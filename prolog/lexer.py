from dataclasses import dataclass
from enum import Enum, auto
from typing import List, Optional


class TokenType(Enum):
    # Literals
    ATOM = auto()
    VARIABLE = auto()
    NUMBER = auto()

    # Punctuation
    LPAREN = auto()
    RPAREN = auto()
    LBRACKET = auto()
    RBRACKET = auto()
    DOT = auto()
    COMMA = auto()
    PIPE = auto()
    CUT = auto()

    # Clause
    NECK = auto()       # :-
    QUERY = auto()      # ?-

    # Arithmetic
    PLUS = auto()
    MINUS = auto()
    STAR = auto()
    SLASH = auto()
    IS = auto()

    # Comparison
    LT = auto()
    GT = auto()
    GTE = auto()        # >=
    LTE = auto()        # =<
    ARITH_EQ = auto()   # =:=
    ARITH_NEQ = auto()  # =\=

    # Unification
    UNIFY = auto()      # =
    NOT_UNIFY = auto()  # \=
    EQ = auto()         # ==
    NEQ = auto()        # \==

    # Control
    NAF = auto()        # \+

    # End
    EOF = auto()


@dataclass
class Token:
    type: TokenType
    value: Optional[str]
    line: int
    col: int


class LexerError(Exception):
    def __init__(self, message: str, line: int, col: int):
        super().__init__(f"Lexer error at {line}:{col}: {message}")
        self.line = line
        self.col = col


class Lexer:
    def __init__(self, text: str):
        self.text = text
        self.pos = 0
        self.line = 1
        self.col = 1

    def _peek(self, offset: int = 0) -> Optional[str]:
        idx = self.pos + offset
        if idx < len(self.text):
            return self.text[idx]
        return None

    def _advance(self) -> str:
        ch = self.text[self.pos]
        self.pos += 1
        if ch == '\n':
            self.line += 1
            self.col = 1
        else:
            self.col += 1
        return ch

    def _skip_whitespace_and_comments(self):
        while self.pos < len(self.text):
            ch = self._peek()
            # Whitespace
            if ch is not None and ch.isspace():
                self._advance()
            # Line comment
            elif ch == '%':
                while self.pos < len(self.text) and self._peek() != '\n':
                    self._advance()
            # Block comment
            elif ch == '/' and self._peek(1) == '*':
                self._advance()  # /
                self._advance()  # *
                while self.pos < len(self.text):
                    if self._peek() == '*' and self._peek(1) == '/':
                        self._advance()  # *
                        self._advance()  # /
                        break
                    self._advance()
            else:
                break

    def _read_string(self) -> str:
        """Read a quoted atom (single quotes)."""
        self._advance()  # opening quote
        result = []
        while self.pos < len(self.text):
            ch = self._peek()
            if ch == "'":
                self._advance()
                # Escaped quote ''
                if self._peek() == "'":
                    result.append("'")
                    self._advance()
                else:
                    return ''.join(result)
            else:
                result.append(self._advance())
        raise LexerError("Unterminated quoted atom", self.line, self.col)

    def _read_number(self) -> str:
        """Read an integer or float."""
        result = []
        while self.pos < len(self.text) and self._peek().isdigit():
            result.append(self._advance())
        # Check for float
        if self._peek() == '.' and self._peek(1) is not None and self._peek(1).isdigit():
            result.append(self._advance())  # .
            while self.pos < len(self.text) and self._peek().isdigit():
                result.append(self._advance())
        return ''.join(result)

    def _read_identifier(self) -> str:
        """Read an identifier (atom or variable)."""
        result = []
        while self.pos < len(self.text):
            ch = self._peek()
            if ch is not None and (ch.isalnum() or ch == '_'):
                result.append(self._advance())
            else:
                break
        return ''.join(result)

    def _next_token(self) -> Token:
        self._skip_whitespace_and_comments()

        if self.pos >= len(self.text):
            return Token(TokenType.EOF, None, self.line, self.col)

        line, col = self.line, self.col
        ch = self._peek()

        # Quoted atom
        if ch == "'":
            value = self._read_string()
            return Token(TokenType.ATOM, value, line, col)

        # Number
        if ch.isdigit():
            value = self._read_number()
            return Token(TokenType.NUMBER, value, line, col)

        # Identifier (atom or variable)
        if ch.isalpha() or ch == '_':
            value = self._read_identifier()
            if value == 'is':
                return Token(TokenType.IS, value, line, col)
            if ch.isupper() or ch == '_':
                return Token(TokenType.VARIABLE, value, line, col)
            return Token(TokenType.ATOM, value, line, col)

        # Two/three-character operators starting with '?'
        if ch == '?' and self._peek(1) == '-':
            self._advance()
            self._advance()
            return Token(TokenType.QUERY, "?-", line, col)

        # Operators starting with ':'
        if ch == ':' and self._peek(1) == '-':
            self._advance()
            self._advance()
            return Token(TokenType.NECK, ":-", line, col)

        # Operators starting with '='
        if ch == '=':
            self._advance()
            if self._peek() == ':' and self._peek(1) == '=':
                self._advance()
                self._advance()
                return Token(TokenType.ARITH_EQ, "=:=", line, col)
            if self._peek() == '\\' and self._peek(1) == '=':
                self._advance()
                self._advance()
                return Token(TokenType.ARITH_NEQ, "=\\=", line, col)
            if self._peek() == '=':
                self._advance()
                return Token(TokenType.EQ, "==", line, col)
            if self._peek() == '<':
                self._advance()
                return Token(TokenType.LTE, "=<", line, col)
            return Token(TokenType.UNIFY, "=", line, col)

        # Operators starting with '\'
        if ch == '\\':
            self._advance()
            if self._peek() == '=':
                self._advance()
                if self._peek() == '=':
                    self._advance()
                    return Token(TokenType.NEQ, "\\==", line, col)
                return Token(TokenType.NOT_UNIFY, "\\=", line, col)
            if self._peek() == '+':
                self._advance()
                return Token(TokenType.NAF, "\\+", line, col)
            raise LexerError(f"Unexpected character after \\: {self._peek()}", line, col)

        # Operators starting with '>'
        if ch == '>':
            self._advance()
            if self._peek() == '=':
                self._advance()
                return Token(TokenType.GTE, ">=", line, col)
            return Token(TokenType.GT, ">", line, col)

        # Operators starting with '<'
        if ch == '<':
            self._advance()
            return Token(TokenType.LT, "<", line, col)

        # Single character tokens
        simple = {
            '(': TokenType.LPAREN,
            ')': TokenType.RPAREN,
            '[': TokenType.LBRACKET,
            ']': TokenType.RBRACKET,
            ',': TokenType.COMMA,
            '|': TokenType.PIPE,
            '!': TokenType.CUT,
            '+': TokenType.PLUS,
            '-': TokenType.MINUS,
            '*': TokenType.STAR,
            '/': TokenType.SLASH,
        }

        if ch in simple:
            self._advance()
            # DOT is special: '.' followed by whitespace/EOF is DOT, otherwise might be part of something
            return Token(simple[ch], ch, line, col)

        if ch == '.':
            self._advance()
            return Token(TokenType.DOT, ".", line, col)

        raise LexerError(f"Unexpected character: {ch!r}", line, col)

    def tokenize(self) -> List[Token]:
        tokens = []
        while True:
            token = self._next_token()
            tokens.append(token)
            if token.type == TokenType.EOF:
                break
        return tokens
