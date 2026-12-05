/* The store DLLs' popups, shown by the game itself: its own message box, question box, text field
   and buttons, drawn in its own fonts (the owner, 2026-12: every popup a patch adds uses the
   in-game fonts, never a Windows font).  Shared by the Fish and Plant Tycoon store DLLs; the
   includer defines FTFP_POPUP_FISH or FTFP_POPUP_PLANT first.

   gp_show(parent, GP_TELL / GP_ASK, caption, text) is the game's box with OK, or a question
   (Plant Tycoon: its Yes and No buttons, strings 0x10 / 0x11; Fish Tycoon: the rope box's OK and
   Cancel pictures, as its own "Buy this item?"): 1 for OK / Yes.  The caption is the box's first
   line.  tw_ask_hours(parent, line2) asks how many hours should pass (1-72) in the same box, with
   the game's own number field under the question (typed digits; Plant Tycoon adds the up / down
   arrows of its Set Price of Plant popup); 0 when cancelled.  parent is the screen the game draws
   behind the box (the store, the greenhouse), as the stock code passes it.

   A text is a patcher text in UTF-16 (the Translations DLL points it at the player's translation):
   it is written in the game's text encoding (UTF-8 once "Unicode Text.dll" draws it,
   FtfpUnicodeTextActive, else Windows-1252) and wrapped at word ends (between letters when one
   word alone is too wide) to GP_WRAP pixels in the box's font, so the box, which the game sizes to
   its text and centres, always fits on the 800 x 600 screen. */
#ifndef FTFP_TIME_WARP_POPUP_H
#define FTFP_TIME_WARP_POPUP_H

#include <windows.h>
#include <wchar.h>
#include "setting_file.h"
#include "translated_count.h"

#if !defined(FTFP_POPUP_FISH) && !defined(FTFP_POPUP_PLANT)
#error "define FTFP_POPUP_FISH or FTFP_POPUP_PLANT before including time_warp_popup.h"
#endif

#define TW_MIN_HOURS 1
#define TW_MAX_HOURS 72
#define GP_TELL 0
#define GP_ASK 1
#define GP_WRAP 560                     /* the widest line: the box adds 60, 620 of the screen's 800 */
#define GP_BYTES 4096
#define GP_FIELD_W 60
#define GP_FIELD_ID 0x7A1               /* no stock dialog control has it */
#define GP_AT(base, offset, type) (*(type *)((char *)(base) + (offset)))
#define GP_CALL(T, VA) ((T)(UINT_PTR)(VA))

typedef void *(__cdecl *gp_get_fn)(void);
typedef void *(__cdecl *gp_new_fn)(unsigned int size);
typedef int (__fastcall *gp_this0_fn)(void *self, int edx);
typedef int (__fastcall *gp_this1_fn)(void *self, int edx, int a);
typedef int (__fastcall *gp_this2_fn)(void *self, int edx, int a, int b);
typedef int (__fastcall *gp_width_fn)(void *font, int edx, const char *text, float scale);
typedef void (__fastcall *gp_field_fn)(void *field, int edx, void *parent, int id, int a, int b, const char *text,
                                       void *font, int c, int d, float scale);
typedef int (__stdcall *gp_active_fn)(void);

static unsigned char gp_dialog[0x1000];          /* the stock code keeps its boxes on its stack */
static char gp_bytes[GP_BYTES];
static char gp_wrapped[GP_BYTES + GP_BYTES / 4];

/* ------------------------------------------------------------------ Fish Tycoon */
#ifdef FTFP_POPUP_FISH
#define GP_STRINGS 0x00457340u          /* {id, English, German} x 0xF9, 12 bytes each */
#define GP_STRING_ID 0xEC               /* a question the box is built from; its text is ours meanwhile */
#define GP_BOX_INIT 0x004221A0u         /* the rope box (string id, cancel): OK, and Cancel when asked */
#define GP_BOX_RUN 0x00401D00u          /* (parent, 0): 0 = OK */
#define GP_BOX_FREE 0x00422440u
#define GP_BOX_RECT 0x0040A960u         /* (rect *): left, top, right, bottom */
#define GP_ADD 0x0040A9E0u              /* (control) */
#define GP_NEW 0x0042A793u
#define GP_FONTS 0x00418210u            /* the fonts; (n) 0x4181F0: font n, 0 the box's */
#define GP_FONT 0x004181F0u
#define GP_WIDTH 0x004023D0u
#define GP_HEIGHT 0x004024A0u
#define GP_FIELD 0x0040C1E0u            /* the text field, as the player-name dialog makes it (0x428F89) */
#define GP_FIELD_RECT 0x0040BAD0u
#define GP_FIELD_LIMIT 0x0040BC30u      /* (fixed, bytes) */
#define GP_FIELD_CARET 0x0040BC50u
#define GP_FIELD_GET 0x0040BC90u        /* (buffer, size) */
#define GP_FIELD_FOCUS 0x0040BCC0u
#define GP_TEXT_TOP 0x14                /* the box's text starts 20 below its top (0x42232B) */

