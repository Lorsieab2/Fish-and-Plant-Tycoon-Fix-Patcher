/* Difficulty Sliders (Fish Tycoon): "Difficulty Sliders.dll", a loader tail.

   Four sliders, each its own patch row, each 0.1x to 10x (../common/difficulty_sliders.h reads
   their numbers from "Difficulty Sliders.ini" beside this DLL; a slider not in it is left alone):

   Sale Prices (SalePrices): the sale of a fish (0x424010) adds the species' price to the money
     (0x424044: mov ecx,[edx+ecx*8+0x14B60] / add [edx+0x20],ecx) and to Money Earned (0x42406D:
     mov ecx,[edx+eax*8+0x14B60] / add [edx+0x38C],ecx). Both adds get price x N, rounded down,
     kept within signed 32 bits. The price read is the stock one, so DS Exclusive Fish's rows and
     DS Store Items' treated price (it sets the asking price for the length of the sale) are
     scaled too; Optimize/Max Prices only set asking prices, which still decide the sale odds.

   Growth Speed (GrowthSpeed): one age step is 60 x speed real-time seconds of a fish's banked time
     (0x41FFE9: steps = banked / 60, then / speed at 0x41FFFF; 0x42006C: banked -= steps x speed x
     60). Both use
     600 x speed / N seconds instead, so N times as many steps come from the same time: ageing,
     pregnancy, and each step's health, sickness and food. The catch-up caps on the banked real time
     (0x41FF1D-0x41FF7A) come before and are unchanged; the Time Warp's hours count N times too.

   Sickness (Sickness): the sickness roll Random(10000) < X (0x41E2A8: cmp [esp+0x10],esi / jge)
     uses X x N, after every part of X (rarity, research, difficulty, the Plant of Curing and the
     Cleaning Snail, with or without Snail and Curing, +6 per sick fish, +15 for age).

   Hunger (Hunger): the food a fish loses in a step (0x420527, 0x420542 and 0x42054E, the three
     research levels' ways to the stock add [eax],-1 at 0x420558) is N instead of 1; the game still
     decides by its own roll whether the fish loses food that step.

   Store Prices (StorePrices): every stock store price is in the item table (state + 0x74 + item x
     20), read by the price line, the Buy click's money test, the purchases (with their Money Spent)
     and the Golden Seahorse refund; Everything is Free rewrites those reads into zeros. So the
     instruction that uses each read is hooked instead, and the price in its register becomes
     price x N, rounded down, at least $1 (a $0 price stays $0, so Everything is Free stays free):
     0x4274B1 (the price line's push), 0x42811C (price > money?), 0x427557 / 0x427564 (a supply
     item: money, Money Spent), 0x427B87 / 0x427B94 (a permanent item), 0x427EA6 / 0x427EB3 (the
     refund) and the six research levels' money and Money Spent (0x427654 ... 0x427782). What is
     shown, tested and charged is the same number. DS Store Items and Multiple Ornaments charge
     their own prices and scale them the same way (ds_store_price, from the same ini line).

   Every site holds its stock bytes or nothing is written (../ftfp_ds_fish/install_sites.h). The
   result is in "Fish Tycoon Fix Patcher DLLs\Difficulty Sliders.log". */

#include <windows.h>
#include <string.h>
#include <wchar.h>
#define FTFP_SITE_MAX_BYTES 32
#include "../ftfp_ds_fish/install_sites.h"
#include "../common/difficulty_sliders.h"

#define SALE_MONEY_SITE_VA 0x00424044u
#define SALE_EARNED_SITE_VA 0x0042406Du
#define GROWTH_STEPS_SITE_VA 0x0041FFE9u
#define GROWTH_USED_SITE_VA 0x0042006Cu
#define SICK_SITE_VA 0x0041E2A8u
#define HUNGER_L3_SITE_VA 0x00420527u
#define HUNGER_L2_SITE_VA 0x00420542u
#define HUNGER_L1_SITE_VA 0x0042054Eu

#define STATE_SPEED 0x1E168

extern IMAGE_DOS_HEADER __ImageBase;

