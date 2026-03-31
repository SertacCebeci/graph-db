"""Robinson's unification algorithm with occurs check."""

from prolog.ast import Term, Atom, Number, Variable, Compound


def unify(t1: Term, t2: Term, sub: dict) -> dict | None:
    """Unify two terms under substitution, return new sub or None on failure."""
    t1 = walk(t1, sub)
    t2 = walk(t2, sub)
    if isinstance(t1, Variable):
        return _unify_variable(t1, t2, sub)
    if isinstance(t2, Variable):
        return _unify_variable(t2, t1, sub)
    if isinstance(t1, Atom) and isinstance(t2, Atom):
        return dict(sub) if t1.name == t2.name else None
    if isinstance(t1, Number) and isinstance(t2, Number):
        return dict(sub) if t1.value == t2.value else None
    if isinstance(t1, Compound) and isinstance(t2, Compound):
        if t1.functor != t2.functor or len(t1.args) != len(t2.args):
            return None
        current_sub = dict(sub)
        for a1, a2 in zip(t1.args, t2.args):
            current_sub = unify(a1, a2, current_sub)
            if current_sub is None:
                return None
        return current_sub
    return None


def _unify_variable(var: Variable, term: Term, sub: dict) -> dict | None:
    """Unify a variable with a term, performing occurs check."""
    if isinstance(term, Variable) and var.name == term.name:
        return dict(sub)
    if _occurs_in(var, term, sub):
        return None
    new_sub = dict(sub)
    new_sub[var] = term
    return new_sub


def _occurs_in(var: Variable, term: Term, sub: dict) -> bool:
    """Check if var occurs in term (after walking)."""
    term = walk(term, sub)
    if isinstance(term, Variable):
        return var.name == term.name
    if isinstance(term, Compound):
        return any(_occurs_in(var, arg, sub) for arg in term.args)
    return False


def walk(term: Term, sub: dict) -> Term:
    """Follow variable bindings to final value."""
    while isinstance(term, Variable) and term in sub:
        term = sub[term]
    return term


def apply_substitution(term: Term, sub: dict) -> Term:
    """Recursively apply substitution to a term."""
    term = walk(term, sub)
    if isinstance(term, (Atom, Number, Variable)):
        return term
    if isinstance(term, Compound):
        new_args = [apply_substitution(arg, sub) for arg in term.args]
        return Compound(term.functor, new_args)
    return term
