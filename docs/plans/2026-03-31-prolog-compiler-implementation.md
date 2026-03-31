# Prolog Compiler Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build a Prolog interpreter in Python with AST + visitor pattern, importable as a library and usable via CLI/REPL.

**Architecture:** Hand-written lexer → recursive descent parser → AST nodes → Robinson's unification → generator-based depth-first backtracking solver with visitor pattern. All built-in predicates registered in a dict. `PrologEngine` wraps everything into a clean public API.

**Tech Stack:** Python 3.10+, pytest for testing. No external dependencies for the interpreter itself.

---

### Task 1: Project scaffolding

**Files:**
- Create: `prolog/__init__.py`
- Create: `prolog/ast.py` (empty placeholder)
- Create: `prolog/lexer.py` (empty placeholder)
- Create: `prolog/parser.py` (empty placeholder)
- Create: `prolog/unifier.py` (empty placeholder)
- Create: `prolog/solver.py` (empty placeholder)
- Create: `prolog/builtins.py` (empty placeholder)
- Create: `prolog/engine.py` (empty placeholder)
- Create: `prolog/repl.py` (empty placeholder)
- Create: `main.py` (empty placeholder)
- Create: `tests/__init__.py`
- Create: `pyproject.toml`

**Step 1: Create project structure**

```
mkdir -p prolog tests
```

**Step 2: Create pyproject.toml**

```toml
[project]
name = "prolog"
version = "0.1.0"
requires-python = ">=3.10"

[project.scripts]
prolog = "prolog.repl:main"

[tool.pytest.ini_options]
testpaths = ["tests"]
```

**Step 3: Create all placeholder files**

Each `.py` file in `prolog/` starts empty or with a docstring. `prolog/__init__.py` is empty for now.

**Step 4: Verify structure**

Run: `python -c "import prolog; print('ok')"`
Expected: `ok`

**Step 5: Commit**

```bash
git init
git add -A
git commit -m "chore: scaffold prolog interpreter project"
```

---

### Task 2: AST node classes

**Files:**
- Create: `tests/test_ast.py`
- Modify: `prolog/ast.py`

**Step 1: Write the failing tests**

```python
# tests/test_ast.py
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
    # [a, b, c] is Compound(".", [Atom("a"), Compound(".", [Atom("b"), Compound(".", [Atom("c"), Atom("[]")])])])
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
```

**Step 2: Run tests to verify they fail**

Run: `pytest tests/test_ast.py -v`
Expected: FAIL — cannot import `prolog.ast`

**Step 3: Implement AST nodes**

```python
# prolog/ast.py
from dataclasses import dataclass, field
from typing import List as PyList


class Term:
    """Base class for all Prolog terms."""
    def accept(self, visitor, *args, **kwargs):
        method = f"visit_{type(self).__name__.lower()}"
        return getattr(visitor, method)(self, *args, **kwargs)


@dataclass(frozen=True)
class Atom(Term):
    name: str

    def accept(self, visitor, *args, **kwargs):
        return visitor.visit_atom(self, *args, **kwargs)

    def __str__(self):
        return self.name


@dataclass(frozen=True)
class Number(Term):
    value: float | int

    def accept(self, visitor, *args, **kwargs):
        return visitor.visit_number(self, *args, **kwargs)

    def __str__(self):
        if isinstance(self.value, float) and self.value.is_integer():
            return str(int(self.value))
        return str(self.value)


@dataclass(frozen=True)
class Variable(Term):
    name: str

    def accept(self, visitor, *args, **kwargs):
        return visitor.visit_variable(self, *args, **kwargs)

    def __str__(self):
        return self.name


@dataclass(frozen=True)
class Compound(Term):
    functor: str
    args: tuple  # stored as tuple for hashability

    def __init__(self, functor: str, args):
        object.__setattr__(self, 'functor', functor)
        object.__setattr__(self, 'args', tuple(args))

    def accept(self, visitor, *args, **kwargs):
        return visitor.visit_compound(self, *args, **kwargs)

    @property
    def key(self) -> str:
        return f"{self.functor}/{len(self.args)}"

    def __str__(self):
        if self.functor == "." and len(self.args) == 2:
            return self._format_list()
        if len(self.args) == 0:
            return self.functor
        return f"{self.functor}({', '.join(str(a) for a in self.args)})"

    def _format_list(self):
        elements = []
        current = self
        while isinstance(current, Compound) and current.functor == "." and len(current.args) == 2:
            elements.append(str(current.args[0]))
            current = current.args[1]
        if isinstance(current, Atom) and current.name == "[]":
            return f"[{', '.join(elements)}]"
        return f"[{', '.join(elements)} | {current}]"


class Clause:
    """Base class for all Prolog clauses."""
    pass


@dataclass
class Fact(Clause):
    head: Compound

    def __str__(self):
        return f"{self.head}."


@dataclass
class Rule(Clause):
    head: Compound
    body: PyList[Term]

    def __str__(self):
        body_str = ", ".join(str(g) for g in self.body)
        return f"{self.head} :- {body_str}."


@dataclass
class Query(Clause):
    goals: PyList[Term]

    def __str__(self):
        goals_str = ", ".join(str(g) for g in self.goals)
        return f"?- {goals_str}."
```

**Step 4: Run tests to verify they pass**

Run: `pytest tests/test_ast.py -v`
Expected: All PASS

**Step 5: Commit**

```bash
git add prolog/ast.py tests/test_ast.py
git commit -m "feat: add AST node classes with visitor pattern"
```

---

### Task 3: Lexer

**Files:**
- Create: `tests/test_lexer.py`
- Modify: `prolog/lexer.py`

**Step 1: Write the failing tests**

