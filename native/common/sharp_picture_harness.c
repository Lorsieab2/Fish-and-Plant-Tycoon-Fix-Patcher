/* Test harness for the Sharp Picture filter (tests/test_sharp_picture.py builds and runs it; never shipped).

   sharp_picture_harness image <frame.argb> <window w> <window h> <stretch 0|1> <round 0|1> <out prefix>
                         [<strength 0..100, default 100> [<style 0 AI 4K Filter | 1 Pixel-Sharp>]]
       The filter code the DLLs compile (sharp_picture.h) draws the 800x600 frame into a hidden window of that client
       size on a Direct3D 9Ex device of its own, the back buffer is read back (not presented), and it is compared
       with the research prototype's CPU reference (vv4k_filters.c) in the same rectangle.  Writes
       <prefix>.gpu.argb and <prefix>.cpu.argb and prints "stages S worst D over N of T".  (The CPU reference is
       the AI 4K Filter at Strength 100; other strengths and Pixel-Sharp are compared by the test itself.)

   sharp_picture_harness fit
       (Built with FISH_FIT: Maximizable Window's own fit_picture and to_picture, copied from its source by the
       test.)  For every client size from 400x300 to 3840x2160, the rectangle the Fish filter draws in is the one
       Maximizable Window maps the mouse with.  Prints "fit ok N sizes" or the first size that differs. */
#define SP_FRAME_W 800
#define SP_FRAME_H 600
#include "sharp_picture.h"
#include "vv4k_filters.h"
#include <stdio.h>
#include <stdlib.h>

#ifdef FISH_FIT
#include "fish_fit.h"   /* typedef struct fit; fit_picture; to_picture (from native/ftfp_fish_window) */

static int run_fit(void) {
    int cw, ch, s, n = 0;
    sp_round = 0;
    for (s = 0; s <= 1; ++s) {   /* black bars, then Stretch to Screen (both read Stretch= with the same rule) */
        sp_stretch = s;
        for (cw = 400; cw <= 3840; ++cw) {
            for (ch = 300; ch <= 2160; ch += (cw % 7) + 1) {
                int x, y, w, h;
                fit f = fit_picture(cw, ch, SP_FRAME_W, SP_FRAME_H, s);
                sp_fit(cw, ch, &x, &y, &w, &h);
                if (x != f.x || y != f.y || w != f.w || h != f.h) {
                    printf("fit differs at %dx%d stretch %d: filter %d,%d %dx%d, window %d,%d %dx%d\n", cw, ch, s, x,
                           y, w, h, f.x, f.y, f.w, f.h);
                    return 1;
                }
                /* shown at its size or larger on both axes: the first and last drawn pixels are the picture's first
                   and last for the mouse (smaller, Maximizable Window skips pixels in both) */
                if (w >= SP_FRAME_W && h >= SP_FRAME_H &&
                    (to_picture(x, f.x, f.w, SP_FRAME_W) != 0 || to_picture(x + w - 1, f.x, f.w, SP_FRAME_W) != SP_FRAME_W - 1 ||
                     to_picture(y, f.y, f.h, SP_FRAME_H) != 0 || to_picture(y + h - 1, f.y, f.h, SP_FRAME_H) != SP_FRAME_H - 1)) {
                    printf("mapping differs at %dx%d stretch %d\n", cw, ch, s);
                    return 1;
                }
                ++n;
            }
        }
    }
    printf("fit ok %d sizes\n", n);
    return 0;
}
#endif

static int write_file(const char *prefix, const char *suffix, const unsigned int *pixels, size_t count) {
    char path[1024];
    FILE *file = NULL;
    sprintf_s(path, sizeof path, "%s.%s.argb", prefix, suffix);
    if (fopen_s(&file, path, "wb") != 0 || file == NULL) return 0;
    fwrite(pixels, 4, count, file);
    fclose(file);
    return 1;
}

