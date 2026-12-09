# Compilador µC — Módulos 4 e 5 (PLY + MEPA 5.0)

Projeto da disciplina **ECOI2219 — Compiladores** (UNIFEI - Campus Itabira, Prof. Walter Aoiama Nagai).  
Compilador completo para a linguagem $\mu\text{C}$ em Python utilizando **PLY (Python Lex-Yacc)** e geração de código para a máquina virtual à pilha **MEPA 5.0**, evoluído no **Módulo 5 (Trilha A — Estender a linguagem)** com suporte integral a:
- Laço `for (init; cond; step) stmt` com escopo léxico próprio e *backpatching* de 4 rótulos;
- Atribuições compostas (`+=`, `-=`, `*=`, `/=`) com preservação da ordem de operandos na pilha MVP;
- Comando `continue;` unificado para `for`, `while` e `do-while`;
- Modo de inspeção de todas as fases (`--tokens`, `--ast`, `--symbols`, `--mepa`, `--run`, `--all-phases`).

---

## Estrutura do Projeto

```text
ply-compiler/
├── .gitignore
├── README.md                          # Instruções reproduzíveis de instalação e uso
├── src/
│   ├── uc_m5/                         # Módulo 5 (Trilha A): pacote modular do compilador estendido
│   │   ├── __init__.py
│   │   ├── lexer.py                   # Fase 1: Analisador léxico (+ FOR, CONTINUE, +=/-=/*=//=)
│   │   ├── ast_view.py                # Fase 2: Estrutura e formatador de Árvore Sintática (AST)
│   │   ├── types_env.py               # Fase 3: Sistema de tipos e tabela de símbolos encadeada
│   │   ├── codegen.py                 # Fase 4: Buffer CODE e gerador MVP com backpatching
│   │   └── parser.py                  # Parser LALR(1), análise semântica e geração de código
│   ├── m5_compiler.py                 # CLI principal do Módulo 5 (compila, inspeciona fases e executa)
│   ├── lab1_tds.py                    # Módulo 4 — Lab 1: Tradução Dirigida por Sintaxe (TDS)
│   ├── lab2_semantica.py              # Módulo 4 — Lab 2: Análise Semântica e Síntese de Tipos
│   └── lab3_gerador.py                # Módulo 4 — Lab 3: Geração de Código com Backpatching
├── tests/
│   ├── test_suite_m5.py               # Suíte completa do Módulo 5 (corpus original + Trilha A + erros)
│   ├── test_suite_lab3.py             # Suíte do Lab 3
│   ├── test_suite_lab2.py             # Suíte do Lab 2
│   ├── test_errors.py                 # Bateria oficial de 7 erros (Lab 2)
│   └── test_suite.py                  # Suíte do Lab 1
├── mepa/
│   └── mepa_pt.py                     # Interpretador oficial MEPA 5.0
├── tools/
│   ├── uc-compilador.jar              # Compilador de referência em Java (UNIFEI)
│   └── RefCompiler.java               # Wrapper CLI para comparação com a referência
├── examples/
│   ├── *.uc                           # 15 programas válidos do corpus original
│   ├── errors/                        # 7 casos de erro oficiais do corpus original
│   └── m5/                            # Exemplos da Trilha A (inclui demo_principal.uc e errors/)
└── docs/
    ├── proposta_trilha_m5.md          # Módulo 5 — Proposta de trilha, escopo, arquitetura e conformidade
    ├── especificacao_extensao_m5.md   # Módulo 5 — Especificação formal (gramática, semântica, backpatch)
    ├── relato_modulo5.md              # Módulo 5 — Relatório técnico consolidado da Trilha A
    ├── roteiro_video_m5.md            # Módulo 5 — Roteiro de gravação e checklist do Adendo
    ├── relato_lab2.md                 # Módulo 4 — Relato técnico do Lab 2
    ├── relato_lab3.md                 # Módulo 4 — Relato técnico do Lab 3
    └── trabalho-ply-relato.md         # Módulo 4 — Relato técnico do Lab 1
```

---

## Instalação Reproduzível (Passo a Passo)

### 1. Requisitos
- **Python 3.10 ou superior**
- Biblioteca **`ply`** (`pip install ply`)
- *(Opcional)* Java JRE/JDK apenas se desejar comparar com `tools/uc-compilador.jar`

### 2. Preparar ambiente
```bash
git clone https://github.com/FabricioRickelmer/ply-compiler.git
cd ply-compiler
python -m venv .venv
# Windows (PowerShell):
.\.venv\Scripts\Activate.ps1
# Linux/macOS:
# source .venv/bin/activate
pip install ply
```

---

## Como Executar o Módulo 5 (Trilha A)

### 1. Demonstração Completa (Todas as Fases + Execução no MEPA 5.0)
Compila o caso não trivial `examples/m5/demo_principal.uc` exibindo **Tokens (Fase 1)**, **AST (Fase 2)**, **Tabela de Símbolos (Fase 3)**, **Código MVP + Eventos de Backpatching (Fase 4)** e **Saída no MEPA 5.0 (Fase 5)**:
```bash
python src/m5_compiler.py examples/m5/demo_principal.uc --all-phases
```
Saída esperada no MEPA 5.0:
```text
3
37
40
25
```

### 2. Inspecionar Fases Individuais ou Executar com Entrada (`read`)
```bash
# Somente código MEPA 5.0 (compatível com redirecionamento > saida.mepa)
python src/m5_compiler.py examples/m5/for_basico.uc

# Fases específicas
python src/m5_compiler.py examples/m5/demo_principal.uc --tokens
python src/m5_compiler.py examples/m5/demo_principal.uc --ast
python src/m5_compiler.py examples/m5/demo_principal.uc --symbols
python src/m5_compiler.py examples/m5/demo_principal.uc --mepa

# Compilar e executar direto no MEPA fornecendo entrada para read()
python src/m5_compiler.py examples/m5/fatorial_for.uc --run --input "5"
# Saída esperada: 5 e 120
```

### 3. Executar a Suíte Automatizada Completa do Módulo 5
Valida automaticamente:
- **15/15** programas válidos do corpus original no MEPA 5.0;
- **7/7** erros oficiais do corpus original;
- Regressão da correção do `if-else`;
- **8/8** programas novos da Trilha A executados no MEPA 5.0;
- Cobertura das 4 fases + MEPA via `--all-phases`;
- **4/4** novos casos de erro semântico da extensão;
- Contraste com o Lab 3 ("O antes").

```bash
python tests/test_suite_m5.py
```

### 4. Contraste "O Antes" (Módulo 4 rejeita a nova sintaxe)
```bash
python src/lab3_gerador.py examples/m5/demo_principal.uc
# Erro esperado: linha 19: erro de sintaxe: token inesperado '(' ...
```

---

## Execução dos Laboratórios Anteriores (Módulo 4)
- **Lab 1:** `python tests/test_suite.py`
- **Lab 2:** `python tests/test_suite_lab2.py` e `python tests/test_errors.py`
- **Lab 3:** `python tests/test_suite_lab3.py`
- **Compilador de Referência Java:** `java -cp "tools;tools/uc-compilador.jar" RefCompiler examples/fib.uc`