```python
# tests/test_lexer.py
from prolog.lexer import Lexer, TokenType


def test_atom_token():
    tokens = Lexer("tom").tokenize()
    assert tokens[0].type == TokenType.ATOM
    assert tokens[0].value == "tom"


def test_variable_token():
    tokens = Lexer("X").tokenize()
    assert tokens[0].type == TokenType.VARIABLE
    assert tokens[0].value == "X"


def test_underscore_variable():
    tokens = Lexer("_Temp").tokenize()
    assert tokens[0].type == TokenType.VARIABLE
    assert tokens[0].value == "_Temp"


def test_anonymous_variable():
    tokens = Lexer("_").tokenize()
    assert tokens[0].type == TokenType.VARIABLE
    assert tokens[0].value == "_"


def test_integer_token():
    tokens = Lexer("42").tokenize()
    assert tokens[0].type == TokenType.NUMBER
    assert tokens[0].value == 42


def test_float_token():
    tokens = Lexer("3.14").tokenize()
    assert tokens[0].type == TokenType.NUMBER
    assert tokens[0].value == 3.14


def test_quoted_atom():
    tokens = Lexer("'hello world'").tokenize()
    assert tokens[0].type == TokenType.ATOM
    assert tokens[0].value == "hello world"


def test_fact_tokens():
    tokens = Lexer("parent(tom, bob).").tokenize()
    types = [t.type for t in tokens]
    assert types == [
        TokenType.ATOM, TokenType.LPAREN, TokenType.ATOM,
        TokenType.COMMA, TokenType.ATOM, TokenType.RPAREN,
        TokenType.DOT, TokenType.EOF,
    ]


def test_rule_tokens():
    tokens = Lexer("grandparent(X, Z) :- parent(X, Y), parent(Y, Z).").tokenize()
    assert any(t.type == TokenType.NECK for t in tokens)


def test_query_tokens():
    tokens = Lexer("?- parent(tom, X).").tokenize()
    assert tokens[0].type == TokenType.QUERY


def test_list_tokens():
    tokens = Lexer("[H|T]").tokenize()
    types = [t.type for t in tokens]
    assert TokenType.LBRACKET in types
    assert TokenType.PIPE in types
    assert TokenType.RBRACKET in types


def test_arithmetic_operators():
    tokens = Lexer("X is 3 + 4 * 2").tokenize()
    types = [t.type for t in tokens]
    assert TokenType.IS in types
    assert TokenType.PLUS in types
    assert TokenType.STAR in types


def test_comparison_operators():
    tokens = Lexer("X =:= Y").tokenize()
    assert tokens[1].type == TokenType.ARITH_EQ


def test_cut_token():
    tokens = Lexer("!").tokenize()
    assert tokens[0].type == TokenType.CUT


def test_negation_token():
    tokens = Lexer("\\+ foo").tokenize()
    assert tokens[0].type == TokenType.NAF


def test_whitespace_and_comments():
    tokens = Lexer("% this is a comment\natom").tokenize()
    assert tokens[0].type == TokenType.ATOM
    assert tokens[0].value == "atom"


def test_multiline_comment():
    tokens = Lexer("/* comment */ atom").tokenize()
    assert tokens[0].type == TokenType.ATOM
    assert tokens[0].value == "atom"


def test_eof():
    tokens = Lexer("").tokenize()
    assert tokens[0].type == TokenType.EOF
```

**Step 2: Run tests to verify they fail**

Run: `pytest tests/test_lexer.py -v`
Expected: FAIL — cannot import `prolog.lexer`

**Step 3: Implement the lexer**

