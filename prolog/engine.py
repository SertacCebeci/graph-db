"""PrologEngine: public API for the Prolog interpreter."""

from typing import Iterator

from .ast import Fact, Rule, Query, Variable, Compound, Atom
from .parser import Parser
from .solver import Solver
from .builtins import get_builtins
from .unifier import apply_substitution


class PrologEngine:
    def __init__(self):
        self._kb: dict = {}
        self._builtins = get_builtins()

    def load(self, path: str) -> None:
        """Load clauses from a Prolog source file."""
        with open(path, "r") as f:
            text = f.read()
        self.consult(text)

    def consult(self, text: str) -> None:
        """Parse and add clauses from a string into the knowledge base."""
        clauses = Parser(text).parse()
        for clause in clauses:
            if isinstance(clause, (Fact, Rule)):
                key = clause.head.key
                self._kb.setdefault(key, []).append(clause)

    def query(self, text: str) -> list[dict[str, str]]:
        """Run a query and return all results as a list of dicts."""
        return list(self.query_iter(text))

    def query_iter(self, text: str) -> Iterator[dict[str, str]]:
        """Run a query and lazily yield result dicts."""
        goals, original_vars = self._parse_query(text)
        solver = Solver(self._kb, self._builtins)
        for sub in solver.solve(goals, {}):
            result = {}
            for var in original_vars:
                val = apply_substitution(var, sub)
                result[var.name] = str(val)
            yield result

    def _parse_query(self, text: str) -> tuple[list, list]:
        """Parse query text, return (goals, original_variables).

        Accepts strings with or without '?-' prefix and trailing '.'.
        """
        text = text.strip()
        # Strip optional ?- prefix
        if text.startswith("?-"):
            text = text[2:].strip()
        # Ensure trailing dot
        if not text.endswith("."):
            text = text + "."
        # Parse as a query
        text = "?- " + text
        clauses = Parser(text).parse()
        query = clauses[0]
        assert isinstance(query, Query)
        # Collect original variable names from goals
        original_vars = []
        seen = set()
        for goal in query.goals:
            self._collect_variables(goal, original_vars, seen)
        return query.goals, original_vars

    def _collect_variables(self, term, variables, seen):
        """Recursively collect Variable instances from a term."""
        if isinstance(term, Variable):
            if term.name != "_" and term.name not in seen:
                seen.add(term.name)
                variables.append(term)
        elif isinstance(term, Compound):
            for arg in term.args:
                self._collect_variables(arg, variables, seen)