enum { SALE, GROWTH, SICK, HUNGER, STORE, SLIDERS };
static const char *const KEYS[SLIDERS] = {"SalePrices", "GrowthSpeed", "Sickness", "Hunger", "StorePrices"};
static const char *const NAMES[SLIDERS] = {"Sale Prices", "Growth Speed", "Sickness", "Hunger", "Store Prices"};
static int tenths[SLIDERS];
static int installed = 0;

static const unsigned char SALE_MONEY_STOCK[10] = {0x8B, 0x8C, 0xCA, 0x60, 0x4B, 0x01, 0x00, 0x01, 0x4A, 0x20};
static const unsigned char SALE_EARNED_STOCK[13] = {
    0x8B, 0x8C, 0xC2, 0x60, 0x4B, 0x01, 0x00, 0x01, 0x8A, 0x8C, 0x03, 0x00, 0x00};
static const unsigned char GROWTH_STEPS_STOCK[22] = {
    0x8B, 0x4E, 0x34, 0xB8, 0x89, 0x88, 0x88, 0x88, 0xF7, 0xA4, 0x39, 0x94, 0x03, 0x00, 0x00, 0x8B,
    0xC2, 0xC1, 0xE8, 0x05, 0x33, 0xD2};
static const unsigned char GROWTH_USED_STOCK[22] = {
    0x8B, 0x81, 0x68, 0xE1, 0x01, 0x00, 0x0F, 0xAF, 0xC3, 0x8B, 0xD0, 0xC1, 0xE2, 0x04, 0x2B, 0xD0,
    0xF7, 0xDA, 0x03, 0xD2, 0x03, 0xD2};
static const unsigned char SICK_STOCK[6] = {0x39, 0x74, 0x24, 0x10, 0x7D, 0x10};
static const unsigned char HUNGER_L3_STOCK[12] = {0x8B, 0x4E, 0x34, 0x8D, 0x84, 0x0F, 0xD4, 0x03, 0x00, 0x00, 0xEB, 0x25};
static const unsigned char HUNGER_L2_STOCK[12] = {0x8B, 0x56, 0x34, 0x8D, 0x84, 0x17, 0xD4, 0x03, 0x00, 0x00, 0xEB, 0x0A};
static const unsigned char HUNGER_L1_STOCK[10] = {0x8B, 0x46, 0x34, 0x8D, 0x84, 0x07, 0xD4, 0x03, 0x00, 0x00};

static const DWORD k_sale_money_back = 0x0042404Eu;
static const DWORD k_sale_earned_back = 0x0042407Au;
static const DWORD k_growth_steps_back = 0x0041FFFFu;   /* div dword ptr [ecx+0x1E168] */
static const unsigned int k_one = 1;                        /* what that div divides by here */
static const DWORD k_growth_used_back = 0x00420082u;
static const DWORD k_sick_yes = 0x0041E2AEu;
static const DWORD k_sick_no = 0x0041E2BEu;
static const DWORD k_hunger_back = 0x0042055Bu;

/* ------------------------------------------------------------ the arithmetic */

/* The sale's add of the price: stock *at += price (wrapping, as the game) at 1x. */
static void __cdecl sale_add(int *at, int price) {
    if (tenths[SALE] == DS_NORMAL) *at = (int)((unsigned int)*at + (unsigned int)price);
    else ds_add_money(at, ds_scale_down(price, tenths[SALE]));
}

/* One step's length in real-time seconds: 60 x speed at 1x (the stock divisions, unsigned). */
static unsigned int step_seconds(const char *state) {
    unsigned int speed = *(const unsigned int *)(state + STATE_SPEED);
    return speed * 600u / (unsigned int)tenths[GROWTH];
}

static unsigned int __cdecl growth_steps(const unsigned int *banked, const char *state) {
    if (tenths[GROWTH] == DS_NORMAL) return *banked / 60u / *(const unsigned int *)(state + STATE_SPEED);
    return *banked / step_seconds(state);
}

static unsigned int __cdecl growth_used(const char *state, unsigned int steps) {
    return steps * step_seconds(state);
}

static int __cdecl sick_roll(int roll, int x) {
    return ds_chance(roll, x, tenths[SICK]);
}

