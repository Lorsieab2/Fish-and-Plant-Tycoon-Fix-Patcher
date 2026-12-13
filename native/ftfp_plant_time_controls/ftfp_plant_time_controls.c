/* Time Controls -- more game speeds and a pause, in Plant Tycoon.

   WHAT.  The Main Menu's Options dialog gets a second button on its Done row, "Time Controls...",
   in the same art as Done (widePTButton02.png, sprite 0xB6, 3 frames of 163 x 39: normal, under the
   mouse, pressed), 23 px right of Done.  It opens a small Windows dialog
   (../common/time_controls_dialog.h): a status line, Pause and Resume, and the speeds -- the game's
   own Slow, Normal and Fast (5x), and a new 10x.  A save never holds 10x: it holds Normal.

   THE SPEED (all read from the vanilla executable).  state+0x534 (the game state, [0x49333C]) holds
   real minutes per age unit: 15 Slow, 10 Normal, 2 Fast; the age tick divides by it (0x42E000,
   fidiv), so 1 is 10x and the fastest there is (0 is no age at all, an infinite one).  Stop Time
   adds 9999 to it (0x42C269) and the greenhouse's Space key adds or takes away 9999 (0x4232F0), so
   9999 or more is stopped and the speed underneath is kept.  The catch-up after a load has no cap: a
   save holding 1 would replay a week away at 10x.  So no save ever holds it.

   THE HOOKS.  All checked and written, or none (../ftfp_ds_fish/install_sites.h); every one is a
   table slot holding its stock function or another companion's wrapper, which is then chained:
     * 0x469240, the greenhouse screen's tick (0x428810; Extra Greenhouses' wrapper is chained): a
       running speed of 0 or less (none of the game's own) becomes Normal;
     * 0x467D6C, the game state's Save slot (0x41D120; Prune Zoom's wrapper is chained): a game slot
       (any but 0, the settings) saved at a speed that is none of 2, 10 and 15 is written holding
       Normal, plus 9999 when stopped, and the live value is put back after;
     * 0x467D68, the game state's Load slot (0x41EE00): after a game slot loads (al = 1), a speed
       that is none of 2, 10 and 15 becomes Normal, staying stopped when it was;
     * 0x469418, the Options dialog's draw (0x42B710): it draws the speed radios only at exactly 15,
       10, 2 or 9999 and more (0x42B887-0x42BA5A), so at 10x the four blank radios
       ([dialog+0x90]) are drawn here, as the stock draw does (0x409080), and then the button
       (0x4208F0 with the dialog's sprites [dialog+0xB0]) and its label (0x4092A0, the dialog's
       graphics [dialog+0xA0], font 0, the game's text colour [0x493C70]); the button's place
       follows Done's control ([dialog+0xD0], its rectangle by its table's +8, 0x4014F0);
     * 0x4693EC, the Options dialog's mouse (0x42BF70, thiscall (type, x, y), 1 move, 2 press,
       3 release, screen pixels, as its own rectangles are): moves light the button, a press on it
       stays here, and the release on it opens the dialog.

   THE DIALOG'S SPEEDS.  Each is written as Options does it (0x42C25B-0x42C319): the plants' update
   (0x41D810) first settles the time so far at the old speed (when [state+0x30] is set), then the
   new value.  Pause adds 9999 and Resume takes it away (0 becomes Normal), as the Space key does,
   each after the same settling, so paused time is thrown away by the update and never aged.

   INSTALL.  "Time Controls.dll" is a loader tail (src/ds_fish_loader.py): the startup loader loads it
   after every companion that is not a loader tail (other tails, such as Translations.dll, may load
   after it; no other tail changes a place it chains).  "Time Controls.log" beside the DLL says whether it was
   installed. */
#include <windows.h>
#include "../ftfp_ds_fish/install_sites.h"
#include "../common/time_controls_dialog.h"

#define AT(base, offset, type) (*(type *)((char *)(base) + (offset)))

