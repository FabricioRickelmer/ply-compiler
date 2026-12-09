# Relatório Técnico — Módulo 5: Projeto de Extensão do Compilador $\mu\text{C}$ (Trilha A)

**Disciplina:** ECOI2219 — Compiladores  
**Professor:** Prof. Walter Aoiama Nagai  
**Equipe:** Fabrício Rickelmer Souza Duarte | Esther de Faria | Luiza Alves de Oliveira Vieira | Thamara Luiza Bicalho Oliveira Silva  
**Data:** 9 de Dezembro de 2026  

---

## 1. Resumo do Projeto

Neste quinto e último módulo da disciplina, o compilador para a linguagem $\mu\text{C}$ desenvolvido em **Python** com a biblioteca **PLY (Python Lex-Yacc)** deixou de seguir um roteiro fixo e passou a ser conduzido pela equipe como um projeto de extensão completo. Conforme estabelecido pelo enunciado do Módulo 5:

> *"Você já tem um compilador que funciona. Este projeto não pede que você construa outro — pede que você decida para onde ele deve crescer e faça essa decisão acontecer. É a diferença entre seguir um roteiro e conduzir um projeto: a segunda habilidade é a que você vai usar profissionalmente."*

A equipe escolheu a **Trilha A — Estender a linguagem $\mu\text{C}$**, refatorando o compilador em uma arquitetura modular (`src/uc_m5/` + `src/m5_compiler.py`) e integrando novas construções imperativas **de ponta a ponta em todas as fases da compilação** (Análise Léxica, Análise Sintática, Análise Semântica e Geração de Código MVP com *Backpatching* para o interpretador oficial **MEPA 5.0**), preservando integralmente os compiladores anteriores do Módulo 4 e 100% de conformidade com o corpus original.

O projeto contemplou:
- **Sprint 1 (Conformidade, Fundação e Proposta de Trilha):** validação integral dos 15 programas válidos e dos 7 casos de erro do corpus original, auditoria que revelou e corrigiu um bug herdado no `if-else` do Lab 3, definição do contrato de escopo (mínimo e desejado) e desenho da arquitetura modular ([`docs/proposta_trilha_m5.md`](proposta_trilha_m5.md)).
- **Arquitetura Modular (`src/uc_m5/`):** separação limpa entre analisador léxico (`lexer.py`), árvore sintática (`ast_view.py`), tipos e ambientes encadeados (`types_env.py`), gerador de código com *backpatching* (`codegen.py`), analisador sintático/semântico (`parser.py`) e interface de linha de comando (`src/m5_compiler.py`).
- **Extensão 1 — Laço `for (init; cond; step) stmt`:** suporte a inicialização por atribuição ou declaração com escopo léxico próprio (`for (int i = 1; ...)` com `AMEM`/`DMEM`), cláusulas opcionais (`init`, `cond`, `step`), laços `for` aninhados, integração com `break` e geração em passagem única via *backpatching* de 4 rótulos.
- **Extensão 2 — Atribuições Compostas (`+=`, `-=`, `*=`, `/=`):** integradas em comandos e no cabeçalho do `for`, com checagem estrita de tipos numéricos e preservação da ordem correta na pilha MVP para operadores não-comutativos (`-=` e `/=`).
- **Extensão 3 — Comando `continue;` Unificado:** integrado aos três laços da linguagem (`for`, `while` e `do-while`), saltando para o ponto semântico exato de cada construção (`L_step` no `for`, `L_cond` no `while` e no `do-while`) e rejeitando `continue` fora de laço com erro semântico.
- **Inspeção Completa das 4 Fases + Execução no MEPA (`--all-phases`):** CLI capaz de exibir em tomada única os tokens (`--tokens`), a árvore sintática (`--ast`), a tabela de símbolos (`--symbols`), o código MVP e os eventos de *backpatching* (`--mepa`) e a saída real no MEPA 5.0 (`--run`).
- **Especificação Formal, Testes Automatizados e Roteiro de Vídeo:** documentação completa em [`docs/especificacao_extensao_m5.md`](especificacao_extensao_m5.md), suíte automatizada [`tests/test_suite_m5.py`](../tests/test_suite_m5.py) com 100% de aprovação e guia de gravação em [`docs/roteiro_video_m5.md`](roteiro_video_m5.md).

