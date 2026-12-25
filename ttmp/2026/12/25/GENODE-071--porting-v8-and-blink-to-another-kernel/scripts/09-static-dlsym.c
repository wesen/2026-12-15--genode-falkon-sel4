/* A program without a dynamic loader has no dlsym. Chromium's
 * base/files/scoped_file_linux.cc replaces close() to find descriptors that are
 * closed by mistake, and asks dlsym for the real one. Everything else that asks
 * can live without an answer. */
#include <stddef.h>
#include <string.h>
int __close(int);
void *dlsym(void *library, char const *name)
{
    (void)library;
    return strcmp(name, "close") ? NULL : (void *)__close;
}
