#include <stdio.h>
#include <stdlib.h>

#ifdef _WIN32
#define EXPORT __declspec(dllexport)
#else
#define EXPORT __attribute__((visibility("default")))
#endif

typedef struct {
    const char* code;
    const char* filename;
} WriteFormat;

EXPORT WriteFormat write_code(const char* code, const char* filename) {
    WriteFormat result = { code, filename };
    if (!code || !filename) {
        return result;
    }

    FILE* fp = fopen(filename, "wb");
    if (fp) {
        fputs(code, fp);
        fclose(fp);
    }
    return result;
}
