from prolog.solver import Solver
from prolog.ast import Atom, Variable, Compound, Fact, Rule


def make_kb(clauses):
    kb = {}
    for clause in clauses:
        key = clause.head.key
        kb.setdefault(key, []).append(clause)
    return kb


def test_simple_fact_query():
    kb = make_kb([
        Fact(Compound("parent", [Atom("tom"), Atom("bob")])),
        Fact(Compound("parent", [Atom("tom"), Atom("liz")])),
    ])
    solver = Solver(kb)
    results = list(solver.solve(
        [Compound("parent", [Atom("tom"), Variable("X")])], {}
    ))
    names = [r[Variable("X")].name for r in results]
    assert "bob" in names
    assert "liz" in names


def test_rule_query():
    kb = make_kb([
        Fact(Compound("parent", [Atom("tom"), Atom("bob")])),
        Fact(Compound("parent", [Atom("bob"), Atom("ann")])),
        Rule(
            Compound("grandparent", [Variable("X"), Variable("Z")]),
            [
                Compound("parent", [Variable("X"), Variable("Y")]),
                Compound("parent", [Variable("Y"), Variable("Z")]),
            ],
        ),
    ])
    solver = Solver(kb)
    results = list(solver.solve(
        [Compound("grandparent", [Atom("tom"), Variable("W")])], {}
    ))
    assert len(results) == 1
    assert results[0][Variable("W")] == Atom("ann")


def test_no_match():
    kb = make_kb([Fact(Compound("parent", [Atom("tom"), Atom("bob")]))])
    solver = Solver(kb)
    results = list(solver.solve(
        [Compound("parent", [Atom("bob"), Variable("X")])], {}
    ))
    assert results == []


def test_multiple_goals():
    kb = make_kb([
        Fact(Compound("parent", [Atom("tom"), Atom("bob")])),
        Fact(Compound("parent", [Atom("tom"), Atom("liz")])),
        Fact(Compound("male", [Atom("bob")])),
    ])
    solver = Solver(kb)
    results = list(solver.solve([
        Compound("parent", [Atom("tom"), Variable("X")]),
        Compound("male", [Variable("X")]),
    ], {}))
    assert len(results) == 1
    assert results[0][Variable("X")] == Atom("bob")


def test_recursive_rule():
    kb = make_kb([
        Fact(Compound("parent", [Atom("tom"), Atom("bob")])),
        Fact(Compound("parent", [Atom("bob"), Atom("ann")])),
        Fact(Compound("parent", [Atom("ann"), Atom("pat")])),
        Rule(
            Compound("ancestor", [Variable("X"), Variable("Y")]),
            [Compound("parent", [Variable("X"), Variable("Y")])],
        ),
        Rule(
            Compound("ancestor", [Variable("X"), Variable("Y")]),
            [
                Compound("parent", [Variable("X"), Variable("Z")]),
                Compound("ancestor", [Variable("Z"), Variable("Y")]),
            ],
        ),
    ])
    solver = Solver(kb)
    results = list(solver.solve(
        [Compound("ancestor", [Atom("tom"), Variable("W")])], {}
    ))
    names = sorted([r[Variable("W")].name for r in results])
    assert names == ["ann", "bob", "pat"]
