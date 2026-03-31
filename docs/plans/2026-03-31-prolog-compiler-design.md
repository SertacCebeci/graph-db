# Prolog Compiler/Interpreter — Design Document

## Overview

A Prolog interpreter built in Python using an AST + visitor pattern architecture. Provides both an importable library (`PrologEngine`) and a CLI with interactive REPL.

## Package Structure

```
prolog/
├── __init__.py          # exports PrologEngine
├── ast.py               # AST node classes
├── lexer.py             # tokenizer
├── parser.py            # tokens → AST (recursive descent)
├── unifier.py           # Robinson's unification algorithm
├── solver.py            # depth-first backtracking solver (visitor pattern)
├── builtins.py          # built-in predicates
├── engine.py            # PrologEngine public API
└── repl.py              # interactive REPL + CLI entry point
main.py                  # CLI entry: python main.py [file.pl ...]
```

## AST Nodes

### Terms

- **Atom** — constants (`tom`, `hello`)
- **Number** — integers and floats (`42`, `3.14`)
- **Variable** — unbound variables (`X`, `_Temp`)
- **Compound** — structures with functor and args (`parent(tom, bob)`)
- **List** — syntactic sugar for list notation, desugars to nested `Compound(".", [Head, Tail])`

### Clauses

- **Fact** — a head with no body (`parent(tom, bob).`)
- **Rule** — head + body goals (`grandparent(X,Z) :- parent(X,Y), parent(Y,Z).`)
- **Query** — goals to solve (`?- parent(tom, X).`)

### Key Representations

- Cut (`!`) is `Atom("!")` with special solver handling
- Arithmetic: `X is 3 + 4` → `Compound("is", [Variable("X"), Compound("+", [Number(3), Number(4)])])`
- Lists: `[H|T]` → `Compound(".", [H, T])`

## Lexer

Produces tokens: `ATOM`, `VARIABLE`, `NUMBER`, operators (`:-`, `,`, `.`, `(`, `)`, `[`, `]`, `|`, `!`, `+`, `-`, `*`, `/`, `<`, `>`, `=:=`, `=\=`, `>=`, `=<`, `is`, `\+`, `=`, `\=`), `EOF`.

No external dependencies — hand-written tokenizer.

## Parser

Recursive descent parser that builds AST nodes:
- Handles operator precedence (arithmetic, comparison, `is`)
- Parses list syntax `[a, b, c]` and `[H|T]`
- Parses clauses: facts, rules, queries

## Unifier

Robinson's unification algorithm:
- Takes two `Term` nodes and a substitution environment
- Returns the most general unifier (MGU) or fails
- Includes occurs check to prevent infinite terms

## Solver

Depth-first search with backtracking using the visitor pattern:
- `solve(goals, substitution)` yields each successful substitution via Python generators
- Per goal type:
  - **Compound** → match clauses in KB, unify head, recursively solve body
  - **Atom("!")** → cut (commit, prune alternatives)
  - **Built-in** → delegate to builtins
- Variables standardized apart per clause to avoid collisions
- Generator-based: lazy iteration over solutions

## Built-in Predicates

| Category    | Predicates                                       |
|-------------|--------------------------------------------------|
| I/O         | `write/1`, `nl/0`, `writeln/1`                   |
| Arithmetic  | `is/2`, `</2`, `>/2`, `>=/2`, `=</2`, `=:=/2`, `=\=/2` |
| Lists       | `member/2`, `append/3`, `length/2`, `last/2`, `reverse/2` |
| Comparison  | `=/2`, `\=/2`, `==/2`, `\==/2`                   |
| Control     | `!/0`, `\+/1`, `true/0`, `fail/0`                |
| Meta        | `assert/1`, `retract/1`, `findall/3`             |

## Public API (Engine)

```python
engine = PrologEngine()
engine.load("family.pl")
engine.consult("parent(tom, bob).")
results = engine.query("parent(tom, X)")       # list of dicts
for r in engine.query_iter("parent(X, Y)"):    # lazy
    print(r)
```

## REPL

```
$ python main.py family.pl
?- parent(tom, X).
X = bob ;
X = liz.
?- halt.
```

- `;` requests next solution, `.` stops
- `halt.` exits

## Knowledge Base

Shared — all loaded files merge into a single knowledge base. No module system in v1.

## Future Work

- **Module system** — namespaced knowledge bases with explicit imports between files
- Not planned: DCG, constraint logic programming, debugging/tracing, ISO compliance
