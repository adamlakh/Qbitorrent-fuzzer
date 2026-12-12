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
    line, sep, rest = request.partition(b"\r\n")
    if sep and line.endswith(b" HTTP/1.1"):
        return line + b"\r\nHost: x\r\n" + rest
    return request

def h11_parse(request: bytes) -> Solution:
    conn = h11.Connection(h11.SERVER)
    conn.receive_data(add_host(request))

    content_length = 0
    content_type = b""

    while True:
        try:
            event = conn.next_event()
        except h11.RemoteProtocolError:
            return Solution.BadRequest

        if event is h11.NEED_DATA:
            return Solution.Incomplete

        if isinstance(event, h11.Request):
            if event.method in (b"GET", b"HEAD"):
                return Solution.OK
            if event.method not in (b"GET", b"HEAD", b"POST"):
                return Solution.BadMethod

            for name, value in event.headers:
                if name == b"content-length":
                    content_length = int(value)
                    if content_length > MAX_CONTENT_SIZE:
                        return Solution.BadRequest
                elif name == b"content-type":
                    content_type = value.lower()

        elif isinstance(event, h11.EndOfMessage):
            if content_length > 0 and not (
                content_type.startswith(b"application/x-www-form-urlencoded")
                or content_type.startswith(b"multipart/form-data")
            ):
                return Solution.BadRequest
            return Solution.OK

        elif not isinstance(event, h11.Data):
            return Solution.BadRequest