"""Tests for PrologEngine public API."""

from prolog.engine import PrologEngine


def test_consult_and_query():
    engine = PrologEngine()
    engine.consult("parent(tom, bob).")
    engine.consult("parent(tom, liz).")
    results = engine.query("parent(tom, X)")
    assert len(results) == 2
    names = [r["X"] for r in results]
    assert "bob" in names
    assert "liz" in names


def test_load_file(tmp_path):
    pl_file = tmp_path / "test.pl"
    pl_file.write_text("parent(tom, bob).\nparent(tom, liz).\n")
    engine = PrologEngine()
    engine.load(str(pl_file))
    results = engine.query("parent(tom, X)")
    assert len(results) == 2


def test_query_with_rule():
    engine = PrologEngine()
    engine.consult("parent(tom, bob).")
    engine.consult("parent(bob, ann).")
    engine.consult("grandparent(X, Z) :- parent(X, Y), parent(Y, Z).")
    results = engine.query("grandparent(tom, W)")
    assert len(results) == 1
    assert results[0]["W"] == "ann"


def test_query_iter():
    engine = PrologEngine()
    engine.consult("num(1). num(2). num(3).")
    results = list(engine.query_iter("num(X)"))
    assert len(results) == 3


def test_query_no_variables():
    engine = PrologEngine()
    engine.consult("parent(tom, bob).")
    results = engine.query("parent(tom, bob)")
    assert len(results) == 1
    assert results[0] == {}


def test_query_no_match():
    engine = PrologEngine()
    engine.consult("parent(tom, bob).")
    results = engine.query("parent(bob, tom)")
    assert results == []


def test_consult_multiple():
    engine = PrologEngine()
    engine.consult("a(1). a(2). a(3).")
    results = engine.query("a(X)")
    assert len(results) == 3
