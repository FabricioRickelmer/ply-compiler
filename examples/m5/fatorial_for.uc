/* Fatorial iterativo com read(n), for e *= (entrada 5 -> 120) */
{
    int n;
    int fat;
    read(n);
    fat = 1;
    for (int i = 2; i <= n; i += 1) {
        fat *= i;
    }
    print(n);
    print(fat);
}
