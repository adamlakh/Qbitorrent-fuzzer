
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
