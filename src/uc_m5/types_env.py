"""
Modulo de Tipos e Tabela de Simbolos Encadeada (Modulo 5 — Trilha A).

Mantem o sistema de tipos do uC (int, float, char, bool, Array, Pointer) e
estende a tabela de simbolos com rastreamento de escopos e registro historico
de entradas (SymbolRecord) para inspecao completa na fase semantica.
"""


class Type:
    """Classe base para representacao de tipos do uC."""

    def __init__(self, name, width, numeric=False):
        self.name = name
        self.width = width
        self.numeric = numeric

    def matches(self, other):
        return self == other

    def __str__(self):
        return self.name

    def __repr__(self):
        return self.name


Type.Int = Type("int", 4, numeric=True)
Type.Float = Type("float", 8, numeric=True)
Type.Char = Type("char", 1, numeric=True)
Type.Bool = Type("bool", 1, numeric=False)


class Array(Type):
    """Representacao de arranjos com equivalencia estrutural recursiva."""

    def __init__(self, of, size):
        super().__init__(f"{of}[{size}]", size * of.width, numeric=False)
        self.of = of
        self.size = size

    def matches(self, other):
        return (
            isinstance(other, Array)
            and self.size == other.size
            and self.of.matches(other.of)
        )


class Pointer(Type):
    """Representacao de ponteiros com equivalencia estrutural recursiva."""

    def __init__(self, of):
        super().__init__(f"*{of}", 4, numeric=False)
        self.of = of

    def matches(self, other):
        return isinstance(other, Pointer) and self.of.matches(other.of)


def is_numeric(t):
    """Verifica se o tipo participa de operacoes aritmeticas (int, float, char)."""
    return getattr(t, 'numeric', False)


def max_type(t1, t2):
    """Retorna o tipo numerico mais abrangente ou None se incompativel."""
    if not (is_numeric(t1) and is_numeric(t2)):
        return None
    if t1 == Type.Float or t2 == Type.Float:
        return Type.Float
    if t1 == Type.Int or t2 == Type.Int:
        return Type.Int
    return Type.Char


class Id:
    """Informacoes armazenadas para cada simbolo: nome, tipo, deslocamento e escopo."""

    def __init__(self, name, type_, offset, scope_name="global", line=0):
        self.name = name
        self.type = type_
        self.offset = offset
        self.scope_name = scope_name
        self.line = line

    def __repr__(self):
        return f"{self.name}:{self.type}@{self.offset}({self.scope_name})"


class Env:
    """
    Ambiente encadeado para suporte a escopos aninhados (blocos '{...}' e lacos 'for').
    """

    def __init__(self, prev=None, scope_name="global"):
        self.table = {}
        self.prev = prev
        self.scope_name = scope_name
        self.usage = 0

    def put(self, name, id_):
        if name in self.table:
            return False
        self.table[name] = id_
        self.usage += id_.type.width
        return True

    def get(self, name):
        env = self
        while env is not None:
            if name in env.table:
                return env.table[name]
            env = env.prev
        return None