---

## 2. Decisões de Projeto

Para cada aspecto arquitetural relevante do Módulo 5, registramos as alternativas técnicas analisadas, a alternativa descartada com sua justificativa e a solução escolhida com suas vantagens.

### 2.1 Escolha da Trilha: Trilha A (Estender a Linguagem) vs. Trilhas B, C e D
* **Alternativas descartadas:**
  * *Trilha B (Chegar ao editor):* demandaria empacotamento específico de extensão em TypeScript/VS Code, deslocando o foco principal para APIs de editor em vez do núcleo do compilador.
  * *Trilha C (Mudar o alvo para LLVM):* exige `clang` instalado para gerar e validar executáveis nativos, ferramenta indisponível no ambiente local da equipe.
  * *Trilha D (Repensar a interface):* acarreta o risco descrito no roteiro de a interface crescer em detrimento do compilador.
* **Escolhida:** **Trilha A — Estender a linguagem $\mu\text{C}$** com um conjunto coeso e completo de construções (`for` com escopo próprio, atribuições compostas `+=`/`-=`/`*=`/`/=` e `continue`).
* **Vantagem:** aprofunda diretamente os conceitos centrais da disciplina (léxico, gramática LALR, escopos encadeados, verificação de tipos e *backpatching*) com validação 100% objetiva no interpretador oficial MEPA 5.0 e cobertura verificável em todas as fases.

### 2.2 Organização do Código: Arquivo Monolítico vs. Pacote Modular (`src/uc_m5/`)
* **Alternativa descartada:** continuar acrescentando regras diretamente dentro de um único script monolítico (como nos Labs 1 a 3, que já ultrapassavam 850 linhas).
  * *Motivo:* dificulta a manutenção, mistura responsabilidades de léxico, AST, tabela de símbolos e geração de código, e prejudica o critério de Organização (15% da nota: *"código modular, documentado e reprodutível"*).
* **Escolhida:** pacote Python modular `src/uc_m5/` (`lexer.py`, `ast_view.py`, `types_env.py`, `codegen.py`, `parser.py`) orquestrado pela CLI `src/m5_compiler.py`, mantendo os scripts do Módulo 4 (`lab1_tds.py`, `lab2_semantica.py`, `lab3_gerador.py`) preservados para rastreabilidade e demonstração do contraste *"O antes"*.
* **Vantagem:** separação clara de responsabilidades, reuso programático via `compile_uc()` retornando um objeto `CompilationResult` completo e fácil inspeção de cada fase da compilação.

```mermaid
flowchart LR
    SRC["Programa Fonte (.uc)"] --> LEX["src/uc_m5/lexer.py<br/>+ FOR, CONTINUE<br/>+ +=, -=, *=, /="]
    LEX -->|"Tokens"| PAR["src/uc_m5/parser.py<br/>LALR(1) + Semântica<br/>+ for, assign_expr, continue"]
    PAR <-->|"Escopos (block / for)<br/>e Síntese de Tipos"| ENV["src/uc_m5/types_env.py<br/>Env, Id, Type, max_type"]
    PAR -->|"Construção Simultânea"| AST["src/uc_m5/ast_view.py<br/>Árvore Sintática (AST)"]
    PAR -->|"emit / emit_marked<br/>backpatch (4 rótulos)"| CG["src/uc_m5/codegen.py<br/>Buffer CODE + MEPA 5.0"]
    CG -->|"Código MVP"| MEPA["mepa/mepa_pt.py<br/>Execução MEPA 5.0"]
    CLI["src/m5_compiler.py<br/>--tokens --ast --symbols --mepa --run --all-phases"] -. "Orquestra e Exibe" .-> PAR
```

