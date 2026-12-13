/* Time Controls -- more game speeds and a pause, in Fish Tycoon.

   WHAT.  The Main Menu's Options popup grows 52 px and gets a "Time Controls..." button under its
   speed radios.  It opens a small Windows dialog (../common/time_controls_dialog.h): a status line,
   Pause and Resume, and the speeds -- the game's own 1/2, Normal and 2x, and two new ones, 5x and
   10x.  A save never holds 5x or 10x: it holds Normal, as Virtual Villagers' Time Controls do.

   THE SPEED (all read from the vanilla executable).  state+0x1E168 (the game state, [0x45ABDC]) holds
   real minutes per age step: 15 (1/2), 10 (Normal), 5 (2x); above 100 is stopped, and Stop Time writes
   9999.  The fish update (0x41FE70) makes bank / 60 / speed age steps (0x41FFFF, div) and research the
   same (0x420953), so 2 is 5x and 1 is 10x, the fastest there is (0 would divide by zero).  At a
   value that is none of the stock ones the catch-up cap is Normal's 7 hours (0x41FF31-0x41FF57), but a
   bank over 72 hours is cut to 72 hours at any speed (0x41FF1D): a save holding 1 would replay up to
   72 x 60 = 4320 age steps when loaded.  So no save ever holds 1 or 2.

   THE HOOKS.  All checked and written, or none (../ftfp_ds_fish/install_sites.h):
     * 0x443A74, the tank screen's update slot (0x422180): before the stock update, a value the game
       wrote itself (Options, the tutorial's 2x 0x421976, a new game, a load) is adopted as the speed
       Resume goes back to; a stray value that is none of the speeds becomes Normal;
     * 0x4424D4, the game state's Save slot (0x419100; DS Store Items', Extra Tanks' and Extra Supply
       Slots' wrappers are chained), and the quit save's direct call at 0x41A663 (the same three
       chained): a game slot (not 0, the settings, nor 11) saved at 5x or 10x is written holding Normal
       (10), and the live value is put back after;
     * 0x4424D0, the game state's Load slot (0x41AE70, chained the same way): after a game slot loads,
       a speed that is none of 5, 10, 15 and 9999 becomes Normal (a paused save stays paused);
     * 0x443AC4, the Options popup's OnCommand (0x422F10): at 5x or 10x none of its speed radios is
       checked, and OK would write the stale stack value 8 (0x42302A, the event code): it is undone;
     * 0x443ABC, the popup's mouse slot (stock 0x401040, "not mine"): the popup is a window that
       registers itself with the input dispatcher when shown (0x401D00 -> 0x40AC30 -> 0x402260,
       newest first), which calls its slot with (type, x, y) in screen pixels, 1 move, 2 press,
       3 release (0x4021A7); a press and release on the button open the dialog;
     * 0x443AD4, the popup's overlay slot (stock 0x41B5F0, a bare ret), run every frame of its modal
       loop after its controls (0x401D00 -> 0x401E20 -> 0x40AC90): the button is drawn there, the
       label in the game's font, white, yellow under the mouse;
     * seven immediates in the popup's constructor (0x422530, its only caller 0x41CC7D): its height
       350 -> 402 (0x422578, re-centred by 0x401D90 at y 99; and 0x422625, which places OK / Cancel
       from the bottom), and the Fullscreen header 230 -> 282 (0x422CE6) and its two radios
       256 -> 308 (0x422D39, 0x422D95, 0x422E2F, 0x422E3E).  The controls are placed relative to the
       popup (0x401530), so everything above the speed rows stays where it was in the popup, and
       the button gets the 52 px under them.

   THE DIALOG'S SPEEDS.  Choosing a speed writes it as Options does: from stopped, every fish's banked
   time is cleared first, as Options' OK does (0x423041-0x4230CF), so paused time is never aged.
   Pause writes 9999 (Stop Time), remembering the speed; Resume puts it back.  While the Options popup
   is open its radios are set to match, so its OK keeps the dialog's choice.

   INSTALL.  "Time Controls.dll" is a loader tail (src/ds_fish_loader.py): the startup loader loads it
   after every companion that is not a loader tail (other tails, such as Translations.dll, may load
   after it; no other tail changes a place it chains).  "Time Controls.log" beside the DLL says whether it was
   installed. */
