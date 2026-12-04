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

   Store Prices (StorePrices): the stock store's purchase dialog (0x430950) holds its price at
     dialog + 0x84, which its "Price: $%d" line, its cash test and its Buy charge all read (the
     reads Everything is Free rewrites). The price is scaled where it is set, so every read sees
     price x N, rounded down, at least $1 ($0 stays $0, so Everything is Free stays free): right
     after each seed packet's fixed price (the 5 + 3 + 1 calls of operator new that follow each write,
     0x430A3E ... 0x431378, so the Extinct packets' $2000 that Store Upgrades and Items may change to
     a Legendary $5000 or $0 is scaled after it), a tool's (0x431551, also the edx its cash test
     reads), a nursery item's (0x432155, the same) and a chemical's (0x432721, after Store Upgrades
     and Items' own chemical prices at 0x432716). Store Upgrades and Items charges its own items
     (Time Warp, Add $1,000, the seed boxes, the greenhouses) and shows its prices with the same
     scaling (ds_store_price, from the same ini line).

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

enum { SALE, GROWTH, INFEST, THIRST, STORE, SLIDERS };
static const char *const KEYS[SLIDERS] = {"SalePrices", "GrowthSpeed", "Infestation", "Thirst", "StorePrices"};
static const char *const NAMES[SLIDERS] = {"Sale Prices", "Growth Speed", "Infestation", "Thirst", "Store Prices"};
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

/* ------------------------------------------------------------ store prices */

#define STORE_SEED_1_SITE_VA 0x00430A3Eu
#define STORE_SEED_2_SITE_VA 0x00430B99u
#define STORE_SEED_3_SITE_VA 0x00430CB2u
#define STORE_SEED_4_SITE_VA 0x00430EFAu
#define STORE_SEED_5_SITE_VA 0x00430F9Eu
#define STORE_SEED_6_SITE_VA 0x0043101Fu
#define STORE_SEED_7_SITE_VA 0x0043123Bu
#define STORE_SEED_8_SITE_VA 0x004312DEu
#define STORE_SEED_9_SITE_VA 0x00431378u
#define STORE_TOOL_SITE_VA 0x00431551u
#define STORE_NURSERY_SITE_VA 0x00432155u
#define STORE_CHEM_SITE_VA 0x00432721u
#define OPERATOR_NEW 0x0044E894u

static const unsigned char STORE_TOOL_STOCK[12] = {0x8B, 0x91, 0xE8, 0x06, 0x00, 0x00, 0x89, 0x96, 0x84, 0x00, 0x00, 0x00};
static const unsigned char STORE_NURSERY_STOCK[12] = {0x8B, 0x90, 0xE8, 0x09, 0x00, 0x00, 0x89, 0x96, 0x84, 0x00, 0x00, 0x00};
static const unsigned char STORE_CHEM_STOCK[6] = {0x89, 0x96, 0x84, 0x00, 0x00, 0x00};
/* The stock bytes at each seed site, "call OPERATOR_NEW" (E8 rel32), read-only and only compared. */
#define CALL_NEW_FROM(site) {0xE8, (unsigned char)((OPERATOR_NEW - ((site) + 5u)) & 0xFFu), \
    (unsigned char)(((OPERATOR_NEW - ((site) + 5u)) >> 8) & 0xFFu), \
    (unsigned char)(((OPERATOR_NEW - ((site) + 5u)) >> 16) & 0xFFu), \
    (unsigned char)(((OPERATOR_NEW - ((site) + 5u)) >> 24) & 0xFFu)}
static const unsigned char STORE_SEED_STOCK[9][5] = {
    CALL_NEW_FROM(STORE_SEED_1_SITE_VA), CALL_NEW_FROM(STORE_SEED_2_SITE_VA), CALL_NEW_FROM(STORE_SEED_3_SITE_VA),
    CALL_NEW_FROM(STORE_SEED_4_SITE_VA), CALL_NEW_FROM(STORE_SEED_5_SITE_VA), CALL_NEW_FROM(STORE_SEED_6_SITE_VA),
    CALL_NEW_FROM(STORE_SEED_7_SITE_VA), CALL_NEW_FROM(STORE_SEED_8_SITE_VA), CALL_NEW_FROM(STORE_SEED_9_SITE_VA)};