```python
# prolog/lexer.py
from enum import Enum, auto
from dataclasses import dataclass


class TokenType(Enum):
    # Literals
    ATOM = auto()
    VARIABLE = auto()
    NUMBER = auto()

    # Punctuation
    LPAREN = auto()      # (
    RPAREN = auto()      # )
    LBRACKET = auto()    # [
    RBRACKET = auto()    # ]
    DOT = auto()         # .
    COMMA = auto()       # ,
    PIPE = auto()        # |
    CUT = auto()         # !

    # Clause
    NECK = auto()        # :-
    QUERY = auto()       # ?-

    # Arithmetic
    PLUS = auto()        # +
    MINUS = auto()       # -
    STAR = auto()        # *
    SLASH = auto()       # /
    IS = auto()          # is

    # Comparison
    LT = auto()          # <
    GT = auto()          # >
    GTE = auto()         # >=
    LTE = auto()         # =<
    ARITH_EQ = auto()    # =:=
    ARITH_NEQ = auto()   # =\=

    # Unification
    UNIFY = auto()       # =
    NOT_UNIFY = auto()   # \=
    EQ = auto()          # ==
    NEQ = auto()         # \==

    # Control
    NAF = auto()         # \+

    # End
    EOF = auto()


@dataclass
class Token:
    type: TokenType
    value: object
    line: int = 0
    col: int = 0


class LexerError(Exception):
    pass


class Lexer:
    def __init__(self, text: str):
        self.text = text
        self.pos = 0
        self.line = 1
        self.col = 1

    def tokenize(self) -> list[Token]:
        tokens = []
        while self.pos < len(self.text):
            self._skip_whitespace_and_comments()
            if self.pos >= len(self.text):
                break
            ch = self.text[self.pos]

            if ch == '(' :
                tokens.append(Token(TokenType.LPAREN, '(', self.line, self.col))
                self._advance()
            elif ch == ')':
                tokens.append(Token(TokenType.RPAREN, ')', self.line, self.col))
                self._advance()
            elif ch == '[':
                tokens.append(Token(TokenType.LBRACKET, '[', self.line, self.col))
                self._advance()
            elif ch == ']':
                tokens.append(Token(TokenType.RBRACKET, ']', self.line, self.col))
                self._advance()
            elif ch == ',' :
                tokens.append(Token(TokenType.COMMA, ',', self.line, self.col))
                self._advance()
            elif ch == '|':
                tokens.append(Token(TokenType.PIPE, '|', self.line, self.col))
                self._advance()
            elif ch == '!':
                tokens.append(Token(TokenType.CUT, '!', self.line, self.col))
                self._advance()
            elif ch == '+':
                tokens.append(Token(TokenType.PLUS, '+', self.line, self.col))
                self._advance()
            elif ch == '*':
                tokens.append(Token(TokenType.STAR, '*', self.line, self.col))
                self._advance()
            elif ch == '?' and self._peek(1) == '-':
                tokens.append(Token(TokenType.QUERY, '?-', self.line, self.col))
                self._advance()
                self._advance()
            elif ch == ':' and self._peek(1) == '-':
                tokens.append(Token(TokenType.NECK, ':-', self.line, self.col))
                self._advance()
                self._advance()
            elif ch == '.':
                # Check if it's a decimal point in a number
                if tokens and tokens[-1].type == TokenType.NUMBER and self._peek(1) and self._peek(1).isdigit():
                    # This shouldn't happen — floats handled in number parsing
                    tokens.append(Token(TokenType.DOT, '.', self.line, self.col))
                    self._advance()
                else:
                    tokens.append(Token(TokenType.DOT, '.', self.line, self.col))
                    self._advance()
            elif ch == '-':
                # Could be negative number or minus operator
                if self._peek(1) and self._peek(1).isdigit() and (not tokens or tokens[-1].type in (TokenType.LPAREN, TokenType.COMMA, TokenType.NECK, TokenType.QUERY, TokenType.IS, TokenType.PLUS, TokenType.MINUS, TokenType.STAR, TokenType.SLASH)):
                    tokens.append(self._read_number())
                else:
                    tokens.append(Token(TokenType.MINUS, '-', self.line, self.col))
                    self._advance()
            elif ch == '/':
                tokens.append(Token(TokenType.SLASH, '/', self.line, self.col))
                self._advance()
            elif ch == '<':
                tokens.append(Token(TokenType.LT, '<', self.line, self.col))
                self._advance()
            elif ch == '>':
                if self._peek(1) == '=':
                    tokens.append(Token(TokenType.GTE, '>=', self.line, self.col))
                    self._advance()
                    self._advance()
                else:
                    tokens.append(Token(TokenType.GT, '>', self.line, self.col))
                    self._advance()
            elif ch == '=':
                if self._peek(1) == ':' and self._peek(2) == '=':
                    tokens.append(Token(TokenType.ARITH_EQ, '=:=', self.line, self.col))
                    self._advance()
                    self._advance()
                    self._advance()
                elif self._peek(1) == '\\' and self._peek(2) == '=':
                    tokens.append(Token(TokenType.ARITH_NEQ, '=\\=', self.line, self.col))
                    self._advance()
                    self._advance()
                    self._advance()
                elif self._peek(1) == '=':
                    tokens.append(Token(TokenType.EQ, '==', self.line, self.col))
                    self._advance()
                    self._advance()
                elif self._peek(1) == '<':
                    tokens.append(Token(TokenType.LTE, '=<', self.line, self.col))
                    self._advance()
                    self._advance()
                else:
                    tokens.append(Token(TokenType.UNIFY, '=', self.line, self.col))
                    self._advance()
            elif ch == '\\':
                if self._peek(1) == '+':
                    tokens.append(Token(TokenType.NAF, '\\+', self.line, self.col))
                    self._advance()
                    self._advance()
                elif self._peek(1) == '=' and self._peek(2) == '=':
                    tokens.append(Token(TokenType.NEQ, '\\==', self.line, self.col))
                    self._advance()
                    self._advance()
                    self._advance()
                elif self._peek(1) == '=':
                    tokens.append(Token(TokenType.NOT_UNIFY, '\\=', self.line, self.col))
                    self._advance()
                    self._advance()
                else:
                    raise LexerError(f"Unexpected character '\\' at line {self.line}, col {self.col}")
            elif ch == "'":
                tokens.append(self._read_quoted_atom())
            elif ch.isdigit():
                tokens.append(self._read_number())
            elif ch.islower() or ch == '_' and not (self._peek(1) and (self._peek(1).isalnum() or self._peek(1) == '_')):
                # This branch won't work correctly for atoms vs variables — handled below
                tokens.append(self._read_identifier())
            elif ch.isupper() or ch == '_':
                tokens.append(self._read_identifier())
            elif ch.islower():
                tokens.append(self._read_identifier())
            else:
                raise LexerError(f"Unexpected character '{ch}' at line {self.line}, col {self.col}")

        tokens.append(Token(TokenType.EOF, None, self.line, self.col))
        return tokens

    def _advance(self):
        if self.pos < len(self.text):
            if self.text[self.pos] == '\n':
                self.line += 1
                self.col = 1
            else:
                self.col += 1
            self.pos += 1

    def _peek(self, offset=1):
        pos = self.pos + offset
        if pos < len(self.text):
            return self.text[pos]
        return None

    def _skip_whitespace_and_comments(self):
        while self.pos < len(self.text):
            ch = self.text[self.pos]
            if ch.isspace():
                self._advance()
            elif ch == '%':
                while self.pos < len(self.text) and self.text[self.pos] != '\n':
                    self._advance()
            elif ch == '/' and self._peek(1) == '*':
                self._advance()
                self._advance()
                while self.pos < len(self.text):
                    if self.text[self.pos] == '*' and self._peek(1) == '/':
                        self._advance()
                        self._advance()
                        break
                    self._advance()
            else:
                break

    def _read_identifier(self):
        start_line, start_col = self.line, self.col
        start = self.pos
        first_char = self.text[self.pos]
        self._advance()
        while self.pos < len(self.text) and (self.text[self.pos].isalnum() or self.text[self.pos] == '_'):
            self._advance()
        word = self.text[start:self.pos]

        if word == "is":
            return Token(TokenType.IS, "is", start_line, start_col)

        if first_char.isupper() or first_char == '_':
            return Token(TokenType.VARIABLE, word, start_line, start_col)
        return Token(TokenType.ATOM, word, start_line, start_col)

    def _read_number(self):
        start_line, start_col = self.line, self.col
        start = self.pos
        if self.text[self.pos] == '-':
            self._advance()
        while self.pos < len(self.text) and self.text[self.pos].isdigit():
            self._advance()
        if self.pos < len(self.text) and self.text[self.pos] == '.' and self._peek(1) and self._peek(1).isdigit():
            self._advance()  # skip '.'
            while self.pos < len(self.text) and self.text[self.pos].isdigit():
                self._advance()
            return Token(TokenType.NUMBER, float(self.text[start:self.pos]), start_line, start_col)
        return Token(TokenType.NUMBER, int(self.text[start:self.pos]), start_line, start_col)

    def _read_quoted_atom(self):
        start_line, start_col = self.line, self.col
        self._advance()  # skip opening quote
        start = self.pos
        while self.pos < len(self.text) and self.text[self.pos] != "'":
            if self.text[self.pos] == '\\':
                self._advance()
            self._advance()
        value = self.text[start:self.pos]
        self._advance()  # skip closing quote
        return Token(TokenType.ATOM, value, start_line, start_col)
```

