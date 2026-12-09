# Especificação Técnica e Relatório — Módulo 5 (Trilha A: Extensão da Linguagem $\mu\text{C}$)

**Disciplina:** ECOI2219 — Compiladores  
**Professor:** Prof. Walter Aoiama Nagai  
**Equipe:** Fabrício Rickelmer Souza Duarte | Esther de Faria | Luiza Alves de Oliveira Vieira | Thamara Luiza Bicalho Oliveira Silva  
**Data:** 8 de Dezembro de 2026  

---

## 1. Visão Geral da Extensão

Na **Trilha A (Estender a linguagem)** do Módulo 5, o compilador $\mu\text{C}$ construído no Módulo 4 foi refatorado em uma arquitetura modular (`src/uc_m5/` + `src/m5_compiler.py`) e estendido **em todas as fases da compilação** (Análise Léxica, Análise Sintática, Análise Semântica e Geração de Código MVP com *Backpatching*) com três construções integradas e coesas:

1. **Laço `for (init; cond; step) stmt`** com escopo léxico próprio para declarações no cabeçalho (`for (int i = 0; ...)`), cláusulas opcionais (`init`, `cond`, `step`), suporte a aninhamento e geração em passagem única via *backpatching* de 4 rótulos.
2. **Atribuições compostas (`+=`, `-=`, `*=`, `/=`)**, válidas tanto como comandos autônomos quanto nas cláusulas de inicialização/passo do `for`, garantindo a ordem exata de operandos na pilha MVP para operadores não-comutativos (`-=` e `/=`).
3. **Comando `continue;`** integrado de forma uniforme aos três laços da linguagem (`for`, `while` e `do-while`), direcionando a execução ao ponto semântico correto de cada estrutura.

Além das extensões, o compilador recebeu um modo completo de visualização de fases (`--tokens`, `--ast`, `--symbols`, `--mepa`, `--run`, `--all-phases`) para evidenciar de forma objetiva a travessia da mesma entrada por toda a *pipeline* de compilação.

---

## 2. Especificação Formal da Extensão

### 2.1 Fase 1 — Análise Léxica (`src/uc_m5/lexer.py`)

Novos tokens acrescentados ao vocabulário do $\mu\text{C}$:

| Token | Lexema | Expressão Regular | Categoria |
|---|---|---|---|
| `FOR` | `for` | palavra reservada em `reserved` | Controle de fluxo |
| `CONTINUE` | `continue` | palavra reservada em `reserved` | Controle de laço |
| `PLUS_ASSIGN` | `+=` | `r'\+='` | Atribuição composta |
| `MINUS_ASSIGN` | `-=` | `r'-='` | Atribuição composta |
| `TIMES_ASSIGN` | `*=` | `r'\*='` | Atribuição composta |
| `DIV_ASSIGN` | `/=` | `r'/='` | Atribuição composta |

Pela regra de *maximal munch* do PLY, todos os operadores compostos de 2 caracteres têm prioridade automática sobre os operadores simples (`+`, `-`, `*`, `/`, `=`).

### 2.2 Fase 2 — Gramática BNF / LALR(1) (`src/uc_m5/parser.py`)

Novas produções integradas à gramática do $\mu\text{C}$:

```bnf
stmt         ::= assign_expr ';'
               | for_head stmt
               | CONTINUE ';'
               | DO do_start stmt WHILE do_cond_mark '(' bool ')' ';'
               | ... (demais comandos do corpus original)

assign_expr  ::= ID ASSIGN bool
               | compound_lhs bool

compound_lhs ::= ID PLUS_ASSIGN
               | ID MINUS_ASSIGN
               | ID TIMES_ASSIGN
               | ID DIV_ASSIGN

for_head     ::= for_scope '(' for_init ';' for_cond_mark for_cond ';' for_step_mark for_step ')'

for_scope    ::= FOR

for_decl_lhs ::= type ID ASSIGN

for_init     ::= for_decl_lhs bool
               | assign_expr
               | ε

for_cond     ::= bool
               | ε

for_step     ::= assign_expr
               | ε
```

