/* The Difficulty Sliders' shared part (Fish Tycoon's and Plant Tycoon's "Difficulty Sliders.dll").

   Each slider is a patch row of its own; the patcher writes the ticked rows' numbers into
   "Difficulty Sliders.ini" beside the DLL (src/difficulty_sliders.py):

     [Sliders]
     SalePrices=2
     Sickness=0.5

   A number is 0.1 to 10 in tenths (1 is the normal game). A slider missing from the file, or with
   a number that is not 0.1-10 in tenths, is off: its code is left as it is. At 1 each hook does
   exactly the game's own arithmetic, and never calls the DLL's own random numbers.

   The game's rand is never called more or less often than in the normal game. Where a scaled
   amount has a fraction (0.7 water a unit), the fraction comes from the DLL's own numbers, so on
   average the amount is exactly the slider's times the game's. Money is rounded down, as the game
   rounds its prices, and stays within signed 32 bits. */
#ifndef FTFP_DIFFICULTY_SLIDERS_H
#define FTFP_DIFFICULTY_SLIDERS_H

#include <windows.h>
#include <string.h>
#include <wchar.h>

#define DS_INI L"Difficulty Sliders.ini"
#define DS_LOG L"Difficulty Sliders.log"
#define DS_NORMAL 10                    /* tenths: 1x */
#define DS_MIN 1                        /* 0.1x */
#define DS_MAX 100                      /* 10x */

/* The DLL's own random numbers (never the game's): a 32-bit LCG. */
static unsigned int ds_seed = 0x2545F491u;

static unsigned int ds_random(unsigned int n) {
    ds_seed = ds_seed * 1664525u + 1013904223u;
    return (ds_seed >> 16) % n;
}

/* amount x tenths / 10, rounded down (toward zero), kept within signed 32 bits. */
static int ds_scale_down(int amount, int tenths) {
    __int64 v = (__int64)amount * tenths / 10;
    if (v > 0x7FFFFFFF) return 0x7FFFFFFF;
    if (v < -0x7FFFFFFF - 1) return -0x7FFFFFFF - 1;
    return (int)v;
}

/* amount x tenths / 10 with the fraction kept on average: |amount| x tenths / 10 whole, plus one
   more on (|amount| x tenths mod 10) in 10 of the DLL's own rolls; the sign kept. Exactly the
   amount at 1x, without a roll. */
static int ds_scale_spread(int amount, int tenths) {
    __int64 m, whole;
    int negative = amount < 0;
    if (tenths == DS_NORMAL) return amount;
    m = (negative ? -(__int64)amount : (__int64)amount) * tenths;
    whole = m / 10;
    if (m % 10 != 0 && ds_random(10) < (unsigned int)(m % 10)) ++whole;
    if (whole > 0x7FFFFFFF) whole = 0x7FFFFFFF;
    return negative ? -(int)whole : (int)whole;
}

/* The same for an unsigned number of seconds. */
static unsigned int ds_scale_seconds(unsigned int seconds, int tenths) {
    unsigned __int64 m, whole;
    if (tenths == DS_NORMAL) return seconds;
    m = (unsigned __int64)seconds * (unsigned int)tenths;
    whole = m / 10;
    if (m % 10 != 0 && ds_random(10) < (unsigned int)(m % 10)) ++whole;
    return whole > 0xFFFFFFFFu ? 0xFFFFFFFFu : (unsigned int)whole;
}

/* The game's "roll < X" with X scaled: roll x 10 + one of the DLL's own 0-9 < X x tenths, so the
   chance is exactly the slider's times the game's (and "always" once X x tenths / 10 passes the
   roll's top). At 1x it is the game's own test, without a roll. */
static int ds_chance(int roll, int x, int tenths) {
    if (tenths == DS_NORMAL) return roll < x;
    return (__int64)roll * 10 + (__int64)ds_random(10) < (__int64)x * tenths;
}

/* A store price x tenths / 10, rounded down as the game rounds its prices, never below $1 (only
   what is free is $0) and never past signed 32 bits. $0 (Everything is Free, Free upgrades) stays
   $0; at 1x, or with the slider off (0), the price itself. */
static int ds_store_price(int price, int tenths) {
    __int64 v;
    if (tenths == 0 || tenths == DS_NORMAL || price <= 0) return price;
    v = (__int64)price * tenths / 10;
    if (v < 1) v = 1;
    if (v > 0x7FFFFFFF) v = 0x7FFFFFFF;
    return (int)v;
}

/* *money + amount, kept within signed 32 bits. */
static void ds_add_money(int *money, int amount) {
    __int64 v = (__int64)*money + amount;
    if (v > 0x7FFFFFFF) v = 0x7FFFFFFF;
    if (v < -0x7FFFFFFF - 1) v = -0x7FFFFFFF - 1;
    *money = (int)v;
}

/* "<folder of this DLL>\<name>" into path; 0 when it does not fit. */
static int ds_beside(HMODULE self, const wchar_t *name, wchar_t *path, int cap) {
    wchar_t *slash;
    DWORD n = GetModuleFileNameW(self, path, (DWORD)cap);
    if (n == 0 || n >= (DWORD)cap || (slash = wcsrchr(path, L'\\')) == NULL) return 0;
    slash[1] = L'\0';
    if (wcslen(path) + wcslen(name) + 1 >= (size_t)cap) return 0;
    wcscat_s(path, (size_t)cap, name);
    return 1;
}