#include <windows.h>
#include "../ftfp_ds_fish/install_sites.h"
#include "../common/time_controls_dialog.h"

#define AT(base, offset, type) (*(type *)((char *)(base) + (offset)))

#define STATE_GLOBAL 0x0045ABDCu
#define S_SPEED 0x1E168
#define STOPPED 100                        /* above this, time is stopped */
#define PAUSED 9999                        /* what Stop Time writes */
#define NORMAL 10
#define SLOT_SETTINGS 0
#define SLOT_EXTRA 11

#define CODE_COMMAND 8
#define ID_OK 1
#define RADIO_FIRST 8                      /* 8 Stop Time, 9 1/2, 10 Normal, 11 2x */
#define RADIO_LAST 11

#define MOUSE_MOVE 1
#define MOUSE_PRESS 2
#define MOUSE_RELEASE 3

/* The button, relative to the popup (270 x 402 once grown): under the speed rows (they end at 216). */
#define BUTTON_LEFT 60
#define BUTTON_TOP 222
#define BUTTON_W 150
#define BUTTON_H 45
#define GROW 52
#define WHITE 0xFFFFFFFFu
#define YELLOW 0xFF40D0FFu                 /* the game's yellow captions; the draw takes 0xAABBGGRR */
#define SHADOW 0xFF000000u

#define TICK_SLOT_VA 0x00443A74u
#define TICK_STOCK 0x00422180u
#define SAVE_SLOT_VA 0x004424D4u
#define SAVE_STOCK 0x00419100u
#define LOAD_SLOT_VA 0x004424D0u
#define LOAD_STOCK 0x0041AE70u
#define COMMAND_SLOT_VA 0x00443AC4u
#define COMMAND_STOCK 0x00422F10u
#define MOUSE_SLOT_VA 0x00443ABCu
#define MOUSE_STOCK 0x00401040u
#define OVERLAY_SLOT_VA 0x00443AD4u
#define OVERLAY_STOCK 0x0041B5F0u
#define SAVE_CALL_SITE_VA 0x0041A663u
static const unsigned char SAVE_CALL_SITE[5] = { 0xE8, 0x98, 0xEA, 0xFF, 0xFF };          /* call 0x419100 */
/* The Options popup's constructor: each a whole instruction, its 32-bit immediate at +1. */
#define HEIGHT_SITE_VA 0x00422578u
static const unsigned char HEIGHT_SITE[5] = { 0x68, 0x5E, 0x01, 0x00, 0x00 };             /* push 350 */
#define BOTTOM_SITE_VA 0x00422625u
static const unsigned char BOTTOM_SITE[5] = { 0xBD, 0x5E, 0x01, 0x00, 0x00 };             /* mov ebp, 350 */
#define FULLSCREEN_SITE_VA 0x00422CE6u
static const unsigned char FULLSCREEN_SITE[5] = { 0xB8, 0xE6, 0x00, 0x00, 0x00 };         /* mov eax, 230 */
#define WINDOWED_SITE_VA 0x00422D39u
#define FULL_SITE_VA 0x00422D95u
static const unsigned char RADIO_MOV_SITE[5] = { 0xB8, 0x00, 0x01, 0x00, 0x00 };          /* mov eax, 256 */
#define WINDOWED_POS_SITE_VA 0x00422E2Fu
#define FULL_POS_SITE_VA 0x00422E3Eu
static const unsigned char RADIO_PUSH_SITE[5] = { 0x68, 0x00, 0x01, 0x00, 0x00 };         /* push 256 */

