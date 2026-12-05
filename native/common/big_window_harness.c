/* big_window_harness -- tests/test_big_window.py's checks of "Big Window.dll" (both games), on hidden windows that
   nobody sees (never shown, never focused; no mouse or keyboard is used).  Not shipped.

   Built twice: with /DPLANT it includes native/ftfp_plant_big_window/ftfp_plant_big_window.c, else Fish's.

     size <room_w> <room_h> <min_w> <min_h>      prints "size <ok> <w> <h>"                      (bw_client_size)
     place <l> <t> <r> <b> <cx> <cy> <ow> <oh>   prints "place <x> <y>"                           (bw_place)
     fish                                        the Fish hook on a hidden captioned 800x600 window: windowed ->
                                                 "fish windowed <cw> <ch>", full screen -> "fish fullscreen <cw> <ch>"
     plant <SDL2.dll>                            Plant Tycoon's SDL2.dll (2.0.3): a hidden resizable 800x600 window,
                                                 the hook of SDL_SetWindowMinimumSize ("plant window <w> <h> <hint>"),
                                                 a software renderer with the game's logical size; then for each
                                                 window size, every window pixel along the middle row and column is
                                                 pushed as an SDL mouse motion: SDL's own event watch converts it,
                                                 and to_game must give that, kept inside the picture; and every game
                                                 pixel taken to the window and back is itself.
                                                 "plant <w>x<h> ok <n>" per size, "FAIL ..." otherwise.
   Exit code 0 only with no failure. */
#include <stdio.h>
#include <stdlib.h>
#ifdef PLANT
#include "../ftfp_plant_big_window/ftfp_plant_big_window.c"
#else
#include "../ftfp_fish_big_window/ftfp_fish_big_window.c"
#endif

static int failures;

#ifndef PLANT
static HWND fish_window;
static sdl_surface fish_surface;

static sdl_surface *__cdecl fake_set_video_mode(int width, int height, int bpp, DWORD flags) {
    RECT r = {0, 0, width, height};
    (void)bpp;
    AdjustWindowRect(&r, WS_OVERLAPPEDWINDOW, FALSE);
    SetWindowPos(fish_window, NULL, 200, 150, r.right - r.left, r.bottom - r.top, SWP_NOZORDER | SWP_NOACTIVATE);
    fish_surface.flags = flags;
    fish_surface.w = width;
    fish_surface.h = height;
    return &fish_surface;
}

static int __cdecl fake_wm_info(sdl_wm_info *info) {
    info->window = fish_window;
    return 1;
}

static int run_fish(void) {
    RECT client;
    fish_window = CreateWindowExW(0, L"STATIC", L"big window harness", WS_OVERLAPPEDWINDOW, 200, 150, 800, 600,
                                  NULL, NULL, GetModuleHandleW(NULL), NULL);
    if (fish_window == NULL) return 3;
    next_set_video_mode = fake_set_video_mode;
    sdl_wm_info_get = fake_wm_info;
    hook_set_video_mode(800, 600, 32, 0);
    GetClientRect(fish_window, &client);
    printf("fish windowed %ld %ld\n", client.right, client.bottom);
    hook_set_video_mode(800, 600, 32, SDL_FULLSCREEN);
    GetClientRect(fish_window, &client);
    printf("fish fullscreen %ld %ld\n", client.right, client.bottom);
    DestroyWindow(fish_window);
    return 0;
}
#else
typedef int(__cdecl *init_fn)(unsigned int);
typedef void *(__cdecl *create_window_fn)(const char *, int, int, int, int, unsigned int);
typedef void *(__cdecl *create_renderer_fn)(void *, int, unsigned int);
typedef int(__cdecl *logical_fn)(void *, int, int);
typedef void(__cdecl *window_size_fn)(void *, int, int);
typedef void(__cdecl *get_window_size_fn)(void *, int *, int *);
typedef int(__cdecl *push_fn)(void *);
typedef int(__cdecl *poll_fn)(void *);
typedef unsigned int(__cdecl *window_id_fn)(void *);
typedef const char *(__cdecl *get_hint_fn)(const char *);
typedef void(__cdecl *quit_fn)(void);

static poll_fn poll_event;
static push_fn push_event;

/* SDL's own conversion of window pixel (x, y): a mouse motion through its event watch, read back from the queue. */
static int sdl_converts(unsigned int id, int x, int y, int *gx, int *gy) {
    unsigned int e[16];
    while (poll_event(e)) {
    }
    memset(e, 0, sizeof e);
    e[0] = 0x400;   /* SDL_MOUSEMOTION */
    e[2] = id;
    e[5] = (unsigned int)x;
    e[6] = (unsigned int)y;
    if (push_event(e) != 1) return 0;
    while (poll_event(e)) {
        if (e[0] == 0x400) {
            *gx = (int)e[5];
            *gy = (int)e[6];
            return 1;
        }
    }
    return 0;
}

static void check_point(unsigned int id, int x, int y, const char *size) {
    int gx, gy, tx = x, ty = y;
    if (!sdl_converts(id, x, y, &gx, &gy)) {
        printf("FAIL %s: no event for %d,%d\n", size, x, y);
        ++failures;
        return;
    }
    gx = gx < 0 ? 0 : (gx > 799 ? 799 : gx);
    gy = gy < 0 ? 0 : (gy > 599 ? 599 : gy);
    to_game(&tx, &ty);
    if (tx != gx || ty != gy) {
        printf("FAIL %s: window %d,%d -> %d,%d, SDL says %d,%d\n", size, x, y, tx, ty, gx, gy);
        ++failures;
    }
}

