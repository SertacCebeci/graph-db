from dataclasses import dataclass, field
from typing import List as PyList


class Term:
    """Base class for all Prolog terms."""
    def accept(self, visitor, *args, **kwargs):
        method = f"visit_{type(self).__name__.lower()}"
        return getattr(visitor, method)(self, *args, **kwargs)


@dataclass(frozen=True)
class Atom(Term):
    name: str

    def accept(self, visitor, *args, **kwargs):
        return visitor.visit_atom(self, *args, **kwargs)

    def __str__(self):
        return self.name


@dataclass(frozen=True)
class Number(Term):
    value: float | int

    def accept(self, visitor, *args, **kwargs):
        return visitor.visit_number(self, *args, **kwargs)

    def __str__(self):
        if isinstance(self.value, float) and self.value.is_integer():
            return str(int(self.value))
        return str(self.value)


@dataclass(frozen=True)
class Variable(Term):
    name: str

    def accept(self, visitor, *args, **kwargs):
        return visitor.visit_variable(self, *args, **kwargs)

    def __str__(self):
        return self.name


@dataclass(frozen=True)
class Compound(Term):
    functor: str
    args: tuple

    def __init__(self, functor: str, args):
        object.__setattr__(self, 'functor', functor)
        object.__setattr__(self, 'args', tuple(args))

    def accept(self, visitor, *args, **kwargs):
        return visitor.visit_compound(self, *args, **kwargs)

    @property
    def key(self) -> str:
        return f"{self.functor}/{len(self.args)}"

    def __str__(self):
        if self.functor == "." and len(self.args) == 2:
            return self._format_list()
        if len(self.args) == 0:
            return self.functor
        return f"{self.functor}({', '.join(str(a) for a in self.args)})"

    def _format_list(self):
        elements = []
        current = self
        while isinstance(current, Compound) and current.functor == "." and len(current.args) == 2:
            elements.append(str(current.args[0]))
            current = current.args[1]
        if isinstance(current, Atom) and current.name == "[]":
            return f"[{', '.join(elements)}]"
        return f"[{', '.join(elements)} | {current}]"


class Clause:
    """Base class for all Prolog clauses."""
    pass


@dataclass
class Fact(Clause):
    head: Compound

    def __str__(self):
        return f"{self.head}."


@dataclass
class Rule(Clause):
    head: Compound
    body: PyList[Term]

    def __str__(self):
        body_str = ", ".join(str(g) for g in self.body)
        return f"{self.head} :- {body_str}."


@dataclass
class Query(Clause):
    goals: PyList[Term]

    def __str__(self):
        goals_str = ", ".join(str(g) for g in self.goals)
        return f"?- {goals_str}."
