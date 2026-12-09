"""
Analisador Sintatico, Semantico e Gerador de Codigo MVP (Modulo 5 — Trilha A).

Integra todas as fases do compilador uC estendido em passagem unica com PLY:
  - Analise Sintatica LALR(1) com construcao simultanea de AST para inspecao
  - Analise Semantica com tabela de simbolos encadeada (blocos e escopo do 'for')
    e verificacao estrita de tipos (incluindo guarda do 'for', atribuicoes
    compostas e contexto de 'break'/'continue')
  - Geracao de Codigo MVP com Backpatching:
      * if / if-else (corrigido: DSVS antes do rotulo L1 do else)
      * while / do-while (com suporte a break e continue)
      * for (init; cond; step) stmt com backpatching de 4 rotulos
      * atribuicoes compostas +=, -=, *=, /= com preservacao da ordem na pilha
"""

import os
import ply.yacc as yacc

from .types_env import Type, Id, Env, is_numeric, max_type
from .ast_view import ASTNode, format_ast
from .codegen import CodeGenerator
from .lexer import tokens, build_lexer, tokenize, CompilerError


# =====================================================================
# ESTADO INTERNO DE COMPILACAO (reiniciado a cada chamada de compile_uc)
# =====================================================================

CG = CodeGenerator()
GLOBAL_OFFSET = 0
TOP = Env(None, scope_name="global")
BLOCK_STACK = []
LOOPS = []
IFS = []
SYMBOL_LOG = []
SCOPE_COUNTERS = {'block': 0, 'for': 0}
LAST_AST = None


def _reset_state():
    global GLOBAL_OFFSET, TOP, BLOCK_STACK, LOOPS, IFS, SYMBOL_LOG, SCOPE_COUNTERS, LAST_AST
    CG.reset()
    GLOBAL_OFFSET = 0
    TOP = Env(None, scope_name="global")
    BLOCK_STACK = []
    LOOPS = []
    IFS = []
    SYMBOL_LOG = []
    SCOPE_COUNTERS = {'block': 0, 'for': 0}
    LAST_AST = None


def _next_scope_name(prefix):
    SCOPE_COUNTERS[prefix] += 1
    return f"{prefix}#{SCOPE_COUNTERS[prefix]}"


def _declare_var(name, var_type, line):
    """Registra uma variavel no escopo atual, emite AMEM e atualiza GLOBAL_OFFSET."""
    global GLOBAL_OFFSET
    sym = Id(name, var_type, GLOBAL_OFFSET, scope_name=TOP.scope_name, line=line)
    if not TOP.put(name, sym):
        raise CompilerError(f"linha {line}: erro semântico: variável redeclarada {name}")
    SYMBOL_LOG.append(sym)
    CG.emit(f"AMEM {var_type.width}", comment=f"{name} address: {GLOBAL_OFFSET}")
    GLOBAL_OFFSET += var_type.width
    return sym


def _check_assign_types(lhs_type, rhs_type, line):
    """Valida compatibilidade de tipos em atribuicao simples."""
    if is_numeric(lhs_type) and is_numeric(rhs_type):
        return
    if lhs_type.matches(rhs_type):
        return
    raise CompilerError(
        f"linha {line}: erro semântico: tipos {lhs_type} e {rhs_type} são incompatíveis"
    )


class CompilationResult:
    """Agrega os artefatos de todas as fases para exibicao ou execucao."""

    def __init__(self, token_list, ast_root, symbols, mepa_code, backpatch_events):
        self.tokens = token_list
        self.ast = ast_root
        self.symbols = symbols
        self.mepa_code = mepa_code
        self.backpatch_events = backpatch_events

    def format_tokens(self):
        lines = ["LINHA  TIPO            VALOR           ORIGEM"]
        lines.append("-" * 54)
        for lineno, ttype, val, is_ext in self.tokens:
            tag = "[EXTENSAO M5]" if is_ext else "base uC"
            lines.append(f"{lineno:<6} {ttype:<15} {repr(val):<15} {tag}")
        return "\n".join(lines)

    def format_ast(self):
        return format_ast(self.ast)

    def format_symbols(self):
        if not self.symbols:
            return "(nenhum simbolo declarado)"
        lines = ["NOME        TIPO     LARGURA  OFFSET  ESCOPO     LINHA"]
        lines.append("-" * 56)
        for s in self.symbols:
            lines.append(
                f"{s.name:<11} {str(s.type):<8} {s.type.width:<8} "
                f"{s.offset:<7} {s.scope_name:<10} {s.line}"
            )
        return "\n".join(lines)

    def format_backpatch_events(self):
        if not self.backpatch_events:
            return "(nenhum backpatch necessario)"
        lines = []
        for ev in self.backpatch_events:
            idxs = ", ".join(f"CODE[{i}]" for i in ev['indices'])
            lines.append(f"  backpatch([{idxs}] -> {ev['label']})  ; {ev['reason']}")
        return "\n".join(lines)