static void *gp_font(void) {
    void *fonts = GP_CALL(gp_get_fn, GP_FONTS)();
    return fonts != NULL ? (void *)(UINT_PTR)GP_CALL(gp_this1_fn, GP_FONT)(fonts, 0, 0) : NULL;
}

/* The rope box built from GP_STRING_ID while that line's text (English and German) is ours. */
static int gp_build(const char *text, int kind) {
    char *entry = (char *)(UINT_PTR)(GP_STRINGS + GP_STRING_ID * 12u);
    const char *saved[2];
    if (*(int *)entry != GP_STRING_ID) return 0;
    saved[0] = GP_AT(entry, 4, const char *);
    saved[1] = GP_AT(entry, 8, const char *);
    GP_AT(entry, 4, const char *) = text;
    GP_AT(entry, 8, const char *) = text;
    __try {
        memset(gp_dialog, 0, sizeof gp_dialog);
        GP_CALL(gp_this2_fn, GP_BOX_INIT)(gp_dialog, 0, GP_STRING_ID, kind == GP_ASK);
    } __finally {
        GP_AT(entry, 4, const char *) = saved[0];
        GP_AT(entry, 8, const char *) = saved[1];
    }
    return 1;
}

static int gp_box_width(void) {
    int r[4] = { 0, 0, 0, 0 };
    GP_CALL(gp_this1_fn, GP_BOX_RECT)(gp_dialog, 0, (int)(UINT_PTR)r);
    return r[2] - r[0];
}
#endif

/* ------------------------------------------------------------------ Plant Tycoon */
#ifdef FTFP_POPUP_PLANT
#define GP_BASE_INIT 0x0040D040u        /* the dialog base (1), as 0x42AB50 starts */
#define GP_BOX_VTABLE 0x004692F0u       /* the question box's (0x42AB50), 13 slots */
#define GP_BOX_BUILD 0x0042A700u        /* (text, a, cancel, cancel label, OK label): NULL labels = OK, Cancel */
#define GP_BOX_COMMAND 0x0042AB20u      /* the box's command (vtable + 0xC): button 1 is OK, any other Cancel */
#define GP_BOX_RUN 0x00401C90u          /* (parent, 0): 0 = OK */
#define GP_BOX_FREE 0x0042AAA0u
#define GP_ADD 0x0040B400u              /* (control) */
#define GP_NEW 0x0044E894u
#define GP_STRINGS_GET 0x0044D0B0u      /* the string table; (id) 0x44CA70: its line */
#define GP_LOOKUP 0x0044CA70u
#define GP_GRAPHICS 0x00407A90u         /* + (0x407D60): its default font, the box's */
#define GP_GRAPHICS_FONT 0x00407D60u
#define GP_WIDTH 0x00402380u
#define GP_HEIGHT 0x00402450u
#define GP_SPRITES 0x00420670u          /* (picture, 0, 0, parent, 0) 0x420460: a button's picture */
#define GP_PICTURE 0x00420460u
#define GP_BUTTON 0x00401B60u           /* (id, picture) */
#define GP_FIELD 0x0040CCB0u            /* the text field, as the Set Price of Plant popup makes it (0x430473) */
#define GP_FIELD_RECT 0x0040C580u
#define GP_FIELD_LIMIT 0x0040C6E0u      /* (fixed, bytes) */
#define GP_FIELD_NUMBER 0x0040C700u     /* (1, n): a number field showing n */
#define GP_FIELD_VALUE 0x0040C770u
#define GP_FIELD_FOCUS 0x0040C790u
#define GP_ARROW_UP 0xDC                /* arrowup_strip.png, the price popup's arrows (ids 3 and 4) */
#define GP_ARROW_DOWN 0xDD
#define GP_ARROW 50                     /* an arrow's frame is 50 x 50 */
#define GP_TEXT_TOP 0x14                /* the box's text starts 20 below its top (0x42A926) */
#define GP_STR_YES 0x10
#define GP_STR_NO 0x11
#define GP_SLOTS 13

