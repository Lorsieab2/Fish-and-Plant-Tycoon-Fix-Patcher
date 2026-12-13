/* exe_stem.h -- the game's save folder name, cut from the executable's path exactly as the game cuts it.

   Fish Tycoon (0x402C21) and Plant Tycoon (0x402D01) take the executable's file name and end it at the FIRST
   dot (strchr(name, '.')): "Fish Tycoon v1.2.exe" saves in Documents\LDW\"Fish Tycoon v1".  Companions used to
   cut at the last dot, so with a dot in the executable's name they looked in a folder the game never writes.
   Every companion and shared header that builds a path under LDW cuts the name here.  src/save_folder.py
   exe_stem is the same rule for the patcher.  The same shape as Virtual Villagers' native/shared/exe_stem.h.

   Header-only, file-static; no import. */
#ifndef FTFP_EXE_STEM_H
#define FTFP_EXE_STEM_H

#include <windows.h>

/* The file name in `path` (after its last backslash or slash), cut in place at its first dot.  Returns the name;
   `path` itself is shortened.  Dots in folder names don't count. */
static __inline wchar_t *ftfp_exe_stem_w(wchar_t *path) {
    wchar_t *name = path;
    wchar_t *p;
    for (p = path; *p != L'\0'; ++p) {
        if (*p == L'\\' || *p == L'/') {
            name = p + 1;
        }
    }
    for (p = name; *p != L'\0'; ++p) {
        if (*p == L'.') {
            *p = L'\0';
            break;
        }
    }
    return name;
}

#endif /* FTFP_EXE_STEM_H */
