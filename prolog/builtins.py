"""Built-in predicates for the Prolog interpreter."""

from prolog.ast import Term, Atom, Number, Variable, Compound, Fact
from prolog.unifier import unify, apply_substitution, walk


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _eval_arithmetic(term, sub):
    """Recursively evaluate an arithmetic expression, return a Number."""
    term = apply_substitution(term, sub)
    if isinstance(term, Number):
        return term
    if isinstance(term, Variable):
        raise ValueError(f"Unbound variable in arithmetic expression: {term}")
    if isinstance(term, Compound):
        # Unary minus
        if term.functor == "-" and len(term.args) == 1:
            val = _eval_arithmetic(term.args[0], sub)
            return _make_number(-val.value)
        # Binary operators
        if len(term.args) == 2:
            left = _eval_arithmetic(term.args[0], sub).value
            right = _eval_arithmetic(term.args[1], sub).value
            if term.functor == "+":
                return _make_number(left + right)
            if term.functor == "-":
                return _make_number(left - right)
            if term.functor == "*":
                return _make_number(left * right)
            if term.functor == "/":
                return _make_number(left / right)
    raise ValueError(f"Cannot evaluate arithmetic expression: {term}")


def _make_number(value):
    """Create a Number, converting float to int when appropriate."""
    if isinstance(value, float) and value.is_integer():
        return Number(int(value))
    return Number(value)


def _python_to_list(elements):
    """Convert a Python list of terms to a Prolog list."""
    result = Atom("[]")
    for elem in reversed(elements):
        result = Compound(".", [elem, result])
    return result


def _list_to_python(term):
    """Convert a Prolog list to a Python list of terms."""
    elements = []
    current = term
    while isinstance(current, Compound) and current.functor == "." and len(current.args) == 2:
        elements.append(current.args[0])
        current = current.args[1]
    if isinstance(current, Atom) and current.name == "[]":
        return elements
    return None  # Not a proper list


# ---------------------------------------------------------------------------
# Builtin handlers
# Each handler is a generator: handler(solver, goal, sub, rest) -> yields subs
# ---------------------------------------------------------------------------

def _builtin_is(solver, goal, sub, rest):
    lhs = goal.args[0]
    rhs = goal.args[1]
    value = _eval_arithmetic(rhs, sub)
    new_sub = unify(lhs, value, sub)
    if new_sub is not None:
        yield from solver.solve(rest, new_sub)


def _make_comparison(op):
    def handler(solver, goal, sub, rest):
        left = _eval_arithmetic(goal.args[0], sub)
        right = _eval_arithmetic(goal.args[1], sub)
        if op(left.value, right.value):
            yield from solver.solve(rest, sub)
    return handler


def _builtin_unify(solver, goal, sub, rest):
    new_sub = unify(goal.args[0], goal.args[1], sub)
    if new_sub is not None:
        yield from solver.solve(rest, new_sub)


def _builtin_not_unify(solver, goal, sub, rest):
    new_sub = unify(goal.args[0], goal.args[1], sub)
    if new_sub is None:
        yield from solver.solve(rest, sub)


def _builtin_structural_eq(solver, goal, sub, rest):
    t1 = apply_substitution(goal.args[0], sub)
    t2 = apply_substitution(goal.args[1], sub)
    if t1 == t2:
        yield from solver.solve(rest, sub)


def _builtin_structural_neq(solver, goal, sub, rest):
    t1 = apply_substitution(goal.args[0], sub)
    t2 = apply_substitution(goal.args[1], sub)
    if t1 != t2:
        yield from solver.solve(rest, sub)


def _builtin_naf(solver, goal, sub, rest):
    """Negation as failure: \\+(Goal) succeeds if Goal fails."""
    inner_goal = goal.args[0]
    # Check if inner goal has any solution
    found = False
    for _ in solver.solve([inner_goal], sub):
        found = True
        break
    if not found:
        yield from solver.solve(rest, sub)


def _builtin_write(solver, goal, sub, rest):
    term = apply_substitution(goal.args[0], sub)
    print(str(term), end="")
    yield from solver.solve(rest, sub)


def _builtin_nl(solver, goal, sub, rest):
    print()
    yield from solver.solve(rest, sub)


def _builtin_writeln(solver, goal, sub, rest):
    term = apply_substitution(goal.args[0], sub)
    print(str(term))
    yield from solver.solve(rest, sub)


def _builtin_member(solver, goal, sub, rest):
    elem = goal.args[0]
    lst = apply_substitution(goal.args[1], sub)
    current = lst
    while isinstance(current, Compound) and current.functor == "." and len(current.args) == 2:
        head = current.args[0]
        new_sub = unify(elem, head, sub)
        if new_sub is not None:
            yield from solver.solve(rest, new_sub)
        current = current.args[1]


