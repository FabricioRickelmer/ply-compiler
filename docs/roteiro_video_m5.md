# Roteiro do Vídeo de Demonstração — Módulo 5 (Adendo)

**Entrega única:** 09/12/2026, até 23h59, no SIGAA  
**Arquivo:** `ECOI2219_M5_equipe.mp4` + legendas `ECOI2219_M5_equipe.srt` (1920×1080, H.264/AAC, 6 a 8 minutos)  
**Tag Git obrigatória:** `modulo5-final`  
**Integrantes:** Fabrício Rickelmer Souza Duarte | Esther de Faria | Luiza Alves de Oliveira Vieira | Thamara Luiza Bicalho Oliveira Silva  

---

## 1. Preparação Antes de Gravar

1. **Verifique o commit e a tag** (depois de subir as alterações finais e criar a tag `modulo5-final`):
   ```bash
   git log -1 --format='%h %s'
   git tag --points-at HEAD
   ```
2. **Terminal legível:** use fonte grande (16–18pt) e alto contraste (fundo escuro com texto claro ou fundo claro com texto preto).
3. **Regra da tomada única:** o **Bloco 4 (Demonstração principal)** precisa ser gravado sem cortes, do comando digitado até a saída do MEPA. Os demais blocos podem ser gravados separadamente e montados na edição.
4. **Áudio e autoria:** cada integrante narra com a **própria voz** (não usar voz sintética!) os blocos atribuídos abaixo.

---

## 2. Roteiro por Blocos (Alvo: ~7 minutos)

### Bloco 1 — Resultado (0:00 – 0:15) · *[Sem fala ou narração breve — Tela do terminal]*
- Mostrar 10 segundos do comando `python src/m5_compiler.py examples/m5/demo_principal.uc --all-phases` rolando rapidamente até exibir a saída final do MEPA: `3`, `37`, `40`, `25`.

### Bloco 2 — Abertura (0:15 – 0:45) · **Narrador: Fabrício**
> *"Somos a equipe composta por Fabrício, Esther, Luiza e Thamara, e escolhemos a Trilha A para estender o compilador $\mu\text{C}$ com o laço `for` com escopo próprio, atribuições compostas (`+=`, `-=`, `*=`, `/=`) e o comando `continue` integrado a todos os laços. Antes, o compilador do Módulo 4 só suportava `while` e `do-while` com atribuições simples; agora, ele reconhece, valida e gera código MEPA com backpatching em passagem única para essas novas construções, mantendo 100% do corpus original passando. Nos próximos minutos, vocês vão ver o sistema funcionando de ponta a ponta — não percorrendo arquivos de código."*

### Bloco 3 — O Antes (0:45 – 1:15) · **Narradora: Esther**
- **Comando na tela:**
  ```bash
  git log -1 --format='%h %s'
  python src/lab3_gerador.py examples/m5/demo_principal.uc
  ```
- **O que narrar:**
  - Mostrar o hash e a mensagem do commit atual (que corresponde à tag `modulo5-final`).
  - Mostrar que o compilador do Módulo 4 (`lab3_gerador.py`) rejeita imediatamente o arquivo `examples/m5/demo_principal.uc` na linha 19, pois não conhece o token `for`, nem `+=`, nem `continue`.

### Bloco 4 — Demonstração Principal em TOMADA ÚNICA (1:15 – 3:45) · **Narradora: Luiza**
> ⚠️ **ATENÇÃO:** grave este bloco inteiro **sem nenhum corte** no terminal!
- **Comandos na tela (em sequência na mesma tomada):**
  1. Mostrar brevemente o programa não trivial:
     ```bash
     type examples\m5\demo_principal.uc
     ```
     *(No Linux/Git Bash: `cat examples/m5/demo_principal.uc`)*
  2. Executar o compilador estendido mostrando todas as fases e a execução no MEPA 5.0:
     ```bash
     python src/m5_compiler.py examples/m5/demo_principal.uc --all-phases
     ```
  3. Executar a suíte completa para mostrar o corpus original passando junto com os novos testes e os erros semânticos:
     ```bash
     python tests/test_suite_m5.py
     ```
- **O que narrar durante a tomada:**
  - Explicar o que `demo_principal.uc` calcula: laço `for` de 1 a 10 com escopo próprio (`int i = 1`), `continue` pulando `i == 3`, `break` parando em `i == 8`, `if-else` dobrando os pares (`pares = 3`, `soma = 37`), operadores compostos não-comutativos (`bonus -= 20; bonus /= 4; bonus *= 2;` $\to$ `40`) e laços `for` aninhados calculando a soma triangular (`matriz = 25`).
  - Apontar a saída exata no MEPA 5.0: `3`, `37`, `40`, `25`.
  - Apontar no `test_suite_m5.py` os **15/15** programas válidos originais, **7/7** erros originais, **8/8** testes novos no MEPA e **4/4** novos erros semânticos da extensão.

