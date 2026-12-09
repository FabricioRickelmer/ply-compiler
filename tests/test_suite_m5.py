"""
Suite de Testes Automatizada — Modulo 5 (Trilha A: Extensao da Linguagem uC)
Disciplina: ECOI2219 — Compiladores (UNIFEI - Campus Itabira)

Valida:
  1. Prova de Conformidade (Sprint 1): 15 programas validos + 7 erros oficiais
     do corpus original + regressao da correcao do if-else.
  2. Funcionalidade da Extensao (Trilha A): for, escopo do for, atribuicoes
     compostas (+=, -=, *=, /=), continue em for/while/do-while e caso nao trivial.
  3. Cobertura de Todas as Fases: tokens, AST, tabela de simbolos, codigo MVP e MEPA.
  4. Bateria de Erros da Extensao: 4 novos casos semanticos rejeitados com linha/mensagem.
  5. Contraste "O Antes" (Modulo 4 vs Modulo 5).
"""

import os
import subprocess
import sys
import tempfile

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
M5_COMPILER = os.path.join(BASE_DIR, 'src', 'm5_compiler.py')
LAB3_COMPILER = os.path.join(BASE_DIR, 'src', 'lab3_gerador.py')
MEPA = os.path.join(BASE_DIR, 'mepa', 'mepa_pt.py')

ENV = os.environ.copy()
ENV['PYTHONIOENCODING'] = 'utf-8'


def run_compiler(compiler_path, source_path, extra_args=None):
    cmd = [sys.executable, compiler_path, source_path] + (extra_args or [])
    return subprocess.run(
        cmd, capture_output=True, text=True, encoding='utf-8', errors='replace', env=ENV
    )


def compile_and_run_mepa(source_path, stdin_data=None):
    res_comp = run_compiler(M5_COMPILER, source_path)
    if res_comp.returncode != 0:
        return False, f"Falha na compilacao:\n{res_comp.stderr or res_comp.stdout}"

    tmp = tempfile.NamedTemporaryFile('w', suffix='.mepa', delete=False, encoding='utf-8')
    try:
        tmp.write(res_comp.stdout)
        tmp.close()
        res_mepa = subprocess.run(
            [sys.executable, MEPA, '--progfile', tmp.name, '--silent'],
            input=stdin_data,
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='replace',
            env=ENV,
        )
    finally:
        if os.path.exists(tmp.name):
            os.remove(tmp.name)

    if res_mepa.returncode != 0:
        return False, f"Falha no MEPA:\n{res_mepa.stderr or res_mepa.stdout}"

    actual = [
        int(float(line.strip()))
        for line in res_mepa.stdout.strip().splitlines()
        if line.strip()
    ]
    return True, actual


def compile_inline_and_run(code_str, stdin_data=None):
    tmp = tempfile.NamedTemporaryFile('w', suffix='.uc', delete=False, encoding='utf-8')
    try:
        tmp.write(code_str)
        tmp.close()
        return compile_and_run_mepa(tmp.name, stdin_data=stdin_data)
    finally:
        if os.path.exists(tmp.name):
            os.remove(tmp.name)