static void *gp_font(void) {
    void *graphics = GP_CALL(gp_get_fn, GP_GRAPHICS)();
    return graphics != NULL ? (void *)(UINT_PTR)GP_CALL(gp_this0_fn, GP_GRAPHICS_FONT)(graphics, 0) : NULL;
}

static const char *gp_line(int id) {
    void *strings = GP_CALL(gp_get_fn, GP_STRINGS_GET)();
    return strings != NULL ? (const char *)(UINT_PTR)GP_CALL(gp_this1_fn, GP_LOOKUP)(strings, 0, id) : NULL;
}

typedef void (__fastcall *gp_build_fn)(void *dlg, int edx, const char *text, int a, int cancel, const char *no,
                                       const char *yes);

/* As 0x42AB50 builds its box, from a text of ours; a question's buttons are Yes and No. */
static int gp_build(const char *text, int kind) {
    const char *yes = kind == GP_ASK ? gp_line(GP_STR_YES) : NULL, *no = kind == GP_ASK ? gp_line(GP_STR_NO) : NULL;
    memset(gp_dialog, 0, sizeof gp_dialog);
    GP_CALL(gp_this1_fn, GP_BASE_INIT)(gp_dialog, 0, 1);
    GP_AT(gp_dialog, 0x50, int) = 0;
    GP_AT(gp_dialog, 0, DWORD) = GP_BOX_VTABLE;
    GP_CALL(gp_build_fn, GP_BOX_BUILD)(gp_dialog, 0, text, kind == GP_ASK, kind == GP_ASK, no, yes);
    return 1;
}

static int gp_box_width(void) { return GP_AT(gp_dialog, 0x1C, int) - GP_AT(gp_dialog, 0x14, int); }
#endif

static int gp_run(void *parent) { return GP_CALL(gp_this2_fn, GP_BOX_RUN)(gp_dialog, 0, (int)(UINT_PTR)parent, 0); }

static void gp_free(void) { GP_CALL(gp_this0_fn, GP_BOX_FREE)(gp_dialog, 0); }

/* ------------------------------------------------------------------ text */

static int gp_utf8(void) {
    HMODULE unicode = GetModuleHandleW(L"Unicode Text.dll");
    gp_active_fn active = unicode != NULL ? (gp_active_fn)GetProcAddress(unicode, "FtfpUnicodeTextActive") : NULL;
    return active != NULL && active() != 0;
}

static int gp_width(void *font, const char *text) {
    return font != NULL ? GP_CALL(gp_width_fn, GP_WIDTH)(font, 0, text, 1.0f) : 0;
}

/* in, wrapped so no line is wider than GP_WRAP: at the last space that fits, or before the letter
   that does not fit when one word alone is too wide.  Its own line breaks stay. */
static void gp_wrap(const char *in, char *out, int cap, int utf8) {
    void *font = gp_font();
    int at = 0, line = 0, i = 0;
    while (in[i] != '\0') {
        int start = i, n, k, cut = -1;
        do { ++i; } while (utf8 && in[i] != '\0' && (in[i] & 0xC0) == 0x80);    /* one whole letter */
        n = i - start;
        if (at + n + 1 >= cap - 1) break;
        memcpy(out + at, in + start, (size_t)n);
        at += n;
        out[at] = '\0';
        if (in[start] == '\n') { line = at; continue; }
        if (gp_width(font, out + line) <= GP_WRAP) continue;
        for (k = at - n; k > line; --k) {
            if (out[k - 1] == ' ') { cut = k - 1; break; }
        }
        if (cut >= 0) {
            out[cut] = '\n';                          /* the last space that fits becomes the break */
            line = cut + 1;
        } else if (at - n > line) {                   /* one word too wide: break before this letter */
            memmove(out + at - n + 1, out + at - n, (size_t)n);
            out[at - n] = '\n';
            line = at - n + 1;
            out[++at] = '\0';
        }
    }
    out[at] = '\0';
}

/* The caption (if any), a blank line, the text and `extra` lines of room: in the game's encoding,
   wrapped, in gp_wrapped. */