### 2.3 Ordem de Execução do `step` no `for`: Recorte do Buffer `CODE` vs. Backpatching de 4 Rótulos
* **Alternativa descartada:** gravar os índices `[inicio_step, fim_step]` no buffer `CODE` e deslocar fisicamente as instruções do `step` para depois do corpo `stmt` ao finalizar a produção `stmt : for_head stmt`.
  * *Motivo:* em um compilador de passagem única com *backpatching*, deslocar fatias do vetor `CODE` altera o índice de todas as instruções subsequentes, invalidando posições já armazenadas nas listas de pendências (`exits`, `falses`, `continues`) de laços ou condicionais aninhados.
* **Escolhida:** **backpatching de 4 rótulos (`L_cond`, `L_step`, `L_body`, `L_end`)**:
  1. Emite `<for_init>`;
  2. `L_cond:` avalia `<for_cond>`, emite `DSVF L_end` (pendente em `exits`) e `DSVS L_body` (pendente em `body_jumps`, pulando o passo na entrada);
  3. `L_step:` emite `<for_step>` e `DSVS L_cond` (volta à condição);
  4. `L_body:` aplica `backpatch(body_jumps, L_body)`, emite o corpo `<stmt>` e ao final emite `DSVS L_step`;
  5. `L_end:` aplica `backpatch(exits, L_end)` e `backpatch(continues, L_step)`, emitindo `DMEM` se houve variável declarada no cabeçalho do `for`.
* **Vantagem:** mantém todos os índices do buffer `CODE` estritamente imutáveis em uma única passagem sintática e ainda fornece o rótulo `L_step` já conhecido para o comando `continue`.

```mermaid
flowchart TD
    INIT["for_init (AMEM + atribuição inicial)"] --> LCOND["L_cond: avalia for_cond"]
    LCOND -->|"DSVF (pendente em exits)"| LEND["L_end: DMEM (se usage > 0) / saída"]
    LCOND -->|"DSVS (pendente em body_jumps)"| LBODY["L_body: corpo stmt do laço"]
    LBODY -->|"fim do corpo: DSVS L_step"| LSTEP["L_step: executa for_step"]
    LBODY -. "continue: backpatch -> L_step" .-> LSTEP
    LBODY -. "break: backpatch -> L_end" .-> LEND
    LSTEP -->|"DSVS L_cond"| LCOND
```

### 2.4 Atribuições Compostas Não-Comutativas (`-=` e `/=`): Redução Direta vs. Regra Auxiliar `compound_lhs`
* **Alternativa descartada:** escrever diretamente `assign_expr : ID MINUS_ASSIGN bool` e emitir `CRVL`, `SUBT` e `ARMZ` na redução.
  * *Motivo:* quando a redução ocorre no PLY, o código da expressão à direita (`bool`) já foi emitido no topo da pilha da MVP. Empilhar `ID` depois colocaria `[rhs, x]` na pilha, computando `rhs - x` e `rhs / x` em vez de `x - rhs` e `x / rhs`.
* **Escolhida:** regra marcadora `compound_lhs : ID PLUS_ASSIGN | ID MINUS_ASSIGN | ID TIMES_ASSIGN | ID DIV_ASSIGN`, que valida a declaração de `ID` e emite `CRVL 0,offset` **antes** da avaliação de `bool`.
* **Vantagem:** garante a ordem exata `[x, rhs]` na pilha para todos os operadores compostos (incluindo os não-comutativos `-=` e `/=`) com **zero conflitos LALR**.

### 2.5 Declaração no Cabeçalho do `for`: Alocação na Redução vs. Regra Auxiliar `for_decl_lhs`
* **Alternativa descartada:** emitir `AMEM` e `ARMZ` juntos ao reduzir `for_init : type ID ASSIGN bool`.
  * *Motivo:* a instrução `AMEM` altera o registrador de topo de pilha `s` da MEPA. Se emitida após a avaliação de `bool`, desloca o topo da pilha para memória não inicializada, corrompendo o valor gravado por `ARMZ`.
* **Escolhida:** regra marcadora `for_decl_lhs : type ID ASSIGN`, que registra a variável no escopo próprio do `for` e emite `AMEM` **antes** de avaliar `bool`; na redução de `for_init : for_decl_lhs bool`, valida a compatibilidade de tipos e emite `ARMZ`.
* **Vantagem:** mantém a pilha 100% balanceada e isola o tempo de vida da variável de controle ao escopo do laço `for`.