# =====================================================================
# REGRAS SINTATICAS, SEMANTICAS E DE GERACAO DE CODIGO (PLY Yacc)
# =====================================================================

start = 'program'


def p_program(p):
    """program : program_start block"""
    global LAST_AST
    CG.emit("PARA")
    LAST_AST = ASTNode("Program", children=[p[2]])
    p[0] = LAST_AST


def p_program_start(p):
    """program_start : """
    CG.emit("INPP")


def p_block_start(p):
    """block_start : '{'"""
    global TOP
    scope_name = _next_scope_name('block')
    TOP = Env(prev=TOP, scope_name=scope_name)
    BLOCK_STACK.append({'env': TOP, 'prev_top': TOP.prev})
    p[0] = scope_name


def p_block(p):
    """block : block_start opt_stmts '}'"""
    global TOP
    ctx = BLOCK_STACK.pop()
    if ctx['env'].usage > 0:
        CG.emit(f"DMEM {ctx['env'].usage}", comment=f"fecha {ctx['env'].scope_name}")
    TOP = ctx['prev_top']
    p[0] = ASTNode("Block", label=p[1], children=p[2])


def p_stmt_block(p):
    """stmt : block"""
    p[0] = p[1]


def p_opt_stmts(p):
    """opt_stmts : stmts
                 | empty"""
    p[0] = p[1] if p[1] is not None else []


def p_stmts_multi(p):
    """stmts : stmts stmt"""
    p[0] = p[1] + [p[2]]


def p_stmts_single(p):
    """stmts : stmt"""
    p[0] = [p[1]]


# ---------------------------------------------------------------------
# Declaracoes de variaveis
# ---------------------------------------------------------------------

def p_type(p):
    """type : INT
            | FLOAT
            | CHAR
            | BOOL"""
    p[0] = {
        'int': Type.Int,
        'float': Type.Float,
        'char': Type.Char,
        'bool': Type.Bool,
    }[p[1]]


def p_id_list_multi(p):
    """id_list : ID ',' id_list"""
    p[0] = [(p[1], p.lineno(1))] + p[3]


def p_id_list_single(p):
    """id_list : ID"""
    p[0] = [(p[1], p.lineno(1))]


def p_stmt_decl(p):
    """stmt : type id_list ';'"""
    var_type = p[1]
    names = []
    for name, line in p[2]:
        _declare_var(name, var_type, line)
        names.append(name)
    p[0] = ASTNode("Decl", label=f"{var_type} {', '.join(names)}", type_info=var_type)


# ---------------------------------------------------------------------
# Atribuicoes: simples (=) e compostas (+=, -=, *=, /=) [EXTENSAO M5]
# ---------------------------------------------------------------------

def p_compound_lhs(p):
    """compound_lhs : ID PLUS_ASSIGN
                    | ID MINUS_ASSIGN
                    | ID TIMES_ASSIGN
                    | ID DIV_ASSIGN"""
    name = p[1]
    op = p[2]
    line = p.lineno(1)
    id_ = TOP.get(name)
    if id_ is None:
        raise CompilerError(f"linha {line}: variável não declarada (nao declarada)")
    # Empilha o valor atual da variavel ANTES da avaliacao da expressao a direita,
    # preservando a ordem correta de operandos para operadores nao-comutativos (-= e /=).
    CG.emit(f"CRVL 0,{id_.offset}", comment=f"{name} (lhs {op})")
    p[0] = (id_, op, line)


def p_assign_expr_simple(p):
    """assign_expr : ID ASSIGN bool"""
    name = p[1]
    line = p.lineno(1)
    id_ = TOP.get(name)
    if id_ is None:
        raise CompilerError(f"linha {line}: variável não declarada (nao declarada)")
    rhs_type, rhs_ast = p[3]
    _check_assign_types(id_.type, rhs_type, line)
    CG.emit(f"ARMZ 0,{id_.offset}", comment=name)
    p[0] = ASTNode("Assign", label=f"{name} =", children=[rhs_ast], type_info=id_.type)