static int run_plant(const char *sdl_path) {
    static const int sizes[][2] = {{800, 600}, {1024, 768}, {1920, 1080}, {1366, 768}, {1200, 1000}, {2560, 1440}};
    HMODULE sdl = LoadLibraryA(sdl_path);
    init_fn init;
    create_window_fn create_window;
    create_renderer_fn create_renderer;
    logical_fn set_logical;
    window_size_fn set_size;
    get_window_size_fn get_size;
    window_id_fn window_id;
    get_hint_fn get_hint;
    quit_fn quit;
    void *window, *r;
    unsigned int id;
    const char *hint;
    int i, w, h;
    if (sdl == NULL) return 3;
    init = (init_fn)GetProcAddress(sdl, "SDL_Init");
    create_window = (create_window_fn)GetProcAddress(sdl, "SDL_CreateWindow");
    create_renderer = (create_renderer_fn)GetProcAddress(sdl, "SDL_CreateRenderer");
    set_logical = (logical_fn)GetProcAddress(sdl, "SDL_RenderSetLogicalSize");
    set_size = (window_size_fn)GetProcAddress(sdl, "SDL_SetWindowSize");
    get_size = (get_window_size_fn)GetProcAddress(sdl, "SDL_GetWindowSize");
    window_id = (window_id_fn)GetProcAddress(sdl, "SDL_GetWindowID");
    get_hint = (get_hint_fn)GetProcAddress(sdl, "SDL_GetHint");
    quit = (quit_fn)GetProcAddress(sdl, "SDL_Quit");
    push_event = (push_fn)GetProcAddress(sdl, "SDL_PushEvent");
    poll_event = (poll_fn)GetProcAddress(sdl, "SDL_PollEvent");
    if (stock_sdl() != sdl) {
        printf("FAIL the event watch's bytes\n");
        return 1;
    }
    get_renderer = (get_renderer_fn)GetProcAddress(sdl, "SDL_GetRenderer");
    logical_size = (logical_size_fn)GetProcAddress(sdl, "SDL_RenderGetLogicalSize");
    wm_info = (wm_info_fn)GetProcAddress(sdl, "SDL_GetWindowWMInfo");
    set_hint = (set_hint_fn)GetProcAddress(sdl, "SDL_SetHint");
    real_min_size = (min_size_fn)GetProcAddress(sdl, "SDL_SetWindowMinimumSize");
    if (init(0x20) != 0) return 3;   /* SDL_INIT_VIDEO */
    /* as the game's window setup: resizable (0x20), here also hidden (0x8) */
    window = create_window("big window harness", 100, 100, 800, 600, 0x20 | 0x8);
    if (window == NULL) return 3;
    hook_min_size(window, 800, 600);
    get_size(window, &w, &h);
    hint = get_hint("SDL_RENDER_SCALE_QUALITY");
    printf("plant window %d %d %s\n", w, h, hint != NULL ? hint : "none");
    r = create_renderer(window, -1, 1);   /* SDL_RENDERER_SOFTWARE */
    if (r == NULL || set_logical(r, 800, 600) != 0) return 3;
    id = window_id(window);
    for (i = 0; i < (int)(sizeof sizes / sizeof sizes[0]); ++i) {
        char name[32];
        int x, y, n = 0, before = failures;
        set_size(window, sizes[i][0], sizes[i][1]);
        get_size(window, &w, &h);
        sprintf(name, "%dx%d", w, h);
        for (x = 0; x < w; ++x, ++n) check_point(id, x, h / 2, name);
        for (y = 0; y < h; ++y, ++n) check_point(id, w / 2, y, name);
        for (x = 0; x < 800; ++x, ++n) {
            int wx = x, wy = 300, gx, gy;
            to_window(&wx, &wy);
            gx = wx;
            gy = wy;
            to_game(&gx, &gy);
            if (gx != x || gy != 300) {
                printf("FAIL %s: game x %d -> window %d -> game %d\n", name, x, wx, gx);
                ++failures;
            }
        }
        for (y = 0; y < 600; ++y, ++n) {
            int wx = 400, wy = y, gx, gy;
            to_window(&wx, &wy);
            gx = wx;
            gy = wy;
            to_game(&gx, &gy);
            if (gx != 400 || gy != y) {
                printf("FAIL %s: game y %d -> window %d -> game %d\n", name, y, wy, gy);
                ++failures;
            }
        }
        if (failures == before) printf("plant %s ok %d\n", name, n);
    }
    quit();
    return 0;
}
#endif

int main(int argc, char **argv) {
    int code = 2;
    if (argc == 6 && strcmp(argv[1], "size") == 0) {
        int w = 0, h = 0, ok = bw_client_size(atoi(argv[2]), atoi(argv[3]), atoi(argv[4]), atoi(argv[5]), &w, &h);
        printf("size %d %d %d\n", ok, w, h);
        code = 0;
    } else if (argc == 10 && strcmp(argv[1], "place") == 0) {
        RECT work;
        int x, y;
        SetRect(&work, atoi(argv[2]), atoi(argv[3]), atoi(argv[4]), atoi(argv[5]));
        bw_place(&work, atoi(argv[6]), atoi(argv[7]), atoi(argv[8]), atoi(argv[9]), &x, &y);
        printf("place %d %d\n", x, y);
        code = 0;
#ifndef PLANT
    } else if (argc == 2 && strcmp(argv[1], "fish") == 0) {
        code = run_fish();
#else
    } else if (argc == 3 && strcmp(argv[1], "plant") == 0) {
        code = run_plant(argv[2]);
#endif
    }
    if (code == 0 && failures != 0) code = 1;
    return code;
}
