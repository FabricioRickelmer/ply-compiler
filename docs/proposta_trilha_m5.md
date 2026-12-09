# Proposta de Trilha e Fundação — Módulo 5: Projeto de Extensão do Compilador $\mu\text{C}$

**Disciplina:** ECOI2219 — Compiladores  
**Professor:** Prof. Walter Aoiama Nagai  
**Equipe:** Fabrício Rickelmer Souza Duarte | Esther de Faria | Luiza Alves de Oliveira Vieira | Thamara Luiza Bicalho Oliveira Silva  
**Data:** 8 de Dezembro de 2026  

---

## 1. Escolha da Trilha e Justificativa

**Trilha escolhida:** **Trilha A — Estender a linguagem $\mu\text{C}$**

> Escolhemos a **Trilha A (Estender a linguagem)** porque desejamos aprofundar o domínio do núcleo conceitual de compiladores — integrando novas construções imperativas de ponta a ponta nas fases léxica, sintática, semântica e de geração de código MVP com *backpatching*. Essa escolha aproveita diretamente a arquitetura em Python/PLY consolidada no Módulo 4 e garante entregas incrementais objetivamente verificáveis no interpretador oficial MEPA 5.0.

---

## 2. Contrato de Escopo

### Escopo Mínimo (garantido mesmo sob restrição de tempo)
- **Conformidade integral do corpus original:** manter 100% de aprovação nos 15 programas válidos e nos 7 casos de erro do Módulo 4, corrigindo qualquer inconsistência encontrada na base.
- **Laço `for (init; cond; step) stmt` completo em todas as fases:** reconhecimento léxico (`FOR`), gramática LALR(1) sem conflitos adicionais (suportando inicialização por atribuição ou declaração com escopo próprio e cláusulas opcionais), verificação semântica da guarda booleana e geração de código MVP com *backpatching* de 4 rótulos + suporte a `break`.
- **Inspeção transparente de todas as fases via CLI:** exibição estruturada de tokens, árvore sintática (AST), tabela de símbolos, código MVP e execução no MEPA 5.0.
- **Especificação formal e testes automatizados** cobrindo o corpus original e a nova construção.

### Escopo Desejado (entregue integralmente)
- **Atribuições compostas (`+=`, `-=`, `*=`, `/=`):** integradas em comandos e nas cláusulas do `for`, com verificação estrita de tipos numéricos e preservação da ordem de operandos na pilha MVP para operadores não-comutativos (`-=` e `/=`).
- **Comando `continue;` unificado:** integrado aos três laços da linguagem (`for`, `while` e `do-while`), direcionando corretamente o fluxo para `L_step` no `for` e `L_cond` no `while`/`do-while`, e rejeitando `continue` fora de laço com erro semântico e número de linha.
- **Arquitetura modular em pacote Python (`src/uc_m5/`)** com separação limpa entre léxico, tipos/escopos, AST, gerador de código (*backpatching*) e parser/semântica.
- **Caso integrador não trivial (`examples/m5/demo_principal.uc`)** e bateria de erros própria da extensão (`examples/m5/errors/`).

---

## 3. Riscos Identificados e Plano de Mitigação

| Risco Identificado | Impacto | Mitigação Adotada |
|---|---|---|
| **Ordem de execução do `step` no `for` em parser de passagem única** | Em um parser LALR, `step` é lido antes do corpo `stmt`, mas precisa executar depois dele; mover instruções no buffer `CODE` invalidaria índices de *backpatch*. | Empregar *backpatching* de 4 rótulos (`L_cond`, `L_step`, `L_body`, `L_end`), mantendo todos os índices do buffer `CODE` imutáveis. |
| **Inversão de operandos na pilha MVP em `-=` e `/=`** | Avaliar a expressão da direita antes de empilhar a variável da esquerda inverteria `x - rhs` para `rhs - x`. | Criar regra auxiliar `compound_lhs` que emite `CRVL 0,addr` antes de analisar a expressão à direita. |
| **Conflitos *shift/reduce* na gramática do `for`** | Cláusulas opcionais (`init`, `cond`, `step`) e declarações no cabeçalho podem gerar ambiguidade LALR(1). | Isolar `for_decl_lhs`, `for_init`, `for_cond` e `for_step` com conjuntos de *lookahead* disjuntos e validar o log do PLY (`0` conflitos novos). |
| **Bug herdado no `if-else` do Lab 3** | Na auditoria de conformidade do Sprint 1, detectamos que `p_if_else_head` emitia `L1:` antes de `DSVS L2`, fazendo o ramo falso pular o `else`. | Corrigir a ordem em `uc_m5/parser.py` (emitir `DSVS` antes de `emit_here(l1)`) e adicionar teste de regressão automático para ambos os ramos. |

---

## 4. Esboço de Arquitetura (Encaixe da Extensão no Compilador)

```mermaid
flowchart LR
    SRC["Programa Fonte (.uc)"] --> LEX["src/uc_m5/lexer.py<br/>+ FOR, CONTINUE<br/>+ +=, -=, *=, /="]
    LEX -->|"Fluxo de Tokens"| PAR["src/uc_m5/parser.py<br/>Gramática LALR(1)<br/>+ for, assign_expr, continue"]
    PAR <-->|"Escopos (block / for)<br/>e Síntese de Tipos"| ENV["src/uc_m5/types_env.py<br/>Env, Id, Type, max_type"]
    PAR -->|"Construção Simultânea"| AST["src/uc_m5/ast_view.py<br/>Árvore Sintática (AST)"]
    PAR -->|"emit / emit_marked<br/>backpatch (4 rótulos)"| CG["src/uc_m5/codegen.py<br/>Buffer CODE + MEPA 5.0"]
    CG -->|"Código MVP"| MEPA["mepa/mepa_pt.py<br/>Execução MEPA 5.0"]
    CLI["src/m5_compiler.py<br/>--tokens --ast --symbols --mepa --run --all-phases"] -. "Orquestra e Exibe" .-> PAR
```

---

## 5. Prova de Conformidade (Sprint 1)

Antes de construir sobre a base, validamos integralmente o corpus original no compilador modular `src/m5_compiler.py` através de `python tests/test_suite_m5.py`:
- **Corpus original — Programas válidos:** **15/15 aprovados** no interpretador MEPA 5.0 (incluindo os 13 originais do `uc-full` + `charlit.uc` e `decl_multipla.uc`, com `fib.uc` retornando `[10, 55]`).
- **Corpus original — Bateria oficial de erros:** **7/7 rejeitados** com número de linha e mensagem equivalente à referência Java.
- **Regressão `if-else` (bug corrigido no Sprint 1):** ramo verdadeiro (`x = 0 -> [1]`) e ramo falso (`x = 5 -> [2]`) validados no MEPA 5.0.

---

**Assinaturas da Equipe:**
- Fabrício Rickelmer Souza Duarte
- Esther de Faria
- Luiza Alves de Oliveira Vieira
- Thamara Luiza Bicalho Oliveira Silva