def p_assign_expr_compound(p):
    """assign_expr : compound_lhs bool"""
    id_, op, line = p[1]
    rhs_type, rhs_ast = p[2]
    if not (is_numeric(id_.type) and is_numeric(rhs_type)):
        raise CompilerError(
            f"linha {line}: erro semântico: tipos {id_.type} e {rhs_type} são incompatíveis para '{op}'"
        )
    mepa_op = {
        '+=': 'SOMA',
        '-=': 'SUBT',
        '*=': 'MULT',
        '/=': 'DIVI',
    }[op]
    CG.emit(mepa_op, comment=f"atrib composta {op}")
    CG.emit(f"ARMZ 0,{id_.offset}", comment=id_.name)
    p[0] = ASTNode(
        "CompoundAssign",
        label=f"{id_.name} {op}",
        children=[rhs_ast],
        type_info=id_.type,
        is_extension=True,
    )


def p_stmt_assign(p):
    """stmt : assign_expr ';'"""
    p[0] = p[1]


# ---------------------------------------------------------------------
# Entrada e Saida
# ---------------------------------------------------------------------

def p_stmt_print(p):
    """stmt : PRINT '(' bool ')' ';'"""
    expr_type, expr_ast = p[3]
    if expr_type == Type.Bool:
        raise CompilerError(
            f"linha {p.lineno(1)}: erro semântico: a expressão deveria ter valor numérico"
        )
    CG.emit("IMPR")
    p[0] = ASTNode("Print", children=[expr_ast])


def p_stmt_read(p):
    """stmt : READ '(' ID ')' ';'"""
    name = p[3]
    id_ = TOP.get(name)
    if id_ is None:
        raise CompilerError(f"linha {p.lineno(3)}: variável não declarada (nao declarada)")
    CG.emit("LEIT")
    CG.emit(f"ARMZ 0,{id_.offset}", comment=name)
    p[0] = ASTNode("Read", label=name, type_info=id_.type)


# ---------------------------------------------------------------------
# Comandos Condicionais (if / if-else com correcao da ordem DSVS / L1)
# ---------------------------------------------------------------------

def p_if_head(p):
    """if_head : IF '(' bool ')'"""
    cond_type, cond_ast = p[3]
    if cond_type != Type.Bool:
        raise CompilerError(
            f"linha {p.lineno(1)}: erro semântico: a expressão não tem valor booleano."
        )
    idx = CG.emit_marked("DSVF", comment="if falso")
    IFS.append({'falses': [idx], 'exits': [], 'cond_ast': cond_ast, 'then_ast': None})


def p_stmt_if(p):
    """stmt : if_head stmt"""
    l1 = CG.new_label()
    CG.emit_here(l1)
    info = IFS.pop()
    CG.backpatch(info['falses'], l1, reason="if sem else -> saida")
    p[0] = ASTNode("If", children=[
        ASTNode("Cond", children=[info['cond_ast']]),
        ASTNode("Then", children=[p[2]]),
    ])


def p_if_else_head(p):
    """if_else_head : if_head stmt ELSE"""
    # CORRECAO SPRINT 1: primeiro emite o DSVS ao final do ramo 'then' para pular o 'else';
    # somente DEPOIS posiciona L1 na primeira instrucao do ramo 'else'.
    idx = CG.emit_marked("DSVS", comment="pula else")
    IFS[-1]['exits'] = [idx]
    IFS[-1]['then_ast'] = p[2]
    l1 = CG.new_label()
    CG.emit_here(l1)
    CG.backpatch(IFS[-1]['falses'], l1, reason="if-else falso -> inicio do else")


def p_stmt_if_else(p):
    """stmt : if_else_head stmt"""
    l2 = CG.new_label()
    CG.emit_here(l2)
    info = IFS.pop()
    CG.backpatch(info['exits'], l2, reason="if-else fim do then -> apos else")
    p[0] = ASTNode("IfElse", children=[
        ASTNode("Cond", children=[info['cond_ast']]),
        ASTNode("Then", children=[info['then_ast']]),
        ASTNode("Else", children=[p[2]]),
    ])


