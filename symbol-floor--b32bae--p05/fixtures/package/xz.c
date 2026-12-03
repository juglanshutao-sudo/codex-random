/* The pointer is passed through unchanged. Both functions are exported by liblzma.so.5. */
struct fixture_filter;
struct fixture_allocator;
extern void lzma_filters_free(struct fixture_filter *, const struct fixture_allocator *);
extern const char *lzma_version_string(void);

const char *sample(struct fixture_filter *filters)
{
#ifdef USE_FREE
    lzma_filters_free(filters, 0);
#endif
    return lzma_version_string();
}