def _builtin_append(solver, goal, sub, rest):
    l1 = apply_substitution(goal.args[0], sub)
    l2 = apply_substitution(goal.args[1], sub)
    l3 = goal.args[2]

    if isinstance(l1, Atom) and l1.name == "[]":
        # append([], L2, L3) -> unify L2 with L3
        new_sub = unify(l2, l3, sub)
        if new_sub is not None:
            yield from solver.solve(rest, new_sub)
    elif isinstance(l1, Compound) and l1.functor == "." and len(l1.args) == 2:
        # append([H|T1], L2, [H|T3]) -> append(T1, L2, T3)
        head = l1.args[0]
        tail = l1.args[1]
        # Create a fresh variable for the result tail
        solver._var_counter += 1
        t3_var = Variable(f"_AppendT{solver._var_counter}")
        result = Compound(".", [head, t3_var])
        new_sub = unify(l3, result, sub)
        if new_sub is not None:
            append_goal = Compound("append", [tail, l2, t3_var])
            yield from solver.solve([append_goal] + list(rest), new_sub)


def _builtin_length(solver, goal, sub, rest):
    lst = apply_substitution(goal.args[0], sub)
    elements = _list_to_python(lst)
    if elements is not None:
        length = Number(len(elements))
        new_sub = unify(goal.args[1], length, sub)
        if new_sub is not None:
            yield from solver.solve(rest, new_sub)


def _builtin_last(solver, goal, sub, rest):
    lst = apply_substitution(goal.args[0], sub)
    elements = _list_to_python(lst)
    if elements is not None and len(elements) > 0:
        new_sub = unify(goal.args[1], elements[-1], sub)
        if new_sub is not None:
            yield from solver.solve(rest, new_sub)


def _builtin_reverse(solver, goal, sub, rest):
    lst = apply_substitution(goal.args[0], sub)
    elements = _list_to_python(lst)
    if elements is not None:
        reversed_list = _python_to_list(list(reversed(elements)))
        new_sub = unify(goal.args[1], reversed_list, sub)
        if new_sub is not None:
            yield from solver.solve(rest, new_sub)


def _builtin_assert(solver, goal, sub, rest):
    term = apply_substitution(goal.args[0], sub)
    fact = Fact(term)
    key = term.key if isinstance(term, Compound) else f"{term}/0"
    solver.kb.setdefault(key, []).append(fact)
    yield from solver.solve(rest, sub)


def _builtin_retract(solver, goal, sub, rest):
    term = apply_substitution(goal.args[0], sub)
    key = term.key if isinstance(term, Compound) else f"{term}/0"
    clauses = solver.kb.get(key, [])
    for i, clause in enumerate(clauses):
        if isinstance(clause, Fact):
            new_sub = unify(term, clause.head, sub)
            if new_sub is not None:
                solver.kb[key] = clauses[:i] + clauses[i+1:]
                yield from solver.solve(rest, new_sub)
                return


def _builtin_findall(solver, goal, sub, rest):
    template = goal.args[0]
    query = goal.args[1]
    bag = goal.args[2]

    collected = []
    for result_sub in solver.solve([query], sub):
        collected.append(apply_substitution(template, result_sub))

    result_list = _python_to_list(collected)
    new_sub = unify(bag, result_list, sub)
    if new_sub is not None:
        yield from solver.solve(rest, new_sub)


# ---------------------------------------------------------------------------
# Registry
# ---------------------------------------------------------------------------

def get_builtins():
    import operator
    return {
        "is/2": _builtin_is,
        "</2": _make_comparison(operator.lt),
        ">/2": _make_comparison(operator.gt),
        ">=/2": _make_comparison(operator.ge),
        "=</2": _make_comparison(operator.le),
        "=:=/2": _make_comparison(operator.eq),
        "=\\=/2": _make_comparison(operator.ne),
        "=/2": _builtin_unify,
        "\\=/2": _builtin_not_unify,
        "==/2": _builtin_structural_eq,
        "\\==/2": _builtin_structural_neq,
        "\\+/1": _builtin_naf,
        "write/1": _builtin_write,
        "nl/0": _builtin_nl,
        "writeln/1": _builtin_writeln,
        "member/2": _builtin_member,
        "append/3": _builtin_append,
        "length/2": _builtin_length,
        "last/2": _builtin_last,
        "reverse/2": _builtin_reverse,
        "assert/1": _builtin_assert,
        "retract/1": _builtin_retract,
        "findall/3": _builtin_findall,
    }