**Step 4: Run tests to verify they pass**

Run: `pytest tests/test_lexer.py -v`
Expected: All PASS

**Step 5: Commit**

```bash
git add prolog/lexer.py tests/test_lexer.py
git commit -m "feat: add Prolog lexer/tokenizer"
```

---

### Task 4: Parser

**Files:**
- Create: `tests/test_parser.py`
- Modify: `prolog/parser.py`

**Step 1: Write the failing tests**

```python
# tests/test_parser.py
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
```

**Step 2: Run tests to verify they fail**

Run: `pytest tests/test_parser.py -v`
Expected: FAIL — cannot import `prolog.parser`

**Step 3: Implement the parser**

```python
# prolog/parser.py
from prolog.lexer import Lexer, Token, TokenType, LexerError
from prolog.ast import Atom, Number, Variable, Compound, Fact, Rule, Query, Term


class ParseError(Exception):
    pass


class Parser:
    def __init__(self, text: str):
        self.tokens = Lexer(text).tokenize()
        self.pos = 0

    def parse(self) -> list:
        clauses = []
        while not self._at_end():
            clauses.append(self._parse_clause())
        return clauses

    def _parse_clause(self):
        if self._check(TokenType.QUERY):
            self._advance()
            goals = self._parse_term_list()
            self._expect(TokenType.DOT)
            return Query(goals)

        term = self._parse_term()
        if self._check(TokenType.NECK):
            self._advance()
            body = self._parse_term_list()
            self._expect(TokenType.DOT)
            head = self._term_to_compound(term)
            return Rule(head, body)
        else:
            self._expect(TokenType.DOT)
            head = self._term_to_compound(term)
            return Fact(head)

    def _term_to_compound(self, term: Term) -> Compound:
        if isinstance(term, Compound):
            return term
        if isinstance(term, Atom):
            return Compound(term.name, [])
        raise ParseError(f"Expected callable term, got {term}")

    def _parse_term_list(self) -> list[Term]:
        terms = [self._parse_term()]
        while self._check(TokenType.COMMA):
            self._advance()
            terms.append(self._parse_term())
        return terms

    def _parse_term(self) -> Term:
        return self._parse_comparison()

    def _parse_comparison(self) -> Term:
        left = self._parse_arithmetic()
        comp_tokens = {
            TokenType.UNIFY: "=", TokenType.NOT_UNIFY: "\\=",
            TokenType.EQ: "==", TokenType.NEQ: "\\==",
            TokenType.LT: "<", TokenType.GT: ">",
            TokenType.LTE: "=<", TokenType.GTE: ">=",
            TokenType.ARITH_EQ: "=:=", TokenType.ARITH_NEQ: "=\\=",
            TokenType.IS: "is",
        }
        for tt, functor in comp_tokens.items():
            if self._check(tt):
                self._advance()
                right = self._parse_arithmetic()
                return Compound(functor, [left, right])
        return left

    def _parse_arithmetic(self) -> Term:
        left = self._parse_mul()
        while self._check(TokenType.PLUS) or self._check(TokenType.MINUS):
            op = "+" if self._current().type == TokenType.PLUS else "-"
            self._advance()
            right = self._parse_mul()
            left = Compound(op, [left, right])
        return left

    def _parse_mul(self) -> Term:
        left = self._parse_unary()
        while self._check(TokenType.STAR) or self._check(TokenType.SLASH):
            op = "*" if self._current().type == TokenType.STAR else "/"
            self._advance()
            right = self._parse_unary()
            left = Compound(op, [left, right])
        return left

    def _parse_unary(self) -> Term:
        if self._check(TokenType.MINUS):
            self._advance()
            operand = self._parse_primary()
            if isinstance(operand, Number):
                return Number(-operand.value)
            return Compound("-", [operand])
        if self._check(TokenType.NAF):
            self._advance()
            operand = self._parse_primary()
            return Compound("\\+", [operand])
        return self._parse_primary()

    def _parse_primary(self) -> Term:
        tok = self._current()

        if tok.type == TokenType.NUMBER:
            self._advance()
            return Number(tok.value)

        if tok.type == TokenType.VARIABLE:
            self._advance()
            return Variable(tok.value)

        if tok.type == TokenType.CUT:
            self._advance()
            return Atom("!")

        if tok.type == TokenType.ATOM:
            name = tok.value
            self._advance()
            if self._check(TokenType.LPAREN):
                self._advance()
                if self._check(TokenType.RPAREN):
                    self._advance()
                    return Compound(name, [])
                args = self._parse_term_list()
                self._expect(TokenType.RPAREN)
                return Compound(name, args)
            return Atom(name)

        if tok.type == TokenType.LPAREN:
            self._advance()
            term = self._parse_term()
            self._expect(TokenType.RPAREN)
            return term

        if tok.type == TokenType.LBRACKET:
            return self._parse_list()

        raise ParseError(f"Unexpected token {tok.type}: {tok.value} at line {tok.line}")

    def _parse_list(self) -> Term:
        self._expect(TokenType.LBRACKET)
        if self._check(TokenType.RBRACKET):
            self._advance()
            return Atom("[]")
        elements = [self._parse_term()]
        while self._check(TokenType.COMMA):
            self._advance()
            elements.append(self._parse_term())
        if self._check(TokenType.PIPE):
            self._advance()
            tail = self._parse_term()
        else:
            tail = Atom("[]")
        self._expect(TokenType.RBRACKET)
        # Build nested Compound(".", ...) from right
        result = tail
        for elem in reversed(elements):
            result = Compound(".", [elem, result])
        return result

    # --- Token helpers ---

    def _current(self) -> Token:
        return self.tokens[self.pos]

    def _check(self, tt: TokenType) -> bool:
        return self.pos < len(self.tokens) and self.tokens[self.pos].type == tt

    def _advance(self) -> Token:
        tok = self.tokens[self.pos]
        self.pos += 1
        return tok

    def _expect(self, tt: TokenType) -> Token:
        if not self._check(tt):
            tok = self._current()
            raise ParseError(f"Expected {tt}, got {tok.type} ({tok.value}) at line {tok.line}")
        return self._advance()

    def _at_end(self) -> bool:
        return self._check(TokenType.EOF)
```

