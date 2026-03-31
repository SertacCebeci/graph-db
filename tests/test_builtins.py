from prolog.builtins import get_builtins
from prolog.solver import Solver
from prolog.ast import Atom, Number, Variable, Compound, Fact


def make_solver(facts=None):
    kb = {}
    for f in (facts or []):
        key = f.head.key
        kb.setdefault(key, []).append(f)
    return Solver(kb, get_builtins())


def test_true():
    solver = make_solver()
    results = list(solver.solve([Atom("true")], {}))
    assert len(results) == 1


def test_fail():
    solver = make_solver()
    results = list(solver.solve([Atom("fail")], {}))
    assert len(results) == 0


def test_is_arithmetic():
    solver = make_solver()
    goal = Compound("is", [Variable("X"), Compound("+", [Number(3), Number(4)])])
    results = list(solver.solve([goal], {}))
    assert len(results) == 1
    assert results[0][Variable("X")] == Number(7)


def test_is_multiplication():
    solver = make_solver()
    goal = Compound("is", [Variable("X"), Compound("*", [Number(3), Number(4)])])
    results = list(solver.solve([goal], {}))
    assert results[0][Variable("X")] == Number(12)


def test_is_nested_arithmetic():
    solver = make_solver()
    expr = Compound("*", [Compound("+", [Number(3), Number(4)]), Number(2)])
    goal = Compound("is", [Variable("X"), expr])
    results = list(solver.solve([goal], {}))
    assert results[0][Variable("X")] == Number(14)


def test_comparison_lt():
    solver = make_solver()
    results = list(solver.solve([Compound("<", [Number(1), Number(2)])], {}))
    assert len(results) == 1


def test_comparison_lt_fail():
    solver = make_solver()
    results = list(solver.solve([Compound("<", [Number(2), Number(1)])], {}))
    assert len(results) == 0


def test_arith_eq():
    solver = make_solver()
    results = list(solver.solve([Compound("=:=", [Number(5), Compound("+", [Number(2), Number(3)])])], {}))
    assert len(results) == 1


def test_unify_builtin():
    solver = make_solver()
    goal = Compound("=", [Variable("X"), Atom("tom")])
    results = list(solver.solve([goal], {}))
    assert len(results) == 1
    assert results[0][Variable("X")] == Atom("tom")


def test_not_unify():
    solver = make_solver()
    goal = Compound("\\=", [Atom("tom"), Atom("bob")])
    results = list(solver.solve([goal], {}))
    assert len(results) == 1


def test_not_unify_fail():
    solver = make_solver()
    goal = Compound("\\=", [Atom("tom"), Atom("tom")])
    results = list(solver.solve([goal], {}))
    assert len(results) == 0


def test_naf_success():
    solver = make_solver()
    results = list(solver.solve([Compound("\\+", [Atom("fail")])], {}))
    assert len(results) == 1


def test_naf_failure():
    solver = make_solver()
    results = list(solver.solve([Compound("\\+", [Atom("true")])], {}))
    assert len(results) == 0


def test_write(capsys):
    solver = make_solver()
    results = list(solver.solve([Compound("write", [Atom("hello")])], {}))
    assert len(results) == 1
    assert capsys.readouterr().out == "hello"


def test_nl(capsys):
    solver = make_solver()
    list(solver.solve([Compound("nl", [])], {}))
    assert capsys.readouterr().out == "\n"


def test_member():
    solver = make_solver()
    lst = Compound(".", [Atom("a"), Compound(".", [Atom("b"), Compound(".", [Atom("c"), Atom("[]")])])])
    goal = Compound("member", [Variable("X"), lst])
    results = list(solver.solve([goal], {}))
    names = [r[Variable("X")].name for r in results]
    assert names == ["a", "b", "c"]


def test_append():
    solver = make_solver()
    l1 = Compound(".", [Atom("a"), Compound(".", [Atom("b"), Atom("[]")])])
    l2 = Compound(".", [Atom("c"), Atom("[]")])
    goal = Compound("append", [l1, l2, Variable("R")])
    results = list(solver.solve([goal], {}))
    assert len(results) == 1


def test_length():
    solver = make_solver()
    lst = Compound(".", [Atom("a"), Compound(".", [Atom("b"), Compound(".", [Atom("c"), Atom("[]")])])])
    goal = Compound("length", [lst, Variable("N")])
    results = list(solver.solve([goal], {}))
    assert len(results) == 1
    assert results[0][Variable("N")] == Number(3)


def test_findall():
    kb = {}
    for name in ["bob", "liz", "ann"]:
        f = Fact(Compound("person", [Atom(name)]))
        kb.setdefault(f.head.key, []).append(f)
    solver = Solver(kb, get_builtins())
    goal = Compound("findall", [Variable("X"), Compound("person", [Variable("X")]), Variable("L")])
    results = list(solver.solve([goal], {}))
    assert len(results) == 1


def test_assert_and_query():
    solver = make_solver()
    assert_goal = Compound("assert", [Compound("color", [Atom("red")])])
    list(solver.solve([assert_goal], {}))
    results = list(solver.solve([Compound("color", [Variable("X")])], {}))
    assert len(results) == 1
    assert results[0][Variable("X")] == Atom("red")


def test_retract():
    kb = {}
    f = Fact(Compound("color", [Atom("red")]))
    kb.setdefault(f.head.key, []).append(f)
    solver = Solver(kb, get_builtins())
    list(solver.solve([Compound("retract", [Compound("color", [Atom("red")])])], {}))
    results = list(solver.solve([Compound("color", [Variable("X")])], {}))
    assert results == []
