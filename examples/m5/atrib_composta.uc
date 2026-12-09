/* Atribuicoes compostas +=, -=, *=, /= (verifica ordem de operandos nao-comutativos) */
{
    int x;
    x = 10;
    x += 5;    // 15
    x -= 3;    // 12 (se a pilha invertesse, daria -12!)
    x *= 4;    // 48
    x /= 6;    // 8  (se a pilha invertesse, daria 0!)
    print(x);
}
