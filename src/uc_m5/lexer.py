"""
Analisador Lexico do Compilador uC Estendido (Modulo 5 — Trilha A).

Estende o lexico do Modulo 4 com os tokens da Trilha A:
  - Palavras reservadas: 'for' (FOR), 'continue' (CONTINUE)
  - Operadores de atribuicao composta: '+=' (PLUS_ASSIGN), '-=' (MINUS_ASSIGN),
    '*=' (TIMES_ASSIGN), '/=' (DIV_ASSIGN)
"""

import re
import ply.lex as lex


class CompilerError(Exception):
    """Excecao padrao para erros lexicos, sintaticos ou semanticos do uC."""
    pass


reserved = {
    'if': 'IF',
    'else': 'ELSE',
    'while': 'WHILE',
    'do': 'DO',
    'for': 'FOR',
    'break': 'BREAK',
    'continue': 'CONTINUE',
    'print': 'PRINT',
    'read': 'READ',
    'true': 'TRUE',
    'false': 'FALSE',
    'int': 'INT',
    'float': 'FLOAT',
    'char': 'CHAR',
    'bool': 'BOOL',
}

EXTENSION_TOKENS = {
    'FOR',
    'CONTINUE',
    'PLUS_ASSIGN',
    'MINUS_ASSIGN',
    'TIMES_ASSIGN',
    'DIV_ASSIGN',
}

tokens = [
    'ID', 'NUM', 'REAL', 'CHARLIT',
    'EQ', 'NE', 'LE', 'GE',
    'AND', 'OR', 'NOT',
    'LT', 'GT', 'ASSIGN',
    'PLUS_ASSIGN', 'MINUS_ASSIGN', 'TIMES_ASSIGN', 'DIV_ASSIGN',
    'PLUS', 'MINUS', 'TIMES', 'DIVI',
] + list(reserved.values())

literals = '{}();,'

# Operadores de 2 caracteres (maximal munch do PLY prioriza sobre 1 caractere)
t_EQ           = r'=='
t_NE           = r'!='
t_LE           = r'<='
t_GE           = r'>='
t_AND          = r'&&'
t_OR           = r'\|\|'
t_PLUS_ASSIGN  = r'\+='
t_MINUS_ASSIGN = r'-='
t_TIMES_ASSIGN = r'\*='
t_DIV_ASSIGN   = r'/='

# Operadores de 1 caractere
t_NOT    = r'!'
t_LT     = r'<'
t_GT     = r'>'
t_ASSIGN = r'='
t_PLUS   = r'\+'
t_MINUS  = r'-'
t_TIMES  = r'\*'
t_DIVI   = r'/'

t_ignore = ' \t\r'


def t_COMMENT_SINGLE(t):
    r'//.*'
    pass


def t_COMMENT_BLOCK(t):
    r'/\*(.|\n)*?(\*/|$)'
    if not t.value.endswith('*/'):
        raise CompilerError(f"linha {t.lexer.lineno}: comentário não fechado")
    t.lexer.lineno += t.value.count('\n')


def t_REAL(t):
    r'\d+\.\d+([eE][+-]?\d*)?|\d+[eE][+-]?\d*'
    val_str = t.value
    if 'e' in val_str.lower():
        parts = re.split(r'[eE]', val_str)
        exp = parts[1]
        if exp.startswith('+') or exp.startswith('-'):
            exp = exp[1:]
        if not exp:
            raise CompilerError(f"linha {t.lexer.lineno}: expoente sem dígitos")
    t.value = float(val_str)
    return t


def t_NUM(t):
    r'\d+'
    t.value = int(t.value)
    return t


def t_CHARLIT(t):
    r"'([^'\\\n]|\\.)'"
    raw = t.value[1:-1]
    if raw.startswith('\\'):
        escapes = {'\\n': '\n', '\\t': '\t', '\\0': '\0', '\\\\': '\\', "\\'": "'"}
        val = escapes.get(raw, raw[1])
    else:
        val = raw
    t.value = ord(val)
    return t


def t_ID(t):
    r'[a-zA-Z_][a-zA-Z0-9_]*'
    t.type = reserved.get(t.value, 'ID')
    return t


def t_newline(t):
    r'\n+'
    t.lexer.lineno += len(t.value)


def t_error(t):
    raise CompilerError(f"linha {t.lexer.lineno}: caractere ilegal '{t.value[0]}'")


def build_lexer():
    """Cria uma nova instancia limpa do lexer PLY."""
    return lex.lex()


def tokenize(source_code):
    """
    Executa a analise lexica isolada e retorna lista de tuplas:
    (lineno, token_type, value, is_extension)
    """
    lx = build_lexer()
    lx.input(source_code)
    result = []
    for tok in lx:
        result.append((tok.lineno, tok.type, tok.value, tok.type in EXTENSION_TOKENS))
    return result
