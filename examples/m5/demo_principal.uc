/*
 * Demonstracao Principal — Modulo 5 (Trilha A: Extensao da Linguagem uC)
 * Caso nao trivial integrando:
 *   - laco 'for' com escopo proprio (int i = 1)
 *   - 'continue' e 'break' dentro de 'for'
 *   - 'if-else' com ramo falso ativo (corrigido no Sprint 1)
 *   - atribuicoes compostas (+=, -=, *=, /=) com ordem de pilha preservada
 *   - lacos 'for' aninhados
 * Saida esperada no MEPA: 3, 37, 40, 25
 */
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