/* "2", "0.5", "10", "1.0" as tenths; 0 when it is not a number 0.1-10 with at most one decimal. */
static int ds_parse_tenths(const char *s) {
    int whole = 0, tenth = 0, digits = 0;
    while (*s == ' ' || *s == '\t') ++s;
    while (*s >= '0' && *s <= '9') {
        whole = whole * 10 + (*s++ - '0');
        if (++digits > 3) return 0;
    }
    if (*s == '.') {
        ++s;
        if (*s < '0' || *s > '9') return 0;
        tenth = *s++ - '0';
        ++digits;
    }
    while (*s == ' ' || *s == '\t') ++s;
    if (digits == 0 || (*s != '\0' && *s != '\r' && *s != '\n')) return 0;
    whole = whole * 10 + tenth;
    return whole >= DS_MIN && whole <= DS_MAX ? whole : 0;
}

static int ds_same_key(const char *a, const char *b, size_t n) {
    size_t i;
    for (i = 0; i < n; ++i) {
        char x = a[i], y = b[i];
        if (x >= 'A' && x <= 'Z') x = (char)(x + 32);
        if (y >= 'A' && y <= 'Z') y = (char)(y + 32);
        if (x != y) return 0;
    }
    return 1;
}

/* Each key's number from the ini text (keys compared without case), into tenths[]: 0 for off. */
static void ds_read_values(HMODULE self, const char *const *keys, int *tenths, int count) {
    wchar_t path[1024];
    char data[2048];
    DWORD got = 0;
    HANDLE file;
    int i;
    for (i = 0; i < count; ++i) tenths[i] = 0;
    if (!ds_beside(self, DS_INI, path, 1024)) return;
    file = CreateFileW(path, GENERIC_READ, FILE_SHARE_READ, NULL, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, NULL);
    if (file == INVALID_HANDLE_VALUE) return;
    if (!ReadFile(file, data, (DWORD)sizeof data - 1, &got, NULL)) got = 0;
    CloseHandle(file);
    data[got] = '\0';
    for (i = 0; i < count; ++i) {
        const char *line = data;
        size_t klen = strlen(keys[i]);
        while (*line) {
            while (*line == ' ' || *line == '\t') ++line;
            if (ds_same_key(line, keys[i], klen) && line[klen] == '=') {
                tenths[i] = ds_parse_tenths(line + klen + 1);
                break;
            }
            while (*line && *line != '\n') ++line;
            if (*line) ++line;
        }
    }
}

static int ds_append(char *out, int at, int cap, const char *s) {
    while (*s && at < cap - 1) out[at++] = *s++;
    out[at] = '\0';
    return at;
}

/* A slider's number as the log writes it: "2x", "0.5x". */
static void ds_number(char *out, int tenths) {
    char *p = out;
    if (tenths >= 100) *p++ = (char)('0' + tenths / 100);
    *p++ = (char)('0' + tenths / 10 % 10);
    if (tenths % 10) {
        *p++ = '.';
        *p++ = (char)('0' + tenths % 10);
    }
    *p++ = 'x';
    *p = '\0';
}

static void ds_hex(char *out, unsigned int v) {
    int i;
    out[0] = '0';
    out[1] = 'x';
    for (i = 0; i < 8; ++i) out[2 + i] = "0123456789ABCDEF"[(v >> (28 - 4 * i)) & 15];
    out[10] = '\0';
}

/* The one-line log: "Difficulty Sliders: installed (Sale Prices 2x, Sickness 0.5x)", or
   "... not installed (0x0041E2A8 is not the stock code)", or "... nothing to install". */
static void ds_write_log(HMODULE self, int installed, unsigned int failed, const char *const *names,
                         const int *tenths, int count) {
    wchar_t path[1024];
    char line[512], number[16];
    DWORD written;
    HANDLE file;
    int len = 0, i, any = 0, first = 1;
    if (!ds_beside(self, DS_LOG, path, 1024)) return;
    for (i = 0; i < count; ++i) any |= tenths[i] != 0;
    if (installed) {
        len = ds_append(line, len, sizeof line, "Difficulty Sliders: installed (");
        for (i = 0; i < count; ++i) {
            if (!tenths[i]) continue;
            if (!first) len = ds_append(line, len, sizeof line, ", ");
            first = 0;
            len = ds_append(line, len, sizeof line, names[i]);
            len = ds_append(line, len, sizeof line, " ");
            ds_number(number, tenths[i]);
            len = ds_append(line, len, sizeof line, number);
        }
        len = ds_append(line, len, sizeof line, ")\r\n");
    } else if (!any) {
        len = ds_append(line, len, sizeof line, "Difficulty Sliders: nothing to install (no slider is ticked)\r\n");
    } else {
        ds_hex(number, failed);
        len = ds_append(line, len, sizeof line, "Difficulty Sliders: not installed (");
        len = ds_append(line, len, sizeof line, number);
        len = ds_append(line, len, sizeof line, " is not the stock code)\r\n");
    }
    file = CreateFileW(path, GENERIC_WRITE, FILE_SHARE_READ, NULL, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
    if (file == INVALID_HANDLE_VALUE) return;
    WriteFile(file, line, (DWORD)len, &written, NULL);
    CloseHandle(file);
}

#endif