static const unsigned int STORE_SEED_SITES[9] = {
    STORE_SEED_1_SITE_VA, STORE_SEED_2_SITE_VA, STORE_SEED_3_SITE_VA, STORE_SEED_4_SITE_VA, STORE_SEED_5_SITE_VA,
    STORE_SEED_6_SITE_VA, STORE_SEED_7_SITE_VA, STORE_SEED_8_SITE_VA, STORE_SEED_9_SITE_VA};

static const DWORD k_operator_new = OPERATOR_NEW;
static const DWORD k_store_tool_back = 0x0043155Du;
static const DWORD k_store_nursery_back = 0x00432161u;
static const DWORD k_store_chem_back = 0x00432727u;

static int __cdecl store_price(int price) {
    return ds_store_price(price, tenths[STORE]);
}

static void __cdecl store_price_at(int *price) {
    *price = store_price(*price);
}

/* edx = store_price(edx), every other register kept. */
__declspec(naked) static void scale_edx(void) {
    __asm {
        pushad
        push edx
        call store_price
        add esp, 4
        mov dword ptr [esp + 0x14], eax
        popad
        ret
    }
}

/* Called instead of operator new right after a seed packet's price write (esi the dialog). */
__declspec(naked) static void stub_store_seed(void) {
    __asm {
        pushad
        lea eax, [esi + 0x84]
        push eax
        call store_price_at
        add esp, 4
        popad
        jmp dword ptr [k_operator_new]
    }
}

__declspec(naked) static void stub_store_tool(void) {
    __asm {
        mov edx, dword ptr [ecx + 0x6E8]
        call scale_edx
        mov dword ptr [esi + 0x84], edx
        jmp dword ptr [k_store_tool_back]
    }
}

__declspec(naked) static void stub_store_nursery(void) {
    __asm {
        mov edx, dword ptr [eax + 0x9E8]
        call scale_edx
        mov dword ptr [esi + 0x84], edx
        jmp dword ptr [k_store_nursery_back]
    }
}

__declspec(naked) static void stub_store_chem(void) {
    __asm {
        call scale_edx
        mov dword ptr [esi + 0x84], edx
        jmp dword ptr [k_store_chem_back]
    }
}

static int build_store(ftfp_site_write *w) {
    int i;
    for (i = 0; i < 9; ++i) {
        ftfp_site_branch(&w[i], STORE_SEED_SITES[i], 5, STORE_SEED_STOCK[i], 0xE8, (const void *)stub_store_seed);
    }
    ftfp_site_branch(&w[i++], STORE_TOOL_SITE_VA, 12, STORE_TOOL_STOCK, 0xE9, (const void *)stub_store_tool);
    ftfp_site_branch(&w[i++], STORE_NURSERY_SITE_VA, 12, STORE_NURSERY_STOCK, 0xE9, (const void *)stub_store_nursery);
    ftfp_site_branch(&w[i++], STORE_CHEM_SITE_VA, 6, STORE_CHEM_STOCK, 0xE9, (const void *)stub_store_chem);
    return i;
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
    if (tenths[STORE]) n += build_store(w + n);
    return n;
}

/* Called once by the executable's startup loader, before WinMain. */
int __stdcall FtfpStartup(void) {
    ftfp_site_write w[17];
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

/* The Store Prices slider for the companions that charge their own prices (../common/store_price.h):
   price x N as the stock store's, or the price itself while the slider is off or not installed. */
int __stdcall FtfpStorePrice(int price) { return installed ? store_price(price) : price; }

/* For the patcher's tests. */
int __stdcall FtfpPlantSlidersInstalled(void) { return installed; }

BOOL WINAPI DllMain(HINSTANCE instance, DWORD reason, LPVOID reserved) {
    (void)reserved;
    if (reason == DLL_PROCESS_ATTACH) {
        DisableThreadLibraryCalls(instance);
    }
    return TRUE;
}