**Verificação LALR(1):** A geração das tabelas LALR via PLY (`parsetab_m5.py`) reporta exatamente **1 conflito shift/reduce** em toda a gramática — o conflito clássico de *dangling-else* já presente no corpus original. As extensões introduzem **zero conflitos novos**.

### 2.3 Fase 3 — Regras Semânticas e Escopos (`src/uc_m5/types_env.py` e `parser.py`)

1. **Escopo isolado do `for`:** Ao reconhecer `FOR`, a regra `for_scope` empilha um novo ambiente `Env(prev=TOP, scope_name="for#k")` sobre `BLOCK_STACK`. Qualquer variável declarada no `for_init` (`for (int i = 0; ...)`) pertence exclusivamente a esse escopo, podendo sombrear variáveis externas sem sobrescrevê-las e tornando-se inacessível após o término do laço (`for_var_fora_escopo.uc` $\to$ erro semântico `variável não declarada`). Ao encerrar `stmt : for_head stmt`, o compilador emite `DMEM <usage>` caso `usage > 0` e restaura `TOP = ctx['prev_top']`.
2. **Guarda booleana do `for`:** Quando `for_cond` está presente, seu tipo sintetizado deve ser estritamente `Type.Bool`; caso contrário, a compilação falha com `linha X: erro semântico: a expressão não tem valor booleano.` (`for_cond_nao_bool.uc`). Quando omitida (`for (i = 0; ; i += 1)`), assume-se guarda verdadeira incondicional.
3. **Verificação de tipos nas atribuições compostas (`+=`, `-=`, `*=`, `/=`):** Tanto a variável à esquerda (`ID`) quanto a expressão à direita (`bool`) devem possuir tipos numéricos (`is_numeric == True`: `int`, `float` ou `char`). Tentativas como `bool b; b += 1;` são rejeitadas com `linha X: erro semântico: tipos bool e int são incompatíveis para '+='` (`compound_tipo_incompativel.uc`). Variáveis não declaradas à esquerda são rejeitadas com `variável não declarada`.
4. **Validação contextual de `continue;`:** Assim como `break;`, o comando `continue;` exige que a pilha unificada de laços `LOOPS` esteja não vazia; caso contrário, emite `linha X: erro semântico: continue fora de um laço` (`continue_fora_laco.uc`).

### 2.4 Fase 4 — Geração de Código MVP e Backpatching (`src/uc_m5/codegen.py`)

#### A) Backpatching de 4 rótulos no laço `for`

Como o parser LALR lê `for_step` **antes** do corpo `stmt`, mas na máquina MEPA o passo precisa executar **depois** do corpo, o gerador emite o esquema de 4 rótulos (`L_cond`, `L_step`, `L_body`, `L_end`) em passagem única, sem deslocar fatias do buffer `CODE`:

```text
    <for_init>                     ; ex.: AMEM 4 + CRCT 1 + ARMZ 0,12
L_cond:
    <for_cond>                     ; avalia expressão booleana
    DSVF L_end                     ; [pendente -> exits] sai se falso
    DSVS L_body                    ; [pendente -> body_jumps] pula o step na entrada
L_step:
    <for_step>                     ; ex.: CRVL 0,12; CRCT 1; SOMA; ARMZ 0,12
    DSVS L_cond                    ; retorna à condição após o passo
L_body:                            ; backpatch(body_jumps, L_body)
    <stmt>                         ; break -> exits; continue -> continues
    DSVS L_step                    ; ao fim do corpo, salta para o passo
L_end:                             ; backpatch(exits, L_end); backpatch(continues, L_step)
    [DMEM <usage>]                 ; desaloca variável declarada no cabeçalho do for
```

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

#### B) Preservação da ordem de pilha em atribuições compostas (`-=`, `/=`)
Para `x -= expr;` (ou `x /= expr;`), a regra auxiliar `compound_lhs : ID MINUS_ASSIGN` emite `CRVL 0,offset(x)` **antes** de o parser analisar `expr`. Desse modo, ao reduzir `assign_expr : compound_lhs bool`, a pilha contém `[valor_atual_de_x, valor_de_expr]`, permitindo emitir diretamente `SUBT` (ou `DIVI`) seguido de `ARMZ 0,offset(x)` — computando exatamente `x - expr` e `x / expr`.