def main():
    print("=" * 72)
    print("  SUITE DE TESTES AUTOMATIZADA — MODULO 5 (TRILHA A: EXTENSAO uC)")
    print("=" * 72)
    failures = 0

    # ------------------------------------------------------------------
    # PARTE 1: PROVA DE CONFORMIDADE — CORPUS ORIGINAL (15 VALIDOS + 7 ERROS)
    # ------------------------------------------------------------------
    print("\n--- PARTE 1A: CORPUS ORIGINAL — PROGRAMAS VALIDOS (15/15) ---")
    corpus_valid = [
        ('examples/expr.uc', None, None),
        ('examples/decl.uc', None, None),
        ('examples/precedencia.uc', None, None),
        ('examples/if.uc', None, None),
        ('examples/while.uc', None, [10, 9, 8, 7, 6, 5, 4, 3, 2, 1]),
        ('examples/break.uc', None, [1, 2, 3, 4, 5]),
        ('examples/dowhile.uc', None, [1, 2, 3, 4, 5]),
        ('examples/fib.uc', "10\n", [10, 55]),
        ('examples/atribuicao.uc', None, [42]),
        ('examples/blocos.uc', None, [2, 1]),
        ('examples/charlit.uc', None, [98]),
        ('examples/decl_multipla.uc', None, [6]),
        ('examples/leitura.uc', "21\n", [42]),
        ('examples/logica.uc', None, [1]),
        ('examples/relacionais.uc', None, [1]),
    ]
    ok_valid = 0
    for rel_path, inp, expected in corpus_valid:
        ok, res = compile_and_run_mepa(os.path.join(BASE_DIR, rel_path), inp)
        if not ok:
            print(f"  [FALHA] {rel_path}: {res}")
            failures += 1
        elif expected is not None and res != expected:
            print(f"  [FALHA] {rel_path}: esperado {expected}, obtido {res}")
            failures += 1
        else:
            print(f"  [OK] {rel_path}" + (f" -> {res}" if expected is not None else ""))
            ok_valid += 1
    print(f"Total corpus valido: {ok_valid}/{len(corpus_valid)}")

    print("\n--- PARTE 1B: CORPUS ORIGINAL — BATERIA OFICIAL DE ERROS (7/7) ---")
    corpus_errors = [
        ('examples/errors/break_outside_loop.uc', 'break fora'),
        ('examples/errors/comentario_nao_fechado.uc', 'comentário não fechado'),
        ('examples/errors/expoente_sem_digitos.uc', 'expoente sem dígitos'),
        ('examples/errors/redeclared_var.uc', 'redeclarada'),
        ('examples/errors/tokens_after_block.uc', 'token inesperado'),
        ('examples/errors/type_mismatch.uc', 'incompatíveis'),
        ('examples/errors/undeclared_var.uc', 'nao declarada'),
    ]
    ok_err = 0
    for rel_path, expected_sub in corpus_errors:
        res = run_compiler(M5_COMPILER, os.path.join(BASE_DIR, rel_path))
        combined = (res.stdout + res.stderr).lower()
        if res.returncode != 0 and expected_sub.lower() in combined:
            print(f"  [OK REJEITADO] {os.path.basename(rel_path)}")
            ok_err += 1
        else:
            print(f"  [FALHA] {rel_path}: rc={res.returncode}, saida={combined.strip()}")
            failures += 1
    print(f"Total erros originais rejeitados: {ok_err}/{len(corpus_errors)}")

    print("\n--- PARTE 1C: REGRESSAO DA CORRECAO DO IF-ELSE (SPRINT 1) ---")
    ifelse_code = """{
        int x;
        read(x);
        if (x == 0) x = 1;
        else x = 2;
        print(x);
    }"""
    ok_t, out_t = compile_inline_and_run(ifelse_code, "0\n")
    ok_f, out_f = compile_inline_and_run(ifelse_code, "5\n")
    if ok_t and out_t == [1] and ok_f and out_f == [2]:
        print("  [OK] if-else ramo verdadeiro (0 -> [1]) e ramo falso (5 -> [2])")
    else:
        print(f"  [FALHA] if-else: true=({ok_t}, {out_t}), false=({ok_f}, {out_f})")
        failures += 1

    # ------------------------------------------------------------------
    # PARTE 2: TESTES DA EXTENSAO (TRILHA A) NO MEPA 5.0
    # ------------------------------------------------------------------
    print("\n--- PARTE 2: EXTENSAO TRILHA A — EXECUCAO NO MEPA 5.0 (8/8) ---")
    m5_valid = [
        ('examples/m5/demo_principal.uc', None, [3, 37, 40, 25]),
        ('examples/m5/for_basico.uc', None, [55]),
        ('examples/m5/for_opcional.uc', None, [13]),
        ('examples/m5/atrib_composta.uc', None, [8]),
        ('examples/m5/continue_lacos.uc', None, [12, 8, 12]),
        ('examples/m5/for_escopo.uc', None, [1, 2, 3, 99]),
        ('examples/m5/fatorial_for.uc', "5\n", [5, 120]),
        ('examples/m5/fatorial_for.uc', "7\n", [7, 5040]),
    ]
    ok_m5 = 0
    for rel_path, inp, expected in m5_valid:
        ok, res = compile_and_run_mepa(os.path.join(BASE_DIR, rel_path), inp)
        label = f"{rel_path}" + (f" (entrada {inp.strip()})" if inp else "")
        if ok and res == expected:
            print(f"  [OK] {label} -> {res}")
            ok_m5 += 1
        else:
            print(f"  [FALHA] {label}: esperado {expected}, obtido {res}")
            failures += 1
    print(f"Total testes extensao aprovados: {ok_m5}/{len(m5_valid)}")

    # ------------------------------------------------------------------
    # PARTE 3: COBERTURA DE TODAS AS FASES (--all-phases)
    # ------------------------------------------------------------------
    print("\n--- PARTE 3: COBERTURA DAS 4 FASES + MEPA (--all-phases) ---")
    demo_path = os.path.join(BASE_DIR, 'examples', 'm5', 'demo_principal.uc')
    res_demo = run_compiler(M5_COMPILER, demo_path, ['--all-phases'])
    required_markers = [
        '[FASE 1', 'FOR', 'CONTINUE', 'PLUS_ASSIGN', 'MINUS_ASSIGN', 'TIMES_ASSIGN', 'DIV_ASSIGN',
        '[FASE 2', 'For(for#1) [EXTENSAO M5]', 'CompoundAssign', 'Continue(for) [EXTENSAO M5]',
        '[FASE 3', 'for#1', 'for#2', 'for#3',
        '[FASE 4', 'DSVF', 'DSVS', '[EVENTOS DE BACKPATCHING]', 'for continue -> passo',
        '[FASE 5', '\n3\n37\n40\n25',
    ]
    missing = [m for m in required_markers if m not in res_demo.stdout]
    if res_demo.returncode == 0 and not missing:
        print("  [OK] Todas as 5 secoes (Lexica, Sintatica, Semantica, MVP/Backpatch, MEPA) verificadas!")
    else:
        print(f"  [FALHA] Marcadores ausentes em --all-phases: {missing}")
        failures += 1

    # ------------------------------------------------------------------
    # PARTE 4: BATERIA DE ERROS DA EXTENSAO (4/4)
    # ------------------------------------------------------------------
    print("\n--- PARTE 4: ERROS SEMANTICOS DA EXTENSAO (4/4) ---")
    m5_errors = [
        ('examples/m5/errors/for_cond_nao_bool.uc', 'booleano'),
        ('examples/m5/errors/continue_fora_laco.uc', 'continue fora'),
        ('examples/m5/errors/compound_tipo_incompativel.uc', 'incompatíveis'),
        ('examples/m5/errors/for_var_fora_escopo.uc', 'nao declarada'),
    ]
    ok_m5_err = 0
    for rel_path, expected_sub in m5_errors:
        res = run_compiler(M5_COMPILER, os.path.join(BASE_DIR, rel_path))
        combined = (res.stdout + res.stderr).lower()
        if res.returncode != 0 and expected_sub.lower() in combined:
            first_line = (res.stderr or res.stdout).strip().splitlines()[0]
            print(f"  [OK REJEITADO] {os.path.basename(rel_path)} -> {first_line}")
            ok_m5_err += 1
        else:
            print(f"  [FALHA] {rel_path}: rc={res.returncode}, saida={combined.strip()}")
            failures += 1
    print(f"Total erros da extensao rejeitados: {ok_m5_err}/{len(m5_errors)}")

    # ------------------------------------------------------------------
    # PARTE 5: CONTRASTE "O ANTES" (LAB 3 REJEITA EXTENSAO)
    # ------------------------------------------------------------------
    print("\n--- PARTE 5: CONTRASTE 'O ANTES' (LAB 3 vs MODULO 5) ---")
    res_lab3 = run_compiler(LAB3_COMPILER, demo_path)
    if res_lab3.returncode != 0:
        first_err = (res_lab3.stderr or res_lab3.stdout).strip().splitlines()[0]
        print(f"  [OK] Lab 3 rejeita demo_principal.uc como esperado -> {first_err}")
    else:
        print("  [FALHA] Lab 3 aceitou inesperadamente codigo da extensao M5")
        failures += 1

    print("\n" + "=" * 72)
    if failures == 0:
        print("  TODOS OS TESTES DO MODULO 5 PASSARAM COM 100% DE SUCESSO!")
        print("=" * 72)
        sys.exit(0)
    else:
        print(f"  ATENCAO: {failures} FALHA(S) ENCONTRADA(S).")
        print("=" * 72)
        sys.exit(1)


if __name__ == '__main__':
    main()