typedef int (__fastcall *tick_fn)(void *scene, int edx);
typedef int (__fastcall *slot_fn)(char *state, int edx, int slot);
typedef int (__fastcall *command_fn)(char *popup, int edx, int code, int id);
typedef int (__fastcall *mouse_fn)(char *popup, int edx, int type, int x, int y);
typedef void (__fastcall *overlay_fn)(char *popup, int edx);
typedef void *(__fastcall *control_fn)(char *window, int edx, int id);
typedef int (__fastcall *checked_fn)(void *radio, int edx);
typedef void (__fastcall *check_fn)(void *radio, int edx, int on);
typedef void *(__cdecl *getter_fn)(void);
typedef void *(__fastcall *font_fn)(void *fonts, int edx, int index);
typedef int (__fastcall *width_fn)(void *font, void *edx, const char *text, float scale);
typedef void (__fastcall *text_fn)(void *graphics, int edx, const char *text, int x, int y, unsigned int colour,
                                   void *font);

static const control_fn get_control = (control_fn)0x0040AA30u;   /* a window's control by its id */
static const checked_fn radio_checked = (checked_fn)0x0040A360u;
static const check_fn radio_check = (check_fn)0x0040A350u;
static const getter_fn game_graphics = (getter_fn)0x00407900u;
static const getter_fn font_manager = (getter_fn)0x00418210u;
static const font_fn font_get = (font_fn)0x004181F0u;           /* 0: the popup's own font */
static const width_fn text_width = (width_fn)0x004023D0u;
static const text_fn draw_text = (text_fn)0x00408B80u;          /* (text, x, y, colour, font) */

static tick_fn next_tick = NULL;
static slot_fn next_save = NULL, next_save_call = NULL, next_load = NULL;
static command_fn next_command = NULL;
static mouse_fn next_mouse = NULL;
static overlay_fn next_overlay = NULL;

static HMODULE self_module;

static const char LABEL[] = "Time Controls...";

/* ------------------------------------------------------------------ the speed */

static int last_seen = NORMAL;            /* the field as this DLL last wrote or adopted it */
static int resume_to = NORMAL;            /* the speed Resume goes back to */
static char *open_popup = NULL;           /* the Options popup the dialog was opened from */

static char *live_state(void) { return *(char *volatile *)(UINT_PTR)STATE_GLOBAL; }

static int is_stock(int v) { return v == 5 || v == NORMAL || v == 15; }
static int is_speed(int v) { return is_stock(v) || v == 1 || v == 2; }

/* A value the game wrote itself is adopted: Resume goes back to it.  A running value that is none of
   the speeds (a stray) becomes Normal. */
static void adopt(char *state) {
    int f = AT(state, S_SPEED, int);
    if (f == last_seen) return;
    if (f <= STOPPED) {
        if (!is_speed(f)) AT(state, S_SPEED, int) = f = NORMAL;
        resume_to = f;
    }
    last_seen = f;
}

/* From stopped to running, as Options' OK does it (0x423041-0x4230CF): every fish record of the four
   tanks loses its banked time (+4; its stamp +8 = its last time +0xC), so the paused time is never
   aged.  Also every record of the tanks Extra Tanks.dll holds out of a stock place (its
   FtfpExtraTanksHeld(e), e = 0-2: a tank's block of records, the layout DS Store Items' Time Warp
   reads), whose own update would otherwise age them by the paused time.  As many records a tank as
   the game uses (0x4206B3: 21, or 30 with Bigger tanks), as DS Store Items counts them. */
#define TANK_SLOTS (*(const unsigned char *)(UINT_PTR)0x004206B3u)
#define RECORD_STRIDE 0x288
#define HELD_TANKS 3
typedef unsigned char *(__stdcall *held_fn)(int e);

static void clear_record(char *rec) {
    AT(rec, 0x04, int) = 0;
    AT(rec, 0x08, int) = AT(rec, 0x0C, int);
}

static void clear_banks(char *state) {
    HMODULE tanks = GetModuleHandleW(L"Extra Tanks.dll");
    held_fn held = tanks != NULL ? (held_fn)GetProcAddress(tanks, "FtfpExtraTanksHeld") : NULL;
    int tank, k, e, slots = TANK_SLOTS;
    if (slots < 21 || slots > 30) slots = 21;
    for (tank = 0; tank < 4; ++tank) {
        for (k = 0; k < slots; ++k) clear_record(state + 0x390 + tank * 0x51EC + k * RECORD_STRIDE);
    }
    for (e = 0; held != NULL && e < HELD_TANKS; ++e) {
        unsigned char *b = held(e);
        if (b == NULL) break;
        for (k = 0; k < slots; ++k) clear_record((char *)b + k * RECORD_STRIDE);
    }
}

