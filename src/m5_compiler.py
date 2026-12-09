"""
CLI do Compilador uC Estendido — Modulo 5 (Trilha A: Extensao da Linguagem)
Disciplina: ECOI2219 — Compiladores (UNIFEI - Campus Itabira)

Uso:
  python src/m5_compiler.py <arquivo.uc>                 # emite codigo MEPA (padrao)
  python src/m5_compiler.py <arquivo.uc> --tokens        # exibe tokens (Fase 1)
  python src/m5_compiler.py <arquivo.uc> --ast           # exibe arvore sintatica (Fase 2)
  python src/m5_compiler.py <arquivo.uc> --symbols       # exibe tabela de simbolos (Fase 3)
  python src/m5_compiler.py <arquivo.uc> --mepa          # exibe codigo MVP + backpatching (Fase 4)
  python src/m5_compiler.py <arquivo.uc> --run           # compila e executa no MEPA 5.0
  python src/m5_compiler.py <arquivo.uc> --all-phases    # demonstra todas as fases + MEPA
  python src/m5_compiler.py <arquivo.uc> --all-phases --input "10"
"""

import argparse
import os
import subprocess
import sys
import tempfile

# Garante importacao do pacote uc_m5 independentemente do diretorio de execucao
SRC_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(SRC_DIR)
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from uc_m5 import compile_uc, CompilerError  # noqa: E402

MEPA_SCRIPT = os.path.join(ROOT_DIR, 'mepa', 'mepa_pt.py')


def run_in_mepa(mepa_code, stdin_data=None):
    """Executa o codigo MVP gerado no interpretador oficial MEPA 5.0."""
    tmp = tempfile.NamedTemporaryFile('w', suffix='.mepa', delete=False, encoding='utf-8')
    try:
        tmp.write(mepa_code)
        tmp.close()
        res = subprocess.run(
            [sys.executable, MEPA_SCRIPT, '--progfile', tmp.name, '--silent'],
            input=stdin_data,
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='replace',
        )
        return res.returncode, res.stdout, res.stderr
    finally:
        if os.path.exists(tmp.name):
            os.remove(tmp.name)


def build_arg_parser():
    ap = argparse.ArgumentParser(
        description="Compilador uC Estendido — Modulo 5 (Trilha A: for, +=/-=/*=//=, continue)"
    )
    ap.add_argument('file', help="Caminho para o arquivo fonte .uc")
    ap.add_argument('--tokens', action='store_true', help="Exibe os tokens da Fase 1 (Lexica)")
    ap.add_argument('--ast', action='store_true', help="Exibe a arvore sintatica da Fase 2 (Sintatica)")
    ap.add_argument('--symbols', action='store_true', help="Exibe a tabela de simbolos da Fase 3 (Semantica)")
    ap.add_argument('--mepa', action='store_true', help="Exibe o codigo MVP e eventos de backpatching (Fase 4)")
    ap.add_argument('--run', action='store_true', help="Executa o codigo gerado no interpretador MEPA 5.0")
    ap.add_argument(
        '--all-phases', '--demo', dest='all_phases', action='store_true',
        help="Exibe todas as fases (Lexica, Sintatica, Semantica, MVP) e executa no MEPA"
    )
    ap.add_argument(
        '--input', dest='stdin_input', default=None,
        help="Entrada fornecida ao MEPA para comandos read() (use espacos/novas linhas)"
    )
    return ap


def main():
    args = build_arg_parser().parse_args()

    if not os.path.exists(args.file):
        print(f"erro: arquivo nao encontrado: {args.file}", file=sys.stderr)
        sys.exit(1)

    with open(args.file, 'r', encoding='utf-8') as f:
        source_code = f.read()

    try:
        res = compile_uc(source_code)
    except CompilerError as exc:
        print(str(exc), file=sys.stderr)
        print(str(exc))
        sys.exit(1)

    stdin_data = None
    if args.stdin_input is not None:
        stdin_data = args.stdin_input.replace('\\n', '\n')
        if not stdin_data.endswith('\n'):
            stdin_data += '\n'

    # Modo padrao (sem flags): imprime somente o codigo MEPA (100% compativel com pipes)
    if not (args.tokens or args.ast or args.symbols or args.mepa or args.run or args.all_phases):
        print(res.mepa_code)
        return

    show_tokens = args.tokens or args.all_phases
    show_ast = args.ast or args.all_phases
    show_symbols = args.symbols or args.all_phases
    show_mepa = args.mepa or args.all_phases
    do_run = args.run or args.all_phases

    if args.all_phases:
        print("=" * 68)
        print(f"COMPILADOR uC ESTENDIDO (MODULO 5 — TRILHA A) | Arquivo: {args.file}")
        print("=" * 68)

    if show_tokens:
        print("\n[FASE 1 — ANALISE LEXICA: TOKENS]")
        print(res.format_tokens())

    if show_ast:
        print("\n[FASE 2 — ANALISE SINTATICA: ARVORE SINTATICA (AST)]")
        print(res.format_ast())

    if show_symbols:
        print("\n[FASE 3 — ANALISE SEMANTICA: TABELA DE SIMBOLOS]")
        print(res.format_symbols())

    if show_mepa:
        print("\n[FASE 4 — GERACAO DE CODIGO MVP (BACKPATCHING)]")
        print(res.mepa_code)
        print("\n[EVENTOS DE BACKPATCHING]")
        print(res.format_backpatch_events())

    if do_run:
        rc, out, err = run_in_mepa(res.mepa_code, stdin_data=stdin_data)
        print("\n[FASE 5 — EXECUCAO NO INTERPRETADOR MEPA 5.0]")
        if rc != 0:
            print(f"Erro na execucao MEPA (codigo {rc}):\n{err}", file=sys.stderr)
            sys.exit(rc)
        clean_out = out.strip()
        print(clean_out if clean_out else "(sem saida)")


if __name__ == '__main__':
    main()