### 2.6 Comando `continue` Unificado nos Três Laços (`for`, `while` e `do-while`)
* **Alternativa descartada:** implementar `continue` apenas no `for` ou fazê-lo saltar para o início do corpo no `do-while`.
  * *Motivo:* em `do-while`, saltar para o início do corpo pularia a verificação booleana `while (bool)`, criando laços infinitos quando a condição de parada já fosse atingida.
* **Escolhida:** lista unificada `continues` em `LOOPS[-1]` combinada com o marcador `do_cond_mark` antes da condição do `do-while`. Cada laço remenda `continues` para seu alvo semântico exato (`L_step` no `for`, `L_cond` no `while` e no `do-while`).
* **Vantagem:** comportamento 100% fiel à semântica da linguagem C em todas as estruturas de repetição.

### 2.7 Correção de Conformidade no `if-else` (Sprint 1)
* **Bug detectado na auditoria do Sprint 1:** em `src/lab3_gerador.py`, a função `p_if_else_head` chamava `emit_here(l1)` *antes* de `emit_marked("DSVS")`, produzindo `L1: DSVS L2`. Quando a condição do `if` era falsa, `DSVF L1` saltava para `L1: DSVS L2` e pulava o ramo `else`.
* **Correção aplicada em `src/uc_m5/parser.py`:** emitir `DSVS` (para pular o `else` ao fim do `then`) **antes** de chamar `emit_here(l1)` para a primeira instrução do `else`, garantindo a sequência correta `DSVS L2` $\to$ `L1: <else>` $\to$ `L2:`.

---

## 3. Evidências de Execução

Todas as etapas foram validadas com a suíte automatizada [`tests/test_suite_m5.py`](../tests/test_suite_m5.py), executada no terminal diretamente contra o interpretador oficial **MEPA 5.0**.

### 3.1 Bateria de Testes Automatizada

Comando executado:
```bash
python tests/test_suite_m5.py
```

#### Parte 1A: Prova de Conformidade — Corpus Original Válido (15/15)

| Programa Válido | Saída Esperada no MEPA | Saída Obtida no MEPA | Status |
|---|---|---|---|
| `examples/expr.uc` | `[]` | `[]` | ✅ Aprovado |
| `examples/decl.uc` | `[]` | `[]` | ✅ Aprovado |
| `examples/precedencia.uc` | `[]` | `[]` | ✅ Aprovado |
| `examples/if.uc` | `[]` | `[]` | ✅ Aprovado |
| `examples/while.uc` | `[10, 9, 8, 7, 6, 5, 4, 3, 2, 1]` | `[10, 9, 8, 7, 6, 5, 4, 3, 2, 1]` | ✅ Aprovado |
| `examples/break.uc` | `[1, 2, 3, 4, 5]` | `[1, 2, 3, 4, 5]` | ✅ Aprovado |
| `examples/dowhile.uc` | `[1, 2, 3, 4, 5]` | `[1, 2, 3, 4, 5]` | ✅ Aprovado |
| `examples/fib.uc` (entrada 10) | `[10, 55]` | `[10, 55]` | ✅ Aprovado |
| `examples/atribuicao.uc` | `[42]` | `[42]` | ✅ Aprovado |
| `examples/blocos.uc` | `[2, 1]` | `[2, 1]` | ✅ Aprovado |
| `examples/charlit.uc` | `[98]` | `[98]` | ✅ Aprovado |
| `examples/decl_multipla.uc` | `[6]` | `[6]` | ✅ Aprovado |
| `examples/leitura.uc` (entrada 21) | `[42]` | `[42]` | ✅ Aprovado |
| `examples/logica.uc` | `[1]` | `[1]` | ✅ Aprovado |
| `examples/relacionais.uc` | `[1]` | `[1]` | ✅ Aprovado |

#### Parte 1B: Prova de Conformidade — Bateria Oficial de Erros (7/7) e Regressão `if-else`

