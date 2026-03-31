from prolog.parser import Parser
from prolog.ast import Atom, Number, Variable, Compound, Fact, Rule, Query


def test_parse_fact():
    clauses = Parser("parent(tom, bob).").parse()
    assert len(clauses) == 1
    fact = clauses[0]
    assert isinstance(fact, Fact)
    assert fact.head.functor == "parent"
    assert fact.head.args == (Atom("tom"), Atom("bob"))


def test_parse_atom_fact():
    clauses = Parser("true.").parse()
    assert len(clauses) == 1
    fact = clauses[0]
    assert isinstance(fact, Fact)
    assert fact.head == Compound("true", [])


def test_parse_rule():
    clauses = Parser("grandparent(X, Z) :- parent(X, Y), parent(Y, Z).").parse()
    assert len(clauses) == 1
    rule = clauses[0]
    assert isinstance(rule, Rule)
    assert rule.head.functor == "grandparent"
    assert len(rule.body) == 2


def test_parse_query():
    clauses = Parser("?- parent(tom, X).").parse()
    assert len(clauses) == 1
    query = clauses[0]
    assert isinstance(query, Query)
    assert len(query.goals) == 1


def test_parse_number_args():
    clauses = Parser("age(tom, 42).").parse()
    fact = clauses[0]
    assert fact.head.args[1] == Number(42)


def test_parse_empty_list():
    clauses = Parser("foo([]).").parse()
    fact = clauses[0]
    assert fact.head.args[0] == Atom("[]")


def test_parse_list():
    clauses = Parser("foo([a, b, c]).").parse()
    fact = clauses[0]
    lst = fact.head.args[0]
    assert isinstance(lst, Compound)
    assert lst.functor == "."


def test_parse_list_head_tail():
    clauses = Parser("foo([H|T]).").parse()
    fact = clauses[0]
    lst = fact.head.args[0]
    assert isinstance(lst, Compound)
    assert lst.functor == "."
    assert lst.args[0] == Variable("H")
    assert lst.args[1] == Variable("T")


def test_parse_arithmetic():
    clauses = Parser("?- X is 3 + 4.").parse()
    query = clauses[0]
    goal = query.goals[0]
    assert isinstance(goal, Compound)
    assert goal.functor == "is"


def test_parse_comparison():
    clauses = Parser("?- X > 3.").parse()
    query = clauses[0]
    goal = query.goals[0]
    assert goal.functor == ">"


def test_parse_cut_in_rule():
    clauses = Parser("max(X, Y, X) :- X >= Y, !.").parse()
    rule = clauses[0]
    assert isinstance(rule, Rule)
    assert any(isinstance(g, Atom) and g.name == "!" for g in rule.body)


def test_parse_negation():
    clauses = Parser("?- \\+ member(X, L).").parse()
    query = clauses[0]
    goal = query.goals[0]
    assert goal.functor == "\\+"


def test_parse_multiple_clauses():
    src = "parent(tom, bob). parent(tom, liz). parent(bob, ann)."
    clauses = Parser(src).parse()
    assert len(clauses) == 3


def test_parse_unification():
    clauses = Parser("?- X = tom.").parse()
    query = clauses[0]
    goal = query.goals[0]
    assert goal.functor == "="
