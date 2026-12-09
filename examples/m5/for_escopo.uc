/* Escopo proprio do for: sombreamento de variavel sem afetar o escopo externo */
{
    int i;
    i = 99;
    for (int i = 1; i <= 3; i += 1) {
        print(i);
    }
    print(i);
}