| Arquivo de Teste | Fase | Substring Esperada | Status |
|---|---|---|---|
| `examples/errors/break_outside_loop.uc` | Semântica | `break fora` | ✅ OK |
| `examples/errors/comentario_nao_fechado.uc` | Léxica | `comentário não fechado` | ✅ OK |
| `examples/errors/expoente_sem_digitos.uc` | Léxica | `expoente sem dígitos` | ✅ OK |
| `examples/errors/redeclared_var.uc` | Semântica | `redeclarada` | ✅ OK |
| `examples/errors/tokens_after_block.uc` | Sintática | `token inesperado` | ✅ OK |
| `examples/errors/type_mismatch.uc` | Semântica | `incompatíveis` | ✅ OK |
| `examples/errors/undeclared_var.uc` | Semântica | `nao declarada` | ✅ OK |
| **Regressão `if-else` (Sprint 1)** | Geração/MEPA | `x = 0 -> [1]` e `x = 5 -> [2]` | ✅ Aprovado |

#### Parte 2: Testes da Extensão Trilha A no MEPA 5.0 (8/8)

| Programa da Extensão | Construções Exercitadas | Saída Esperada | Saída Obtida | Status |
|---|---|---|---|---|
| `examples/m5/demo_principal.uc` | `for` com escopo, `for` aninhados, `+=`/`-=`/`*=`/`/=`, `continue`, `break`, `if-else` | `[3, 37, 40, 25]` | `[3, 37, 40, 25]` | ✅ Aprovado |
| `examples/m5/for_basico.uc` | `for (int i = 1; i <= 10; i += 1)` e `+=` | `[55]` | `[55]` | ✅ Aprovado |
| `examples/m5/for_opcional.uc` | `for (; ; )` com cláusulas vazias, `continue` e `break` | `[13]` | `[13]` | ✅ Aprovado |
| `examples/m5/atrib_composta.uc` | `+=`, `-=`, `*=`, `/=` (prova ordem não-comutativa) | `[8]` | `[8]` | ✅ Aprovado |
| `examples/m5/continue_lacos.uc` | `continue` em `for`, `while` e `do-while` | `[12, 8, 12]` | `[12, 8, 12]` | ✅ Aprovado |
| `examples/m5/for_escopo.uc` | Sombreamento e restauração de `i` fora do `for` | `[1, 2, 3, 99]` | `[1, 2, 3, 99]` | ✅ Aprovado |
| `examples/m5/fatorial_for.uc` (entrada `5`) | `read(n)`, `for`, `*=` | `[5, 120]` | `[5, 120]` | ✅ Aprovado |
| `examples/m5/fatorial_for.uc` (entrada `7`) | `read(n)`, `for`, `*=` | `[7, 5040]` | `[7, 5040]` | ✅ Aprovado |

#### Parte 3: Bateria de Erros Semânticos da Extensão (4/4)

| Arquivo de Erro | Substring Esperada | Saída Emitida pelo Compilador M5 | Status |
|---|---|---|---|
| `examples/m5/errors/for_cond_nao_bool.uc` | `booleano` | `linha 3: erro semântico: a expressão não tem valor booleano.` | ✅ OK |
| `examples/m5/errors/continue_fora_laco.uc` | `continue fora` | `linha 2: erro semântico: continue fora de um laço` | ✅ OK |
| `examples/m5/errors/compound_tipo_incompativel.uc` | `incompatíveis` | `linha 4: erro semântico: tipos bool e int são incompatíveis para '+='` | ✅ OK |
| `examples/m5/errors/for_var_fora_escopo.uc` | `nao declarada` | `linha 5: variável não declarada (nao declarada)` | ✅ OK |

#### Parte 4: Contraste "O Antes" (Módulo 4 vs. Módulo 5)

Ao submeter `examples/m5/demo_principal.uc` ao compilador do Módulo 4 (`python src/lab3_gerador.py examples/m5/demo_principal.uc`), a compilação falha imediatamente na linha 19 (`linha 19: erro de sintaxe: token inesperado '(' após o fim do programa`), comprovando que a nova sintaxe não era suportada antes da extensão.