# ---------------------------------------------------------------------
# Lacos while e do-while (com suporte unificado a break e continue)
# ---------------------------------------------------------------------

def p_while_start(p):
    """while_start : """
    l1 = CG.new_label()
    CG.emit_here(l1)
    LOOPS.append({
        'kind': 'while',
        'cond_label': l1,
        'step_label': l1,
        'exits': [],
        'continues': [],
        'cond_ast': None,
    })


def p_while_head(p):
    """while_head : WHILE '(' while_start bool ')'"""
    cond_type, cond_ast = p[4]
    if cond_type != Type.Bool:
        raise CompilerError(
            f"linha {p.lineno(1)}: erro semântico: a expressão não tem valor booleano."
        )
    idx = CG.emit_marked("DSVF", comment="while exit")
    LOOPS[-1]['exits'].append(idx)
    LOOPS[-1]['cond_ast'] = cond_ast


def p_stmt_while(p):
    """stmt : while_head stmt"""
    w = LOOPS.pop()
    CG.emit(f"DSVS {w['cond_label']}", comment="while volta ao teste")
    l2 = CG.new_label()
    CG.emit_here(l2)
    CG.backpatch(w['exits'], l2, reason="while saida (DSVF + breaks)")
    if w['continues']:
        CG.backpatch(w['continues'], w['cond_label'], reason="while continue -> teste")
    p[0] = ASTNode("While", children=[
        ASTNode("Cond", children=[w['cond_ast']]),
        ASTNode("Body", children=[p[2]]),
    ])


def p_do_start(p):
    """do_start : """
    l1 = CG.new_label()
    CG.emit_here(l1)
    LOOPS.append({
        'kind': 'do-while',
        'body_label': l1,
        'cond_label': None,
        'exits': [],
        'continues': [],
    })


def p_do_cond_mark(p):
    """do_cond_mark : """
    l_cond = CG.new_label()
    CG.emit_here(l_cond)
    LOOPS[-1]['cond_label'] = l_cond


def p_stmt_do(p):
    """stmt : DO do_start stmt WHILE do_cond_mark '(' bool ')' ';'"""
    cond_type, cond_ast = p[7]
    if cond_type != Type.Bool:
        raise CompilerError(
            f"linha {p.lineno(4)}: erro semântico: a expressão não tem valor booleano."
        )
    d = LOOPS.pop()
    l_end = CG.new_label()
    CG.emit(f"DSVF {l_end}", comment="do-while exit")
    CG.emit(f"DSVS {d['body_label']}", comment="do-while repete")
    CG.emit_here(l_end)
    if d['exits']:
        CG.backpatch(d['exits'], l_end, reason="do-while break -> saida")
    if d['continues']:
        CG.backpatch(d['continues'], d['cond_label'], reason="do-while continue -> teste")
    p[0] = ASTNode("DoWhile", children=[
        ASTNode("Body", children=[p[3]]),
        ASTNode("Cond", children=[cond_ast]),
    ])


# ---------------------------------------------------------------------
# Laco FOR com escopo proprio e backpatching de 4 rotulos [EXTENSAO M5]
#
# Ordem de execucao gerada em passagem unica (sem mover codigo no buffer):
#   <for_init>
#   L_cond: <for_cond>
#           DSVF L_end         (se condicao presente)
#           DSVS L_body        (salta o passo na entrada)
#   L_step: <for_step>
#           DSVS L_cond        (volta ao teste apos o passo)
#   L_body: <stmt>             (break -> L_end; continue -> L_step)
#           DSVS L_step        (fim do corpo executa o passo)
#   L_end:  [DMEM <usage>]     (desaloca variaveis do cabecalho do for)
# ---------------------------------------------------------------------

def p_for_scope(p):
    """for_scope : FOR"""
    global TOP
    scope_name = _next_scope_name('for')
    TOP = Env(prev=TOP, scope_name=scope_name)
    BLOCK_STACK.append({'env': TOP, 'prev_top': TOP.prev})
    p[0] = (scope_name, p.lineno(1))


def p_for_decl_lhs(p):
    """for_decl_lhs : type ID ASSIGN"""
    var_type = p[1]
    name = p[2]
    line = p.lineno(2)
    # Emite AMEM antes da avaliacao da expressao de inicializacao
    sym = _declare_var(name, var_type, line)
    p[0] = (sym, line)


