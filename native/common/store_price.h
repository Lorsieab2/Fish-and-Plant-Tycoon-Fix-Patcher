/* The Store Prices slider for a companion DLL that charges its own prices (DS Store Items, Multiple
   Ornaments, Store Upgrades and Items): its price goes through "Difficulty Sliders.dll"'s
   FtfpStorePrice export (native/common/difficulty_sliders.h, ds_store_price), so what it shows and
   charges is scaled exactly as the stock store's prices are, and only while that DLL has installed
   the slider. Without the DLL, or with the slider off, the price is the price. $0 stays $0. */
#ifndef FTFP_STORE_PRICE_H
#define FTFP_STORE_PRICE_H

#include <windows.h>

typedef int (__stdcall *ftfp_store_price_fn)(int price);

static int ftfp_store_price(int price) {
    static ftfp_store_price_fn fn = NULL;
    if (fn == NULL) {
        HMODULE sliders = GetModuleHandleW(L"Difficulty Sliders.dll");
        if (sliders != NULL) fn = (ftfp_store_price_fn)GetProcAddress(sliders, "FtfpStorePrice");
    }
    return fn != NULL ? fn(price) : price;
}

#endif