static void __cdecl lose_food(int *food) {
    *food -= ds_scale_spread(1, tenths[HUNGER]);
}

/* ------------------------------------------------------------ the stubs */

__declspec(naked) static void stub_sale_money(void) {
    __asm {
        mov ecx, dword ptr [edx + ecx*8 + 0x14B60]
        pushad
        push ecx
        lea eax, [edx + 0x20]
        push eax
        call sale_add
        add esp, 8
        popad
        jmp dword ptr [k_sale_money_back]
    }
}

__declspec(naked) static void stub_sale_earned(void) {
    __asm {
        mov ecx, dword ptr [edx + eax*8 + 0x14B60]
        pushad
        push ecx
        lea eax, [edx + 0x38C]
        push eax
        call sale_add
        add esp, 8
        popad
        jmp dword ptr [k_sale_earned_back]
    }
}

/* In: esi the tank scene, edi the fish's offset in the state. Out: edx:eax the steps and ecx such
   that the stock div [ecx+0x1E168] that follows (0x41FFFF, on the next page, left as it is) divides
   by 1. ecx is not read again before it is loaded afresh (0x420017, 0x420062). */
__declspec(naked) static void stub_growth_steps(void) {
    __asm {
        mov ecx, dword ptr [esi + 0x34]
        push ecx
        lea eax, [ecx + edi + 0x394]
        push eax
        call growth_steps
        add esp, 8
        xor edx, edx
        mov ecx, offset k_one
        sub ecx, STATE_SPEED
        jmp dword ptr [k_growth_steps_back]
    }
}

/* In: ecx the state, ebx the steps. Out: edx minus the seconds they used. */
__declspec(naked) static void stub_growth_used(void) {
    __asm {
        push ecx
        push ebx
        push ecx
        call growth_used
        add esp, 8
        pop ecx
        neg eax
        mov edx, eax
        jmp dword ptr [k_growth_used_back]
    }
}

/* In: esi X, [esp+0x10] the roll. */
__declspec(naked) static void stub_sick(void) {
    __asm {
        pushad
        push esi
        push dword ptr [esp + 0x34]
        call sick_roll
        add esp, 8
        test eax, eax
        popad
        jz healthy
        jmp dword ptr [k_sick_yes]
    healthy:
        jmp dword ptr [k_sick_no]
    }
}

__declspec(naked) static void stub_hunger_common(void) {
    __asm {
        pushad
        push eax
        call lose_food
        add esp, 4
        popad
        jmp dword ptr [k_hunger_back]
    }
}

__declspec(naked) static void stub_hunger_l3(void) {
    __asm {
        mov ecx, dword ptr [esi + 0x34]
        lea eax, [edi + ecx + 0x3D4]
        jmp stub_hunger_common
    }
}

__declspec(naked) static void stub_hunger_l2(void) {
    __asm {
        mov edx, dword ptr [esi + 0x34]
        lea eax, [edi + edx + 0x3D4]
        jmp stub_hunger_common
    }
}

__declspec(naked) static void stub_hunger_l1(void) {
    __asm {
        mov eax, dword ptr [esi + 0x34]
        lea eax, [edi + eax + 0x3D4]
        jmp stub_hunger_common
    }
}

/* ------------------------------------------------------------ store prices */

#define STORE_LINE_SITE_VA 0x004274B1u
#define STORE_TEST_SITE_VA 0x0042811Cu
#define STORE_SUPPLY_SITE_VA 0x00427557u
#define STORE_SUPPLY_SPENT_SITE_VA 0x00427564u
#define STORE_ITEM_SITE_VA 0x00427B87u
#define STORE_ITEM_SPENT_SITE_VA 0x00427B94u
#define STORE_REFUND_SITE_VA 0x00427EA6u
#define STORE_REFUND_SPENT_SITE_VA 0x00427EB3u
#define STORE_RESEARCH_1_SITE_VA 0x00427654u
#define STORE_RESEARCH_1_SPENT_SITE_VA 0x00427663u
#define STORE_RESEARCH_2_SITE_VA 0x0042768Au
#define STORE_RESEARCH_2_SPENT_SITE_VA 0x00427699u
#define STORE_RESEARCH_3_SITE_VA 0x004276D2u
#define STORE_RESEARCH_3_SPENT_SITE_VA 0x004276E1u
#define STORE_RESEARCH_4_SITE_VA 0x00427708u
#define STORE_RESEARCH_4_SPENT_SITE_VA 0x00427717u
#define STORE_RESEARCH_5_SITE_VA 0x00427749u
#define STORE_RESEARCH_5_SPENT_SITE_VA 0x00427758u
#define STORE_RESEARCH_6_SITE_VA 0x00427773u
#define STORE_RESEARCH_6_SPENT_SITE_VA 0x00427782u