static int run_image(const char *frame_path, int cw, int ch, int stretch, int round_bars, const char *prefix,
                     int strength, int style) {
    vv4k_image frame, reference;
    unsigned int *gpu;
    FILE *file = NULL;
    HWND hwnd;
    IDirect3DSurface9 *back = NULL, *copy = NULL;
    D3DLOCKED_RECT locked;
    int stages = 0, q = -1, worst = 0, x, y, fx, fy, fw, fh, k;
    long long over = 0;
    if (vv4k_alloc(&frame, SP_FRAME_W, SP_FRAME_H) != 0 || fopen_s(&file, frame_path, "rb") != 0 || file == NULL) {
        printf("no frame\n");
        return 2;
    }
    fread(frame.pixels, 4, (size_t)SP_FRAME_W * SP_FRAME_H, file);
    fclose(file);
    sp_stretch = stretch;
    sp_round = round_bars;
    sp_strength = strength;
    sp_style = style;
    hwnd = CreateWindowExW(0, L"STATIC", L"sharp picture harness", WS_POPUP, 0, 0, cw, ch, NULL, NULL, NULL, NULL);
    if (hwnd == NULL) {
        printf("no window\n");
        return 2;
    }
    if (!sp_ready(hwnd, cw, ch) || !sp_upload(frame.pixels, SP_FRAME_W * 4) || !sp_render(cw, ch, &stages, &q)) {
        printf("no Direct3D 9Ex device\n");
        return 3;
    }
    gpu = (unsigned int *)malloc((size_t)cw * ch * 4);
    if (gpu == NULL ||
        FAILED(IDirect3DDevice9_GetBackBuffer((IDirect3DDevice9 *)sp_dev, 0, 0, D3DBACKBUFFER_TYPE_MONO, &back)) ||
        FAILED(IDirect3DDevice9_CreateOffscreenPlainSurface((IDirect3DDevice9 *)sp_dev, cw, ch, D3DFMT_X8R8G8B8,
                                                            D3DPOOL_SYSTEMMEM, &copy, NULL)) ||
        FAILED(IDirect3DDevice9_GetRenderTargetData((IDirect3DDevice9 *)sp_dev, back, copy)) ||
        FAILED(IDirect3DSurface9_LockRect(copy, &locked, NULL, D3DLOCK_READONLY))) {
        printf("no read back\n");
        return 3;
    }
    for (y = 0; y < ch; ++y) {
        memcpy(gpu + (size_t)y * cw, (const unsigned char *)locked.pBits + (size_t)y * locked.Pitch, (size_t)cw * 4);
    }
    IDirect3DSurface9_UnlockRect(copy);
    if (vv4k_alloc(&reference, cw, ch) != 0) return 2;
    for (k = 0; k < cw * ch; ++k) reference.pixels[k] = 0xFF000000u;
    sp_fit(cw, ch, &fx, &fy, &fw, &fh);
    if (stages == 2) {
        vv4k_image x2, x4;
        vv4k_edge_directed_2x(&frame, &x2);
        vv4k_edge_directed_2x(&x2, &x4);
        vv4k_fit_catmull_rom(&x4, SP_FRAME_W, SP_FRAME_H, 4.0, -1.5, &reference, fx, fy, fw, fh);
        vv4k_free(&x2);
        vv4k_free(&x4);
    } else {
        vv4k_image x2;
        vv4k_edge_directed_2x(&frame, &x2);
        vv4k_fit_catmull_rom(&x2, SP_FRAME_W, SP_FRAME_H, 2.0, -0.5, &reference, fx, fy, fw, fh);
        vv4k_free(&x2);
    }
    for (k = 0; k < cw * ch; ++k) {
        unsigned int a = gpu[k], b = reference.pixels[k];
        int c, d = 0;
        for (c = 0; c < 24; c += 8) {
            int e = abs((int)((a >> c) & 0xFF) - (int)((b >> c) & 0xFF));
            if (e > d) d = e;
        }
        if (d > worst) worst = d;
        if (d > 2) ++over;
        gpu[k] |= 0xFF000000u;
    }
    write_file(prefix, "gpu", gpu, (size_t)cw * ch);
    write_file(prefix, "cpu", reference.pixels, (size_t)cw * ch);
    printf("stages %d worst %d over %lld of %lld rect %d %d %d %d\n", stages, worst, over, (long long)cw * ch, fx, fy,
           fw, fh);
    IDirect3DSurface9_Release(copy);
    IDirect3DSurface9_Release(back);
    sp_free_device();
    DestroyWindow(hwnd);
    return 0;
}

int main(int argc, char **argv) {
#ifdef FISH_FIT
    if (argc >= 2 && strcmp(argv[1], "fit") == 0) return run_fit();
#endif
    if (argc >= 8 && strcmp(argv[1], "image") == 0) {
        return run_image(argv[2], atoi(argv[3]), atoi(argv[4]), atoi(argv[5]), atoi(argv[6]), argv[7],
                         argc >= 9 ? atoi(argv[8]) : 100, argc >= 10 ? atoi(argv[9]) : SP_STYLE_AI_4K);
    }
    printf("usage: see the comment at the top of sharp_picture_harness.c\n");
    return 2;
}