static const char *gp_prepare(const wchar_t *caption, const wchar_t *text, int extra) {
    static wchar_t joined[GP_BYTES];
    int k, utf8 = gp_utf8();
    joined[0] = L'\0';
    if (caption != NULL && caption[0] != L'\0') {
        wcsncat_s(joined, GP_BYTES, caption, _TRUNCATE);
        wcsncat_s(joined, GP_BYTES, L"\n\n", _TRUNCATE);
    }
    wcsncat_s(joined, GP_BYTES, text, _TRUNCATE);
    for (k = 0; k < extra; ++k) wcsncat_s(joined, GP_BYTES, L"\n ", _TRUNCATE);
    gp_bytes[0] = '\0';
    if (WideCharToMultiByte(utf8 ? CP_UTF8 : 1252, 0, joined, -1, gp_bytes, GP_BYTES, NULL, NULL) <= 0) {
        gp_bytes[GP_BYTES - 1] = '\0';                /* too long: what fitted */
    }
    gp_wrap(gp_bytes, gp_wrapped, (int)sizeof gp_wrapped, utf8);
    return gp_wrapped;
}

static int gp_lines(const char *s) {
    int n = 1;
    for (; *s; ++s) if (*s == '\n') ++n;
    return n;
}

static int gp_line_height(void) {
    void *font = gp_font();
    int h = font != NULL ? GP_CALL(gp_this1_fn, GP_HEIGHT)(font, 0, 0) : 0;
    return h > 0 ? h : 20;
}

/* ------------------------------------------------------------------ the popups */

/* The game's box with OK (GP_TELL) or a question (GP_ASK); 1 for OK / Yes.  Tests stand in for it. */
__declspec(noinline) static int gp_show(void *parent, int kind, const wchar_t *caption, const wchar_t *text) {
    int answer = -1;
    if (parent == NULL) return 0;
    __try {
        if (gp_build(gp_prepare(caption, text, 0), kind)) {
            answer = gp_run(parent);
            gp_free();
        }
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        answer = -1;
    }
    return answer == 0;
}

static int tw_confirm_as(void *parent, const wchar_t *caption, const wchar_t *text) {
    return gp_show(parent, GP_ASK, caption, text);
}

static void tw_tell_as(void *parent, const wchar_t *caption, const wchar_t *text) {
    gp_show(parent, GP_TELL, caption, text);
}

static int tw_confirm(void *parent, const wchar_t *text) { return tw_confirm_as(parent, L"Time Warp", text); }
static void tw_tell(void *parent, const wchar_t *text) { tw_tell_as(parent, L"Time Warp", text); }

#ifdef FTFP_POPUP_FISH
/* The lines of room the field takes under the question. */
static int gp_room_lines(void) { return 2; }

/* Typed digits, in a field made as the player-name dialog makes its own; empty is 1 hour. */
static void *gp_add_field(int lines) {
    void *field = GP_CALL(gp_new_fn, GP_NEW)(0x14);
    int r[4], h = gp_line_height();
    if (field == NULL) return NULL;
    GP_CALL(gp_field_fn, GP_FIELD)(field, 0, gp_dialog, GP_FIELD_ID, 0, 0, NULL, gp_font(), 0, 0, 1.0f);
    r[0] = (gp_box_width() - GP_FIELD_W) / 2;
    r[1] = GP_TEXT_TOP + lines * h + h / 2;
    r[2] = r[0] + GP_FIELD_W;
    r[3] = r[1] + h;
    GP_CALL(gp_this1_fn, GP_FIELD_RECT)(field, 0, (int)(UINT_PTR)r);
    GP_CALL(gp_this2_fn, GP_FIELD_LIMIT)(field, 0, 1, 2);
    GP_AT(GP_AT(field, 0x10, char *), 0x2D, unsigned char) = 1;       /* digits only (0x40C058) */
    GP_CALL(gp_this0_fn, GP_FIELD_FOCUS)(field, 0);
    GP_CALL(gp_this1_fn, GP_FIELD_CARET)(field, 0, '_');
    GP_CALL(gp_this1_fn, GP_ADD)(gp_dialog, 0, (int)(UINT_PTR)field);
    return field;
}