#### C) Semântica unificada de `continue;` nos três laços
- Em **`for`**: `backpatch(loop['continues'], loop['step_label'])` $\to$ executa o passo `step` antes de reavaliar `cond`, evitando laço infinito.
- Em **`while`**: `backpatch(loop['continues'], loop['cond_label'])` $\to$ retorna ao início da condição.
- Em **`do-while`**: a regra marcadora `do_cond_mark` posiciona `L_cond` imediatamente antes da expressão `while (bool)`, e `backpatch(loop['continues'], loop['cond_label'])` garante que `continue;` avalie a condição de saída antes de repetir o corpo.

---

## 3. Decisões de Projeto e Alternativas Descartadas

### 3.1 Ordem de Execução do `step` no `for`: Backpatching de 4 Rótulos vs. Recorte do Buffer `CODE`
* **Alternativa descartada:** guardar o intervalo `[inicio_step, fim_step]` do buffer `CODE` e mover fisicamente essas instruções para depois do corpo `stmt` ao reduzir `p_stmt_for`.
* **Motivo do descarte:** mover fatias do vetor `CODE` desloca os índices de todas as instruções subsequentes, invalidando índices já armazenados nas listas de pendências (`exits`, `falses`, `continues`) de laços ou condicionais aninhados.
* **Escolhida:** *backpatching* com 4 rótulos (`L_cond`, `L_step`, `L_body`, `L_end`). Mantém os índices de `CODE` estritamente imutáveis em passagem única e ainda oferece gratuitamente `L_step` já conhecido para o comando `continue`.

### 3.2 Operadores Compostos Não-Comutativos: Regra Auxiliar `compound_lhs` vs. Redução Direta
* **Alternativa descartada:** escrever diretamente `assign_expr : ID MINUS_ASSIGN bool` e emitir `CRVL` + `SUBT` na redução.
* **Motivo do descarte:** na redução, o código de `bool` já foi emitido no topo da pilha; empilhar `ID` depois inverteria a subtração (`rhs - x`) e a divisão (`rhs / x`).
* **Escolhida:** marcador `compound_lhs`, que empilha `CRVL 0,offset` antes da avaliação de `bool`, preservando a ordem exata na pilha sem introduzir conflitos LALR.

### 3.3 Declaração no Cabeçalho do `for`: Regra Auxiliar `for_decl_lhs` vs. Alocação na Redução
* **Alternativa descartada:** emitir `AMEM` e `ARMZ` juntos ao reduzir `type ID ASSIGN bool`.
* **Motivo do descarte:** `AMEM` modifica o ponteiro de pilha `s` da MEPA; se emitido após avaliar `bool`, desloca o topo da pilha para memória não inicializada, corrompendo o `ARMZ`.
* **Escolhida:** `for_decl_lhs : type ID ASSIGN`, que emite `AMEM` antes de avaliar `bool` e `ARMZ` após a avaliação.

### 3.4 Correção de Conformidade no `if-else` (Sprint 1)
* **Bug detectado no Lab 3:** na implementação anterior (`src/lab3_gerador.py`), `p_if_else_head` chamava `emit_here(l1)` *antes* de `emit_marked("DSVS")`, gerando `L1: DSVS L2`. Quando a condição era falsa, `DSVF L1` saltava sobre `DSVS L2` e pulava o ramo `else`.
* **Correção aplicada em `src/uc_m5/parser.py`:** emitir `DSVS` (pular `else`) **antes** de registrar `emit_here(l1)` na primeira instrução do ramo `else`, acompanhado de teste de regressão automatizado (`0 -> [1]` e `5 -> [2]`).

