import subprocess
from pathlib import Path
from fandango import Fandango

CPP = r"""
#include <iostream>
#include <sstream>
#include <QByteArray>
#include "base/http/requestparser.h"

int main()
{
    std::ostringstream ss;
    ss << std::cin.rdbuf();
    const std::string in = ss.str();

    const Http::RequestParser::ParseResult result = Http::RequestParser::parse(QByteArray(in.data(), in.size()));
    std::cout << (int)result.status << '\n';
}
"""

STATUS = {0: "OK", 1: "IncompleteRequest", 2: "BadMethod", 3:"BadRequest"}
GRAMMAR = "http.fan"
DESIRED_SOLUTIONS = 5

def build_harness() -> None:
    Path("harness.cpp").write_text(CPP)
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



def run_harness(request: bytes) -> str:
    """Feed one request to the harness and return a status label."""
    result = subprocess.run(["./harness"], input=request, capture_output=True)
    if result.returncode != 0:
        return f"CRASH (returncode={result.returncode})"
    code = int(result.stdout.decode().strip())
    return f"{code} ({STATUS.get(code, '?')})"
    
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
    for i, request in enumerate(requests):
        print(format_request(i, run_harness(request), request))
    print("=" * 70)


if __name__ == "__main__":
    main()