Saída resumida da suíte no console:
```text
========================================================================
  SUITE DE TESTES AUTOMATIZADA — MODULO 5 (TRILHA A: EXTENSAO uC)
========================================================================
Total corpus valido: 15/15
Total erros originais rejeitados: 7/7
  [OK] if-else ramo verdadeiro (0 -> [1]) e ramo falso (5 -> [2])
Total testes extensao aprovados: 8/8
  [OK] Todas as 5 secoes (Lexica, Sintatica, Semantica, MVP/Backpatch, MEPA) verificadas!
Total erros da extensao rejeitados: 4/4
  [OK] Lab 3 rejeita demo_principal.uc como esperado -> linha 19: erro de sintaxe: token inesperado '(' após o fim do programa
========================================================================
  TODOS OS TESTES DO MODULO 5 PASSARAM COM 100% DE SUCESSO!
========================================================================
```

---

### 3.2 Demonstração Principal — Caso Não Trivial (`examples/m5/demo_principal.uc`)

Para atender integralmente à Seção 4 do Adendo (caso não trivial atravessando todas as fases na tela), elaboramos [`examples/m5/demo_principal.uc`](../examples/m5/demo_principal.uc):

```c
{
    int soma;
    int pares;
    int bonus;
    soma = 0;
    pares = 0;
    bonus = 100;

    for (int i = 1; i <= 10; i += 1) {
        if (i == 3) continue;
        if (i == 8) break;

        if ((i / 2) * 2 == i) {
            pares += 1;
            soma += i * 2;
        } else {
            soma += i;
        }
    }

    bonus -= 20;
    bonus /= 4;
    bonus *= 2;

    int matriz;
    matriz = 0;
    for (int a = 1; a <= 3; a += 1) {
        for (int b = 1; b <= a; b += 1) {
            matriz += a * b;
        }
    }

    print(pares);
    print(soma);
    print(bonus);
    print(matriz);
}
```

Executando `python src/m5_compiler.py examples/m5/demo_principal.uc --all-phases`:
- **Fase 1 (Análise Léxica):** destaca `FOR`, `CONTINUE`, `PLUS_ASSIGN`, `MINUS_ASSIGN`, `TIMES_ASSIGN` e `DIV_ASSIGN` como `[EXTENSAO M5]`.
- **Fase 2 (Análise Sintática):** exibe a AST completa contendo `For(for#1)`, `ForDeclInit`, `Continue(for)`, `IfElse`, `CompoundAssign` e os laços aninhados `For(for#2)` e `For(for#3)`.
- **Fase 3 (Análise Semântica — Tabela de Símbolos):**
  ```text
  NOME        TIPO     LARGURA  OFFSET  ESCOPO     LINHA
  --------------------------------------------------------
  soma        int      4        0       block#1    12
  pares       int      4        4       block#1    13
  bonus       int      4        8       block#1    14
  i           int      4        12      for#1      19
  matriz      int      4        16      block#1    35
  a           int      4        20      for#2      37
  b           int      4        24      for#3      38
  ```
- **Fase 4 (Geração de Código MVP e Eventos de Backpatching):**
  ```text
  backpatch([CODE[17]] -> L3)             ; for condicao verdadeira -> inicio do corpo
  backpatch([CODE[40]] -> L6)             ; if-else falso -> inicio do else
  backpatch([CODE[51]] -> L7)             ; if-else fim do then -> apos else
  backpatch([CODE[16], CODE[32]] -> L8)   ; for saida (DSVF + breaks)
  backpatch([CODE[27]] -> L2)             ; for continue -> passo
  ```
- **Fase 5 (Execução no MEPA 5.0):** imprime exatamente **`3`**, **`37`**, **`40`** e **`25`**.

---

## 4. Especificação Formal da Extensão (Contrato de Aceitação — Trilha A)

### 4.1 Novos Tokens (Léxico)
- Palavras reservadas: `for` (`FOR`), `continue` (`CONTINUE`).
- Operadores compostos (priorizados sobre os simples via *maximal munch*): `+=` (`PLUS_ASSIGN`), `-=` (`MINUS_ASSIGN`), `*=` (`TIMES_ASSIGN`), `/=` (`DIV_ASSIGN`).

