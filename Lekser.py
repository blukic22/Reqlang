from enum import Enum

class TokenType(Enum) :
    IF = "if"
    ELSE = "else"
    ELIF = "elif"
    ASSIGN = "->"
    FOR = "for"
    IN = "in"
    PRINT = "print"
    GET = "GET"
    POST = "POST"
    PUT = "PUT"
    PATCH = "PATCH"
    DELETE = "DELETE"
    TRUE = "true"
    FALSE = "false"
    AND = "and"
    OR = "or"
    NOT = "not"
    IDENT = "<ident>"
    INT = "<int>"
    FLOAT = "<float>"
    STRING = "<string>"
    EQ = "=="
    NEQ = "!="
    LT = "<"
    GT = ">"
    LE = "<="
    GE = ">="
    PLUS = "+"
    MINUS = "-"
    SLASH = "/"
    STAR = "*"
    LBRACE = "{"
    RBRACE = "}"
    LPAREN = "("
    RPAREN = ")"
    LBRACKET = "["
    RBRACKET = "]"
    COLON = ":"
    COMMA = ","
    DOT = "."
    HEADER = "header"
    BODY = "body"
    NEWLINE = "<newline>"
    EOF = "<eof>"

OPENQUOTE = '"'
CLOSEQUOTE = '"'

class Token :
    def __init__(self, type: TokenType, value: str, line: int, column: int) :
        self.type = type
        self.value = value
        self.line = line
        self.column = column

    def __str__(self) :
        return f"Token({self.type}, {self.value}, {self.line}, {self.column})"

    def __repr__(self) :
        return f"{self.line}:{self.column} {self.type} {self.value}"

class LekserErr(Exception) :
    def __init__(self, message: str, line: int, column: int) :
        super().__init__(message)
        self.line = line
        self.column = column

    def __str__(self) :
        return f"LekserErr({self.line}, {self.column}): {super().__str__()}"

class Lekser :
    def __init__(self, source: str) :
        self.source = source
        self.pos = 0
        self.line = 1
        self.column = 1
        self.tokens = []

    def current_token(self) :
        return self.source[self.pos] if self.pos < len(self.source) else ""

    def next_token(self) -> Token :
        return self.source[self.pos + 1] if self.pos + 1 < len(self.source) else ""

    def move(self) :
        c = self.source[self.pos]
        self.pos += 1
        if c == '\n' :
            self.line += 1
            self.column = 1
        else :
            self.column += 1
        return c

    def add(self, type, value, line, column) :
        self.tokens.append(Token(type, value, line, column))

    def tokenize(self) :
        while self.pos < len(self.source) :
            c = self.current_token()
            line, column = self.line, self.column

            if c in " \t\r" :
                self.move()
            elif c == "$" :
                while self.current_token() not in ("\n", "") :
                    self.move()
            elif c == "\n" :
                self.move()
                if self.tokens and self.tokens[-1].type != TokenType.NEWLINE :
                    self.add(TokenType.NEWLINE, "\\n", line, column)
            elif c.isdigit() :
                self.num(line, column)
            elif c.isalpha() or c == "_" :
                self.ident(line, column)
            elif c in OPENQUOTE :
                self.string(line, column)
            elif c + self.next_token() in ("->", "==", "!=", "<=", ">=") :
                op = self.move() + self.move()
                self.add(TokenType(op), op, line, column)
            elif c in ("<", ">", "+", "-", "/", "*", "{", "}", "(", ")", "[", "]", ":", ",", ".") :
                op = self.move()
                self.add(TokenType(op), op, line, column)
            else :
                raise LekserErr(f"Unexpected character: {c}", line, column)
        if self.tokens and self.tokens[-1].type != TokenType.NEWLINE :
            self.add(TokenType.NEWLINE, "\\n", self.line, self.column)
        self.add(TokenType.EOF, "<eof>", self.line, self.column)
        return self.tokens

    def num(self, line, column) :
        c = self.pos
        while self.current_token().isdigit() :
            self.move()
        if self.current_token() == "." and self.next_token().isdigit() :
            self.move()
            while self.current_token().isdigit() :
                self.move()
            self.add(TokenType.FLOAT, float(self.source[c:self.pos]), line, column)
        else :
            self.add(TokenType.INT, int(self.source[c:self.pos]), line, column)

    def ident(self, line, column) :
        c = self.pos
        while self.current_token().isalnum() or self.current_token() == "_" :
            self.move()
        value = self.source[c:self.pos]
        try:
            type = TokenType(value)
        except ValueError:
            type = TokenType.IDENT
        self.add(type, value, line, column)

    def string(self, line, column) :
        self.move()  # Skip opening quote
        parts, buf = [], ""
        while True :
            c = self.current_token()
            if c in ("", "\n") :
                raise LekserErr("Unterminated string literal", line, column)
            if c in CLOSEQUOTE :
                self.move()
                break
            if c == "{" :
                if buf :
                    parts.append(("tekst", buf))
                    buf = ""
                self.move()
                expression = ""
                while self.current_token() != "}" :
                    if self.current_token() in ("", "\n") or self.current_token() in CLOSEQUOTE :
                        raise LekserErr("Unterminated string interpolation", line, column)
                    expression += self.move()
                self.move()
                parts.append(("izraz", expression.strip()))
            else :
                buf += self.move()
        if buf or not parts :
            parts.append(("tekst", buf))
        self.add(TokenType.STRING, parts, line, column)