def p_for_init_decl(p):
    """for_init : for_decl_lhs bool"""
    sym, line = p[1]
    rhs_type, rhs_ast = p[2]
    _check_assign_types(sym.type, rhs_type, line)
    CG.emit(f"ARMZ 0,{sym.offset}", comment=f"{sym.name} (for init)")
    p[0] = ASTNode(
        "ForDeclInit",
        label=f"{sym.type} {sym.name} =",
        children=[rhs_ast],
        type_info=sym.type,
        is_extension=True,
    )


def p_for_init_assign(p):
    """for_init : assign_expr"""
    p[0] = p[1]


def p_for_init_empty(p):
    """for_init : empty"""
    p[0] = ASTNode("Empty", label="sem init")


def p_for_cond_mark(p):
    """for_cond_mark : """
    l_cond = CG.new_label()
    CG.emit_here(l_cond)
    LOOPS.append({
        'kind': 'for',
        'cond_label': l_cond,
        'step_label': None,
        'body_jumps': [],
        'exits': [],
        'continues': [],
    })


def p_for_cond_expr(p):
    """for_cond : bool"""
    cond_type, cond_ast = p[1]
    if cond_type != Type.Bool:
        raise CompilerError(
            f"linha {p.lexer.lineno}: erro semântico: a expressão não tem valor booleano."
        )
    idx_exit = CG.emit_marked("DSVF", comment="for exit")
    LOOPS[-1]['exits'].append(idx_exit)
    idx_body = CG.emit_marked("DSVS", comment="for body")
    LOOPS[-1]['body_jumps'].append(idx_body)
    p[0] = cond_ast


def p_for_cond_empty(p):
    """for_cond : empty"""
    idx_body = CG.emit_marked("DSVS", comment="for body (sem cond)")
    LOOPS[-1]['body_jumps'].append(idx_body)
    p[0] = ASTNode("Empty", label="true")


def p_for_step_mark(p):
    """for_step_mark : """
    l_step = CG.new_label()
    CG.emit_here(l_step)
    LOOPS[-1]['step_label'] = l_step


def p_for_step_assign(p):
    """for_step : assign_expr"""
    p[0] = p[1]


def p_for_step_empty(p):
    """for_step : empty"""
    p[0] = ASTNode("Empty", label="sem step")


def p_for_head(p):
    """for_head : for_scope '(' for_init ';' for_cond_mark for_cond ';' for_step_mark for_step ')'"""
    scope_name, _ = p[1]
    loop = LOOPS[-1]
    CG.emit(f"DSVS {loop['cond_label']}", comment="for volta a condicao")
    l_body = CG.new_label()
    CG.emit_here(l_body)
    CG.backpatch(loop['body_jumps'], l_body, reason="for condicao verdadeira -> inicio do corpo")
    p[0] = (scope_name, p[3], p[6], p[9])


def p_stmt_for(p):
    """stmt : for_head stmt"""
    global TOP
    scope_name, init_ast, cond_ast, step_ast = p[1]
    loop = LOOPS.pop()

    # Ao final do corpo, desvia para o bloco de passo (step)
    CG.emit(f"DSVS {loop['step_label']}", comment="for executa passo")

    # Rotulo de saida do laco (recebe DSVF da condicao e todos os breaks)
    l_end = CG.new_label()
    CG.emit_here(l_end)
    CG.backpatch(loop['exits'], l_end, reason="for saida (DSVF + breaks)")

    # Todos os continues do for saltam diretamente para L_step (executam o passo!)
    if loop['continues']:
        CG.backpatch(loop['continues'], loop['step_label'], reason="for continue -> passo")

    # Fecha o escopo proprio do for e desaloca variaveis declaradas no cabecalho
    ctx = BLOCK_STACK.pop()
    if ctx['env'].usage > 0:
        CG.emit(f"DMEM {ctx['env'].usage}", comment=f"fecha {ctx['env'].scope_name}")
    TOP = ctx['prev_top']

    p[0] = ASTNode(
        "For",
        label=scope_name,
        children=[
            ASTNode("Init", children=[init_ast]),
            ASTNode("Cond", children=[cond_ast]),
            ASTNode("Step", children=[step_ast]),
            ASTNode("Body", children=[p[2]]),
        ],
        is_extension=True,
    )


# ---------------------------------------------------------------------
# Comandos de controle de laco: break e continue [EXTENSAO M5]
# ---------------------------------------------------------------------

