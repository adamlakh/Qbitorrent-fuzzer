import subprocess
from pathlib import Path
from fandango import Fandango
from oracle import Solution, h11_parse

STATUS = {0: "OK", 1: "IncompleteRequest", 2: "BadMethod", 3:"BadRequest"}
GRAMMAR = "http.fan"
DESIRED_SOLUTIONS = 500

def build_harness() -> None:
    qt = subprocess.run(["pkg-config", "--cflags", "--libs", "Qt6Core"],
                        capture_output=True, text=True, check=True).stdout.split()
    subprocess.run(["g++", "-std=c++20", "-fPIC", "-I", "qbt", "harness.cpp",
                    "qbt/base/http/requestparser.cpp",
                    "qbt/base/utils/bytearray.cpp",
                    "qbt/base/utils/string.cpp",
                    *qt, "-o", "harness"], check=True)


def generate_requests(grammar_path: str, count: int) -> list[bytes]:
    with open(grammar_path) as f:
        fan = Fandango(f)
    return [sol.to_bytes() for sol in fan.fuzz(desired_solutions=count)]



def run_harness(request: bytes) -> Solution | None:
    result = subprocess.run(["./harness"], input=request, capture_output=True)
    if result.returncode != 0:
        return None
    return Solution(int(result.stdout.decode().strip()))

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

def main() -> None:
    build_harness()
    requests = generate_requests(GRAMMAR, DESIRED_SOLUTIONS)
    mismatches = 0
    for i, request in enumerate(requests):
        real = run_harness(request)
        expected = h11_parse(request)
        label = "CRASH" if real is None else real.name
        if real == expected:
            verdict = "MATCH"
        else:
            verdict = f"MISMATCH (oracle={expected.name})"
            mismatches += 1
            print(format_request(i, f"{label} | {verdict}", request))
    print("=" * 70)
    print(f"{mismatches} mismatches out of {len(requests)}")


if __name__ == "__main__":
    main()