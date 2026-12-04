/* Blue Dead (Plant Tycoon) -- "Dead fish and brown/dead plant parts are colored blue" (Plant Tycoon).

   A brown or dead plant part (a dead branch or leaf, and every part of a dead plant) is drawn from the foliage's <name>_dead.png sheet (0x42CFE0 picks it); this DLL gives those sheets a bright overlay, pure blue or pure red (beside the DLL, "Dead Colour.ini", Colour=blue or Colour=red; blue when missing) as they load. The game draws no wilted flower or head differently: flowers are only drawn while alive, and a dead plant draws none (the sheets are loaded once, on first use, and kept: native/common/blue_dead.h).

   THE HOOK.  One checked site, all or nothing (../ftfp_ds_fish/install_sites.h): the loader (0x40A4D0)'s conversion of the loaded image to ARGB8888, the call of SDL_ConvertSurface (0x44E744, 5 bytes at 0x40A6E0, stock E8 5F 40 04 00).
   A call of the hook replaces it. The hook calls the game's own conversion first (the surface it gives
   back is what the game keeps), reads the sheet's file name from the loader's frame (the name is at
   [esp+0x10] of the loader there, one more push deep at the call: the call has three arguments and a format pushed before it, so the name is at [esp+0x20] there), and tints the surface
   when the name is a dead sheet; for every other sheet it returns the surface as it is. Reading the
   name or the pixels is guarded: on a fault the surface is returned untouched.
   The result is in "%(folder)s\Blue Dead.log" beside the DLL. */

#include <windows.h>
#include <intrin.h>
#include <wchar.h>
#define FTFP_SITE_MAX_BYTES 8
#include "../ftfp_ds_fish/install_sites.h"
#include "../common/blue_dead.h"

#define CONVERT_SITE_VA 0x0040A6E0u
#define CONVERT_VA 0x0044E744u
#define CONVERT_FRAME_OFFSET 0x24u

extern IMAGE_DOS_HEADER __ImageBase;

static const unsigned char STOCK[5] = {0xE8, 0x5F, 0x40, 0x04, 0x00};
static int installed = 0;
static unsigned int dead_colour = FTFP_DEAD_BLUE;     /* "Dead Colour.ini" beside the DLL: Colour=red, else blue */

/* SDL 2's surface: flags, format, w, h, pitch, pixels; its format's masks at +0x0C..+0x18. */
static void tint_surface(void *surface) {
    unsigned char *s = (unsigned char *)surface;
    unsigned char *f = *(unsigned char **)(s + 4);
    if (f == NULL || f[8] != 32 || (*(unsigned int *)s & 0x2u) != 0) return;        /* 32 bits, not RLE-encoded */
    ftfp_dead_pixels(*(unsigned char **)(s + 0x14), *(int *)(s + 8), *(int *)(s + 12), *(int *)(s + 0x10), dead_colour,
                     *(unsigned int *)(f + 0x0C), *(unsigned int *)(f + 0x10), *(unsigned int *)(f + 0x14),
                     *(unsigned int *)(f + 0x18));
}

static void *__cdecl hooked_convert(void *src, void *format, int flags) {
    void *out = ((void *(__cdecl *)(void *, void *, int))(UINT_PTR)CONVERT_VA)(src, format, flags);
    __try {
        const char *name = *(const char **)((char *)_AddressOfReturnAddress() + CONVERT_FRAME_OFFSET);
        if (out != NULL && name != NULL && (ftfp_name_ends(name, "_dead.png"))) {
            tint_surface(out);
        }
    } __except (EXCEPTION_EXECUTE_HANDLER) {
    }
    return out;
}

static int append_text(char *out, int at, const char *s) {
    while (*s && at < 118) out[at++] = *s++;
    return at;
}

static void write_install_log(void) {
    wchar_t path[1024];
    char line[120];
    DWORD n = GetModuleFileNameW((HMODULE)&__ImageBase, path, 1024), written;
    wchar_t *slash;
    HANDLE file;
    int len = 0;
    if (n == 0 || n >= 1024 || (slash = wcsrchr(path, L'\\')) == NULL) return;
    slash[1] = L'\0';
    if (wcslen(path) + 32 >= 1024) return;
    wcscat_s(path, 1024, L"Blue Dead.log");
    if (installed) {
        len = append_text(line, len, "Blue Dead: installed\r\n");
    } else {
        len = append_text(line, len, "Blue Dead: not installed (0x0040A6E0 is not the stock code)\r\n");
    }
    file = CreateFileW(path, GENERIC_WRITE, FILE_SHARE_READ, NULL, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
    if (file == INVALID_HANDLE_VALUE) return;
    WriteFile(file, line, (DWORD)len, &written, NULL);
    CloseHandle(file);
}

static void read_colour(void) {
    wchar_t path[1024];
    wchar_t value[16];
    char text[16];
    DWORD n = GetModuleFileNameW((HMODULE)&__ImageBase, path, 1024);
    wchar_t *slash;
    int i;
    if (n == 0 || n >= 1024 || (slash = wcsrchr(path, L'\\')) == NULL) return;
    slash[1] = L'\0';
    if (wcslen(path) + 32 >= 1024) return;
    wcscat_s(path, 1024, L"Dead Colour.ini");
    value[0] = L'\0';
    GetPrivateProfileStringW(L"Dead Colour", L"Colour", L"blue", value, 16, path);
    for (i = 0; i < 15 && value[i]; ++i) text[i] = value[i] < 128 ? (char)value[i] : '?';
    text[i] = 0;
    dead_colour = ftfp_dead_colour(text);
}

/* Called once by the executable's startup loader, before WinMain. */
int __stdcall FtfpStartup(void) {
    ftfp_site_write w;
    if (installed) return 1;
    __try {
        memset(&w, 0, sizeof w);
        ftfp_site_branch(&w, CONVERT_SITE_VA, 5, STOCK, 0xE8, (const void *)hooked_convert);
        installed = ftfp_install_sites(&w, 1);
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        installed = 0;
    }
    read_colour();
    write_install_log();
    return installed;
}

/* For the patcher's tests. */
int __stdcall FtfpBlueDeadInstalled(void) { return installed; }

BOOL WINAPI DllMain(HINSTANCE instance, DWORD reason, LPVOID reserved) {
    (void)reserved;
    if (reason == DLL_PROCESS_ATTACH) {
        DisableThreadLibraryCalls(instance);
    }
    return TRUE;
}