/* The open Options popup's radios follow the field, so its OK keeps what the dialog chose. */
static void sync_radios(char *state) {
    static const int VALUES[4] = { PAUSED, 15, NORMAL, 5 };   /* radios 8-11 */
    int f = AT(state, S_SPEED, int), id;
    if (open_popup == NULL) return;
    for (id = RADIO_FIRST; id <= RADIO_LAST; ++id) {
        void *radio = get_control(open_popup, 0, id);
        if (radio != NULL) radio_check(radio, 0, VALUES[id - RADIO_FIRST] == (f > STOPPED ? PAUSED : f));
    }
}

static void run_at(char *state, int v) {
    if (AT(state, S_SPEED, int) > STOPPED) clear_banks(state);
    AT(state, S_SPEED, int) = v;
    last_seen = resume_to = v;
}

static void set_paused(char *state, int on) {
    int f = AT(state, S_SPEED, int);
    if (on && f <= STOPPED) {
        if (is_speed(f)) resume_to = f;
        AT(state, S_SPEED, int) = last_seen = PAUSED;
    } else if (!on && f > STOPPED) {
        run_at(state, is_speed(resume_to) ? resume_to : NORMAL);
    }
}

/* Pause (0), Resume (-1) or run at a speed value: the dialog's actions, and the tests'. */
int __stdcall FtfpTimeControlsSet(int request) {
    char *state = live_state();
    if (state == NULL) return 0;
    __try {
        adopt(state);
        if (request == 0) set_paused(state, 1);
        else if (request == -1) set_paused(state, 0);
        else if (is_speed(request)) run_at(state, request);
        sync_radios(state);
        return AT(state, S_SPEED, int);
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        return 0;
    }
}

/* ------------------------------------------------------------------ the dialog */

static const tc_speed SPEEDS[] = {
    { 15, L"1/2 speed", L"1/2 speed" },
    { NORMAL, L"Normal", L"Normal speed" },
    { 5, L"2x speed", L"2x speed" },
    { 2, L"5x speed (new)", L"5x speed" },
    { 1, L"10x speed (new)", L"10x speed" },
};
#define SPEED_COUNT ((int)(sizeof SPEEDS / sizeof SPEEDS[0]))

static int dialog_current(int *paused) {
    char *state = live_state();
    int f, i;
    *paused = 0;
    if (state == NULL) return -1;
    adopt(state);
    f = AT(state, S_SPEED, int);
    if (f > STOPPED) {
        *paused = 1;
        f = resume_to;
    }
    for (i = 0; i < SPEED_COUNT; ++i) {
        if (SPEEDS[i].value == f) return i;
    }
    return -1;
}

static void dialog_choose(int index) { FtfpTimeControlsSet(SPEEDS[index].value); }
static void dialog_pause(int on) { FtfpTimeControlsSet(on ? 0 : -1); }

static const tc_game GAME = { SPEEDS, SPEED_COUNT, dialog_current, dialog_choose, dialog_pause };

/* ------------------------------------------------------------------ the hooks */

/* The tank screen's update (0x443A74; thiscall scene, no arguments). */
static int __fastcall on_tick(void *scene, int edx) {
    char *state = live_state();
    (void)edx;
    __try {
        if (state != NULL) adopt(state);
    } __except (EXCEPTION_EXECUTE_HANDLER) {
    }
    return next_tick(scene, 0);
}

/* A save (thiscall state, slot; ret 4): a game slot at 5x or 10x is written holding Normal. */
static int save_through(slot_fn next, char *state, int slot) {
    int live = 0, swapped = 0, r = 0;
    __try {
        if (state != NULL && slot != SLOT_SETTINGS && slot != SLOT_EXTRA) {
            live = AT(state, S_SPEED, int);
            if (live <= STOPPED && !is_stock(live)) {
                AT(state, S_SPEED, int) = NORMAL;
                swapped = 1;
            }
        }
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        swapped = 0;
    }
    __try {
        r = next(state, 0, slot);
    } __finally {
        if (swapped) AT(state, S_SPEED, int) = live;
    }
    return r;
}

