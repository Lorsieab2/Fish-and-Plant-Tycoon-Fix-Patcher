/* side_path.h -- where a companion's own save file ("sidecar") is, under its short name.

   Since v1.0.39 the patcher's files beside the saves are "<save folder>\Patcher\<what> <n>.dat",
   short on purpose: a save folder, and its backups inside it, must stay under Windows' limit of
   260 characters in a path.  Before, they were "<save folder>\<Game> Tycoon Fix Patcher
   Data\<longer what> <n>.dat".  A file still under its old name is renamed the first time it is
   asked for (also one that restoring an older backup brought back).

   An old file that cannot be renamed, or that was busy when it was read (sidecar_guard.h), stays
   in use under its old name until it can be.  Where both names are there the new one is the
   player's; the old one is kept beside it as "<what> <n>.older.dat".  src/side_files.py has the
   same names for the patcher's tools. */
#ifndef FTFP_SIDE_PATH_H
#define FTFP_SIDE_PATH_H

#include "sidecar_guard.h"

#define SIDE_FOLDER L"\\Patcher"

static void side_tail(wchar_t *out, DWORD cap, int slot, const wchar_t *kind) {
    wchar_t digits[12];
    int i = 0;
    unsigned int v = (unsigned int)slot;
    wcscat_s(out, cap, L" ");
    do { digits[i++] = (wchar_t)(L'0' + v % 10); v /= 10; } while (v && i < 11);
    while (i) { size_t len = wcslen(out); out[len] = digits[--i]; out[len + 1] = L'\0'; }
    wcscat_s(out, cap, kind);
    wcscat_s(out, cap, L".dat");
}

/* The old file moved to its new name; `now` then holds the name in use. */
static void side_adopt(const wchar_t *old, wchar_t *now, DWORD cap) {
    wchar_t *busy = sc_find(old);
    wchar_t folder[1024];
    wchar_t *cut;
    if (!sc_there(old)) {
        if (busy != NULL) {                       /* another companion renamed it: still unread here */
            if (sc_there(now) && sc_find(now) == NULL) wcscpy_s(busy, 1024, now);
            else busy[0] = L'\0';
        }
        return;
    }
    if (busy == NULL) {
        wcscpy_s(folder, 1024, now);
        if (!sc_there(now)) {
            cut = wcsrchr(folder, L'\\');
            if (cut != NULL) *cut = L'\0';
            CreateDirectoryW(folder, NULL);
            if (MoveFileExW(old, now, MOVEFILE_WRITE_THROUGH)) {
                wcscpy_s(folder, 1024, old);
                cut = wcsrchr(folder, L'\\');
                if (cut != NULL) *cut = L'\0';
                RemoveDirectoryW(folder);         /* only when nothing is left in it */
                return;
            }
        } else {
            folder[wcslen(folder) - 4] = L'\0';   /* ".dat" */
            wcscat_s(folder, 1024, L".older.dat");
            MoveFileExW(old, folder, MOVEFILE_WRITE_THROUGH);
            return;
        }
    }
    wcscpy_s(now, cap, old);
}

/* `out` holds the save folder and becomes the path of "<what> <slot><kind>.dat".  Only the file
   itself (kind L"") and its L".previous" copy can still be under the old names. */
static int side_path(wchar_t *out, DWORD cap, const wchar_t *old_folder, const wchar_t *old_what,
                     const wchar_t *what, int slot, const wchar_t *kind, int make_folder) {
    wchar_t old[1024];
    if (wcslen(out) + wcslen(kind) + 80 >= 1024 || wcslen(out) + wcslen(kind) + 80 >= cap) return 0;
    wcscpy_s(old, 1024, out);
    wcscat_s(old, 1024, L"\\");
    wcscat_s(old, 1024, old_folder);
    wcscat_s(old, 1024, L"\\");
    wcscat_s(old, 1024, old_what);
    side_tail(old, 1024, slot, kind);
    wcscat_s(out, cap, SIDE_FOLDER);
    if (make_folder) CreateDirectoryW(out, NULL);
    wcscat_s(out, cap, L"\\");
    wcscat_s(out, cap, what);
    side_tail(out, cap, slot, kind);
    if (kind[0] == L'\0' || wcscmp(kind, L".previous") == 0) side_adopt(old, out, cap);
    return 1;
}

#endif