/* The hours typed: empty is 1, else its number; 0 when it is not 1-72. */
static int gp_field_hours(void *field) {
    char digits[8];
    int k, n = 0;
    digits[0] = '\0';
    GP_CALL(gp_this2_fn, GP_FIELD_GET)(field, 0, (int)(UINT_PTR)digits, (int)sizeof digits);
    if (digits[0] == '\0') return TW_MIN_HOURS;
    for (k = 0; digits[k] != '\0'; ++k) {
        if (digits[k] < '0' || digits[k] > '9') return 0;
        n = n * 10 + (digits[k] - '0');
    }
    return n >= TW_MIN_HOURS && n <= TW_MAX_HOURS ? n : 0;
}

static void gp_field_done(void) {}
#endif

#ifdef FTFP_POPUP_PLANT
static void *gp_hours_field;

/* The box's command (vtable + 0xC, thiscall (message, id)): the arrows step the hours by one
   within 1-72, as the price popup's arrows step its price (0x4305EB); the rest is the box's own. */
static char __fastcall gp_command(char *dlg, int edx, int message, int id) {
    if (message == 8 && (id == 3 || id == 4) && gp_hours_field != NULL) {
        int n = GP_CALL(gp_this0_fn, GP_FIELD_VALUE)(gp_hours_field, 0) + (id == 3 ? 1 : -1);
        if (n < TW_MIN_HOURS) n = TW_MIN_HOURS;
        if (n > TW_MAX_HOURS) n = TW_MAX_HOURS;
        GP_CALL(gp_this2_fn, GP_FIELD_NUMBER)(gp_hours_field, 0, 1, n);
        return 1;
    }
    return (char)GP_CALL(gp_this2_fn, GP_BOX_COMMAND)(dlg, edx, message, id);
}

/* The question box's table as the game has it, and the same with gp_command in its command slot. */
typedef void (*gp_slot)(void);
static const DWORD GP_BOX_STOCK[GP_SLOTS] = {
    0x0042ABD0u, 0x00421830u, 0x004307C0u, 0x0042AB20u, 0x00401DE0u, 0x00401E10u, 0x0040D310u,
    0x00416730u, 0x0040D240u, 0x0040D220u, 0x0040D0E0u, 0x0042AB10u, 0x00416730u,
};
static const gp_slot GP_BOX_HOURS[GP_SLOTS] = {
    (gp_slot)0x0042ABD0u, (gp_slot)0x00421830u, (gp_slot)0x004307C0u, (gp_slot)gp_command, (gp_slot)0x00401DE0u,
    (gp_slot)0x00401E10u, (gp_slot)0x0040D310u, (gp_slot)0x00416730u, (gp_slot)0x0040D240u, (gp_slot)0x0040D220u,
    (gp_slot)0x0040D0E0u, (gp_slot)0x0042AB10u, (gp_slot)0x00416730u,
};

/* The lines of room the field and its arrows take under the question. */
static int gp_room_lines(void) {
    int h = gp_line_height();
    return (GP_ARROW + 8 + h - 1) / h;
}

static void gp_add_arrow(int picture, int id, int x, int y) {
    typedef void *(__fastcall *picture_fn)(void *sprites, int edx, int id, int a, int b, void *parent, int c);
    void *button = GP_CALL(gp_new_fn, GP_NEW)(0x14), *sprites = GP_CALL(gp_get_fn, GP_SPRITES)(), *image;
    if (button == NULL || sprites == NULL) return;
    image = GP_CALL(picture_fn, GP_PICTURE)(sprites, 0, picture, 0, 0, gp_dialog, 0);
    GP_CALL(gp_this2_fn, GP_BUTTON)(button, 0, id, (int)(UINT_PTR)image);
    GP_CALL(gp_this2_fn, (*(DWORD **)button)[1])(button, 0, x, y);     /* its place (vtable + 4) */
    GP_CALL(gp_this1_fn, GP_ADD)(gp_dialog, 0, (int)(UINT_PTR)button);
}

/* The number field, showing 1, made as the price popup makes its own; its arrows to the right
   while the box's table is the game's (so they can step it). */