static int __fastcall on_save(char *state, int edx, int slot) { (void)edx; return save_through(next_save, state, slot); }
static int __fastcall on_save_call(char *state, int edx, int slot) {
    (void)edx;
    return save_through(next_save_call, state, slot);
}

/* A load (thiscall state, slot; ret 4; al = loaded): a speed that is none of the stock ones becomes
   Normal; a paused one stays paused. */
static int __fastcall on_load(char *state, int edx, int slot) {
    int r = next_load(state, 0, slot);
    (void)edx;
    __try {
        if ((r & 0xFF) != 0 && state != NULL && slot != SLOT_SETTINGS && slot != SLOT_EXTRA) {
            int f = AT(state, S_SPEED, int);
            if (!is_stock(f) && f != PAUSED) AT(state, S_SPEED, int) = f = NORMAL;
            if (state == live_state()) {
                last_seen = f;
                resume_to = f <= STOPPED ? f : NORMAL;
            }
        }
    } __except (EXCEPTION_EXECUTE_HANDLER) {
    }
    return r;
}

/* The Options popup's OnCommand (thiscall popup, code, id; ret 8): OK with none of its speed radios
   checked (at 5x or 10x) keeps the speed instead of the stray 8. */
static int __fastcall on_command(char *popup, int edx, int code, int id) {
    char *state = NULL;
    int live = 0, keep = 0, r, radio;
    (void)edx;
    __try {
        if (code == CODE_COMMAND && id == ID_OK && (state = live_state()) != NULL) {
            live = AT(state, S_SPEED, int);
            keep = live == 1 || live == 2;
            for (radio = RADIO_FIRST; keep && radio <= RADIO_LAST; ++radio) {
                void *control = get_control(popup, 0, radio);
                if (control != NULL && (radio_checked(control, 0) & 0xFF) != 0) keep = 0;
            }
        }
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        keep = 0;
    }
    r = next_command(popup, 0, code, id);
    __try {
        if (keep) AT(state, S_SPEED, int) = live;
        if (state != NULL) adopt(state);
    } __except (EXCEPTION_EXECUTE_HANDLER) {
    }
    return r;
}

/* The button's rectangle on the screen: the popup's rectangle (its window data +4: left, top, right,
   bottom; 0x40A960) plus the button's place in it. */
static int button_rect(char *popup, RECT *r) {
    char *data = AT(popup, 4, char *);
    if (data == NULL) return 0;
    r->left = AT(data, 4, int) + BUTTON_LEFT;
    r->top = AT(data, 8, int) + BUTTON_TOP;
    r->right = r->left + BUTTON_W;
    r->bottom = r->top + BUTTON_H;
    return 1;
}

static int hovered = 0, pressed = 0;

static int inside(const RECT *r, int x, int y) { return x >= r->left && x < r->right && y >= r->top && y < r->bottom; }

static void open_dialog(char *popup) {
    char *state = live_state();
    if (state == NULL) return;
    open_popup = popup;
    adopt(state);
    tc_show(&GAME);
    sync_radios(state);
    open_popup = NULL;
}

/* The popup's mouse (thiscall popup, type, x, y; ret 0xC; al = taken). */
static int __fastcall on_mouse(char *popup, int edx, int type, int x, int y) {
    RECT r;
    int in = 0, take = 0, open = 0;
    (void)edx;
    __try {
        in = button_rect(popup, &r) && inside(&r, x, y);
        if (type == MOUSE_MOVE) {
            hovered = in;
        } else if (type == MOUSE_PRESS && in) {
            pressed = take = 1;
        } else if (type == MOUSE_RELEASE && pressed) {
            pressed = 0;
            take = 1;
            open = in;
        }
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        take = open = 0;
    }
    if (open) {
        __try {
            open_dialog(popup);
        } __except (EXCEPTION_EXECUTE_HANDLER) {
            open_popup = NULL;
        }
        hovered = 0;
    }
    return take ? 1 : next_mouse(popup, 0, type, x, y);
}

