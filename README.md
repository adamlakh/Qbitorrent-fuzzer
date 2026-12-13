# Qbitorrent-fuzzer

This project is a grammar-based, coverage-guided fuzzer for the HTTP request parser of qBittorrent
(`base/http/requestparser.cpp`). It builds requests from a grammar, mutates the ones that reach
new code, and compares the parser's answer with a built oracle using h11 python library.

## How it works
1. `grammar/http.fan` describes valid-ish HTTP requests (GET/HEAD, POST form, POST multipart).
2. The parser is compiled with `-fsanitize-coverage=trace-pc` together with `harness.cpp`, which records the control flow graph edges. Python loads it through ctypes.
3. A request that hits new edges is kept in the corpus. Each generation mutates the corpus with Fandango.
4. Every request also goes through the oracle (`oracle.py`), a small wrapper around h11 that returns the same results as qBittorrent: OK, Incomplete, BadMethod, BadRequest.
5. If the oracle differs, the request is written to `findings/<category>/<hash>.bin`, with the two results in `index.jsonl`.

The oracle is not a pure h11 call. It adds a `Host` header when missing, checks multipart bodies by hand, and returns OK for GET/HEAD without looking at `Content-Length`, because qBittorrent never reads a body for those methods se we treid to simulate that.

## Setup

Needs g++, pkg-config and Qt6 headers (on Debian/Ubuntu: `sudo apt install g++ pkg-config qt6-base-dev`).

```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run

From the project root (Always run from the root, the paths are relative):

```
python3 src/qbtfuzz/main.py
python3 src/qbtfuzz/main.py -s 20 -G 100 -i 20
```

| flag | meaning | default |
|------|---------|---------|
| `-s` | seed requests generated at the start | 10 |
| `-G` | generations | 50 |
| `-i` | new requests per generation | 10 |
| `-g` | grammar file | `grammar/http.fan` |
| `-o` | output folder | `findings` |

To replay a saved finding against the oracle:

```
python3 -c "import sys; sys.path.insert(0,'src/qbtfuzz'); from oracle import h11_parse; print(h11_parse(open(sys.argv[1],'rb').read()))" findings/category/<id>.bin
```

## Layout

```
grammar/    Fandango grammar
seeds/      hand-written example requests
qbt/        copy of qBittorrent's base/ sources (the code under test)
src/qbtfuzz/
    main.py            CLI and the fuzzing loop
    parser_harness.py  builds and calls the C++ harness
    harness.cpp        calls the parser, records coverage
    grammar_fuzzer.py  Fandango wrapper
    oracle.py          h11-based reference
    findings.py        categorizes and saves mismatches
build/      compiled output (ignored by git)
findings/   saved mismatches (ignored by git)
```

## Known differences

- Duplicate `Content-Length` headers: qBittorrent and h11 disagree (category `dup_content_length`).

## Handled in the oracle

- `Host` header: the grammar almost never produces one, and h11 rejects HTTP/1.1 requests
  without it (RFC 7230, 5.4). qBittorrent doesn't care. The oracle adds `Host: x` when it is
  missing, so this doesn't hide every other difference.

- `Content-Length` on GET/HEAD: qBittorrent ignores it and answers OK right after the headers,
  while h11 waits for a body. The oracle returns OK for these on purpose, so they are not
  reported. This could matter if a client really sends a body after such a request, since
  qBittorrent would leave those bytes unread.

## Grammar sources

`grammar/http.fan` is written from these references:

- [RFC 7230](https://www.rfc-editor.org/rfc/rfc7230): HTTP/1.1 message syntax (request line, headers, body length)
- [RFC 7230 §7](https://www.rfc-editor.org/rfc/rfc7230#section-7): ABNF list extension (`#rule`)
- [RFC 7231 §4.2.3](https://www.rfc-editor.org/rfc/rfc7231#section-4.2.3): cacheable methods
- [RFC 9112](https://www.rfc-editor.org/rfc/rfc9112.txt): current HTTP/1.1 spec, replaces RFC 7230
- [RFC 3986 §3.3](https://www.rfc-editor.org/rfc/rfc3986#section-3.3): URI path (`<path>`, `<segment>`, `<pchar>`)
- [RFC 3986 §3.4](https://www.rfc-editor.org/rfc/rfc3986#section-3.4): URI query (`<query>`, `<param>`)
- [MDN: HTTP request methods](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Methods)
- [qBittorrent's request parser](https://github.com/qbittorrent/qBittorrent/blob/master/src/base/http/requestparser.cpp):
  the code under test. The grammar follows what it accepts (GET/HEAD/POST, form and multipart bodies).