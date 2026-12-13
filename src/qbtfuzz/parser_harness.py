import ctypes
import subprocess
from oracle import Solution
import os

class Harness:
    def __init__(self) -> None:
        self.buf = (ctypes.c_uint64 * (1 << 16))()
        self.lib = None

    def build(self) -> None:
        os.makedirs("build", exist_ok=True)
        qt = subprocess.run(["pkg-config", "--cflags", "--libs", "Qt6Core"],
                            capture_output=True, text=True, check=True).stdout.split()
        base = ["g++", "-std=c++20", "-fPIC", "-I", "qbt"]
        subprocess.run([*base, "-fsanitize-coverage=trace-pc", "-c",
                        "qbt/base/http/requestparser.cpp", *qt,
                        "-o", "build/requestparser.o"], check=True)
        subprocess.run([*base, "-shared", "src/qbtfuzz/harness.cpp", "build/requestparser.o",
                        "qbt/base/utils/bytearray.cpp",
                        "qbt/base/utils/string.cpp",
                        *qt, "-o", "build/harness.so"], check=True)
        self.lib = ctypes.CDLL("./build/harness.so")

    def run(self, request: bytes) -> tuple[Solution, set[tuple[int, int]]]:
        status = self.lib.parse(request, len(request))
        n = self.lib.get_edges(self.buf, len(self.buf))
        edges = set()
        for i in range(n):
            edges.add((self.buf[2 * i], self.buf[2 * i + 1]))
        return Solution(status), edges