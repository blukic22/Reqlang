from Lekser import Lekser, TokenType
from ast_nodes import *

METHODS = (TokenType.GET, TokenType.POST, TokenType.PUT, TokenType.DELETE, TokenType.PATCH)
COMPARISON = (TokenType.EQ, TokenType.NEQ, TokenType.LT, TokenType.GT, TokenType.LE, TokenType.GE)

class ParserErr(Exception):
    def __init__(self, message, line, column):
        super().__init__(f"Sintaksna greška [{line}:{column}]: {message}")
        self.line = line
        self.column = column

class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0

    # ================= pomoćne metode =================

    def current(self):
        return self.tokens[self.pos]

    def peek(self, k=1):
        i = self.pos + k
        return self.tokens[i] if i < len(self.tokens) else self.tokens[-1]   # poslednji je EOF

    def advance(self):
        token = self.tokens[self.pos]
        if token.type != TokenType.EOF:
            self.pos += 1
        return token

    def check(self, *types):
        return self.current().type in types

    def match(self, *types):
        if self.check(*types):
            self.advance()
            return True
        return False

    def expect(self, type, message):
        if self.check(type):
            return self.advance()
        t = self.current()
        raise ParserErr(f"{message}, a dobijeno {t.value!r}", t.line, t.column)

    def skip_newlines(self):
        while self.check(TokenType.NEWLINE):
            self.advance()

    def end_of_statement(self):
        # naredba se završava novim redom; '}' može odmah slediti (npr. { print x })
        if self.check(TokenType.RBRACE, TokenType.EOF):
            return
        self.expect(TokenType.NEWLINE, "očekivan kraj reda")

    # ================= naredbe =================

    def parse_program(self):
        statements = []
        self.skip_newlines()
        while not self.check(TokenType.EOF):
            statements.append(self.parse_statement())
            self.skip_newlines()
        return Program(statements)

    def parse_statement(self):
        t = self.current()

        if t.type == TokenType.IF:
            return self.parse_if()                      # blok se sam završava sa '}'
        if t.type == TokenType.FOR:
            return self.parse_for()

        if t.type == TokenType.PRINT:
            node = self.parse_print()
        elif t.type == TokenType.IDENT and self.peek().type == TokenType.ASSIGN:
            node = self.parse_assign()
        else:
            expr = self.parse_expression()
            if self.check(TokenType.ASSIGN):            # npr. 5 -> x  ili  r.status -> 1
                a = self.current()
                raise ParserErr("sa leve strane '->' mora biti ime promenljive", a.line, a.column)
            node = ExprStatement(expr, t.line, t.column)

        self.end_of_statement()
        return node

    def parse_block(self):
        start = self.expect(TokenType.LBRACE, "očekivano '{'")
        statements = []
        self.skip_newlines()
        while not self.check(TokenType.RBRACE):
            if self.check(TokenType.EOF):
                raise ParserErr("blok nije zatvoren, očekivano '}'", start.line, start.column)
            statements.append(self.parse_statement())
            self.skip_newlines()
        self.advance()                                  # '}'
        return Block(statements, start.line, start.column)

    def parse_if(self):
        start = self.advance()                          # 'if'
        branches = [(self.parse_expression(), self.parse_block())]
        else_block = None

        while True:
            # elif/else može biti u istom redu kao '}' ili u sledećem
            saved = self.pos
            self.skip_newlines()
            if self.match(TokenType.ELIF):
                branches.append((self.parse_expression(), self.parse_block()))
            elif self.match(TokenType.ELSE):
                else_block = self.parse_block()
                break
            else:
                self.pos = saved                        # nije elif/else, vrati se
                break

        return If(branches, else_block, start.line, start.column)

    def parse_for(self):
        start = self.advance()                          # 'for'
        name = self.expect(TokenType.IDENT, "posle 'for' očekivano ime promenljive")
        self.expect(TokenType.IN, "očekivano 'in'")
        iterable = self.parse_expression()
        body = self.parse_block()
        return For(name.value, iterable, body, start.line, start.column)

    def parse_print(self):
        start = self.advance()                          # 'print'
        values = [self.parse_expression()]
        while self.match(TokenType.COMMA):
            values.append(self.parse_expression())
        return Print(values, start.line, start.column)

    def parse_assign(self):
        name = self.advance()                           # IDENT
        self.advance()                                  # '->'
        value = self.parse_expression()
        return Assign(name.value, value, name.line, name.column)

    # ================= izrazi (od najslabijeg ka najjačem) =================

    def parse_expression(self):
        return self.parse_or()

    def parse_or(self):
        left = self.parse_and()
        while self.check(TokenType.OR):
            op = self.advance()
            left = Binary("or", left, self.parse_and(), op.line, op.column)
        return left

    def parse_and(self):
        left = self.parse_not()
        while self.check(TokenType.AND):
            op = self.advance()
            left = Binary("and", left, self.parse_not(), op.line, op.column)
        return left

    def parse_not(self):
        if self.check(TokenType.NOT):
            op = self.advance()
            return Unary("not", self.parse_not(), op.line, op.column)
        return self.parse_comparison()

    def parse_comparison(self):
        left = self.parse_additive()
        if self.check(*COMPARISON):                     # bez lanaca: a < b < c nije dozvoljeno
            op = self.advance()
            left = Binary(op.value, left, self.parse_additive(), op.line, op.column)
        return left

    def parse_additive(self):
        left = self.parse_multiplicative()
        while self.check(TokenType.PLUS, TokenType.MINUS):
            op = self.advance()
            left = Binary(op.value, left, self.parse_multiplicative(), op.line, op.column)
        return left

    def parse_multiplicative(self):
        left = self.parse_unary()
        while self.check(TokenType.STAR, TokenType.SLASH):
            op = self.advance()
            left = Binary(op.value, left, self.parse_unary(), op.line, op.column)
        return left

    def parse_unary(self):
        if self.check(TokenType.MINUS):
            op = self.advance()
            return Unary("-", self.parse_unary(), op.line, op.column)
        return self.parse_postfix()

    def parse_postfix(self):
        node = self.parse_primary()
        while True:
            if self.check(TokenType.DOT):
                dot = self.advance()
                name = self.current()
                # ime polja može biti i ključna reč, npr. r.body
                if not (isinstance(name.value, str) and name.value.isidentifier()):
                    raise ParserErr(f"posle '.' očekivano ime polja, a dobijeno {name.value!r}",
                                    name.line, name.column)
                self.advance()
                node = Member(node, name.value, dot.line, dot.column)
            elif self.check(TokenType.LBRACKET):
                br = self.advance()
                index = self.parse_expression()
                self.expect(TokenType.RBRACKET, "očekivano ']'")
                node = Index(node, index, br.line, br.column)
            else:
                return node

    def parse_primary(self):
        t = self.current()

        if t.type in (TokenType.INT, TokenType.FLOAT):
            self.advance()
            return Literal(t.value, t.line, t.column)
        if t.type == TokenType.TRUE:
            self.advance()
            return Literal(True, t.line, t.column)
        if t.type == TokenType.FALSE:
            self.advance()
            return Literal(False, t.line, t.column)
        if t.type == TokenType.STRING:
            self.advance()
            return self.parse_string(t)
        if t.type == TokenType.IDENT:
            self.advance()
            return Var(t.value, t.line, t.column)
        if t.type == TokenType.LPAREN:
            self.advance()
            expr = self.parse_expression()
            self.expect(TokenType.RPAREN, "očekivano ')'")
            return expr
        if t.type == TokenType.LBRACKET:
            return self.parse_list()
        if t.type == TokenType.LBRACE:
            return self.parse_object()
        if t.type in METHODS:
            return self.parse_request()

        raise ParserErr(f"očekivan izraz, a dobijeno {t.value!r}", t.line, t.column)

    # ================= složeni izrazi =================

    def parse_string(self, token):
        """Pretvara delove STRING tokena u Literal ili Interp."""
        parts = []
        for kind, text in token.value:
            if kind == "tekst":
                parts.append(text)
            else:
                # izraz iz {} ponovo prolazi kroz lekser i parser
                sub_tokens = Lekser(text).tokenize()
                for st in sub_tokens:                   # pozicija = pozicija stringa u fajlu
                    st.line, st.column = token.line, token.column
                sub = Parser(sub_tokens)
                try:
                    expr = sub.parse_expression()
                    sub.skip_newlines()
                    if not sub.check(TokenType.EOF):
                        raise ParserErr("", token.line, token.column)
                except ParserErr:
                    raise ParserErr(f"neispravan izraz u stringu: {{{text}}}", token.line, token.column)
                parts.append(expr)

        if all(isinstance(p, str) for p in parts):     # nema interpolacije
            return Literal("".join(parts), token.line, token.column)
        return Interp(parts, token.line, token.column)

    def parse_list(self):
        start = self.advance()                          # '['
        items = []
        self.skip_newlines()
        if not self.check(TokenType.RBRACKET):
            items.append(self.parse_expression())
            self.skip_newlines()
            while self.match(TokenType.COMMA):
                self.skip_newlines()
                items.append(self.parse_expression())
                self.skip_newlines()
        self.expect(TokenType.RBRACKET, "očekivano ']'")
        return ListLit(items, start.line, start.column)

    def parse_object(self):
        start = self.advance()                          # '{'
        pairs = []
        self.skip_newlines()
        if not self.check(TokenType.RBRACE):
            pairs.append(self.parse_pair())
            self.skip_newlines()
            while self.match(TokenType.COMMA):
                self.skip_newlines()
                pairs.append(self.parse_pair())
                self.skip_newlines()
        self.expect(TokenType.RBRACE, "očekivano '}'")
        return ObjLit(pairs, start.line, start.column)

    def parse_pair(self):
        key = self.expect(TokenType.STRING, "ključ u objektu mora biti string")
        key_node = self.parse_string(key)
        if not isinstance(key_node, Literal):
            raise ParserErr("ključ u objektu ne sme imati {}", key.line, key.column)
        self.expect(TokenType.COLON, "očekivano ':'")
        return (key_node.value, self.parse_expression())

    def parse_request(self):
        method = self.advance()                         # GET / POST / PUT / DELETE
        url = self.parse_additive()                     # npr. "{base}/x" ili base + "/x"
        headers, body = [], None

        if self.check(TokenType.LBRACE):                # opcioni blok sa header/body
            self.advance()
            self.skip_newlines()
            while not self.check(TokenType.RBRACE):
                t = self.current()
                if self.match(TokenType.HEADER):
                    key = self.expect(TokenType.STRING, "posle 'header' očekivano ime zaglavlja")
                    key_node = self.parse_string(key)
                    self.expect(TokenType.COLON, "očekivano ':'")
                    headers.append((key_node, self.parse_expression()))
                elif self.match(TokenType.BODY):
                    if body is not None:
                        raise ParserErr("'body' je već zadat", t.line, t.column)
                    body = self.parse_expression()
                else:
                    raise ParserErr("u bloku zahteva su dozvoljeni samo 'header' i 'body'", t.line, t.column)
                self.end_of_statement()
                self.skip_newlines()
            self.advance()                              # '}'

        return Request(method.value, url, headers, body, method.line, method.column)


def parse(source):
    tokens = Lekser(source).tokenize()
    return Parser(tokens).parse_program()