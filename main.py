import subprocess
from pathlib import Path
from fandango import Fandango
from fandango.language.tree import DerivationTree
from oracle import Solution, h11_parse
import hashlib
import json
import argparse
import ctypes


buf = (ctypes.c_uint64 * (1 << 16))()

def build_harness() -> None:
    qt = subprocess.run(["pkg-config", "--cflags", "--libs", "Qt6Core"], capture_output=True, text=True, check=True).stdout.split()
    base = ["g++", "-std=c++20", "-fPIC", "-I", "qbt"]
    subprocess.run([*base, "-fsanitize-coverage=trace-pc", "-c",
                    "qbt/base/http/requestparser.cpp", *qt,
                    "-o", "requestparser.o"], check=True)
    subprocess.run([*base, "-shared", "harness.cpp", "requestparser.o",
                    "qbt/base/utils/bytearray.cpp",
                    "qbt/base/utils/string.cpp",
                    *qt, "-o", "harness.so"], check=True)


def generate_trees(grammar_path: str, count: int) -> list[DerivationTree]:
    with open(grammar_path) as f:
        fan = Fandango(f)
    return list(fan.fuzz(desired_solutions=count))



def run_harness(lib: ctypes.CDLL, request: bytes) -> tuple[Solution, set[tuple[int, int]]]:
    status = lib.parse(request, len(request))
    n = lib.get_edges(buf, len(buf))
    edges = set()
    for i in range(n):
        edges.add((buf[2 * i], buf[2 * i + 1]))
    return Solution(status), edges

def format_request(i: int, status: str, request: bytes) -> str:
    head, sep, body = request.partition(b"\r\n\r\n")
    lines = head.decode(errors="replace").split("\r\n")

    out = [
        "=" * 70,
        f"#{i}  status={status}  total={len(request)} bytes",
        "-" * 70,
        f"Request line : {lines[0]}",
    ]
    out += [f"  header     : {h}" for h in lines[1:]]
    if sep:
        out.append(f"Body ({len(body)} bytes):")
        out += [f"  | {b}" for b in body.decode(errors="replace").split("\r\n")]
    return "\n".join(out)

def has_dup_content_length(request: bytes) -> bool:
    head = request.partition(b"\r\n\r\n")[0]
    values = set()
    for line in head.split(b"\r\n")[1:]:
        name, sep, value = line.partition(b":")
        if sep and name.strip().lower() == b"content-length":
            values.add(value.strip())
    return len(values) > 1

def categorize(request: bytes) -> str:
    if has_dup_content_length(request):
        return "dup_content_length"
    return "other"


def save_finding(output: str, request: bytes, category: str, real, expected) -> str:
    fid = hashlib.sha256(request).hexdigest()[:12]
    folder = Path(output) / category
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{fid}.bin"
    if not path.exists():
        path.write_bytes(request)
        with open(folder / "index.jsonl", "a") as f:
            f.write(json.dumps({"id": fid, "real": str(real), "oracle": expected.name}) + "\n")
    return fid

def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("-g", "--grammar", default="http.fan")
    parser.add_argument("-n", "--iterations", type=int, default=500)
    parser.add_argument("-o", "--output", default="findings")
    return parser.parse_args()
    
def main() -> None:
    args = parse_args()
    build_harness()
    lib = ctypes.CDLL("./harness.so")
    trees = generate_trees(args.grammar, args.iterations)
    seen = set()
    corpus: list[tuple[int, DerivationTree]] = []
    mismatches = 0
    counts = {}
    for i, tree in enumerate(trees):
        request = tree.to_bytes()
        real, edges = run_harness(lib, request)

        new = set()
        new = edges - seen

        if len(new) > 0:
            # |= means union with sets
            seen |= new
            corpus.append((len(new), tree))
        print(i, "new:", len(new), "total:", len(seen))
        expected = h11_parse(request)
        label = "CRASH" if real is None else real.name
        if real == expected:
            verdict = "MATCH"
        else:
            verdict = f"MISMATCH (oracle={expected.name})"
            mismatches += 1
            category = categorize(request)
            counts[category] = counts.get(category, 0) + 1
            fid = save_finding(args.output, request, category, label, expected)
    print("=" * 70)
    for category, n in counts.items():
        print(f"  {category}: {n}")

if __name__ == "__main__":
    main()