def p_stmt_break(p):
    """stmt : BREAK ';'"""
    if not LOOPS:
        raise CompilerError(f"linha {p.lineno(1)}: erro semântico: break fora de um laço")
    idx = CG.emit_marked("DSVS", comment="break")
    LOOPS[-1]['exits'].append(idx)
    p[0] = ASTNode("Break", label=LOOPS[-1]['kind'])


def p_stmt_continue(p):
    """stmt : CONTINUE ';'"""
    if not LOOPS:
        raise CompilerError(f"linha {p.lineno(1)}: erro semântico: continue fora de um laço")
    idx = CG.emit_marked("DSVS", comment="continue")
    LOOPS[-1]['continues'].append(idx)
    p[0] = ASTNode("Continue", label=LOOPS[-1]['kind'], is_extension=True)


# =====================================================================
# CASCATA DE EXPRESSOES E SINTESE DE TIPOS (7 NIVEIS)
# Cada producao retorna (tipo_sintetizado, ast_node)
# =====================================================================

def p_bool_or(p):
    """bool : bool OR join"""
    (a_t, a_ast), (b_t, b_ast) = p[1], p[3]
    if a_t != Type.Bool or b_t != Type.Bool:
        raise CompilerError(
            f"linha {p.lineno(2)}: erro semântico: operandos de || devem ser booleanos"
        )
    CG.emit("DISJ")
    p[0] = (Type.Bool, ASTNode("BinOp", "||", [a_ast, b_ast], Type.Bool))


def p_bool_join(p):
    """bool : join"""
    p[0] = p[1]


def p_join_and(p):
    """join : join AND equality"""
    (a_t, a_ast), (b_t, b_ast) = p[1], p[3]
    if a_t != Type.Bool or b_t != Type.Bool:
        raise CompilerError(
            f"linha {p.lineno(2)}: erro semântico: operandos de && devem ser booleanos"
        )
    CG.emit("CONJ")
    p[0] = (Type.Bool, ASTNode("BinOp", "&&", [a_ast, b_ast], Type.Bool))


def p_join_equality(p):
    """join : equality"""
    p[0] = p[1]


def p_equality_rel(p):
    """equality : rel"""
    p[0] = p[1]


def p_equality_op(p):
    """equality : equality EQ rel
                | equality NE rel"""
    (a_t, a_ast), (b_t, b_ast) = p[1], p[3]
    op = p[2]
    if is_numeric(a_t) and is_numeric(b_t):
        pass
    elif a_t.matches(b_t):
        pass
    else:
        raise CompilerError(
            f"linha {p.lineno(2)}: erro semântico: tipos {a_t} e {b_t} são incompatíveis"
        )
    CG.emit("CMIG" if op == '==' else "CMDG")
    p[0] = (Type.Bool, ASTNode("BinOp", op, [a_ast, b_ast], Type.Bool))


def p_rel_expr(p):
    """rel : expr"""
    p[0] = p[1]


def p_rel_op(p):
    """rel : expr LT expr
           | expr LE expr
           | expr GT expr
           | expr GE expr"""
    (a_t, a_ast), (b_t, b_ast) = p[1], p[3]
    op = p[2]
    if not (is_numeric(a_t) and is_numeric(b_t)):
        raise CompilerError(
            f"linha {p.lineno(2)}: erro semântico: tipos {a_t} e {b_t} são incompatíveis"
        )
    op_code = {'<': 'CMME', '<=': 'CMEG', '>': 'CMMA', '>=': 'CMAG'}[op]
    CG.emit(op_code)
    p[0] = (Type.Bool, ASTNode("BinOp", op, [a_ast, b_ast], Type.Bool))


def p_expr_term(p):
    """expr : term"""
    p[0] = p[1]


def p_expr_arith(p):
    """expr : expr PLUS term
            | expr MINUS term"""
    (a_t, a_ast), (b_t, b_ast) = p[1], p[3]
    op = p[2]
    if not (is_numeric(a_t) and is_numeric(b_t)):
        raise CompilerError(
            f"linha {p.lineno(2)}: erro semântico: tipos {a_t} e {b_t} são incompatíveis"
        )
    CG.emit("SOMA" if op == '+' else "SUBT")
    res_t = max_type(a_t, b_t)
    p[0] = (res_t, ASTNode("BinOp", op, [a_ast, b_ast], res_t))