### 3.5 Dívida Técnica Reconhecida
- Se um `break;` ou `continue;` ocorrer dentro de um bloco aninhado `{ int temp; ... break; }` interno a um laço, o desvio direto para `L_end` ou `L_step` pula o `DMEM` daquele bloco interno (comportamento herdado do compilador do Módulo 4). Uma evolução futura poderia rastrear o somatório de `usage` dos blocos abertos desde a entrada do laço atual e emitir `DMEM` compensatório antes do `DSVS`.

---

## 4. Evidências de Execução e Testes Automatizados

Comando reproduzível para validar integralmente o projeto:
```bash
python tests/test_suite_m5.py
```

Resumo dos resultados obtidos (100% de aprovação):

| Bateria de Testes | Quantidade | Resultado |
|---|---|---|
| Corpus Original — Programas Válidos no MEPA 5.0 | 15/15 | ✅ Aprovado |
| Corpus Original — Bateria Oficial de Erros | 7/7 | ✅ Rejeitado corretamente |
| Regressão `if-else` (ramo verdadeiro e ramo falso) | 2/2 | ✅ Aprovado |
| Extensão Trilha A — Execução no MEPA 5.0 (`examples/m5/*.uc`) | 8/8 | ✅ Aprovado |
| Cobertura das 4 fases + MEPA (`--all-phases` em `demo_principal.uc`) | 5/5 seções | ✅ Verificado |
| Bateria de Erros da Extensão (`examples/m5/errors/*.uc`) | 4/4 | ✅ Rejeitado corretamente |
| Contraste "O Antes" (Lab 3 rejeita `demo_principal.uc`) | 1/1 | ✅ Confirmado |

### Evidência do Caso Não Trivial (`examples/m5/demo_principal.uc`)

Executado via `python src/m5_compiler.py examples/m5/demo_principal.uc --all-phases`:
- **Fase 1 (Léxica):** destaca `FOR`, `CONTINUE`, `PLUS_ASSIGN`, `MINUS_ASSIGN`, `TIMES_ASSIGN` e `DIV_ASSIGN` como `[EXTENSAO M5]`.
- **Fase 2 (Sintática):** exibe a AST hierárquica contendo `For(for#1)`, `ForDeclInit`, `Continue(for)`, `IfElse`, `CompoundAssign` e os laços aninhados `For(for#2)` e `For(for#3)`.
- **Fase 3 (Semântica):** registra os 7 símbolos (`soma@0`, `pares@4`, `bonus@8`, `i@12 [for#1]`, `matriz@16`, `a@20 [for#2]`, `b@24 [for#3]`) com offsets contínuos e escopos isolados.
- **Fase 4 (Código MVP):** emite o código MEPA completo e lista todos os eventos de `backpatch` (incluindo `backpatch([CODE[16], CODE[32]] -> L8) ; for saida (DSVF + breaks)` e `backpatch([CODE[27]] -> L2) ; for continue -> passo`).
- **Fase 5 (Execução no MEPA 5.0):** imprime exatamente `3`, `37`, `40`, `25`.

---

## 5. Declaração de Uso de Inteligência Artificial (Nível 3 — Escala AIAS)

Em conformidade com a Seção 7 do Módulo 5 e a Seção 10 do Adendo (Nível 3 — Colaboração com IA):

> Utilizamos assistente de IA como apoio de engenharia de software na modularização do pacote `src/uc_m5/`, na estruturação da CLI de inspeção de fases (`src/m5_compiler.py`), na elaboração da suíte de testes automatizados (`tests/test_suite_m5.py`) e na organização da documentação técnica e do roteiro do vídeo. Todas as decisões conceituais — como o esquema de *backpatching* de 4 rótulos para o `for`, o marcador `compound_lhs` para preservar a ordem da pilha em `-=` e `/=`, a correção do desvio `if-else` e o tratamento semântico de escopos e `continue` — foram revisadas criticamente pela equipe, validadas mediante inspeção linha a linha do código MEPA gerado e comprovadas por execução empírica no interpretador oficial MEPA 5.0. O relato reflexivo individual de cada integrante é redigido sem uso de IA, conforme exigido pela política da disciplina.