### Bloco 5 — Cobertura nas 4 Fases (3:45 – 5:15) · **Narradora: Esther (Fases 1 e 2) e Thamara (Fases 3 e 4)**
- Rolar calmamente (ou rodar os comandos individuais `--tokens`, `--ast`, `--symbols`, `--mepa`) sobre a saída de `demo_principal.uc` destacando cada fase:
  - **Esther — Fase 1 (Léxica):** mostrar `FOR`, `PLUS_ASSIGN`, `MINUS_ASSIGN`, `TIMES_ASSIGN`, `DIV_ASSIGN` e `CONTINUE` marcados como `[EXTENSAO M5]`.
  - **Esther — Fase 2 (Sintática):** mostrar a AST com `For(for#1)`, `ForDeclInit`, `Continue(for)`, `CompoundAssign` e os `For` aninhados (`for#2` e `for#3`), sem introduzir novos conflitos LALR.
  - **Thamara — Fase 3 (Semântica):** mostrar a tabela de símbolos com `i@12` no escopo `for#1`, `a@20` em `for#2` e `b@24` em `for#3` (offsets contínuos, escopos isolados com `DMEM` ao sair) e rodar um erro semântico real da extensão:
    ```bash
    python src/m5_compiler.py examples/m5/errors/for_var_fora_escopo.uc
    python src/m5_compiler.py examples/m5/errors/compound_tipo_incompativel.uc
    ```
  - **Thamara — Fase 4 (Código MVP e Backpatching):** apontar no código MEPA os 4 rótulos do `for` (`L1` condição, `L2` passo, `L3` corpo, `L8` saída) e os eventos de `backpatch` remendando `DSVF` + `break` para `L8` e `continue` diretamente para `L2`.

### Bloco 6 — Decisões de Projeto e Conformidade (5:15 – 6:25) · **Narradores: Fabrício e Luiza**
- **Fabrício (Decisão mais difícil e alternativa descartada):**
  - Explicar que a decisão mais difícil foi gerar código para o `step` do `for` em passagem única, já que ele é lido antes do corpo mas executa depois.
  - Descartamos recortar e mover instruções no buffer `CODE`, pois isso invalidaria índices de *patchlists* em laços aninhados. Adotamos o *backpatching* com 4 rótulos, que preserva a imutabilidade dos índices e faz o `continue` saltar direto para `L_step`.
  - Mencionar também o marcador `compound_lhs`, criado para empilhar `CRVL` antes do operando direito e evitar inversão em `-=` e `/=`.
- **Luiza (Conformidade do Sprint 1 e Dívida Técnica):**
  - Contar que na verificação do Sprint 1 descobrimos um bug real herdado do Lab 3 no `if-else` (`L1:` estava sendo colocado sobre `DSVS L2`, pulando o ramo `else`), corrigido em `uc_m5/parser.py` e coberto por teste de regressão.
  - Explicar a dívida técnica consciente: um `break` dentro de um bloco interno com declarações locais dentro de um laço ainda não emite `DMEM` compensatório antes de sair do laço.

### Bloco 7 — Revisão por Pares / Ajustes (6:25 – 6:50) · **Narradora: Thamara**
- *(Se a equipe recebeu feedback de outra equipe no Sprint 3, explicar aqui exatamente o que foi corrigido e o que foi recusado com justificativa. Caso não tenha havido troca formal, apresentar a auto-auditoria de conformidade: correção do bug de `if-else`, validação dos operadores não-comutativos `-=` e `/=` e isolamento do escopo do `for`.)*

### Bloco 8 — Uso de Inteligência Artificial (6:50 – 7:20) · **Narradora: Luiza**
> *"Adotamos o Nível 3 da Escala AIAS. Utilizamos assistente de IA como apoio para estruturar a modularização do pacote `uc_m5`, implementar a interface CLI de exibição de fases, montar a suíte automatizada `test_suite_m5.py` e revisar a documentação e este roteiro. Toda a lógica de backpatching de 4 rótulos, a ordem de pilha em operadores compostos, a correção do `if-else` e as verificações semânticas foram avaliadas criticamente pela equipe por inspeção do código MEPA e validadas diretamente no interpretador oficial MEPA 5.0."*
> *(Repita este mesmo parágrafo no campo de comentário da entrega no SIGAA!)*

### Bloco 9 — Fechamento (7:20 – 7:40) · **Narrador: Fabrício**
> *"Se houvesse mais um sprint, o próximo passo seria implementar `DMEM` compensatório para `break`/`continue` em blocos aninhados e avançar para o segundo grupo da Trilha A: procedimentos e funções utilizando as instruções `ENPR`, `CHPR` e `RTPR` que o MEPA 5.0 já oferece. Obrigado!"*

---

## 3. Lembrete Obrigatório — Relato Reflexivo Individual (10% da nota)

> ⚠️ **POLÍTICA DA DISCIPLINA (Seção 7):** É **proibido usar IA para redigir o relato reflexivo individual**. Cada integrante (Fabrício, Esther, Luiza e Thamara) deve escrever o seu próprio arquivo de **1 página** e entregar separadamente no SIGAA até **09/12/2026, 23h59**, respondendo com suas próprias palavras às 4 perguntas da Seção 6.1:
> 1. Qual decisão de projeto foi a mais difícil, e por quê?
> 2. O que você faria diferente se recomeçasse?
> 3. Qual conceito da disciplina ficou mais claro com a prática?
> 4. Como você avalia sua própria contribuição ao trabalho da equipe?

---

## 4. Checklist Final Antes de Enviar no SIGAA (Seção 11 do Adendo)

- [ ] Vídeo em MP4 (1920×1080, 16:9, H.264/AAC) com duração entre **6 e 8 minutos** (`ECOI2219_M5_equipe.mp4`)
- [ ] Legendas revisadas em português (`ECOI2219_M5_equipe.srt` ou embutidas)
- [ ] Demonstração principal em **tomada única**, sem cortes escondidos
- [ ] `git log -1 --format='%h %s'` aparece na tela e bate com a tag `modulo5-final` no repositório entregue
- [ ] Todos os 4 integrantes narram ao menos um bloco com a própria voz
- [ ] Declaração de uso de IA está no fim do vídeo e repetida no comentário da entrega no SIGAA
- [ ] Cada integrante enviou seu **relato reflexivo individual** (1 página, escrito sem IA)
