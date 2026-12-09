/* Comando continue integrado aos tres lacos: for, while e do-while */
{
    int s1;
    int s2;
    int s3;
    int i;

    // 1) continue em for: pula i=3, soma 1+2+4+5 = 12
    s1 = 0;
    for (int k = 1; k <= 5; k += 1) {
        if (k == 3) continue;
        s1 += k;
    }

    // 2) continue em while: pula i=2, soma 1+3+4 = 8
    s2 = 0;
    i = 0;
    while (i < 4) {
        i += 1;
        if (i == 2) continue;
        s2 += i;
    }

    // 3) continue em do-while: pula i=3 mas avalia condicao (i < 5), soma 1+2+4+5 = 12
    s3 = 0;
    i = 0;
    do {
        i += 1;
        if (i == 3) continue;
        s3 += i;
    } while (i < 5);

    print(s1);
    print(s2);
    print(s3);
}
