/* unicode_marker.h -- "Unicode Text.dll" tells the patcher's tools that this copy of the game
   types and draws Latin-1 names.

   Once installed, the DLL writes "<Documents>\LDW\<exe name>\Patcher\Unicode.ini"
   (the save folder the game uses, folders made if missing). The tools (src/save_tools.py,
   unicode_names) accept such names for that save folder only while it is there; the file holds
   one line naming the setting and is never read by the game. Shared by the Fish and Plant
   Tycoon DLLs; `data_folder` is the game's old data folder (side_path.h). */
#ifndef FTFP_UNICODE_MARKER_H
#define FTFP_UNICODE_MARKER_H

#include <windows.h>
#include <wchar.h>
#include <string.h>
#include "exe_stem.h"
#include "side_path.h"

#define FTFP_UNICODE_MARKER L"Unicode.ini"
#define FTFP_UNICODE_OLD_MARKER L"Unicode Text.ini"      /* in the old folder, before v1.0.39 */

typedef BOOL (WINAPI *unicode_special_folder_fn)(HWND, LPWSTR, int, BOOL);

/* "<Documents>\LDW\<exe name>", the save folder, and "Patcher" in it, each made if missing. */
static int unicode_save_folder(wchar_t *out, DWORD cap) {
    size_t end;
    wchar_t exe[MAX_PATH];
    wchar_t *name;
    unicode_special_folder_fn special;
    HMODULE shell = LoadLibraryW(L"shell32.dll");
    DWORD n = GetModuleFileNameW(NULL, exe, MAX_PATH);
    if (shell == NULL || n == 0 || n >= MAX_PATH) return 0;
    special = (unicode_special_folder_fn)GetProcAddress(shell, "SHGetSpecialFolderPathW");
    if (special == NULL || !special(NULL, out, 0x0005 /* CSIDL_PERSONAL */, FALSE)) return 0;
    name = ftfp_exe_stem_w(exe);     /* the game's own cut: the first dot */
    if (wcslen(out) + wcslen(name) + 100 >= cap) return 0;
    wcscat_s(out, cap, L"\\LDW");
    CreateDirectoryW(out, NULL);
    wcscat_s(out, cap, L"\\");
    wcscat_s(out, cap, name);
    CreateDirectoryW(out, NULL);
    end = wcslen(out);
    wcscat_s(out, cap, SIDE_FOLDER);
    CreateDirectoryW(out, NULL);
    out[end] = L'\0';
    return 1;
}

static void unicode_write_marker(const wchar_t *data_folder) {
    static const char text[] = "Unicode Text: this copy types and draws names in any script (UTF-8).\r\n";
    wchar_t path[1024], old[1024];
    wchar_t *cut;
    DWORD written;
    HANDLE file;
    if (!unicode_save_folder(path, 1024)) return;
    wcscpy_s(old, 1024, path);
    wcscat_s(old, 1024, L"\\");
    wcscat_s(old, 1024, data_folder);
    wcscat_s(old, 1024, L"\\");
    wcscat_s(old, 1024, FTFP_UNICODE_OLD_MARKER);
    wcscat_s(path, 1024, SIDE_FOLDER);
    wcscat_s(path, 1024, L"\\");
    wcscat_s(path, 1024, FTFP_UNICODE_MARKER);
    file = CreateFileW(path, GENERIC_WRITE, 0, NULL, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
    if (file == INVALID_HANDLE_VALUE) return;
    WriteFile(file, text, (DWORD)(sizeof text - 1), &written, NULL);
    CloseHandle(file);
    DeleteFileW(old);                              /* our own marker under its old name */
    cut = wcsrchr(old, L'\\');
    if (cut != NULL) *cut = L'\0';
    RemoveDirectoryW(old);                         /* only when nothing is left in it */
}

#endif
