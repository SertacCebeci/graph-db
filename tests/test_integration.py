"""End-to-end integration tests for the Prolog interpreter."""

from prolog.engine import PrologEngine


def test_family_tree():
    engine = PrologEngine()
    engine.consult("""
        parent(tom, bob).
        parent(tom, liz).
        parent(bob, ann).
        parent(bob, pat).
        grandparent(X, Z) :- parent(X, Y), parent(Y, Z).
        sibling(X, Y) :- parent(Z, X), parent(Z, Y), X \\= Y.
    """)
    gp = engine.query("grandparent(tom, X)")
    names = sorted([r["X"] for r in gp])
    assert names == ["ann", "pat"]
    sibs = engine.query("sibling(ann, X)")
    assert len(sibs) == 1
    assert sibs[0]["X"] == "pat"


def test_factorial():
    engine = PrologEngine()
    engine.consult("""
        factorial(0, 1) :- !.
        factorial(N, F) :-
            N > 0,
            N1 is N - 1,
            factorial(N1, F1),
            F is N * F1.
    """)
    results = engine.query("factorial(5, X)")
    assert len(results) == 1
    assert results[0]["X"] == "120"


def test_list_operations():
    engine = PrologEngine()
    engine.consult("""
        my_reverse([], []).
        my_reverse([H|T], R) :- my_reverse(T, RT), append(RT, [H], R).
    """)
    results = engine.query("my_reverse([a, b, c], X)")
    assert len(results) == 1
    assert results[0]["X"] == "[c, b, a]"


def test_fibonacci():
    engine = PrologEngine()
    engine.consult("""
        fib(0, 0) :- !.
        fib(1, 1) :- !.
        fib(N, F) :-
            N > 1,
            N1 is N - 1,
            N2 is N - 2,
            fib(N1, F1),
            fib(N2, F2),
            F is F1 + F2.
    """)
    results = engine.query("fib(6, X)")
    assert len(results) == 1
    assert results[0]["X"] == "8"


def test_member_check():
    engine = PrologEngine()
    results = engine.query("member(b, [a, b, c])")
    assert len(results) == 1
    results = engine.query("member(d, [a, b, c])")
    assert len(results) == 0


def test_findall_integration():
    engine = PrologEngine()
    engine.consult("""
        color(red).
        color(green).
        color(blue).
    """)
    results = engine.query("findall(X, color(X), L)")
    assert len(results) == 1
    assert results[0]["L"] == "[red, green, blue]"


def test_dynamic_assert_retract():
    engine = PrologEngine()
    engine.consult("animal(cat).")
    results = engine.query("animal(X)")
    assert len(results) == 1
    engine.query("assert(animal(dog))")
    results = engine.query("animal(X)")
    assert len(results) == 2
    engine.query("retract(animal(cat))")
    results = engine.query("animal(X)")
    assert len(results) == 1
    assert results[0]["X"] == "dog"


def test_negation_as_failure():
    engine = PrologEngine()
    engine.consult("""
        bird(tweety).
        bird(penguin).
        flies(X) :- bird(X), \\+ penguin(X).
        penguin(penguin).
    """)
    results = engine.query("flies(tweety)")
    assert len(results) == 1
    results = engine.query("flies(penguin)")
    assert len(results) == 0
