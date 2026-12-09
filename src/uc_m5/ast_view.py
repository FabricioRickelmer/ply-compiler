"""
Representacao leve da Arvore Sintatica (AST) para inspecao visual (Modulo 5).

Permite exibir de forma estruturada e legivel a arvore sintatica gerada pelo
parser LALR, evidenciando o reconhecimento das novas construcoes da Trilha A
('For', 'CompoundAssign', 'Continue') integradas ao restante da linguagem uC.
"""


class ASTNode:
    """No generico da arvore sintatica com rotulo, atributos e filhos."""

    def __init__(self, kind, label="", children=None, type_info=None, is_extension=False):
        self.kind = kind
        self.label = label
        self.children = [c for c in (children or []) if c is not None]
        self.type_info = type_info
        self.is_extension = is_extension

    def header(self):
        parts = [self.kind]
        if self.label:
            parts.append(f"({self.label})")
        if self.type_info is not None:
            parts.append(f": {self.type_info}")
        if self.is_extension:
            parts.append(" [EXTENSAO M5]")
        return "".join(parts)


def format_ast(node, prefix="", is_last=True, is_root=True):
    """Formata a arvore sintatica em estilo hierarquico ASCII/UTF-8 legivel."""
    if node is None:
        return "(vazio)"
    lines = []
    if is_root:
        lines.append(node.header())
        child_prefix = ""
    else:
        connector = "`-- " if is_last else "|-- "
        lines.append(f"{prefix}{connector}{node.header()}")
        child_prefix = prefix + ("    " if is_last else "|   ")

    for i, child in enumerate(node.children):
        last = (i == len(node.children) - 1)
        lines.append(format_ast(child, child_prefix, last, is_root=False))
    return "\n".join(lines)