**Step 4: Run tests to verify they pass**

Run: `pytest tests/test_parser.py -v`
Expected: All PASS

**Step 5: Commit**

```bash
git add prolog/parser.py tests/test_parser.py
git commit -m "feat: add recursive descent Prolog parser"
```

---

### Task 5: Unifier

**Files:**
- Create: `tests/test_unifier.py`
- Modify: `prolog/unifier.py`

**Step 1: Write the failing tests**

```python
# tests/test_unifier.py
from prolog.unifier import unify, apply_substitution, UnificationError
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
    # X = f(X) should fail with occurs check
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
```

**Step 2: Run tests to verify they fail**

Run: `pytest tests/test_unifier.py -v`
Expected: FAIL

**Step 3: Implement the unifier**

```python
# prolog/unifier.py
from prolog.ast import Term, Atom, Number, Variable, Compound


class UnificationError(Exception):
    pass


def unify(t1: Term, t2: Term, sub: dict) -> dict | None:
    """Unify two terms under the given substitution. Returns new substitution or None on failure."""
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
    if isinstance(term, Variable) and var.name == term.name:
        return dict(sub)
    if _occurs_in(var, term, sub):
        return None
    new_sub = dict(sub)
    new_sub[var] = term
    return new_sub


def _occurs_in(var: Variable, term: Term, sub: dict) -> bool:
    term = walk(term, sub)
    if isinstance(term, Variable):
        return var.name == term.name
    if isinstance(term, Compound):
        return any(_occurs_in(var, arg, sub) for arg in term.args)
    return False


def walk(term: Term, sub: dict) -> Term:
    """Follow variable bindings to their final value."""
    while isinstance(term, Variable) and term in sub:
        term = sub[term]
    return term


def apply_substitution(term: Term, sub: dict) -> Term:
    """Recursively apply substitution to a term."""
    term = walk(term, sub)
    if isinstance(term, (Atom, Number)):
        return term
    if isinstance(term, Variable):
        return term
    if isinstance(term, Compound):
        new_args = [apply_substitution(arg, sub) for arg in term.args]
        return Compound(term.functor, new_args)
    return term
```

**Step 4: Run tests to verify they pass**

Run: `pytest tests/test_unifier.py -v`
Expected: All PASS

**Step 5: Commit**

```bash
git add prolog/unifier.py tests/test_unifier.py
git commit -m "feat: add Robinson's unification algorithm"
```

---

### Task 6: Solver (core backtracking)

**Files:**
- Create: `tests/test_solver.py`
- Modify: `prolog/solver.py`

**Step 1: Write the failing tests**

```python
# tests/test_solver.py
from prolog.solver import Solver
from prolog.ast import Atom, Variable, Compound, Fact, Rule


def make_kb(clauses):
    """Build a knowledge base dict from a list of Facts/Rules."""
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
    kb = make_kb([
        Fact(Compound("parent", [Atom("tom"), Atom("bob")])),
    ])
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
    results = list(solver.solve(
        [
            Compound("parent", [Atom("tom"), Variable("X")]),
            Compound("male", [Variable("X")]),
        ],
        {},
    ))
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
```

**Step 2: Run tests to verify they fail**

Run: `pytest tests/test_solver.py -v`
Expected: FAIL

**Step 3: Implement the solver**

