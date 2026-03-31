"""Depth-first backtracking solver with cut support."""

from typing import Generator
from prolog.ast import Term, Atom, Number, Variable, Compound, Fact, Rule
from prolog.unifier import unify, apply_substitution, walk


class CutException(Exception):
    pass


class Solver:
    def __init__(self, knowledge_base: dict, builtins: dict | None = None):
        self.kb = knowledge_base
        self.builtins = builtins or {}
        self._var_counter = 0

    def solve(self, goals: list[Term], sub: dict) -> Generator[dict, None, None]:
        if not goals:
            # Resolve all variable bindings to their final values
            resolved = {}
            for var, val in sub.items():
                resolved[var] = apply_substitution(val, sub)
            yield resolved
            return

        goal = goals[0]
        rest = goals[1:]
        resolved_goal = apply_substitution(goal, sub)

        # Handle cut
        if isinstance(resolved_goal, Atom) and resolved_goal.name == "!":
            yield from self.solve(rest, sub)
            raise CutException()

        # Handle true/fail
        if isinstance(resolved_goal, Atom) and resolved_goal.name == "true":
            yield from self.solve(rest, sub)
            return
        if isinstance(resolved_goal, Atom) and resolved_goal.name == "fail":
            return

        # Convert bare atoms to Compound for lookup
        if isinstance(resolved_goal, Atom):
            resolved_goal = Compound(resolved_goal.name, [])

        # Check builtins first
        if isinstance(resolved_goal, Compound):
            key = resolved_goal.key
            if key in self.builtins:
                handler = self.builtins[key]
                yield from handler(self, resolved_goal, sub, rest)
                return

        # KB lookup
        if isinstance(resolved_goal, Compound):
            key = resolved_goal.key
            clauses = self.kb.get(key, [])
            for clause in clauses:
                renamed = self._rename_variables(clause)
                if isinstance(renamed, Fact):
                    new_sub = unify(resolved_goal, renamed.head, sub)
                    if new_sub is not None:
                        try:
                            yield from self.solve(rest, new_sub)
                        except CutException:
                            return
                elif isinstance(renamed, Rule):
                    new_sub = unify(resolved_goal, renamed.head, sub)
                    if new_sub is not None:
                        new_goals = list(renamed.body) + rest
                        try:
                            yield from self.solve(new_goals, new_sub)
                        except CutException:
                            return

    def _rename_variables(self, clause):
        self._var_counter += 1
        suffix = f"_{self._var_counter}"
        mapping = {}

        def rename_term(term: Term) -> Term:
            if isinstance(term, Variable):
                if term.name not in mapping:
                    mapping[term.name] = Variable(f"{term.name}{suffix}")
                return mapping[term.name]
            if isinstance(term, Compound):
                return Compound(term.functor, [rename_term(a) for a in term.args])
            return term  # Atom, Number unchanged

        if isinstance(clause, Fact):
            return Fact(rename_term(clause.head))
        if isinstance(clause, Rule):
            return Rule(
                rename_term(clause.head),
                [rename_term(g) for g in clause.body],
            )
        return clause