static const unsigned char STORE_LINE_STOCK[6] = {0x50, 0x68, 0xAD, 0x00, 0x00, 0x00};
static const unsigned char STORE_TEST_STOCK[6] = {0x3B, 0x9A, 0x8C, 0x03, 0x00, 0x00};
static const unsigned char STORE_SUPPLY_STOCK[6] = {0x29, 0x91, 0x8C, 0x03, 0x00, 0x00};
static const unsigned char STORE_SUPPLY_SPENT_STOCK[7] = {0x01, 0x41, 0x24, 0x8B, 0x4C, 0x24, 0x10};
static const unsigned char STORE_SUB_EAX_STOCK[6] = {0x29, 0x90, 0x8C, 0x03, 0x00, 0x00};  /* sub [eax+0x38C],edx */
static const unsigned char STORE_ADD_SPENT_STOCK[6] = {0x01, 0x50, 0x24, 0x8B, 0x46, 0x10}; /* add [eax+0x24],edx */
static const unsigned char STORE_REFUND_STOCK[6] = {0x01, 0x90, 0x8C, 0x03, 0x00, 0x00};
static const unsigned char STORE_REFUND_SPENT_STOCK[6] = {0x29, 0x48, 0x24, 0x8B, 0x56, 0x10};

static int __cdecl store_price(int price) {
    return ds_store_price(price, tenths[STORE]);
}

/* reg = store_price(reg), every other register (and the stack) kept. */
#define SCALE_REG(NAME, REG, SLOT)                          \
    __declspec(naked) static void NAME(void) {              \
        __asm { pushad }                                    \
        __asm { push REG }                                  \
        __asm { call store_price }                          \
        __asm { add esp, 4 }                                \
        __asm { mov dword ptr [esp + SLOT], eax }           \
        __asm { popad }                                     \
        __asm { ret }                                       \
    }
SCALE_REG(scale_eax, eax, 0x1C)
SCALE_REG(scale_ecx, ecx, 0x18)
SCALE_REG(scale_edx, edx, 0x14)
SCALE_REG(scale_ebx, ebx, 0x10)

static const DWORD k_store_line_back = 0x004274B7u;
static const DWORD k_store_test_back = 0x00428122u;
static const DWORD k_store_supply_back = 0x0042755Du;
static const DWORD k_store_supply_spent_back = 0x0042756Bu;
static const DWORD k_store_refund_back = 0x00427EACu;
static const DWORD k_store_refund_spent_back = 0x00427EB9u;

__declspec(naked) static void stub_store_line(void) {
    __asm {
        call scale_eax
        push eax
        push 0xAD
        jmp dword ptr [k_store_line_back]
    }
}

__declspec(naked) static void stub_store_test(void) {
    __asm {
        call scale_ebx
        cmp ebx, dword ptr [edx + 0x38C]
        jmp dword ptr [k_store_test_back]
    }
}

__declspec(naked) static void stub_store_supply(void) {
    __asm {
        call scale_edx
        sub dword ptr [ecx + 0x38C], edx
        jmp dword ptr [k_store_supply_back]
    }
}

__declspec(naked) static void stub_store_supply_spent(void) {
    __asm {
        call scale_eax
        add dword ptr [ecx + 0x24], eax
        mov ecx, dword ptr [esp + 0x10]
        jmp dword ptr [k_store_supply_spent_back]
    }
}