```python
# prolog/solver.py
from typing import Generator
from prolog.ast import Term, Atom, Number, Variable, Compound, Fact, Rule
from prolog.unifier import unify, apply_substitution, walk


class CutException(Exception):
    """Raised when cut (!) is encountered to prune backtracking."""
    pass


class Solver:
    def __init__(self, knowledge_base: dict, builtins: dict | None = None):
        self.kb = knowledge_base
        self.builtins = builtins or {}
        self._var_counter = 0

    def solve(self, goals: list[Term], sub: dict) -> Generator[dict, None, None]:
        """Yield substitutions that satisfy all goals."""
        if not goals:
            yield sub
            return

        goal = goals[0]
        rest = goals[1:]

        resolved_goal = apply_substitution(goal, sub)

        # Handle cut
        if isinstance(resolved_goal, Atom) and resolved_goal.name == "!":
            yield from self.solve(rest, sub)
            raise CutException()

        # Handle true/0
        if isinstance(resolved_goal, Atom) and resolved_goal.name == "true":
            yield from self.solve(rest, sub)
            return

        # Handle fail/0
        if isinstance(resolved_goal, Atom) and resolved_goal.name == "fail":
            return

        # Convert bare atoms to Compound for KB lookup
        if isinstance(resolved_goal, Atom):
            resolved_goal = Compound(resolved_goal.name, [])

        # Check builtins
        if isinstance(resolved_goal, Compound):
            key = resolved_goal.key
            if key in self.builtins:
                handler = self.builtins[key]
                yield from handler(self, resolved_goal, sub, rest)
                return

        # KB lookup
        if isinstance(resolved_goal, Compound):
            key = resolved_goal.key
            clauses = self.kb.get(key, [])
            for clause in clauses:
                renamed = self._rename_variables(clause)
                if isinstance(renamed, Fact):
                    new_sub = unify(resolved_goal, renamed.head, sub)
                    if new_sub is not None:
                        try:
                            yield from self.solve(rest, new_sub)
                        except CutException:
                            raise
                elif isinstance(renamed, Rule):
                    new_sub = unify(resolved_goal, renamed.head, sub)
                    if new_sub is not None:
                        new_goals = list(renamed.body) + rest
                        try:
                            yield from self.solve(new_goals, new_sub)
                        except CutException:
                            raise

    def _rename_variables(self, clause):
        """Standardize apart: rename all variables in a clause to fresh names."""
        self._var_counter += 1
        suffix = f"_{self._var_counter}"
        mapping = {}

        def rename_term(term: Term) -> Term:
            if isinstance(term, Variable):
                if term.name not in mapping:
                    mapping[term.name] = Variable(f"{term.name}{suffix}")
                return mapping[term.name]
            if isinstance(term, Compound):
                return Compound(term.functor, [rename_term(a) for a in term.args])
            if isinstance(term, Atom):
                return term
            if isinstance(term, Number):
                return term
            return term

        if isinstance(clause, Fact):
            return Fact(rename_term(clause.head))
        if isinstance(clause, Rule):
            return Rule(
                rename_term(clause.head),
                [rename_term(g) for g in clause.body],
            )
        return clause
```

**Step 4: Run tests to verify they pass**

Run: `pytest tests/test_solver.py -v`
Expected: All PASS

**Step 5: Commit**

```bash
git add prolog/solver.py tests/test_solver.py
git commit -m "feat: add depth-first backtracking solver with cut support"
```

---

### Task 7: Built-in predicates

**Files:**
- Create: `tests/test_builtins.py`
- Modify: `prolog/builtins.py`

**Step 1: Write the failing tests**

```python
# tests/test_builtins.py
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
    # X is (3 + 4) * 2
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
```

**Step 2: Run tests to verify they fail**

Run: `pytest tests/test_builtins.py -v`
Expected: FAIL

**Step 3: Implement built-ins**

