/* Laco for com clausulas opcionais (sem init, sem condicao e sem step) */
{
    int k;
    int acc;
    k = 0;
    acc = 0;
    for (; ; ) {
        k += 1;
        if (k == 2) continue;
        acc += k;
        if (k == 5) break;
    }
    // acc = 1 + 3 + 4 + 5 = 13
    print(acc);
}
