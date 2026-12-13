#include <cstdint>
#include <set>
#include <utility>
#include <QByteArray>
#include "base/http/requestparser.h"

static std::set<std::pair<uintptr_t, uintptr_t>> edges;
static uintptr_t prev = 0;

extern "C" void __sanitizer_cov_trace_pc()
{
    uintptr_t cur = reinterpret_cast<uintptr_t>(__builtin_return_address(0));
    edges.insert({prev, cur});
    prev = cur;
}

extern "C" int parse(const char *data, size_t size)
{
    edges.clear();
    prev = 0;
    auto result = Http::RequestParser::parse(QByteArray(data, size));
    return (int)result.status;
}

extern "C" size_t get_edges(uint64_t *out, size_t max)
{
    size_t n = 0;
    for (const std::pair<uintptr_t, uintptr_t> &e : edges) {
        if (n + 2 > max) break;
        out[n++] = e.first;
        out[n++] = e.second;
    }
    return n / 2;
}