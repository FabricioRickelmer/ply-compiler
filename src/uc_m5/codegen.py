"""
Gerador de Codigo MVP com Backpatching (Modulo 5 — Trilha A).

Encapsula o buffer de instrucoes CODE, a resolucao retroativa de desvios
(emit_marked, patch, backpatch), o adiamento de rotulos inline para o MEPA 5.0
(emit_here) e o registro de eventos de backpatching para depuracao/demonstracao.
"""


class CodeGenerator:
    """Gerenciador do buffer de codigo MVP e listas de pendencias."""

    def __init__(self):
        self.reset()

    def reset(self):
        self.code = []
        self.pending_labels = []
        self.label_count = 0
        self.backpatch_events = []

    def new_label(self):
        """Gera um rotulo simbolico unico (L1, L2, ...)."""
        self.label_count += 1
        return f"L{self.label_count}"

    def emit(self, op_or_instr, arg=None, comment=""):
        """
        Emite uma instrucao definida no buffer CODE e prefixa rotulos pendentes.
        """
        if arg is None and ' ' in op_or_instr:
            parts = op_or_instr.split(None, 1)
            op, arg = parts[0], parts[1]
        else:
            op = op_or_instr

        item = {
            'op': op,
            'arg': arg,
            'labels': list(self.pending_labels),
            'comment': comment,
        }
        self.pending_labels.clear()
        self.code.append(item)
        return len(self.code) - 1

    def emit_marked(self, op, comment=""):
        """
        Emite instrucao de desvio com alvo pendente (None) e retorna seu indice
        no buffer CODE (len(code) - 1) para posterior remendo via backpatch.
        """
        item = {
            'op': op,
            'arg': None,
            'labels': list(self.pending_labels),
            'comment': comment,
        }
        self.pending_labels.clear()
        self.code.append(item)
        return len(self.code) - 1

    def patch(self, idx, label):
        """Remenda o alvo da instrucao no indice idx com protecao contra sobrescrita."""
        if idx < 0 or idx >= len(self.code):
            raise IndexError(f"Indice de remendo invalido no buffer CODE: {idx}")
        current = self.code[idx]['arg']
        if current is not None and current != label:
            raise ValueError(
                f"Tentativa de sobrescrever remendo em CODE[{idx}]: "
                f"ja era '{current}', novo: '{label}'"
            )
        self.code[idx]['arg'] = label

    def backpatch(self, lst, label, reason=""):
        """Remenda todas as instrucoes pendentes na lista para o rotulo informado."""
        if not lst:
            return
        for idx in lst:
            self.patch(idx, label)
        self.backpatch_events.append({
            'indices': list(lst),
            'label': label,
            'reason': reason,
        })

    def emit_here(self, label):
        """Adia o rotulo para ser prefixado na mesma linha da proxima instrucao."""
        self.pending_labels.append(label)

    def format_code(self):
        """Formata o buffer CODE no formato aceito diretamente pelo MEPA 5.0."""
        if self.pending_labels:
            self.code.append({
                'op': 'NADA',
                'arg': None,
                'labels': list(self.pending_labels),
                'comment': 'rotulo final',
            })
            self.pending_labels.clear()

        lines = []
        for item in self.code:
            prefix = ""
            if item['labels']:
                prefix = " ".join(f"{lbl}:" for lbl in item['labels']) + " "
            op_str = item['op']
            arg_str = f" {item['arg']}" if item['arg'] is not None else ""
            comment_str = f"\t; {item['comment']}" if item['comment'] else ""
            lines.append(f"{prefix}{op_str}{arg_str}{comment_str}")
        return "\n".join(lines)