```python
# prolog/builtins.py
import sys
from prolog.ast import Term, Atom, Number, Variable, Compound, Fact, Rule
from prolog.unifier import unify, apply_substitution, walk


def _eval_arithmetic(term: Term, sub: dict) -> Number:
    """Evaluate an arithmetic expression to a number."""
    term = apply_substitution(term, sub)
    if isinstance(term, Number):
        return term
    if isinstance(term, Compound) and len(term.args) == 2:
        left = _eval_arithmetic(term.args[0], sub)
        right = _eval_arithmetic(term.args[1], sub)
        ops = {
            "+": lambda a, b: a + b,
            "-": lambda a, b: a - b,
            "*": lambda a, b: a * b,
            "/": lambda a, b: a / b,
        }
        if term.functor in ops:
            result = ops[term.functor](left.value, right.value)
            if isinstance(result, float) and result.is_integer():
                result = int(result)
            return Number(result)
    if isinstance(term, Compound) and term.functor == "-" and len(term.args) == 1:
        val = _eval_arithmetic(term.args[0], sub)
        return Number(-val.value)
    raise RuntimeError(f"Cannot evaluate arithmetic expression: {term}")


def _builtin_is(solver, goal, sub, rest):
    lhs = goal.args[0]
    rhs = goal.args[1]
    result = _eval_arithmetic(rhs, sub)
    new_sub = unify(lhs, result, sub)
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


def _builtin_eq(solver, goal, sub, rest):
    t1 = apply_substitution(goal.args[0], sub)
    t2 = apply_substitution(goal.args[1], sub)
    if t1 == t2:
        yield from solver.solve(rest, sub)


def _builtin_neq(solver, goal, sub, rest):
    t1 = apply_substitution(goal.args[0], sub)
    t2 = apply_substitution(goal.args[1], sub)
    if t1 != t2:
        yield from solver.solve(rest, sub)


def _builtin_naf(solver, goal, sub, rest):
    inner = goal.args[0]
    found = False
    for _ in solver.solve([inner], sub):
        found = True
        break
    if not found:
        yield from solver.solve(rest, sub)


def _builtin_write(solver, goal, sub, rest):
    term = apply_substitution(goal.args[0], sub)
    print(term, end="")
    yield from solver.solve(rest, sub)


def _builtin_nl(solver, goal, sub, rest):
    print()
    yield from solver.solve(rest, sub)


def _builtin_writeln(solver, goal, sub, rest):
    term = apply_substitution(goal.args[0], sub)
    print(term)
    yield from solver.solve(rest, sub)


def _builtin_member(solver, goal, sub, rest):
    """member(X, List) — built-in for efficiency, though definable in Prolog."""
    elem = goal.args[0]
    lst = apply_substitution(goal.args[1], sub)

    current = lst
    while isinstance(current, Compound) and current.functor == "." and len(current.args) == 2:
        head = current.args[0]
        new_sub = unify(elem, head, sub)
        if new_sub is not None:
            yield from solver.solve(rest, new_sub)
        current = apply_substitution(current.args[1], sub)


def _builtin_append(solver, goal, sub, rest):
    """append(L1, L2, L3) — concatenate lists."""
    l1 = apply_substitution(goal.args[0], sub)
    l2 = apply_substitution(goal.args[1], sub)
    l3 = goal.args[2]

    # If l1 is known, build result directly
    if isinstance(l1, Atom) and l1.name == "[]":
        new_sub = unify(l2, l3, sub)
        if new_sub is not None:
            yield from solver.solve(rest, new_sub)
    elif isinstance(l1, Compound) and l1.functor == "." and len(l1.args) == 2:
        # append([H|T1], L2, [H|T3]) :- append(T1, L2, T3)
        h = l1.args[0]
        t1 = l1.args[1]
        t3_var = Variable(f"_append_{solver._var_counter}")
        solver._var_counter += 1
        result = Compound(".", [h, t3_var])
        new_sub = unify(l3, result, sub)
        if new_sub is not None:
            new_goal = Compound("append", [t1, l2, t3_var])
            yield from solver.solve([new_goal] + rest, new_sub)
    elif isinstance(l3, Variable) or (isinstance(l3, Compound) and l3.functor == "."):
        # Try to decompose l3
        resolved_l3 = apply_substitution(l3, sub)
        if isinstance(resolved_l3, Atom) and resolved_l3.name == "[]":
            s1 = unify(l1, Atom("[]"), sub)
            if s1 is not None:
                s2 = unify(l2, Atom("[]"), s1)
                if s2 is not None:
                    yield from solver.solve(rest, s2)
        # Fall back to Prolog-style resolution via clauses if available
        pass


def _list_to_python(term):
    """Convert a Prolog list term to a Python list."""
    elements = []
    current = term
    while isinstance(current, Compound) and current.functor == "." and len(current.args) == 2:
        elements.append(current.args[0])
        current = current.args[1]
    if isinstance(current, Atom) and current.name == "[]":
        return elements
    return None


def _python_to_list(elements):
    """Convert a Python list to a Prolog list term."""
    result = Atom("[]")
    for elem in reversed(elements):
        result = Compound(".", [elem, result])
    return result


def _builtin_length(solver, goal, sub, rest):
    lst = apply_substitution(goal.args[0], sub)
    elements = _list_to_python(lst)
    if elements is not None:
        new_sub = unify(goal.args[1], Number(len(elements)), sub)
        if new_sub is not None:
            yield from solver.solve(rest, new_sub)


def _builtin_last(solver, goal, sub, rest):
    lst = apply_substitution(goal.args[0], sub)
    elements = _list_to_python(lst)
    if elements and len(elements) > 0:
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


def _builtin_findall(solver, goal, sub, rest):
    template = goal.args[0]
    query = goal.args[1]
    bag_var = goal.args[2]

    results = []
    for s in solver.solve([query], sub):
        result = apply_substitution(template, s)
        results.append(result)

    bag = _python_to_list(results)
    new_sub = unify(bag_var, bag, sub)
    if new_sub is not None:
        yield from solver.solve(rest, new_sub)


def _builtin_assert(solver, goal, sub, rest):
    term = apply_substitution(goal.args[0], sub)
    if isinstance(term, Compound):
        fact = Fact(term)
        key = term.key
        solver.kb.setdefault(key, []).append(fact)
        yield from solver.solve(rest, sub)


def _builtin_retract(solver, goal, sub, rest):
    term = apply_substitution(goal.args[0], sub)
    if isinstance(term, Compound):
        key = term.key
        clauses = solver.kb.get(key, [])
        for i, clause in enumerate(clauses):
            head = clause.head if isinstance(clause, (Fact, Rule)) else None
            if head is not None:
                new_sub = unify(term, head, sub)
                if new_sub is not None:
                    solver.kb[key] = clauses[:i] + clauses[i+1:]
                    yield from solver.solve(rest, new_sub)
                    return


def get_builtins() -> dict:
    return {
        "is/2": _builtin_is,
        "</2": _make_comparison(lambda a, b: a < b),
        ">/2": _make_comparison(lambda a, b: a > b),
        ">=/2": _make_comparison(lambda a, b: a >= b),
        "=</2": _make_comparison(lambda a, b: a <= b),
        "=:=/2": _make_comparison(lambda a, b: a == b),
        "=\\=/2": _make_comparison(lambda a, b: a != b),
        "=/2": _builtin_unify,
        "\\=/2": _builtin_not_unify,
        "==/2": _builtin_eq,
        "\\==/2": _builtin_neq,
        "\\+/1": _builtin_naf,
        "write/1": _builtin_write,
        "nl/0": _builtin_nl,
        "writeln/1": _builtin_writeln,
        "member/2": _builtin_member,
        "append/3": _builtin_append,
        "length/2": _builtin_length,
        "last/2": _builtin_last,
        "reverse/2": _builtin_reverse,
        "findall/3": _builtin_findall,
        "assert/1": _builtin_assert,
        "retract/1": _builtin_retract,
    }
```

**Step 4: Run tests to verify they pass**

Run: `pytest tests/test_builtins.py -v`
Expected: All PASS

**Step 5: Commit**

```bash
git add prolog/builtins.py tests/test_builtins.py
git commit -m "feat: add built-in predicates (arithmetic, lists, I/O, meta)"
```

---

### Task 8: Engine (public API)

**Files:**
- Create: `tests/test_engine.py`
- Modify: `prolog/engine.py`
- Modify: `prolog/__init__.py`

**Step 1: Write the failing tests**

```python
# tests/test_engine.py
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
```

**Step 2: Run tests to verify they fail**

Run: `pytest tests/test_engine.py -v`
Expected: FAIL

**Step 3: Implement the engine**