static void *gp_add_field(int lines) {
    void *field = GP_CALL(gp_new_fn, GP_NEW)(0x14);
    int r[4], h = gp_line_height(), top = GP_TEXT_TOP + lines * h + 4, arrows;
    if (field == NULL) return NULL;
    arrows = memcmp(*(const DWORD **)gp_dialog, GP_BOX_STOCK, sizeof GP_BOX_STOCK) == 0;
    GP_CALL(gp_field_fn, GP_FIELD)(field, 0, gp_dialog, GP_FIELD_ID, 0, 0, NULL, gp_font(), 0, 0, 1.0f);
    r[0] = (gp_box_width() - (arrows ? GP_FIELD_W + 8 + 2 * GP_ARROW + 4 : GP_FIELD_W)) / 2;
    r[1] = top + (GP_ARROW - h) / 2;
    r[2] = r[0] + GP_FIELD_W;
    r[3] = r[1] + h;
    GP_CALL(gp_this1_fn, GP_FIELD_RECT)(field, 0, (int)(UINT_PTR)r);
    GP_CALL(gp_this2_fn, GP_FIELD_LIMIT)(field, 0, 1, 2);
    GP_CALL(gp_this2_fn, GP_FIELD_NUMBER)(field, 0, 1, TW_MIN_HOURS);
    GP_CALL(gp_this0_fn, GP_FIELD_FOCUS)(field, 0);
    GP_CALL(gp_this1_fn, GP_ADD)(gp_dialog, 0, (int)(UINT_PTR)field);
    if (arrows) {
        gp_hours_field = field;
        GP_AT(gp_dialog, 0, const gp_slot *) = GP_BOX_HOURS;
        gp_add_arrow(GP_ARROW_UP, 3, r[2] + 8, top);
        gp_add_arrow(GP_ARROW_DOWN, 4, r[2] + 8 + GP_ARROW + 4, top);
    }
    return field;
}

static int gp_field_hours(void *field) {
    int n = GP_CALL(gp_this0_fn, GP_FIELD_VALUE)(field, 0);
    return n >= TW_MIN_HOURS && n <= TW_MAX_HOURS ? n : 0;
}

static void gp_field_done(void) { gp_hours_field = NULL; }
#endif

/* The hours (1-72), or 0 if cancelled.  line2 is the game-specific hint line.  A number out of
   range says so ("Please type ...") and asks again.  Tests stand in for it. */
__declspec(noinline) static int tw_ask_hours(void *parent, const wchar_t *line2) {
    static wchar_t text[GP_BYTES];
    int tries;
    if (parent == NULL) return 0;
    for (tries = 0; tries < 100; ++tries) {
        int answer = -1, hours = 0;
        __try {
            const char *prompt;
            int room = gp_room_lines();
            wcscpy_s(text, GP_BYTES, L"How many hours should pass? (1-72)");
            wcscat_s(text, GP_BYTES, L"\n");
            if (line2 != NULL) wcsncat_s(text, GP_BYTES, line2, _TRUNCATE);
            prompt = gp_prepare(L"Time Warp", text, room);
            if (gp_build(prompt, GP_ASK)) {
                void *field = gp_add_field(gp_lines(prompt) - room);
                answer = gp_run(parent);
                if (answer == 0 && field != NULL) hours = gp_field_hours(field);
                gp_free();
            }
        } __except (EXCEPTION_EXECUTE_HANDLER) {
            answer = -1;
        }
        gp_field_done();
        if (answer != 0) return 0;
        if (hours > 0) return hours;
        tw_tell(parent, L"Please type a whole number of hours from 1 to 72.");
    }
    return 0;
}

/* After the warp has been played: the hours, the game time they made and the price taken, e.g.
   "Time Warp done: 12 hours played (72 age steps). $500 paid."  unit is the game's word in the
   singular ("age step" / "age unit"); counted is the same text as the translation's counted line
   (src/translation_strings.py), used when it has one. */
static void tw_done(void *parent, int hours, unsigned int steps, const wchar_t *unit, int paid,
                    const wchar_t *counted) {
    wchar_t text[160];
    int numbers[3];
    numbers[0] = hours;
    numbers[1] = (int)steps;
    numbers[2] = paid;
    if (!ftfp_counted_w(counted, numbers, 3, text, 160)) {
        swprintf_s(text, 160, L"Time Warp done: %d hour%s played (%d %s%s). $%d paid.", hours, hours == 1 ? L"" : L"s",
                   (int)steps, unit, steps == 1 ? L"" : L"s", paid);
    }
    tw_tell(parent, text);
}

/* "<folder of this DLL>\Time Warp.ini" exists: the Time Warp setting is on. */
static int tw_enabled(HMODULE self) { return ftfp_setting_on(self, L"Time Warp.ini"); }

#endif
