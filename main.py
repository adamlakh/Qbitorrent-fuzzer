import argparse
from fandango.language.tree import DerivationTree

from grammar_fuzzer import GrammarFuzzer
from oracle import h11_parse
from parser_harness import Harness
from findings import categorize, save_finding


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


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("-g", "--grammar", default="http.fan")
    parser.add_argument("-n", "--iterations", type=int, default=500)
    parser.add_argument("-o", "--output", default="findings")
    return parser.parse_args()
    

def add_if_new(seen: set[tuple[int, int]],
               corpus: list[tuple[int, DerivationTree]],
               tree: DerivationTree,
               edges: set[tuple[int, int]]) -> tuple[list[tuple[int, DerivationTree]], int]:
    new = edges - seen
    if new:
        seen |= new
        corpus = corpus + [(len(new), tree)]
    return corpus, len(new)

def main() -> None:
    # getting the arguments
    args = parse_args()

    # building the harness in c++ (the code that executes the code to fuzz and returns teh output + the cfg)
    harness = Harness()
    harness.build()
    
    # initialising the first set of trees
    fuzzer = GrammarFuzzer(args.grammar)
    trees = fuzzer.initial_trees(args.iterations)

    seen = set()
    corpus: list[tuple[int, DerivationTree]] = []
    mismatches = 0
    counts = {}
    for i, tree in enumerate(trees):
        request = tree.to_bytes()
        real, edges = harness.run(request)

        corpus, new = add_if_new(seen, corpus, tree, edges)

        print(i, "new:", new, "total:", len(seen))
        
        expected = h11_parse(request)

        if real != expected:
            mismatches += 1
            category = categorize(request)
            counts[category] = counts.get(category, 0) + 1
            save_finding(args.output, request, category, real, expected)

    print("=" * 70)
    for category, n in counts.items():
        print(f"  {category}: {n}")

if __name__ == "__main__":
    main()