```python
# prolog/engine.py
from prolog.ast import Atom, Number, Variable, Compound, Fact, Rule, Query, Term
from prolog.parser import Parser
from prolog.solver import Solver
from prolog.builtins import get_builtins
from prolog.unifier import apply_substitution, walk


class PrologEngine:
    def __init__(self):
        self.kb: dict[str, list] = {}
        self.builtins = get_builtins()

    def load(self, filename: str):
        """Load a .pl file into the knowledge base."""
        with open(filename, "r") as f:
            text = f.read()
        self._add_clauses(text)

    def consult(self, text: str):
        """Parse and add clauses from a string."""
        self._add_clauses(text)

    def query(self, query_str: str) -> list[dict[str, str]]:
        """Run a query and return all results as a list of dicts."""
        return list(self.query_iter(query_str))

    def query_iter(self, query_str: str):
        """Run a query and yield results lazily."""
        # Parse as a query or bare term
        if not query_str.strip().endswith("."):
            query_str = query_str.strip() + "."
        if not query_str.strip().startswith("?-"):
            query_str = "?- " + query_str

        clauses = Parser(query_str).parse()
        if not clauses or not isinstance(clauses[0], Query):
            return

        query = clauses[0]
        goals = query.goals

        # Collect original variable names
        original_vars = set()
        self._collect_variables(goals, original_vars)

        solver = Solver(self.kb, self.builtins)
        for sub in solver.solve(goals, {}):
            result = {}
            for var in original_vars:
                val = apply_substitution(var, sub)
                if val != var:
                    result[var.name] = self._term_to_string(val)
            yield result

    def _add_clauses(self, text: str):
        clauses = Parser(text).parse()
        for clause in clauses:
            if isinstance(clause, (Fact, Rule)):
                key = clause.head.key
                self.kb.setdefault(key, []).append(clause)

    def _collect_variables(self, terms, var_set):
        for term in terms:
            if isinstance(term, Variable):
                var_set.add(term)
            elif isinstance(term, Compound):
                self._collect_variables(term.args, var_set)

    def _term_to_string(self, term: Term) -> str:
        return str(term)
```

**Step 4: Update `__init__.py`**

```python
# prolog/__init__.py
from prolog.engine import PrologEngine

__all__ = ["PrologEngine"]
```

**Step 5: Run tests to verify they pass**

Run: `pytest tests/test_engine.py -v`
Expected: All PASS

**Step 6: Commit**

```bash
git add prolog/engine.py prolog/__init__.py tests/test_engine.py
git commit -m "feat: add PrologEngine public API"
```

---

### Task 9: REPL and CLI

**Files:**
- Modify: `prolog/repl.py`
- Create: `main.py`

**Step 1: Implement the REPL**

```python
# prolog/repl.py
import sys
from prolog.engine import PrologEngine
from prolog.ast import Variable, Compound, Query
from prolog.parser import Parser, ParseError
from prolog.solver import Solver
from prolog.unifier import apply_substitution


def repl(engine: PrologEngine):
    """Interactive Prolog REPL."""
    print("PyProlog v0.1.0")
    print("Type 'halt.' to exit.\n")

    while True:
        try:
            line = input("?- ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nBye!")
            break

        if not line:
            continue

        if line == "halt.":
            print("Bye!")
            break

        # Allow input without trailing dot
        if not line.endswith("."):
            line += "."

        try:
            query_str = "?- " + line
            clauses = Parser(query_str).parse()
            if not clauses or not isinstance(clauses[0], Query):
                print("Error: not a valid query.")
                continue

            query = clauses[0]
            goals = query.goals

            original_vars = set()
            engine._collect_variables(goals, original_vars)

            solver = Solver(engine.kb, engine.builtins)
            found = False
            for sub in solver.solve(goals, {}):
                found = True
                if not original_vars:
                    print("true.")
                    break
                bindings = {}
                for var in sorted(original_vars, key=lambda v: v.name):
                    val = apply_substitution(var, sub)
                    if val != var:
                        bindings[var.name] = str(val)
                if bindings:
                    parts = [f"{k} = {v}" for k, v in bindings.items()]
                    print(",\n".join(parts), end="")
                else:
                    print("true", end="")

                # Ask for more solutions
                try:
                    ans = input(" ").strip()
                except (EOFError, KeyboardInterrupt):
                    print()
                    break
                if ans == ";":
                    continue
                else:
                    print()
                    break

            if not found:
                print("false.")

        except ParseError as e:
            print(f"Syntax error: {e}")
        except Exception as e:
            print(f"Error: {e}")


def main():
    engine = PrologEngine()

    # Load any files passed as arguments
    files = [arg for arg in sys.argv[1:] if not arg.startswith("-")]
    for filename in files:
        try:
            engine.load(filename)
            print(f"Loaded {filename}")
        except FileNotFoundError:
            print(f"Error: file '{filename}' not found.", file=sys.stderr)
            sys.exit(1)
        except Exception as e:
            print(f"Error loading '{filename}': {e}", file=sys.stderr)
            sys.exit(1)

    repl(engine)


if __name__ == "__main__":
    main()
```

**Step 2: Create main.py**

```python
# main.py
from prolog.repl import main

if __name__ == "__main__":
    main()
```

**Step 3: Test manually**

Run: `echo "parent(tom, bob). parent(tom, liz)." > /tmp/test.pl && echo "?- parent(tom, X)." | python main.py /tmp/test.pl`
Expected: Shows `X = bob` then `X = liz`

**Step 4: Commit**

```bash
git add prolog/repl.py main.py
git commit -m "feat: add REPL and CLI entry point"
```

---

### Task 10: Integration tests

**Files:**
- Create: `tests/test_integration.py`

**Step 1: Write integration tests**

```python
# tests/test_integration.py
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
```

**Step 2: Run all tests**

Run: `pytest tests/ -v`
Expected: All PASS

**Step 3: Commit**

```bash
git add tests/test_integration.py
git commit -m "test: add integration tests for Prolog interpreter"
```

---

Plan complete and saved to `docs/plans/2026-03-31-prolog-compiler-implementation.md`. Two execution options:

**1. Subagent-Driven (this session)** — I dispatch a fresh subagent per task, review between tasks, fast iteration

**2. Parallel Session (separate)** — Open new session with executing-plans, batch execution with checkpoints

Which approach?