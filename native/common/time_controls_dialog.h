/* Time Controls' Windows dialog, shared by the Fish and Plant Tycoon "Time Controls.dll".

   tc_show() shows a small modal dialog built in memory (no resources), as Time Warp's
   (time_warp_popup.h): a status line, Pause and Resume, one radio button for each speed and
   Close.  A speed or Pause / Resume is applied at once, through the game's callbacks, and the
   dialog shows the result; Close (or Esc) only closes it.  It is parented to the game's window,
   so it stays in front of it, and SDL is asked not to minimise a fullscreen game when the dialog
   takes the focus (as time_warp_popup.h does). */
#ifndef FTFP_TIME_CONTROLS_DIALOG_H
#define FTFP_TIME_CONTROLS_DIALOG_H

#include <windows.h>
#include <wchar.h>
#include "scroll_both.h"

#define TC_MAX_SPEEDS 6
#define TC_STATUS 200
#define TC_PAUSE 201
#define TC_RESUME 202
#define TC_SPEED 210                       /* TC_SPEED + i: speed i's radio button */

typedef struct tc_speed {
    int value;                             /* the game's speed field for it */
    const wchar_t *label;                  /* the radio button's text */
    const wchar_t *name;                   /* in the status line: "Time runs at <name>." */
} tc_speed;

typedef struct tc_game {
    const tc_speed *speeds;
    int count;
    /* The speed now: its index in speeds (-1 for a value that is none of them), and *paused. */
    int (*current)(int *paused);
    void (*choose)(int index);             /* run at speed index (this also resumes) */
    void (*pause)(int on);                 /* 1 pause, 0 resume */
} tc_game;

typedef int (__cdecl *tc_sdl_hint_fn)(const char *name, const char *value);

static HWND tc_game_window(void) {
    HWND h = GetActiveWindow();
    if (h == NULL) h = GetForegroundWindow();
    return h;
}

static void tc_keep_game_open(void) {
    HMODULE sdl = GetModuleHandleW(L"SDL2.dll");
    tc_sdl_hint_fn hint;
    if (sdl == NULL) return;
    hint = (tc_sdl_hint_fn)GetProcAddress(sdl, "SDL_SetHint");
    if (hint != NULL) hint("SDL_VIDEO_MINIMIZE_ON_FOCUS_LOSS", "0");
}

static void tc_refresh(HWND dlg, const tc_game *g) {
    wchar_t text[160];
    int paused = 0, at = g->current(&paused), i;
    const wchar_t *name = at >= 0 ? g->speeds[at].name : L"a speed of its own";
    HWND on = GetDlgItem(dlg, paused ? TC_RESUME : TC_PAUSE), off = GetDlgItem(dlg, paused ? TC_PAUSE : TC_RESUME);
    if (paused) _snwprintf_s(text, 160, _TRUNCATE, L"Time is paused. Resume goes on at %s.", name);
    else _snwprintf_s(text, 160, _TRUNCATE, L"Time runs at %s.", name);
    SetDlgItemTextW(dlg, TC_STATUS, text);
    EnableWindow(on, TRUE);
    /* A disabled button can't keep the focus (Tab, Esc and Enter would do nothing): hand it to the
       other one first, through the dialog manager so the default button follows. */
    if (GetFocus() == off) SendMessageW(dlg, WM_NEXTDLGCTL, (WPARAM)on, TRUE);
    EnableWindow(off, FALSE);
    for (i = 0; i < g->count; ++i) CheckDlgButton(dlg, TC_SPEED + i, i == at ? BST_CHECKED : BST_UNCHECKED);
}

static INT_PTR CALLBACK tc_proc(HWND dlg, UINT msg, WPARAM wp, LPARAM lp) {
    const tc_game *g;
    int id;
    switch (msg) {
    case WM_INITDIALOG:
        SetWindowLongPtrW(dlg, DWLP_USER, lp);
        scroll_both_attach(dlg);                       /* both bars, always shown, and resizable */
        tc_refresh(dlg, (const tc_game *)lp);
        SetForegroundWindow(dlg);
        return TRUE;
    case WM_COMMAND:
        g = (const tc_game *)GetWindowLongPtrW(dlg, DWLP_USER);
        id = LOWORD(wp);
        if (id == IDCANCEL || id == IDOK) {
            EndDialog(dlg, 0);
            return TRUE;
        }
        if (g == NULL || HIWORD(wp) != BN_CLICKED) break;
        if (id == TC_PAUSE || id == TC_RESUME) {
            g->pause(id == TC_PAUSE);
        } else if (id >= TC_SPEED && id < TC_SPEED + g->count) {
            g->choose(id - TC_SPEED);
        } else {
            break;
        }
        tc_refresh(dlg, g);
        return TRUE;
    }
    return FALSE;
}

