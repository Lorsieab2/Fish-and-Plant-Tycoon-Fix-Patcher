/* sidecar_guard.h -- a companion's own save file ("sidecar") is never lost to a file that is busy.

   A file that is there but does not open (a virus scanner or a backup program has it for a
   moment) is not a missing file.  sc_open tries for half a second; if it still does not open, the
   path is remembered, and sc_keep, called before that path is next written, first moves the old
   file aside ("<name>.unreadable-<n>.dat", as every file that cannot be read) -- or refuses the
   write while it cannot be moved.  sc_replace is the last step of a write, the finished ".tmp"
   moved over the file, with the same patience. */
#ifndef FTFP_SIDECAR_GUARD_H
#define FTFP_SIDECAR_GUARD_H

#include <windows.h>
#include <string.h>

#define SC_TRIES 10
#define SC_WAIT_MS 50

#define SC_BUSY 64                     /* one add-on's files of every slot: at most 5 x 3 x 3 */
static wchar_t sc_busy[SC_BUSY][1024]; /* files that were there but did not open; "" = free */
static int sc_forgot;                  /* 1: more than SC_BUSY at once, so any file may be an unread one */
static int sc_last_busy;               /* 1: the last sc_open met such a file */

static wchar_t *sc_find(const wchar_t *path) {
    int i;
    for (i = 0; i < SC_BUSY; ++i) if (sc_busy[i][0] != L'\0' && wcscmp(sc_busy[i], path) == 0) return sc_busy[i];
    return NULL;
}

static int sc_there(const wchar_t *path) { return GetFileAttributesW(path) != INVALID_FILE_ATTRIBUTES; }

/* The file opened for reading, or INVALID_HANDLE_VALUE: no file, or a busy one (then remembered). */
static HANDLE sc_open(const wchar_t *path) {
    HANDLE file;
    wchar_t *known = sc_find(path);
    int n, i;
    sc_last_busy = 0;
    for (n = 0; ; ++n) {
        file = CreateFileW(path, GENERIC_READ, FILE_SHARE_READ, NULL, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, NULL);
        if (file != INVALID_HANDLE_VALUE || !sc_there(path)) {
            if (known != NULL) known[0] = L'\0';
            return file;
        }
        if (n >= SC_TRIES) break;
        Sleep(SC_WAIT_MS);
    }
    sc_last_busy = 1;
    if (known == NULL && wcslen(path) < 1024) {
        for (i = 0; i < SC_BUSY && sc_busy[i][0] != L'\0'; ++i) {}
        if (i < SC_BUSY) wcscpy_s(sc_busy[i], 1024, path);
        else sc_forgot = 1;
    }
    return file;
}

/* Before `path` is written: 1 = go on; 0 = an unread file is still there and cannot be moved. */
static int sc_keep(const wchar_t *path) {
    int n;
    size_t stem = wcslen(path);
    wchar_t *known = sc_find(path);
    if (known == NULL && !sc_forgot) return 1;
    if (stem < 4 || stem + 20 >= 1024) return 0;
    for (n = 1; n < 100 && sc_there(path); ++n) {
        wchar_t aside[1100];
        wchar_t number[3];
        number[0] = (wchar_t)(L'0' + (n >= 10 ? n / 10 : n));
        number[1] = n >= 10 ? (wchar_t)(L'0' + n % 10) : L'\0';
        number[2] = L'\0';
        wcscpy_s(aside, 1100, path);
        aside[stem - 4] = L'\0';                            /* drop ".dat" */
        wcscat_s(aside, 1100, L".unreadable-");
        wcscat_s(aside, 1100, number);
        wcscat_s(aside, 1100, L".dat");
        if (sc_there(aside)) continue;
        if (!MoveFileExW(path, aside, MOVEFILE_WRITE_THROUGH)) return 0;
        break;
    }
    if (sc_there(path)) return 0;
    if (known != NULL) known[0] = L'\0';
    return 1;
}

/* The finished `temp` moved over `path`; 0 when it stayed refused (temp is still there). */
static int sc_replace(const wchar_t *temp, const wchar_t *path) {
    int n;
    for (n = 0; ; ++n) {
        if (MoveFileExW(temp, path, MOVEFILE_REPLACE_EXISTING | MOVEFILE_WRITE_THROUGH)) return 1;
        if (n >= SC_TRIES || !sc_there(path)) return 0;
        Sleep(SC_WAIT_MS);
    }
}

#endif