#define STATE_GLOBAL 0x0049333Cu
#define S_SPEED 0x534
#define S_STARTED 0x30
#define PAUSED 9999                        /* added to the speed while stopped */
#define NORMAL 10
#define SLOT_SETTINGS 0

#define D_STATE 0x78
#define D_X 0x7C                           /* the dialog's drawing origin */
#define D_Y 0x84
#define D_BLANK 0x90                       /* radioblank.png */
#define D_GRAPHICS 0xA0
#define D_SPRITES 0xB0
#define D_DONE 0xD0                        /* Done's button control */
#define RADIO_X 200                        /* + 116 a radio; y + 369 (0x42B8AA) */
#define RADIO_STEP 116
#define RADIO_Y 369

#define BUTTON_SPRITE 0xB6                 /* widePTButton02.png */
#define BUTTON_GAP 23
#define BUTTON_W 163
#define BUTTON_H 39
#define LABEL_H 21

#define MOUSE_MOVE 1
#define MOUSE_PRESS 2
#define MOUSE_RELEASE 3

#define TICK_SLOT_VA 0x00469240u
#define TICK_STOCK 0x00428810u
#define SAVE_SLOT_VA 0x00467D6Cu
#define SAVE_STOCK 0x0041D120u
#define LOAD_SLOT_VA 0x00467D68u
#define LOAD_STOCK 0x0041EE00u
#define DRAW_SLOT_VA 0x00469418u
#define DRAW_STOCK 0x0042B710u
#define CLICK_SLOT_VA 0x004693ECu
#define CLICK_STOCK 0x0042BF70u

typedef int (__fastcall *tick_fn)(void *scene, int edx);
typedef int (__fastcall *slot_fn)(char *state, int edx, int slot);
typedef void (__fastcall *draw_fn)(char *dialog, int edx);
typedef int (__fastcall *click_fn)(char *dialog, int edx, int type, int x, int y);
typedef void (__fastcall *update_fn)(char *state, int edx);
typedef void (__fastcall *rect_fn)(void *control, int edx, int *rect);
typedef void (__fastcall *image_fn)(void *graphics, int edx, void *image, int x, int y);
typedef void (__fastcall *sprite_fn)(void *sprites, int edx, int id, int frame, int x, int y, float alpha, int percent,
                                     int centre);
typedef void (__fastcall *text_fn)(void *graphics, int edx, const char *text, int x, int y, unsigned int colour, int font);
typedef int (__fastcall *width_fn)(void *font, void *edx, const char *text, float scale);

static const update_fn update_plants = (update_fn)0x0041D810u;
static const image_fn draw_image = (image_fn)0x00409080u;
static const sprite_fn draw_sprite = (sprite_fn)0x004208F0u;
static const text_fn draw_text = (text_fn)0x004092A0u;
static const width_fn text_width = (width_fn)0x00402380u;
#define TEXT_COLOUR (*(const unsigned int *)(UINT_PTR)0x00493C70u)

static tick_fn next_tick = NULL;
static slot_fn next_save = NULL, next_load = NULL;
static draw_fn next_draw = NULL;
static click_fn next_click = NULL;

static HMODULE self_module;

static const char LABEL[] = "Time Controls...";

/* ------------------------------------------------------------------ the speed */

static char *live_state(void) { return *(char *volatile *)(UINT_PTR)STATE_GLOBAL; }

static int is_stock(int v) { return v == 2 || v == NORMAL || v == 15; }

static int base_of(int v) { return v >= PAUSED ? v - PAUSED : v; }

/* The time so far, at the speed it ran at, as Options does before it changes the speed. */
static void settle(char *state) {
    if (AT(state, S_STARTED, int) != 0) update_plants(state, 0);
}

/* A save holds, and a load leaves, only the game's own speeds: Normal for any other, still stopped
   when it was. */
static int stock_speed(int v) {
    int stopped = v >= PAUSED, base = base_of(v);
    return is_stock(base) ? v : NORMAL + (stopped ? PAUSED : 0);
}

