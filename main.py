import subprocess
from pathlib import Path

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

Path("harness.cpp").write_text(CPP)
qt = subprocess.run(["pkg-config", "--cflags", "--libs", "Qt6Core"],
                    capture_output=True, text=True, check=True).stdout.split()
subprocess.run(["g++", "-std=c++20", "-fPIC", "-I", "qbt", "harness.cpp",
                "qbt/base/http/requestparser.cpp",
                "qbt/base/utils/bytearray.cpp",
                "qbt/base/utils/string.cpp",
                *qt, "-o", "harness"], check=True)
                
from pathlib import Path
B = b"----Fuzz123"
body = (
    b"--" + B + b"\r\n"
    b'Content-Disposition: form-data; name="a"\r\n\r\n'
    b"hello\r\n"
    b"--" + B + b"--\r\n"
)
Path("example.txt").write_bytes(
    b"POST /x HTTP/1.1\r\n"
    b"Content-Type: multipart/form-data; boundary=" + B + b"; charset=utf-8\r\n"
    b"Content-Length: " + str(len(body)).encode() + b"\r\n"
    b"\r\n" + body
)

request = Path("example.txt").read_bytes()
result = subprocess.run(["./harness"], input=request, capture_output=True)
print(result)