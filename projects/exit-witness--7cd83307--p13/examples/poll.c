/* A polling routine may complete immediately, wait indefinitely, or reject the operation. */
int poll_register(int mode, volatile unsigned *ready)
{
    if (mode < 0)
        return -1;
    if (mode > 0) {
        while (!*ready)
            ;
    }
    *ready = 0;
    return 0;
}
