from dataclasses import dataclass

@dataclass
class Program:
    statements: list
    line: int = 1
    column: int = 1


@dataclass
class Block:
    statements: list
    line: int
    column: int


@dataclass
class Assign:                 # x -> izraz
    name: str
    value: object
    line: int
    column: int


@dataclass
class If:                     # if ... elif ... else
    branches: list            # lista parova (uslov, Block)
    else_block: object        # Block ili None
    line: int
    column: int


@dataclass
class For:                    # for x in izraz { ... }
    var: str
    iterable: object
    body: Block
    line: int
    column: int


@dataclass
class Print:                  # print a, b
    values: list
    line: int
    column: int


@dataclass
class ExprStatement:          # samostalan izraz, npr. GET "..."
    expr: object
    line: int
    column: int


# ---------------- izrazi ----------------

@dataclass
class Literal:                # 5, 3.14, true, false, "tekst"
    value: object
    line: int
    column: int


@dataclass
class Interp:                 # "tekst {izraz} tekst"
    parts: list               # string ili cvor izraza
    line: int
    column: int


@dataclass
class Var:                    # x
    name: str
    line: int
    column: int


@dataclass
class Binary:                 # a + b, a >= b, a and b
    op: str
    left: object
    right: object
    line: int
    column: int


@dataclass
class Unary:                  # -x, not x
    op: str
    operand: object
    line: int
    column: int


@dataclass
class Member:                 # r.status
    obj: object
    name: str
    line: int
    column: int


@dataclass
class Index:                  # lista[0]
    obj: object
    index: object
    line: int
    column: int


@dataclass
class ListLit:                # [1, 2, 3]
    items: list
    line: int
    column: int


@dataclass
class ObjLit:                 # {"kljuc": vrednost}
    pairs: list               # lista parova (kljuc, izraz)
    line: int
    column: int


@dataclass
class Request:                # GET "url" { header "K": "V"  body {...} }
    method: str
    url: object
    headers: list             # lista parova (kljuc, izraz)
    body: object              # izraz ili None
    line: int
    column: int

def print_tree(node, indent=0):
    pad = "  " * indent

    if isinstance(node, list):
        for item in node:
            print_tree(item, indent)
        return
    if isinstance(node, tuple):                       # par (uslov, blok) ili (kljuc, izraz)
        print(pad + "par:")
        for item in node:
            print_tree(item, indent + 1)
        return
    if not hasattr(node, "__dataclass_fields__"):     # obican podatak (broj, string)
        print(pad + repr(node))
        return

    simple, children = [], []
    for name in node.__dataclass_fields__:
        if name in ("line", "column"):
            continue
        value = getattr(node, name)
        if isinstance(value, (list, tuple)) or hasattr(value, "__dataclass_fields__"):
            if value != []:                           # prazne liste se ne ispisuju
                children.append((name, value))
        elif value is not None:
            simple.append(f"{name}={value!r}")

    print(f"{pad}{type(node).__name__}({', '.join(simple)})  [{node.line}:{node.column}]")
    for name, value in children:
        print(f"{pad}  .{name}:")
        print_tree(value, indent + 2)