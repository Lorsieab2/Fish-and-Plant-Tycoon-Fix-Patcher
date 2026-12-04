/* Difficulty Sliders (Plant Tycoon): "Difficulty Sliders.dll", a loader tail.

   Four sliders, each its own patch row, each 0.1x to 10x (../common/difficulty_sliders.h reads
   their numbers from "Difficulty Sliders.ini" beside this DLL; a slider not in it is left alone):

   Sale Prices (SalePrices): a visitor's purchase (0x435C70) adds the price paid to Money Earned
     (state + 0x34, 0x435CF2) and to the cash (AddCash 0x41ED70, called at 0x435D16). Store
     Upgrades and Items rewrites both reads (a treated plant's highest price), so the price is not
     scaled there: at 0x435CD8 (mov eax,[esi+0xA3C]) Money Earned and the cash are noted, and after the cash
     (0x435D1B: mov ecx,[esi+0xA4C]) the paid price P is Money Earned's rise; Money Earned and the
     cash are put back as they were and get P x N, rounded down, instead: Money Earned kept within
     signed 32 bits, the cash through the game's own AddCash (which keeps it within its limits). So
     whatever price the sale paid (asking or treated) becomes P x N.

   Growth Speed (GrowthSpeed): each plant update adds the real time since the last one to the
     plant's banked seconds (0x42DFC2: sub edx,[eax+4] / add [eax+8],edx); that time counts N times
     (a part second kept on average). Ageing, water, health, pests, seeds and old age all run on
     those age units. The Time Warp (which moves the plant's last update back) counts N times too.

   Infestation (Infestation): a clean plant's pest roll Random(10000) < X (0x42CBC3: cmp ebp,ecx /
     jge / mov ecx,[ebx+8]) uses X x N, after every part of X (class, water, difficulty, too wet,
     the Fruit of Life).

   Thirst (Thirst): the water a plant loses each age unit (0x42E1DC: add eax,edx /
     add [edi+0x20],eax; 6 + difficulty - water level, 3 less for the cacti) is N times as much
     (a part kept on average).

   Every site holds its stock bytes or nothing is written (../ftfp_ds_fish/install_sites.h). The
   result is in "Plant Tycoon Fix Patcher DLLs\Difficulty Sliders.log". */

#include <windows.h>
#include <string.h>
#include <wchar.h>
#define FTFP_SITE_MAX_BYTES 16
#include "../ftfp_ds_fish/install_sites.h"
#include "../common/difficulty_sliders.h"

#define SALE_NOTE_SITE_VA 0x00435CD8u
#define SALE_PAY_SITE_VA 0x00435D1Bu
#define GROWTH_SITE_VA 0x0042DFC2u
#define INFEST_SITE_VA 0x0042CBC3u
#define THIRST_SITE_VA 0x0042E1DCu

#define STATE_EARNED 0x34
#define STATE_CASH 0x217C

extern IMAGE_DOS_HEADER __ImageBase;

enum { SALE, GROWTH, INFEST, THIRST, SLIDERS };
static const char *const KEYS[SLIDERS] = {"SalePrices", "GrowthSpeed", "Infestation", "Thirst"};
static const char *const NAMES[SLIDERS] = {"Sale Prices", "Growth Speed", "Infestation", "Thirst"};
static int tenths[SLIDERS];
static int installed = 0;

static const unsigned char SALE_NOTE_STOCK[6] = {0x8B, 0x86, 0x3C, 0x0A, 0x00, 0x00};
static const unsigned char SALE_PAY_STOCK[6] = {0x8B, 0x8E, 0x4C, 0x0A, 0x00, 0x00};
static const unsigned char GROWTH_STOCK[6] = {0x2B, 0x50, 0x04, 0x01, 0x50, 0x08};
static const unsigned char INFEST_STOCK[7] = {0x3B, 0xE9, 0x7D, 0x11, 0x8B, 0x4B, 0x08};
static const unsigned char THIRST_STOCK[5] = {0x03, 0xC2, 0x01, 0x47, 0x20};

static const DWORD k_sale_note_back = 0x00435CDEu;
static const DWORD k_sale_pay_back = 0x00435D21u;
static const DWORD k_growth_back = 0x0042DFC8u;
static const DWORD k_infest_yes = 0x0042CBCAu;
static const DWORD k_infest_no = 0x0042CBD8u;
static const DWORD k_thirst_back = 0x0042E1E1u;

typedef void (__fastcall *add_cash_fn)(char *state, int edx, int amount);
static const add_cash_fn add_cash = (add_cash_fn)(UINT_PTR)0x0041ED70u;

/* ------------------------------------------------------------ the arithmetic */

static int earned_before = 0;
static unsigned int cash_before = 0;

/* After the sale: Money Earned and the cash as they were before it, plus the price paid x N (the
   cash through the game's own AddCash, as the sale's own add). */