### 4.2 Gramática BNF / LALR(1)
```bnf
stmt         ::= assign_expr ';' | for_head stmt | CONTINUE ';'
               | DO do_start stmt WHILE do_cond_mark '(' bool ')' ';' | ...
assign_expr  ::= ID ASSIGN bool | compound_lhs bool
compound_lhs ::= ID PLUS_ASSIGN | ID MINUS_ASSIGN | ID TIMES_ASSIGN | ID DIV_ASSIGN
for_head     ::= for_scope '(' for_init ';' for_cond_mark for_cond ';' for_step_mark for_step ')'
for_scope    ::= FOR
for_decl_lhs ::= type ID ASSIGN
for_init     ::= for_decl_lhs bool | assign_expr | ε
for_cond     ::= bool | ε
for_step     ::= assign_expr | ε
```
A tabela LALR gerada pelo PLY apresenta exatamente **1 conflito shift/reduce** (o *dangling-else* clássico herdado do $\mu\text{C}$ original), introduzindo **zero conflitos novos**.

### 4.3 Verificação do Contrato de Aceitação ("O que conta como pronto")
- [x] **Corpus original continua passando:** 15/15 programas válidos + 7/7 erros oficiais + regressão `if-else`.
- [x] **Construção nova aceita e executa no MEPA com resultado correto:** 8/8 programas da extensão aprovados no MEPA 5.0 e 4/4 erros semânticos da extensão rejeitados.
- [x] **Cobertura integral das 4 fases:** léxica, sintática (AST), semântica (escopos e tipos) e geração de código MVP (*backpatching*) documentadas e demonstráveis via `--all-phases`.
- [x] **Especificação formal documentada:** registrada neste relatório e detalhada em [`docs/especificacao_extensao_m5.md`](especificacao_extensao_m5.md) e [`docs/proposta_trilha_m5.md`](proposta_trilha_m5.md).

---

## 5. Dívida Técnica e Evoluções Futuras

1. **Desalocação em blocos internos com salto abrupto (`break` / `continue`):** quando um comando `break;` ou `continue;` ocorre dentro de um bloco aninhado `{ int aux; ... break; }` interno a um laço, o desvio direto para `L_end` ou `L_step` contorna o `DMEM` daquele bloco interno (comportamento herdado do compilador do Módulo 4). Em um próximo sprint, a solução seria acumular o `usage` dos blocos abertos desde a entrada do laço atual e emitir `DMEM` compensatório antes do `DSVS`.
2. **Próximo passo de evolução na Trilha A:** avançar para o segundo grupo da Trilha A (extensões que alteram o alvo), implementando procedimentos e funções com passagem de parâmetros utilizando as instruções nativas da MEPA 5.0 (`ENPR`, `CHPR`, `RTPR`, `CHPP`, `ENRT`).

---

## 6. Dificuldades Encontradas e Soluções

1. **Bug silencioso no `if-else` herdado do Lab 3:**  
   Durante a auditoria de conformidade do Sprint 1, verificamos que `examples/if.uc` não possuía `print`, o que mascarava o fato de `L1:` estar sendo anexado sobre `DSVS L2`, impedindo a execução do ramo `else`.  
   *Solução:* invertemos a ordem em `p_if_else_head` para emitir `DSVS` antes de `emit_here(l1)` e adicionamos teste de regressão para ambos os ramos em `tests/test_suite_m5.py`.

2. **Inversão de operandos em `-=` e `/=` na máquina de pilha:**  
   Na primeira modelagem de atribuição composta, a expressão à direita era empilhada antes da variável à esquerda, invertendo operações não-comutativas (`10 -= 3` resultava em `-7`).  
   *Solução:* criamos o marcador `compound_lhs` para emitir `CRVL 0,offset` antes da avaliação da expressão à direita, preservando `[x, rhs]` na pilha.

3. **Alocação de memória (`AMEM`) na inicialização do `for (int i = ...)`:**  
   Emitir `AMEM` após avaliar a expressão inicializadora deslocava o topo da pilha `s` da MEPA antes do `ARMZ`, corrompendo o valor inicial.  
   *Solução:* introduzimos `for_decl_lhs : type ID ASSIGN` para alocar a variável com `AMEM` antes da avaliação da expressão inicializadora.

