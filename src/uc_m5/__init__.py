"""
Pacote uc_m5 — Compilador uC Estendido (Modulo 5 — Trilha A)
Disciplina: ECOI2219 — Compiladores (UNIFEI - Campus Itabira)

Extensao da linguagem uC em todas as fases (Lexica, Sintatica, Semantica e
Geracao de Codigo MVP com Backpatching):
  - Laco 'for (init; cond; step) stmt' com escopo proprio e backpatching de 4 rotulos
  - Atribuicoes compostas '+=', '-=', '*=', '/=' com ordem de pilha preservada
  - Comando 'continue;' integrado a 'for', 'while' e 'do-while'
  - Modo de inspecao de fases (--tokens, --ast, --symbols, --mepa, --run, --all-phases)
"""

from .parser import compile_uc, CompilationResult, CompilerError

__all__ = ['compile_uc', 'CompilationResult', 'CompilerError']
