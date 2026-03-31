"""Recursive descent parser for Prolog."""

from typing import List, Optional

from .ast import Atom, Number, Variable, Compound, Term, Fact, Rule, Query, Clause
from .lexer import Lexer, Token, TokenType


class ParseError(Exception):
    def __init__(self, message: str, token: Token):
        super().__init__(f"Parse error at {token.line}:{token.col}: {message}")
        self.token = token


class Parser:
    def __init__(self, text: str):
        self.tokens = Lexer(text).tokenize()
        self.pos = 0

    def _current(self) -> Token:
        return self.tokens[self.pos]

    def _peek(self) -> TokenType:
        return self.tokens[self.pos].type

    def _advance(self) -> Token:
        tok = self.tokens[self.pos]
        self.pos += 1
        return tok

    def _expect(self, tt: TokenType) -> Token:
        tok = self._current()
        if tok.type != tt:
            raise ParseError(f"Expected {tt}, got {tok.type}", tok)
        return self._advance()

    def _match(self, tt: TokenType) -> Optional[Token]:
        if self._peek() == tt:
            return self._advance()
        return None

    # ── Public API ──────────────────────────────────────────────

    def parse(self) -> List[Clause]:
        clauses: List[Clause] = []
        while self._peek() != TokenType.EOF:
            clauses.append(self._parse_clause())
        return clauses

    # ── Clause-level ────────────────────────────────────────────

    def _parse_clause(self) -> Clause:
        # Query: ?- goals.
        if self._match(TokenType.QUERY):
            goals = self._parse_term_list()
            self._expect(TokenType.DOT)
            return Query(goals)

        # Fact or Rule
        head_term = self._parse_term()
        head = self._term_to_compound(head_term)

        if self._match(TokenType.NECK):
            body = self._parse_term_list()
            self._expect(TokenType.DOT)
            return Rule(head, body)

        self._expect(TokenType.DOT)
        return Fact(head)

    def _term_to_compound(self, term: Term) -> Compound:
        if isinstance(term, Compound):
            return term
        if isinstance(term, Atom):
            return Compound(term.name, [])
        raise ParseError(f"Expected callable term, got {type(term).__name__}", self._current())

    def _parse_term_list(self) -> List[Term]:
        """Parse a comma-separated list of terms (for rule bodies / query goals)."""
        terms = [self._parse_term()]
        while self._match(TokenType.COMMA):
            terms.append(self._parse_term())
        return terms

    # ── Expression parsing (precedence climbing) ────────────────

    def _parse_term(self) -> Term:
        return self._parse_comparison()

    _COMPARISON_OPS = {
        TokenType.UNIFY: "=",
        TokenType.NOT_UNIFY: "\\=",
        TokenType.EQ: "==",
        TokenType.NEQ: "\\==",
        TokenType.LT: "<",
        TokenType.GT: ">",
        TokenType.GTE: ">=",
        TokenType.LTE: "=<",
        TokenType.ARITH_EQ: "=:=",
        TokenType.ARITH_NEQ: "=\\=",
        TokenType.IS: "is",
    }

    def _parse_comparison(self) -> Term:
        left = self._parse_arithmetic()
        tt = self._peek()
        if tt in self._COMPARISON_OPS:
            op = self._COMPARISON_OPS[tt]
            self._advance()
            right = self._parse_arithmetic()
            return Compound(op, [left, right])
        return left

    def _parse_arithmetic(self) -> Term:
        left = self._parse_mul()
        while self._peek() in (TokenType.PLUS, TokenType.MINUS):
            op = "+" if self._peek() == TokenType.PLUS else "-"
            self._advance()
            right = self._parse_mul()
            left = Compound(op, [left, right])
        return left

    def _parse_mul(self) -> Term:
        left = self._parse_unary()
        while self._peek() in (TokenType.STAR, TokenType.SLASH):
            op = "*" if self._peek() == TokenType.STAR else "/"
            self._advance()
            right = self._parse_unary()
            left = Compound(op, [left, right])
        return left

    def _parse_unary(self) -> Term:
        # Negation as failure
        if self._match(TokenType.NAF):
            operand = self._parse_primary()
            return Compound("\\+", [operand])
        # Unary minus
        if self._peek() == TokenType.MINUS:
            self._advance()
            operand = self._parse_primary()
            if isinstance(operand, Number):
                return Number(-operand.value)
            return Compound("-", [operand])
        return self._parse_primary()

    def _parse_primary(self) -> Term:
        tt = self._peek()

        # Cut
        if tt == TokenType.CUT:
            self._advance()
            return Atom("!")

        # Number
        if tt == TokenType.NUMBER:
            tok = self._advance()
            val = tok.value
            if "." in val:
                return Number(float(val))
            return Number(int(val))

        # Variable
        if tt == TokenType.VARIABLE:
            tok = self._advance()
            return Variable(tok.value)

        # List
        if tt == TokenType.LBRACKET:
            return self._parse_list()

        # Parenthesized expression
        if tt == TokenType.LPAREN:
            self._advance()
            term = self._parse_term()
            self._expect(TokenType.RPAREN)
            return term

        # Atom (possibly compound)
        if tt == TokenType.ATOM:
            tok = self._advance()
            name = tok.value
            if self._match(TokenType.LPAREN):
                args = self._parse_arg_list()
                self._expect(TokenType.RPAREN)
                return Compound(name, args)
            return Atom(name)

        raise ParseError(f"Unexpected token {tt}", self._current())

    def _parse_arg_list(self) -> List[Term]:
        """Parse comma-separated args inside compound term parentheses."""
        args = [self._parse_term()]
        while self._match(TokenType.COMMA):
            args.append(self._parse_term())
        return args

    def _parse_list(self) -> Term:
        """Parse [a, b, c] or [H|T] or []."""
        self._expect(TokenType.LBRACKET)

        # Empty list
        if self._match(TokenType.RBRACKET):
            return Atom("[]")

        first = self._parse_term()

        # Head|Tail
        if self._match(TokenType.PIPE):
            tail = self._parse_term()
            self._expect(TokenType.RBRACKET)
            return Compound(".", [first, tail])

        # Comma-separated elements
        elements = [first]
        while self._match(TokenType.COMMA):
            next_elem = self._parse_term()
            # Check for | after any element
            if self._match(TokenType.PIPE):
                tail = self._parse_term()
                self._expect(TokenType.RBRACKET)
                # Build nested . from right
                result = tail
                for elem in reversed(elements + [next_elem]):
                    result = Compound(".", [elem, result])
                return result
            elements.append(next_elem)

        self._expect(TokenType.RBRACKET)

        # Build nested . with [] tail
        result: Term = Atom("[]")
        for elem in reversed(elements):
            result = Compound(".", [elem, result])
        return result
