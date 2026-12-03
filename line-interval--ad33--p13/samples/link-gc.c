__attribute__((noinline)) int used(int x) {
    return x + 1;
}
__attribute__((noinline)) int dropped(int x) {
    return x * 2;
}
int main(void) {
    return used(0) - 1;
}