/* Pause (0), Resume (-1) or run at a speed value: the dialog's actions, and the tests'. */
int __stdcall FtfpTimeControlsSet(int request) {
    char *state = live_state();
    if (state == NULL) return 0;
    __try {
        int f = AT(state, S_SPEED, int);
        if (request == 0) {
            if (f < PAUSED) {
                settle(state);
                AT(state, S_SPEED, int) += PAUSED;
            }
        } else if (request == -1) {
            if (f >= PAUSED) {
                settle(state);
                AT(state, S_SPEED, int) -= PAUSED;
                if (AT(state, S_SPEED, int) <= 0) AT(state, S_SPEED, int) = NORMAL;
            }
        } else if (request == 1 || is_stock(request)) {
            settle(state);
            AT(state, S_SPEED, int) = request;
        }
        return AT(state, S_SPEED, int);
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        return 0;
    }
}

/* ------------------------------------------------------------------ the dialog */

static const tc_speed SPEEDS[] = {
    { 15, L"Slow", L"Slow speed" },
    { NORMAL, L"Normal", L"Normal speed" },
    { 2, L"Fast (5x)", L"Fast speed (5x)" },
    { 1, L"10x (new)", L"10x speed" },
};
#define SPEED_COUNT ((int)(sizeof SPEEDS / sizeof SPEEDS[0]))

static int dialog_current(int *paused) {
    char *state = live_state();
    int f, i;
    *paused = 0;
    if (state == NULL) return -1;
    f = AT(state, S_SPEED, int);
    *paused = f >= PAUSED;
    f = base_of(f);
    for (i = 0; i < SPEED_COUNT; ++i) {
        if (SPEEDS[i].value == f) return i;
    }
    return -1;
}

static void dialog_choose(int index) { FtfpTimeControlsSet(SPEEDS[index].value); }
static void dialog_pause(int on) { FtfpTimeControlsSet(on ? 0 : -1); }

static const tc_game GAME = { SPEEDS, SPEED_COUNT, dialog_current, dialog_choose, dialog_pause };

/* ------------------------------------------------------------------ the hooks */

/* The greenhouse's tick (0x469240; thiscall scene, no arguments). */
static int __fastcall on_tick(void *scene, int edx) {
    char *state = live_state();
    (void)edx;
    __try {
        if (state != NULL && AT(state, S_SPEED, int) <= 0) AT(state, S_SPEED, int) = NORMAL;
    } __except (EXCEPTION_EXECUTE_HANDLER) {
    }
    return next_tick(scene, 0);
}

/* The game state's Save (thiscall state, slot; ret 4). */
static int __fastcall on_save(char *state, int edx, int slot) {
    int live = 0, swapped = 0, r = 0;
    (void)edx;
    __try {
        if (state != NULL && slot != SLOT_SETTINGS) {
            live = AT(state, S_SPEED, int);
            if (stock_speed(live) != live) {
                AT(state, S_SPEED, int) = stock_speed(live);
                swapped = 1;
            }
        }
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        swapped = 0;
    }
    __try {
        r = next_save(state, 0, slot);
    } __finally {
        if (swapped) AT(state, S_SPEED, int) = live;
    }
    return r;
}

/* The game state's Load (thiscall state, slot; ret 4; al = loaded). */
static int __fastcall on_load(char *state, int edx, int slot) {
    int r = next_load(state, 0, slot);
    (void)edx;
    __try {
        if ((r & 0xFF) != 0 && state != NULL && slot != SLOT_SETTINGS) {
            AT(state, S_SPEED, int) = stock_speed(AT(state, S_SPEED, int));
        }
    } __except (EXCEPTION_EXECUTE_HANDLER) {
    }
    return r;
}