/* The popup's overlay (thiscall popup), every frame after its controls: the button's label. */
static void __fastcall on_overlay(char *popup, int edx) {
    (void)edx;
    next_overlay(popup, 0);
    __try {
        RECT r;
        void *graphics = game_graphics(), *manager = font_manager(), *font;
        int w, x, y;
        if (graphics == NULL || manager == NULL || (font = font_get(manager, 0, 0)) == NULL || !button_rect(popup, &r)) {
            return;
        }
        w = text_width(font, NULL, LABEL, 1.0f);
        x = r.left + (BUTTON_W - w) / 2 + (pressed && hovered ? 1 : 0);
        y = r.top + (BUTTON_H - 20) / 2 + (pressed && hovered ? 1 : 0);
        draw_text(graphics, 0, LABEL, x + 1, y + 1, SHADOW, font);
        draw_text(graphics, 0, LABEL, x, y, hovered ? YELLOW : WHITE, font);
    } __except (EXCEPTION_EXECUTE_HANDLER) {
    }
}

/* ------------------------------------------------------------------ installing */

#define SITES 14
static ftfp_site_write writes[SITES];
static unsigned char kept[SITES][5];
static int installed = 0;

static int own_folder(wchar_t *out, DWORD cap) {
    wchar_t *slash;
    DWORD n = GetModuleFileNameW(self_module, out, cap);
    if (n == 0 || n >= cap || (slash = wcsrchr(out, L'\\')) == NULL) return 0;
    slash[1] = L'\0';
    return 1;
}

/* Code of another companion DLL from this folder (one that installed before this one). */
static int companion_code(DWORD value) {
    MEMORY_BASIC_INFORMATION info;
    wchar_t mine[1024], theirs[1024];
    wchar_t *slash;
    DWORD n;
    if (VirtualQuery((const void *)(UINT_PTR)value, &info, sizeof info) != sizeof info || info.AllocationBase == NULL
        || (HMODULE)info.AllocationBase == GetModuleHandleW(NULL) || (HMODULE)info.AllocationBase == self_module) {
        return 0;
    }
    n = GetModuleFileNameW((HMODULE)info.AllocationBase, theirs, 1024);
    if (n == 0 || n >= 1024 || (slash = wcsrchr(theirs, L'\\')) == NULL || !own_folder(mine, 1024)) return 0;
    slash[1] = L'\0';
    return lstrcmpiW(mine, theirs) == 0;
}

/* A table slot holding its stock function or another companion's wrapper, which is then chained. */
static int table_slot(int i, unsigned int va, unsigned int stock, void **next, const void *to) {
    DWORD now, target = (DWORD)(UINT_PTR)to;
    if (!ftfp_site_holds(va, (const unsigned char *)(UINT_PTR)va, 4)) return 0;
    now = *(const DWORD *)(UINT_PTR)va;
    if (now != stock && !companion_code(now)) {
        ftfp_failed_site = va;
        return 0;
    }
    memcpy(kept[i], &now, 4);
    *next = (void *)(UINT_PTR)now;
    ftfp_site_imm32(&writes[i], va, 4, kept[i], 0, target);
    return 1;
}

/* A call site holding its stock call or the same call into another companion, which is then chained. */
static int call_site(int i, unsigned int va, const unsigned char *stock, unsigned int stock_target, void **next,
                     const void *to) {
    const unsigned char *at = (const unsigned char *)(UINT_PTR)va;
    DWORD target;
    int rel;
    if (!ftfp_site_holds(va, at, 5) || at[0] != 0xE8) return 0;
    memcpy(&rel, at + 1, 4);
    target = (DWORD)(va + 5 + (unsigned int)rel);
    if (!(memcmp(at, stock, 5) == 0 && target == stock_target) && !companion_code(target)) {
        ftfp_failed_site = va;
        return 0;
    }
    memcpy(kept[i], at, 5);
    *next = (void *)(UINT_PTR)target;
    ftfp_site_branch(&writes[i], va, 5, kept[i], 0xE8, to);
    return 1;
}

