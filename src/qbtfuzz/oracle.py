from enum import Enum
import h11

# 64 MB
MAX_CONTENT_SIZE = 64 * 1024 * 1024

class Solution(Enum):
    OK = 0
    Incomplete = 1
    BadMethod = 2
    BadRequest = 3

# The grammar almost never produces one that has a host we add it manually in here to not ovcerrite other errors with this one (this is still
# concidered an error according to the rfc 7320 section 5.4). the qBitorrent parser is more lenient
def add_host(request: bytes) -> bytes:
    head = request.partition(b"\r\n\r\n")[0].lower()
    line, sep, rest = request.partition(b"\r\n")
    if sep and line.endswith(b" HTTP/1.1") and b"\r\nhost:" not in head:
        return line + b"\r\nHost: x\r\n" + rest
    return request

def check_part(part: bytes) -> bool:
    eoh = part.find(b"\r\n\r\n")
    if eoh < 0:
        return False

    keys = set()
    for line in part[:eoh].split(b"\r\n"):
        if not line:
            continue
        i = line.find(b":")
        if i <= 0:
            return False
        name = line[:i].strip().lower()
        if name == b"content-disposition":
            for d in line.split(b";"):
                j = d.find(b"=")
                if j >= 0:
                    keys.add(d[:j].strip().lower())
        else:
            keys.add(name)

    return b"filename" in keys or b"name" in keys

def check_multipart(content_type: bytes, body: bytes) -> bool:
    idx = content_type.find(b"boundary=")
    if idx < 0:
        return False
    delim = content_type[idx + len(b"boundary="):].strip().strip(b'"')
    if not delim:
        return False
    dash_delim = b"--" + delim + b"\r\n"
    end_delim = b"--" + delim + b"--\r\n"

    # we drop empty pieces
    parts = [p for p in body.split(dash_delim) if p]

    # a body with no parts at all (for example just delimiter)
    #if not parts:
    #    return False

    # remove the ending delimiter from the last piece
    if parts[-1].endswith(end_delim):
        parts[-1] = parts[-1][:-len(end_delim)]

    return all(check_part(p) for p in parts)


def h11_parse(request: bytes) -> Solution:
    conn = h11.Connection(h11.SERVER)
    conn.receive_data(add_host(request))

    content_length = 0
    content_type = b""
    body = bytearray()

    while True:
        try:
            event = conn.next_event()
        except h11.RemoteProtocolError:
            return Solution.BadRequest

        if event is h11.NEED_DATA:
            return Solution.Incomplete

        if isinstance(event, h11.Request):
            method = event.method
            if method not in (b"GET", b"HEAD", b"POST"):
                return Solution.BadMethod

            if method in (b"GET", b"HEAD"):
                return Solution.OK

            for name, value in event.headers:
                if name == b"content-length":
                    content_length = int(value)
                    if method == b"POST" and content_length > MAX_CONTENT_SIZE:
                        return Solution.BadRequest
                elif name == b"content-type":
                    content_type = value

        elif isinstance(event, h11.Data):
            body += event.data

        elif isinstance(event, h11.EndOfMessage):
            if method == b"POST" and content_length > 0:
                ct = content_type.lower()
                if ct.startswith(b"multipart/form-data"):
                    if not check_multipart(content_type, bytes(body)):
                        return Solution.BadRequest
                elif not ct.startswith(b"application/x-www-form-urlencoded"):
                    return Solution.BadRequest
            return Solution.OK

        else:
            return Solution.BadRequest