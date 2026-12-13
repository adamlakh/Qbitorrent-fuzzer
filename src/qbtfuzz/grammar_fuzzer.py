from fandango import Fandango
from fandango.language.tree import DerivationTree


class GrammarFuzzer:
    def __init__(self, grammar_path: str) -> None:
        with open(grammar_path) as f:
            self.fandango = Fandango(f)

    def initial_trees(self, count: int) -> list[DerivationTree]:
        return list(self.fandango.fuzz(desired_solutions=count))

    def offspring(self, population: list[DerivationTree], count: int) -> list[DerivationTree]:
        return self.fandango.fuzz(desired_solutions=len(population) + count, initial_population=population)[len(population):]