def p_term_unary(p):
    """term : unary"""
    p[0] = p[1]


def p_term_arith(p):
    """term : term TIMES unary
            | term DIVI unary"""
    (a_t, a_ast), (b_t, b_ast) = p[1], p[3]
    op = p[2]
    if not (is_numeric(a_t) and is_numeric(b_t)):
        raise CompilerError(
            f"linha {p.lineno(2)}: erro semântico: tipos {a_t} e {b_t} são incompatíveis"
        )
    CG.emit("MULT" if op == '*' else "DIVI")
    res_t = max_type(a_t, b_t)
    p[0] = (res_t, ASTNode("BinOp", op, [a_ast, b_ast], res_t))


def p_unary_factor(p):
    """unary : factor"""
    p[0] = p[1]


def p_unary_not(p):
    """unary : NOT unary"""
    u_t, u_ast = p[2]
    if u_t != Type.Bool:
        raise CompilerError(
            f"linha {p.lineno(1)}: erro semântico: o tipo de dado não é booleano."
        )
    CG.emit("NEGA")
    p[0] = (Type.Bool, ASTNode("UnaryOp", "!", [u_ast], Type.Bool))


def p_unary_minus(p):
    """unary : MINUS unary"""
    u_t, u_ast = p[2]
    if not is_numeric(u_t):
        raise CompilerError(
            f"linha {p.lineno(1)}: erro semântico: tipos {u_t} e {u_t} são incompatíveis"
        )
    CG.emit("INVR")
    p[0] = (u_t, ASTNode("UnaryOp", "-", [u_ast], u_t))


def p_factor_group(p):
    """factor : '(' bool ')'"""
    p[0] = p[2]


def p_factor_num(p):
    """factor : NUM"""
    CG.emit(f"CRCT {p[1]}")
    p[0] = (Type.Int, ASTNode("Literal", str(p[1]), type_info=Type.Int))


def p_factor_real(p):
    """factor : REAL"""
    CG.emit(f"CRCT {p[1]}")
    p[0] = (Type.Float, ASTNode("Literal", str(p[1]), type_info=Type.Float))


def p_factor_charlit(p):
    """factor : CHARLIT"""
    CG.emit(f"CRCT {p[1]}")
    p[0] = (Type.Char, ASTNode("Literal", repr(chr(p[1])), type_info=Type.Char))


def p_factor_true(p):
    """factor : TRUE"""
    CG.emit("CRCT 1")
    p[0] = (Type.Bool, ASTNode("Literal", "true", type_info=Type.Bool))


def p_factor_false(p):
    """factor : FALSE"""
    CG.emit("CRCT 0")
    p[0] = (Type.Bool, ASTNode("Literal", "false", type_info=Type.Bool))


def p_factor_id(p):
    """factor : ID"""
    name = p[1]
    id_ = TOP.get(name)
    if id_ is None:
        raise CompilerError(f"linha {p.lineno(1)}: variável não declarada (nao declarada)")
    CG.emit(f"CRVL 0,{id_.offset}", comment=name)
    p[0] = (id_.type, ASTNode("Id", f"{name}@{id_.offset}", type_info=id_.type))


def p_empty(p):
    """empty :"""
    p[0] = None


def p_error(p):
    if p:
        raise CompilerError(
            f"linha {p.lineno}: erro de sintaxe: token inesperado '{p.value}' após o fim do programa"
        )
    raise CompilerError("erro de sintaxe: fim de arquivo inesperado")


_PARSER_DIR = os.path.dirname(os.path.abspath(__file__))
_PARSER = yacc.yacc(
    tabmodule='parsetab_m5',
    outputdir=_PARSER_DIR,
    debug=False,
)


def compile_uc(source_code):
    """
    Compila um programa uC em todas as fases (Lexica, Sintatica, Semantica e MVP)
    e retorna um CompilationResult com todos os artefatos intermediarios e finais.
    """
    _reset_state()
    token_list = tokenize(source_code)
    lx = build_lexer()
    _PARSER.parse(source_code, lexer=lx)
    mepa_code = CG.format_code()
    return CompilationResult(
        token_list=token_list,
        ast_root=LAST_AST,
        symbols=list(SYMBOL_LOG),
        mepa_code=mepa_code,
        backpatch_events=list(CG.backpatch_events),
    )
