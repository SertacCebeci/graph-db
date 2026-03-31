from prolog.lexer import Lexer, TokenType


def test_atom_token():
    tokens = Lexer("hello").tokenize()
    assert tokens[0].type == TokenType.ATOM
    assert tokens[0].value == "hello"


def test_variable_token():
    tokens = Lexer("X").tokenize()
    assert tokens[0].type == TokenType.VARIABLE
    assert tokens[0].value == "X"


def test_underscore_variable():
    tokens = Lexer("_name").tokenize()
    assert tokens[0].type == TokenType.VARIABLE
    assert tokens[0].value == "_name"


def test_anonymous_variable():
    tokens = Lexer("_").tokenize()
    assert tokens[0].type == TokenType.VARIABLE
    assert tokens[0].value == "_"


def test_integer_token():
    tokens = Lexer("42").tokenize()
    assert tokens[0].type == TokenType.NUMBER
    assert tokens[0].value == "42"


def test_float_token():
    tokens = Lexer("3.14").tokenize()
    assert tokens[0].type == TokenType.NUMBER
    assert tokens[0].value == "3.14"


def test_quoted_atom():
    tokens = Lexer("'hello world'").tokenize()
    assert tokens[0].type == TokenType.ATOM
    assert tokens[0].value == "hello world"


def test_fact_tokens():
    tokens = Lexer("parent(tom, bob).").tokenize()
    types = [t.type for t in tokens]
    assert types == [
        TokenType.ATOM,    # parent
        TokenType.LPAREN,
        TokenType.ATOM,    # tom
        TokenType.COMMA,
        TokenType.ATOM,    # bob
        TokenType.RPAREN,
        TokenType.DOT,
        TokenType.EOF,
    ]
    assert tokens[0].value == "parent"
    assert tokens[2].value == "tom"
    assert tokens[4].value == "bob"


def test_rule_tokens():
    tokens = Lexer("grandparent(X, Z) :- parent(X, Y), parent(Y, Z).").tokenize()
    types = [t.type for t in tokens]
    assert TokenType.NECK in types


def test_query_tokens():
    tokens = Lexer("?- parent(tom, X).").tokenize()
    assert tokens[0].type == TokenType.QUERY
    assert tokens[0].value == "?-"


def test_list_tokens():
    tokens = Lexer("[H|T]").tokenize()
    types = [t.type for t in tokens]
    assert TokenType.LBRACKET in types
    assert TokenType.PIPE in types
    assert TokenType.RBRACKET in types


def test_arithmetic_operators():
    tokens = Lexer("X is 1 + 2 * 3").tokenize()
    types = [t.type for t in tokens]
    assert TokenType.IS in types
    assert TokenType.PLUS in types
    assert TokenType.STAR in types


def test_comparison_operators():
    tokens = Lexer("X =:= Y").tokenize()
    assert tokens[1].type == TokenType.ARITH_EQ
    assert tokens[1].value == "=:="


def test_cut_token():
    tokens = Lexer("!").tokenize()
    assert tokens[0].type == TokenType.CUT
    assert tokens[0].value == "!"


def test_negation_token():
    tokens = Lexer("\\+").tokenize()
    assert tokens[0].type == TokenType.NAF
    assert tokens[0].value == "\\+"


def test_whitespace_and_comments():
    tokens = Lexer("hello % this is a comment\nworld").tokenize()
    types = [t.type for t in tokens]
    values = [t.value for t in tokens]
    assert types == [TokenType.ATOM, TokenType.ATOM, TokenType.EOF]
    assert values == ["hello", "world", None]


def test_multiline_comment():
    tokens = Lexer("hello /* this is\na multiline\ncomment */ world").tokenize()
    types = [t.type for t in tokens]
    values = [t.value for t in tokens]
    assert types == [TokenType.ATOM, TokenType.ATOM, TokenType.EOF]
    assert values == ["hello", "world", None]


def test_eof():
    tokens = Lexer("").tokenize()
    assert len(tokens) == 1
    assert tokens[0].type == TokenType.EOF


def test_line_and_col():
    tokens = Lexer("hello\nworld").tokenize()
    assert tokens[0].line == 1
    assert tokens[0].col == 1
    assert tokens[1].line == 2
    assert tokens[1].col == 1


def test_unification_operators():
    tokens = Lexer("X = Y").tokenize()
    assert tokens[1].type == TokenType.UNIFY

    tokens = Lexer("X \\= Y").tokenize()
    assert tokens[1].type == TokenType.NOT_UNIFY

    tokens = Lexer("X == Y").tokenize()
    assert tokens[1].type == TokenType.EQ

    tokens = Lexer("X \\== Y").tokenize()
    assert tokens[1].type == TokenType.NEQ


def test_comparison_lt_gt():
    tokens = Lexer("X < Y").tokenize()
    assert tokens[1].type == TokenType.LT

    tokens = Lexer("X > Y").tokenize()
    assert tokens[1].type == TokenType.GT

    tokens = Lexer("X >= Y").tokenize()
    assert tokens[1].type == TokenType.GTE

    tokens = Lexer("X =< Y").tokenize()
    assert tokens[1].type == TokenType.LTE


def test_arith_neq():
    tokens = Lexer("X =\\= Y").tokenize()
    assert tokens[1].type == TokenType.ARITH_NEQ
    assert tokens[1].value == "=\\="


def test_is_keyword():
    tokens = Lexer("is").tokenize()
    assert tokens[0].type == TokenType.IS
    assert tokens[0].value == "is"


def test_slash_token():
    tokens = Lexer("X / Y").tokenize()
    assert tokens[1].type == TokenType.SLASH


def test_minus_token():
    tokens = Lexer("X - Y").tokenize()
    assert tokens[1].type == TokenType.MINUS