static void __cdecl sale_pay(char *state) {
    int *earned = (int *)(state + STATE_EARNED);
    int paid = (int)((unsigned int)*earned - (unsigned int)earned_before), scaled;
    if (paid <= 0 || tenths[SALE] == DS_NORMAL) return;
    scaled = ds_scale_down(paid, tenths[SALE]);
    *earned = earned_before;
    ds_add_money(earned, scaled);
    *(unsigned int *)(state + STATE_CASH) = cash_before;
    add_cash(state, 0, scaled);
}

static void __cdecl plant_elapsed(char *pot, unsigned int elapsed) {
    *(unsigned int *)(pot + 8) += ds_scale_seconds(elapsed, tenths[GROWTH]);
}

static int __cdecl infest_roll(int roll, int x) {
    return ds_chance(roll, x, tenths[INFEST]);
}

static void __cdecl water_change(int *water, int change) {
    *water += ds_scale_spread(change, tenths[THIRST]);
}

/* ------------------------------------------------------------ the stubs */

__declspec(naked) static void stub_sale_note(void) {
    __asm {
        mov eax, dword ptr [esi + 0xA3C]
        push edx
        mov edx, dword ptr [eax + STATE_EARNED]
        mov dword ptr [earned_before], edx
        mov edx, dword ptr [eax + STATE_CASH]
        mov dword ptr [cash_before], edx
        pop edx
        jmp dword ptr [k_sale_note_back]
    }
}

__declspec(naked) static void stub_sale_pay(void) {
    __asm {
        pushad
        push dword ptr [esi + 0xA3C]
        call sale_pay
        add esp, 4
        popad
        mov ecx, dword ptr [esi + 0xA4C]
        jmp dword ptr [k_sale_pay_back]
    }
}

/* In: eax the plant, edx now. */
__declspec(naked) static void stub_growth(void) {
    __asm {
        sub edx, dword ptr [eax + 4]
        pushad
        push edx
        push eax
        call plant_elapsed
        add esp, 8
        popad
        jmp dword ptr [k_growth_back]
    }
}

/* In: ebp the roll, ecx X. */
__declspec(naked) static void stub_infest(void) {
    __asm {
        pushad
        push ecx
        push ebp
        call infest_roll
        add esp, 8
        test eax, eax
        popad
        jz clean
        mov ecx, dword ptr [ebx + 8]
        jmp dword ptr [k_infest_yes]
    clean:
        jmp dword ptr [k_infest_no]
    }
}

/* In: eax + edx the water change, edi the plant. */
__declspec(naked) static void stub_thirst(void) {
    __asm {
        add eax, edx
        pushad
        push eax
        lea ecx, [edi + 0x20]
        push ecx
        call water_change
        add esp, 8
        popad
        jmp dword ptr [k_thirst_back]
    }
}

/* ------------------------------------------------------------ install */

static int build(ftfp_site_write *w) {
    int n = 0;
    if (tenths[SALE]) {
        ftfp_site_branch(&w[n++], SALE_NOTE_SITE_VA, 6, SALE_NOTE_STOCK, 0xE9, (const void *)stub_sale_note);
        ftfp_site_branch(&w[n++], SALE_PAY_SITE_VA, 6, SALE_PAY_STOCK, 0xE9, (const void *)stub_sale_pay);
    }
    if (tenths[GROWTH]) {
        ftfp_site_branch(&w[n++], GROWTH_SITE_VA, 6, GROWTH_STOCK, 0xE9, (const void *)stub_growth);
    }
    if (tenths[INFEST]) {
        ftfp_site_branch(&w[n++], INFEST_SITE_VA, 7, INFEST_STOCK, 0xE9, (const void *)stub_infest);
    }
    if (tenths[THIRST]) {
        ftfp_site_branch(&w[n++], THIRST_SITE_VA, 5, THIRST_STOCK, 0xE9, (const void *)stub_thirst);
    }
    return n;
}

/* Called once by the executable's startup loader, before WinMain. */
int __stdcall FtfpStartup(void) {
    ftfp_site_write w[5];
    int count;
    if (installed) return 1;
    __try {
        ds_seed ^= GetTickCount();
        ds_read_values((HMODULE)&__ImageBase, KEYS, tenths, SLIDERS);
        memset(w, 0, sizeof w);
        count = build(w);
        installed = count > 0 && ftfp_install_sites(w, count);
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        installed = 0;
    }
    ds_write_log((HMODULE)&__ImageBase, installed, ftfp_failed_site, NAMES, tenths, SLIDERS);
    return installed;
}

/* For the patcher's tests. */
int __stdcall FtfpPlantSlidersInstalled(void) { return installed; }

BOOL WINAPI DllMain(HINSTANCE instance, DWORD reason, LPVOID reserved) {
    (void)reserved;
    if (reason == DLL_PROCESS_ATTACH) {
        DisableThreadLibraryCalls(instance);
    }
    return TRUE;
}
