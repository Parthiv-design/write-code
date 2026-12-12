#ifndef FILEOPEN_H
#define FILEOPEN_H

#ifdef BUILD_DLL
    #define DLL_API __declspec(dllexport)
#else
    #define DLL_API __declspec(dllimport)
#endif

typedef struct WriteFormat WriteFormat;
DLL_API WriteFormat write_code(const char *code, const char *filename);

#endif