/* --- the dialog template, in memory -------------------------------------- */

typedef struct tc_template { WORD buf[1024]; int at; } tc_template;

static void tc_word(tc_template *t, WORD w) { if (t->at < 1024) t->buf[t->at++] = w; }
static void tc_dword(tc_template *t, DWORD d) { tc_word(t, LOWORD(d)); tc_word(t, HIWORD(d)); }
static void tc_text(tc_template *t, const wchar_t *s) { do { tc_word(t, *s); } while (*s++); }
static void tc_align(tc_template *t) { if (t->at & 1) tc_word(t, 0); }

static void tc_item(tc_template *t, DWORD style, short x, short y, short cx, short cy, WORD id, WORD cls,
                    const wchar_t *text) {
    tc_align(t);
    tc_dword(t, style | WS_CHILD | WS_VISIBLE);
    tc_dword(t, 0);
    tc_word(t, (WORD)x); tc_word(t, (WORD)y); tc_word(t, (WORD)cx); tc_word(t, (WORD)cy);
    tc_word(t, id);
    tc_word(t, 0xFFFF); tc_word(t, cls);              /* 0x80 button, 0x82 static */
    tc_text(t, text);
    tc_word(t, 0);                                     /* no creation data */
}

#define TC_ROW 13
#define TC_WIDTH 200

/* The dialog, until the player closes it.  The speeds go one under the other, under Pause / Resume. */
static void tc_show(const tc_game *g) {
    static tc_template t;
    int i, count = g->count > TC_MAX_SPEEDS ? TC_MAX_SPEEDS : g->count;
    short y, height = (short)(64 + count * TC_ROW + 26);
    t.at = 0;
    tc_dword(&t, DS_MODALFRAME | DS_SETFONT | DS_CENTER | WS_POPUP | WS_CAPTION | WS_SYSMENU | DS_SETFOREGROUND
                 | WS_THICKFRAME | WS_HSCROLL | WS_VSCROLL);   /* both bars and a sizing border (scroll_both.h) */
    tc_dword(&t, WS_EX_TOPMOST);
    tc_word(&t, (WORD)(5 + count));                    /* status, Pause, Resume, the label, the speeds, Close */
    tc_word(&t, 0); tc_word(&t, 0); tc_word(&t, TC_WIDTH); tc_word(&t, (WORD)height);
    tc_word(&t, 0);                                    /* no menu */
    tc_word(&t, 0);                                    /* default class */
    tc_text(&t, L"Time Controls");
    tc_word(&t, 9);
    tc_text(&t, L"Segoe UI");
    tc_item(&t, SS_LEFT, 8, 8, TC_WIDTH - 16, 18, TC_STATUS, 0x82, L"");
    tc_item(&t, BS_PUSHBUTTON | WS_TABSTOP | WS_GROUP, 8, 30, 60, 15, TC_PAUSE, 0x80, L"Pause");
    tc_item(&t, BS_PUSHBUTTON | WS_TABSTOP, 74, 30, 60, 15, TC_RESUME, 0x80, L"Resume");
    tc_item(&t, SS_LEFT | WS_GROUP, 8, 52, TC_WIDTH - 16, 10, 0xFFFF, 0x82, L"Speed:");
    for (i = 0, y = 64; i < count; ++i, y = (short)(y + TC_ROW)) {
        tc_item(&t, BS_RADIOBUTTON | WS_TABSTOP | (i == 0 ? WS_GROUP : 0), 16, y, TC_WIDTH - 24, 11,
                (WORD)(TC_SPEED + i), 0x80, g->speeds[i].label);
    }
    tc_item(&t, BS_DEFPUSHBUTTON | WS_TABSTOP | WS_GROUP, TC_WIDTH - 58, (short)(height - 21), 50, 15, IDCANCEL,
            0x80, L"Close");
    tc_keep_game_open();
    DialogBoxIndirectParamW(GetModuleHandleW(NULL), (LPCDLGTEMPLATEW)t.buf, tc_game_window(), tc_proc, (LPARAM)g);
}

#endif