/* The button on the screen: Done's rectangle (its table's +8: left, top, right, bottom), moved right. */
static int button_rect(char *dialog, RECT *r) {
    void *done = AT(dialog, D_DONE, void *);
    int done_rect[4] = { 0, 0, 0, 0 };
    if (done == NULL) return 0;
    ((rect_fn)AT(AT(done, 0, char *), 8, void *))(done, 0, done_rect);
    r->left = done_rect[2] + BUTTON_GAP;
    r->top = done_rect[1];
    r->right = r->left + BUTTON_W;
    r->bottom = r->top + BUTTON_H;
    return 1;
}

static int hovered = 0, pressed = 0;

static int inside(const RECT *r, int x, int y) { return x >= r->left && x < r->right && y >= r->top && y < r->bottom; }

/* The Options dialog's draw (thiscall dialog): the stock draw, the blank radios at 10x, the button. */
static void __fastcall on_draw(char *dialog, int edx) {
    (void)edx;
    next_draw(dialog, 0);
    __try {
        char *state = AT(dialog, D_STATE, char *);
        void *graphics = AT(dialog, D_GRAPHICS, void *), *sprites = AT(dialog, D_SPRITES, void *);
        char *inner;
        RECT r;
        int f, k, w = 0, x, y;
        if (state == NULL || graphics == NULL) return;
        f = AT(state, S_SPEED, int);
        if (f < PAUSED && !is_stock(f)) {
            for (k = 0; k < 4; ++k) {
                draw_image(graphics, 0, AT(dialog, D_BLANK, void *), AT(dialog, D_X, int) + RADIO_X + k * RADIO_STEP,
                           AT(dialog, D_Y, int) + RADIO_Y);
            }
        }
        if (sprites == NULL || !button_rect(dialog, &r)) return;
        draw_sprite(sprites, 0, BUTTON_SPRITE, pressed && hovered ? 2 : hovered ? 1 : 0, r.left, r.top, 1.0f, 100, 0);
        inner = AT(graphics, 0, char *);
        if (inner != NULL && AT(inner, 0x5C, void *) != NULL) w = text_width(AT(inner, 0x5C, void *), NULL, LABEL, 1.0f);
        x = r.left + (BUTTON_W - w) / 2;
        y = r.top + (BUTTON_H - LABEL_H) / 2;
        draw_text(graphics, 0, LABEL, x, y, TEXT_COLOUR, 0);
    } __except (EXCEPTION_EXECUTE_HANDLER) {
    }
}

/* The Options dialog's mouse (thiscall dialog, type, x, y; ret 0xC). */
static int __fastcall on_click(char *dialog, int edx, int type, int x, int y) {
    RECT r;
    int in = 0, r_next;
    (void)edx;
    __try {
        in = button_rect(dialog, &r) && inside(&r, x, y);
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        in = 0;
    }
    if (type == MOUSE_MOVE) hovered = in;
    if (type == MOUSE_PRESS && in) {
        pressed = 1;
        return 0;
    }
    r_next = next_click(dialog, 0, type, x, y);
    if (type == MOUSE_RELEASE && pressed) {
        pressed = 0;
        if (in) {
            __try {
                tc_show(&GAME);
            } __except (EXCEPTION_EXECUTE_HANDLER) {
            }
            hovered = 0;
        }
    }
    return r_next;
}

/* ------------------------------------------------------------------ installing */

#define SITES 5
static ftfp_site_write writes[SITES];
static unsigned char kept[SITES][4];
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
        installed = table_slot(0, TICK_SLOT_VA, TICK_STOCK, (void **)&next_tick, CODE(on_tick))
                 && table_slot(1, SAVE_SLOT_VA, SAVE_STOCK, (void **)&next_save, CODE(on_save))
                 && table_slot(2, LOAD_SLOT_VA, LOAD_STOCK, (void **)&next_load, CODE(on_load))
                 && table_slot(3, DRAW_SLOT_VA, DRAW_STOCK, (void **)&next_draw, CODE(on_draw))
                 && table_slot(4, CLICK_SLOT_VA, CLICK_STOCK, (void **)&next_click, CODE(on_click))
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