__declspec(naked) static void stub_store_refund(void) {
    __asm {
        call scale_edx
        add dword ptr [eax + 0x38C], edx
        jmp dword ptr [k_store_refund_back]
    }
}

__declspec(naked) static void stub_store_refund_spent(void) {
    __asm {
        call scale_ecx
        sub dword ptr [eax + 0x24], ecx
        mov edx, dword ptr [esi + 0x10]
        jmp dword ptr [k_store_refund_spent_back]
    }
}

/* A purchase's money (sub [eax+0x38C],edx) and Money Spent (add [eax+0x24],edx / mov eax,[esi+0x10]):
   the permanent items (0x427B87, 0x427B94) and each research level. */
#define STORE_PAY(NAME, SITE)                               \
    static const DWORD k_##NAME = (SITE) + 6;               \
    __declspec(naked) static void NAME(void) {              \
        __asm { call scale_edx }                            \
        __asm { sub dword ptr [eax + 0x38C], edx }          \
        __asm { jmp dword ptr [k_##NAME] }                  \
    }
#define STORE_SPENT(NAME, SITE)                             \
    static const DWORD k_##NAME = (SITE) + 6;               \
    __declspec(naked) static void NAME(void) {              \
        __asm { call scale_edx }                            \
        __asm { add dword ptr [eax + 0x24], edx }           \
        __asm { mov eax, dword ptr [esi + 0x10] }           \
        __asm { jmp dword ptr [k_##NAME] }                  \
    }
STORE_PAY(stub_store_item, STORE_ITEM_SITE_VA)
STORE_SPENT(stub_store_item_spent, STORE_ITEM_SPENT_SITE_VA)
STORE_PAY(stub_research_1, STORE_RESEARCH_1_SITE_VA)
STORE_SPENT(stub_research_1_spent, STORE_RESEARCH_1_SPENT_SITE_VA)
STORE_PAY(stub_research_2, STORE_RESEARCH_2_SITE_VA)
STORE_SPENT(stub_research_2_spent, STORE_RESEARCH_2_SPENT_SITE_VA)
STORE_PAY(stub_research_3, STORE_RESEARCH_3_SITE_VA)
STORE_SPENT(stub_research_3_spent, STORE_RESEARCH_3_SPENT_SITE_VA)
STORE_PAY(stub_research_4, STORE_RESEARCH_4_SITE_VA)
STORE_SPENT(stub_research_4_spent, STORE_RESEARCH_4_SPENT_SITE_VA)
STORE_PAY(stub_research_5, STORE_RESEARCH_5_SITE_VA)
STORE_SPENT(stub_research_5_spent, STORE_RESEARCH_5_SPENT_SITE_VA)
STORE_PAY(stub_research_6, STORE_RESEARCH_6_SITE_VA)
STORE_SPENT(stub_research_6_spent, STORE_RESEARCH_6_SPENT_SITE_VA)

static int build_store(ftfp_site_write *w) {
    static const struct { unsigned int va; int length; const unsigned char *stock; void (*stub)(void); } SITES[] = {
        {STORE_LINE_SITE_VA, 6, STORE_LINE_STOCK, stub_store_line},
        {STORE_TEST_SITE_VA, 6, STORE_TEST_STOCK, stub_store_test},
        {STORE_SUPPLY_SITE_VA, 6, STORE_SUPPLY_STOCK, stub_store_supply},
        {STORE_SUPPLY_SPENT_SITE_VA, 7, STORE_SUPPLY_SPENT_STOCK, stub_store_supply_spent},
        {STORE_ITEM_SITE_VA, 6, STORE_SUB_EAX_STOCK, stub_store_item},
        {STORE_ITEM_SPENT_SITE_VA, 6, STORE_ADD_SPENT_STOCK, stub_store_item_spent},
        {STORE_REFUND_SITE_VA, 6, STORE_REFUND_STOCK, stub_store_refund},
        {STORE_REFUND_SPENT_SITE_VA, 6, STORE_REFUND_SPENT_STOCK, stub_store_refund_spent},
        {STORE_RESEARCH_1_SITE_VA, 6, STORE_SUB_EAX_STOCK, stub_research_1},
        {STORE_RESEARCH_1_SPENT_SITE_VA, 6, STORE_ADD_SPENT_STOCK, stub_research_1_spent},
        {STORE_RESEARCH_2_SITE_VA, 6, STORE_SUB_EAX_STOCK, stub_research_2},
        {STORE_RESEARCH_2_SPENT_SITE_VA, 6, STORE_ADD_SPENT_STOCK, stub_research_2_spent},
        {STORE_RESEARCH_3_SITE_VA, 6, STORE_SUB_EAX_STOCK, stub_research_3},
        {STORE_RESEARCH_3_SPENT_SITE_VA, 6, STORE_ADD_SPENT_STOCK, stub_research_3_spent},
        {STORE_RESEARCH_4_SITE_VA, 6, STORE_SUB_EAX_STOCK, stub_research_4},
        {STORE_RESEARCH_4_SPENT_SITE_VA, 6, STORE_ADD_SPENT_STOCK, stub_research_4_spent},
        {STORE_RESEARCH_5_SITE_VA, 6, STORE_SUB_EAX_STOCK, stub_research_5},
        {STORE_RESEARCH_5_SPENT_SITE_VA, 6, STORE_ADD_SPENT_STOCK, stub_research_5_spent},
        {STORE_RESEARCH_6_SITE_VA, 6, STORE_SUB_EAX_STOCK, stub_research_6},
        {STORE_RESEARCH_6_SPENT_SITE_VA, 6, STORE_ADD_SPENT_STOCK, stub_research_6_spent},
    };
    int i;
    for (i = 0; i < (int)(sizeof SITES / sizeof SITES[0]); ++i) {
        ftfp_site_branch(&w[i], SITES[i].va, SITES[i].length, SITES[i].stock, 0xE9, (const void *)SITES[i].stub);
    }
    return i;
}

/* ------------------------------------------------------------ install */

static int build(ftfp_site_write *w) {
    int n = 0;
    if (tenths[SALE]) {
        ftfp_site_branch(&w[n++], SALE_MONEY_SITE_VA, 10, SALE_MONEY_STOCK, 0xE9, (const void *)stub_sale_money);
        ftfp_site_branch(&w[n++], SALE_EARNED_SITE_VA, 13, SALE_EARNED_STOCK, 0xE9, (const void *)stub_sale_earned);
    }
    if (tenths[GROWTH]) {
        ftfp_site_branch(&w[n++], GROWTH_STEPS_SITE_VA, 22, GROWTH_STEPS_STOCK, 0xE9, (const void *)stub_growth_steps);
        ftfp_site_branch(&w[n++], GROWTH_USED_SITE_VA, 22, GROWTH_USED_STOCK, 0xE9, (const void *)stub_growth_used);
    }
    if (tenths[SICK]) {
        ftfp_site_branch(&w[n++], SICK_SITE_VA, 6, SICK_STOCK, 0xE9, (const void *)stub_sick);
    }
    if (tenths[HUNGER]) {
        ftfp_site_branch(&w[n++], HUNGER_L3_SITE_VA, 12, HUNGER_L3_STOCK, 0xE9, (const void *)stub_hunger_l3);
        ftfp_site_branch(&w[n++], HUNGER_L2_SITE_VA, 12, HUNGER_L2_STOCK, 0xE9, (const void *)stub_hunger_l2);
        ftfp_site_branch(&w[n++], HUNGER_L1_SITE_VA, 10, HUNGER_L1_STOCK, 0xE9, (const void *)stub_hunger_l1);
    }
    if (tenths[STORE]) n += build_store(w + n);
    return n;
}

/* Called once by the executable's startup loader, before WinMain. */
int __stdcall FtfpStartup(void) {
    ftfp_site_write w[28];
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
int __stdcall FtfpFishSlidersInstalled(void) { return installed; }

BOOL WINAPI DllMain(HINSTANCE instance, DWORD reason, LPVOID reserved) {
    (void)reserved;
    if (reason == DLL_PROCESS_ATTACH) {
        DisableThreadLibraryCalls(instance);
    }
    return TRUE;
}