static void immediate(int i, unsigned int va, const unsigned char *stock, unsigned int value) {
    ftfp_site_imm32(&writes[i], va, 5, stock, 1, value);
}

static void write_install_log(void) {
    static const char HEX[] = "0123456789ABCDEF";
    static const char HEAD[] = "Time Controls: NOT installed; the code at ";
    static const char TAIL[] = " is not the stock code or another companion's wrapper\r\n";
    wchar_t path[1024];
    wchar_t *slash;
    char line[160];
    DWORD written, n = GetModuleFileNameW(self_module, path, 1024);
    HANDLE file;
    int len = 0, shift;
    const char *text;
    if (installed) {
        for (text = "Time Controls: installed\r\n"; *text; ++text) line[len++] = *text;
    } else {
        for (text = HEAD; *text; ++text) line[len++] = *text;
        line[len++] = '0';
        line[len++] = 'x';
        for (shift = 28; shift >= 0; shift -= 4) line[len++] = HEX[(ftfp_failed_site >> shift) & 0xF];
        for (text = TAIL; *text; ++text) line[len++] = *text;
    }
    if (n == 0 || n >= 1024 || (slash = wcsrchr(path, L'\\')) == NULL || wcslen(path) + 32 >= 1024) return;
    slash[1] = L'\0';
    wcscat_s(path, 1024, L"Time Controls.log");
    file = CreateFileW(path, GENERIC_WRITE, FILE_SHARE_READ, NULL, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
    if (file == INVALID_HANDLE_VALUE) return;
    WriteFile(file, line, (DWORD)len, &written, NULL);
    CloseHandle(file);
}

#define CODE(f) ((const void *)(UINT_PTR)(f))

/* Called once by the executable's startup stub, before WinMain, after every companion that is not a tail. */
int __stdcall FtfpStartup(void) {
    if (installed) return 1;
    __try {
        immediate(7, HEIGHT_SITE_VA, HEIGHT_SITE, 350 + GROW);
        immediate(8, BOTTOM_SITE_VA, BOTTOM_SITE, 350 + GROW);
        immediate(9, FULLSCREEN_SITE_VA, FULLSCREEN_SITE, 230 + GROW);
        immediate(10, WINDOWED_SITE_VA, RADIO_MOV_SITE, 256 + GROW);
        immediate(11, FULL_SITE_VA, RADIO_MOV_SITE, 256 + GROW);
        immediate(12, WINDOWED_POS_SITE_VA, RADIO_PUSH_SITE, 256 + GROW);
        immediate(13, FULL_POS_SITE_VA, RADIO_PUSH_SITE, 256 + GROW);
        installed = table_slot(0, TICK_SLOT_VA, TICK_STOCK, (void **)&next_tick, CODE(on_tick))
                 && table_slot(1, SAVE_SLOT_VA, SAVE_STOCK, (void **)&next_save, CODE(on_save))
                 && table_slot(2, LOAD_SLOT_VA, LOAD_STOCK, (void **)&next_load, CODE(on_load))
                 && table_slot(3, COMMAND_SLOT_VA, COMMAND_STOCK, (void **)&next_command, CODE(on_command))
                 && table_slot(4, MOUSE_SLOT_VA, MOUSE_STOCK, (void **)&next_mouse, CODE(on_mouse))
                 && table_slot(5, OVERLAY_SLOT_VA, OVERLAY_STOCK, (void **)&next_overlay, CODE(on_overlay))
                 && call_site(6, SAVE_CALL_SITE_VA, SAVE_CALL_SITE, SAVE_STOCK, (void **)&next_save_call,
                              CODE(on_save_call))
                 && ftfp_install_sites(writes, SITES);
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        installed = 0;
    }
    write_install_log();
    return installed;
}

int __stdcall FtfpTimeControlsInstalled(void) { return installed; }

BOOL WINAPI DllMain(HINSTANCE instance, DWORD reason, LPVOID reserved) {
    (void)reserved;
    if (reason == DLL_PROCESS_ATTACH) {
        self_module = instance;
        DisableThreadLibraryCalls(instance);
    }
    return TRUE;
}