4. **Semântica do `continue;` no laço `do-while`:**  
   Fazer `continue` saltar para `body_label` em um `do-while` pulava o teste booleano final.  
   *Solução:* adicionamos o marcador `do_cond_mark` imediatamente antes da cláusula `while (bool)` e remendamos `continues` para `L_cond`.

---

## 7. Declaração de Uso de Inteligência Artificial (Nível 3 — Escala AIAS)

Em conformidade com a Seção 7 do Módulo 5 e a Seção 10 do Adendo (**Nível 3 — Colaboração com IA**), declaramos que utilizamos ferramentas de IA como apoio de engenharia de software na modularização do pacote `src/uc_m5/`, na estruturação da CLI de visualização das fases (`src/m5_compiler.py`), na elaboração da suíte automatizada (`tests/test_suite_m5.py`) e na organização desta documentação técnica e do roteiro do vídeo. Todas as decisões conceituais — *backpatching* de 4 rótulos, preservação de pilha em `-=`/`/=`, escopos isolados do `for`, semântica de `continue` e correção do `if-else` — foram auditadas criticamente pela equipe por inspeção do código MEPA e validadas no interpretador oficial MEPA 5.0.

> **Nota sobre os relatos reflexivos individuais:** Em estrito cumprimento à Seção 7 do Módulo 5 (*"Não permitido: usar IA para redigir o relato reflexivo"*), o relato reflexivo individual de 1 página de cada integrante é redigido de forma autônoma, sem uso de IA, e entregue em arquivo separado no SIGAA.

*Declaração individual de contribuição da equipe:*

**Fabrício Rickelmer Souza Duarte:**  
> "Conduzi o desenho da arquitetura modular do pacote [`src/uc_m5/`](../src/uc_m5/) e o projeto do esquema de *backpatching* de 4 rótulos para o laço `for` em passagem única, bem como a definição da proposta de trilha e das decisões de projeto. Utilizei IA em Nível 3 como apoio para refatoração e organização dos módulos, validando cada rótulo e desvio emitido diretamente na saída MEPA."

**Esther de Faria:**  
> "Atuei na extensão do analisador léxico em [`src/uc_m5/lexer.py`](../src/uc_m5/lexer.py) com os novos tokens (`FOR`, `CONTINUE`, `+=`, `-=`, `*=`, `/=`), na gramática LALR(1) livre de novos conflitos em [`src/uc_m5/parser.py`](../src/uc_m5/parser.py) e na implementação do visualizador de árvore sintática [`src/uc_m5/ast_view.py`](../src/uc_m5/ast_view.py). Utilizei IA em Nível 3 como suporte na formatação da AST e revisão da gramática BNF, conferindo empiricamente a ausência de conflitos no PLY."

**Luiza Alves de Oliveira Vieira:**  
> "Fui responsável pela auditoria de conformidade do Sprint 1 — identificando e corrigindo o bug do `if-else` herdado do Lab 3 —, pela implementação da CLI de inspeção de fases [`src/m5_compiler.py`](../src/m5_compiler.py), pela elaboração do caso integrador não trivial [`examples/m5/demo_principal.uc`](../examples/m5/demo_principal.uc) e pela suíte automatizada [`tests/test_suite_m5.py`](../tests/test_suite_m5.py). Utilizei IA em Nível 3 como apoio na automação dos testes e organização da documentação, verificando todos os resultados no interpretador MEPA 5.0."

**Thamara Luiza Bicalho Oliveira Silva:**  
> "Atuei na especificação e verificação semântica da extensão — escopo isolado do `for`, guarda booleana, validação de tipos numéricos nas atribuições compostas (`compound_lhs`) e semântica unificada do `continue` nos três laços — além da construção da bateria de erros em [`examples/m5/errors/`](../examples/m5/errors/). Utilizei IA em Nível 3 como apoio na revisão das regras semânticas e na redação da especificação formal, validando cada caso de erro e execução no MEPA."
