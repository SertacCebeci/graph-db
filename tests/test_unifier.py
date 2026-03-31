from prolog.unifier import unify, apply_substitution
from prolog.ast import Atom, Number, Variable, Compound


def test_unify_identical_atoms():
    sub = unify(Atom("tom"), Atom("tom"), {})
    assert sub == {}


def test_unify_different_atoms_fail():
    result = unify(Atom("tom"), Atom("bob"), {})
    assert result is None


def test_unify_variable_to_atom():
    sub = unify(Variable("X"), Atom("tom"), {})
    assert sub == {Variable("X"): Atom("tom")}


def test_unify_atom_to_variable():
    sub = unify(Atom("tom"), Variable("X"), {})
    assert sub == {Variable("X"): Atom("tom")}


def test_unify_two_variables():
    sub = unify(Variable("X"), Variable("Y"), {})
    assert Variable("X") in sub or Variable("Y") in sub


def test_unify_compound():
    c1 = Compound("f", [Variable("X"), Atom("b")])
    c2 = Compound("f", [Atom("a"), Variable("Y")])
    sub = unify(c1, c2, {})
    assert sub[Variable("X")] == Atom("a")
    assert sub[Variable("Y")] == Atom("b")


def test_unify_compound_different_functor_fail():
    c1 = Compound("f", [Atom("a")])
    c2 = Compound("g", [Atom("a")])
    result = unify(c1, c2, {})
    assert result is None


def test_unify_compound_different_arity_fail():
    c1 = Compound("f", [Atom("a")])
    c2 = Compound("f", [Atom("a"), Atom("b")])
    result = unify(c1, c2, {})
    assert result is None


def test_unify_numbers():
    sub = unify(Number(42), Number(42), {})
    assert sub == {}


def test_unify_different_numbers_fail():
    result = unify(Number(1), Number(2), {})
    assert result is None


def test_unify_nested_compound():
    c1 = Compound("f", [Compound("g", [Variable("X")])])
    c2 = Compound("f", [Compound("g", [Atom("a")])])
    sub = unify(c1, c2, {})
    assert sub[Variable("X")] == Atom("a")


def test_unify_with_existing_substitution():
    sub = {Variable("X"): Atom("tom")}
    result = unify(Variable("X"), Atom("tom"), sub)
    assert result is not None


def test_unify_conflict_with_existing_substitution():
    sub = {Variable("X"): Atom("tom")}
    result = unify(Variable("X"), Atom("bob"), sub)
    assert result is None


def test_occurs_check():
    result = unify(Variable("X"), Compound("f", [Variable("X")]), {})
    assert result is None


def test_apply_substitution():
    sub = {Variable("X"): Atom("tom"), Variable("Y"): Number(42)}
    term = Compound("f", [Variable("X"), Variable("Y")])
    result = apply_substitution(term, sub)
    assert result == Compound("f", [Atom("tom"), Number(42)])


def test_apply_substitution_chain():
    sub = {Variable("X"): Variable("Y"), Variable("Y"): Atom("tom")}
    result = apply_substitution(Variable("X"), sub)
    assert result == Atom("tom")
