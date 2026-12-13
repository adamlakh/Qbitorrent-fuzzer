import argparse
from fandango.language.tree import DerivationTree

from grammar_fuzzer import GrammarFuzzer
from oracle import h11_parse
from parser_harness import Harness
from findings import categorize, save_finding


#this function was made with claude code to use in case we need prints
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
    parser.add_argument("-g", "--grammar", default="grammar/http.fan", help="path to the Fandango grammar file")
    parser.add_argument("-s", "--seeds", type=int, default=10, help="number of seed trees generated in the first step")
    parser.add_argument("-G", "--generations", type=int, default=50, help="number of generations that will be mutated")
    parser.add_argument("-i", "--iterations", type=int, default=10, help="number of mutations (offspring) produced per generation")
    parser.add_argument("-o", "--output", default="findings", help="directory where mismatches with the oracle are saved")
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
    
    # initialisings
    fuzzer = GrammarFuzzer(args.grammar)
    seen = set()
    corpus = []
    counts = {}

    # size of the first trees
    seeds = fuzzer.initial_trees(args.seeds)

    #cfg loop
    for i, tree in enumerate(seeds):
        request = tree.to_bytes()
        real, edges = harness.run(request)

        corpus, new = add_if_new(seen, corpus, tree, edges)

        #print(i, "new:", new, "total:", len(seen))

    #mutation loop
    for generation in range(args.generations):
        population = [tree for _, tree in corpus]
        candidates = fuzzer.offspring(population, args.iterations)

        for i, tree in enumerate(candidates):
            request = tree.to_bytes()
            real, edges = harness.run(request)

            corpus, new = add_if_new(seen, corpus, tree, edges)
            #print(f"gen {generation} #{i} new: {new} total: {len(seen)}")

            # we wrap the oracle in a try to not cut the whole run if the roacle has a bug
            try:
                expected = h11_parse(request)
            except Exception as e:
                counts["oracle_error"] = counts.get("oracle_error", 0) + 1
                print(f"oracle error on request #{i}: {e!r}")
                continue

            if real != expected:
                category = categorize(request)
                counts[category] = counts.get(category, 0) + 1
                save_finding(args.output, request, category, real, expected)

    print("=" * 70)
    for category, n in counts.items():
        print(f"  {category}: {n}")

if __name__ == "__main__":
    main()