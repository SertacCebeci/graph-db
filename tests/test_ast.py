from prolog.ast import Atom, Number, Variable, Compound, Fact, Rule, Query


def test_atom_creation():
    a = Atom("tom")
    assert a.name == "tom"
    assert str(a) == "tom"


def test_number_creation():
    n = Number(42)
    assert n.value == 42
    assert str(n) == "42"


def test_variable_creation():
    v = Variable("X")
    assert v.name == "X"
    assert str(v) == "X"


def test_compound_creation():
    c = Compound("parent", [Atom("tom"), Atom("bob")])
    assert c.functor == "parent"
    assert len(c.args) == 2
    assert str(c) == "parent(tom, bob)"


def test_compound_key():
    c = Compound("parent", [Atom("tom"), Atom("bob")])
    assert c.key == "parent/2"


def test_fact_creation():
    f = Fact(Compound("parent", [Atom("tom"), Atom("bob")]))
    assert str(f) == "parent(tom, bob)."


def test_rule_creation():
    head = Compound("grandparent", [Variable("X"), Variable("Z")])
    body = [
        Compound("parent", [Variable("X"), Variable("Y")]),
        Compound("parent", [Variable("Y"), Variable("Z")]),
    ]
    r = Rule(head, body)
    assert str(r) == "grandparent(X, Z) :- parent(X, Y), parent(Y, Z)."


def test_query_creation():
    q = Query([Compound("parent", [Atom("tom"), Variable("X")])])
    assert str(q) == "?- parent(tom, X)."


def test_list_display():
    lst = Compound(".", [Atom("a"), Compound(".", [Atom("b"), Compound(".", [Atom("c"), Atom("[]")])])])
    assert str(lst) == "[a, b, c]"


def test_empty_list():
    assert str(Atom("[]")) == "[]"


def test_atom_equality():
    assert Atom("tom") == Atom("tom")
    assert Atom("tom") != Atom("bob")


def test_compound_equality():
    c1 = Compound("f", [Atom("a"), Number(1)])
    c2 = Compound("f", [Atom("a"), Number(1)])
    assert c1 == c2
