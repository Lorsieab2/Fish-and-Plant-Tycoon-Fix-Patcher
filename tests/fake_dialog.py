"""A dialog in memory, for the emulated tests of the DLLs' Win32 dialogs (native/common/scroll_both.h).

The DLL's own DialogBoxIndirectParamW call is answered by a test; the template and the dialog procedure
it passes are kept. FakeDialog reads the template (its style, size and controls, in dialog units turned
into pixels), then answers the user32 functions the dialog procedure and scroll_both.h call: window
styles and properties, the client area, the scroll bars' SCROLLINFO, ScrollWindowEx moving the child
controls, and so on. It is no Windows: it keeps just enough state to show what the code asked for.
"""

from __future__ import annotations

import struct

WS_VSCROLL, WS_HSCROLL, WS_THICKFRAME, WS_MAXIMIZEBOX, WS_VISIBLE = 0x00200000, 0x00100000, 0x00040000, 0x00010000, 0x10000000
DS_SETFONT = 0x40
SB_HORZ, SB_VERT, SB_BOTH = 0, 1, 3
SIF_RANGE, SIF_PAGE, SIF_POS, SIF_DISABLENOSCROLL, SIF_TRACKPOS = 0x1, 0x2, 0x4, 0x8, 0x10
WM_INITDIALOG, WM_SIZE, WM_HSCROLL, WM_VSCROLL = 0x110, 0x5, 0x114, 0x115
WM_COMMAND, WM_NEXTDLGCTL, BN_CLICKED = 0x111, 0x28, 0
SB_THUMBTRACK, SB_LINEDOWN = 5, 1
BAR = 17                                     # SM_CXVSCROLL / SM_CYHSCROLL
FRAME, CAPTION = 8, 31                       # the frame around the client area: each side, and the caption
UNIT_X, UNIT_Y = 7, 15                       # Segoe UI 9's dialog base units, in pixels
DIALOG, OLD_PROC, REFRESH = 0x5000, 0x7F000000, 0xC100


class Child:
    def __init__(self, hwnd: int, ident: int, style: int, rect: list[int]) -> None:
        self.hwnd, self.id, self.style, self.rect = hwnd, ident, style, rect
        self.proc = OLD_PROC + hwnd
        self.enabled = True


class FakeDialog:
    def __init__(self, emu, template: int) -> None:
        self.emu = emu
        self.props: dict[tuple[int, str], int] = {}
        self.calls: list[tuple] = []
        self.bars = {SB_HORZ: [0, 0, 1, 0, 0], SB_VERT: [0, 0, 1, 0, 0]}   # nMin, nMax, nPage, nPos, nTrackPos
        self.proc = OLD_PROC
        self.user = 0
        self.focus = 0                             # the control with the keyboard focus (0: none)
        self._read(template)

    # ---------------------------------------------------------- the template
    def _read(self, at: int) -> None:
        e = self.emu
        self.style, self.exstyle = e.read32(at), e.read32(at + 4)
        count, _x, _y, cx, cy = struct.unpack("<H4h", bytes(e.uc.mem_read(at + 8, 10)))
        self.size_units = (cx, cy)
        p = at + 18
        p = self._skip(p)                          # menu
        p = self._skip(p)                          # class
        self.title = e.wstring(p)
        p += 2 * (len(self.title) + 1)
        if self.style & DS_SETFONT:
            p += 2
            p += 2 * (len(e.wstring(p)) + 1)
        self.children: list[Child] = []
        for i in range(count):
            p = (p + 3) & ~3
            style = e.read32(p)
            x, y, w, h, ident = struct.unpack("<4hH", bytes(e.uc.mem_read(p + 8, 10)))
            p = self._skip(p + 18)                 # class
            p += 2 * (len(e.wstring(p)) + 1)       # text
            p += 2                                 # no creation data
            self.children.append(Child(0x5100 + i, ident, style, [self.px(x), self.py(y), self.px(x + w),
                                                                   self.py(y + h)]))
        # Windows makes the template's size the client area; scroll bars in the style take from it
        self.client = [self.px(cx) - (BAR if self.style & WS_VSCROLL else 0),
                       self.py(cy) - (BAR if self.style & WS_HSCROLL else 0)]

    def _skip(self, p: int) -> int:
        first = struct.unpack("<H", bytes(self.emu.uc.mem_read(p, 2)))[0]
        if first == 0xFFFF:
            return p + 4
        return p + 2 * (len(self.emu.wstring(p)) + 1)

    @staticmethod
    def px(units: int) -> int:
        return units * UNIT_X // 4

    @staticmethod
    def py(units: int) -> int:
        return units * UNIT_Y // 8

    # ---------------------------------------------------------- what the test reads
    def bar(self, which: int) -> dict:
        n_min, n_max, page, pos, _track = self.bars[which]
        return {"range": n_max - n_min + 1, "page": page, "pos": pos,
                "enabled": n_max - n_min + 1 > page}

    def child(self, ident: int) -> Child:
        return next(c for c in self.children if c.id == ident)

    def resize_client(self, width: int, height: int) -> None:
        self.client = [width, height]

    # ---------------------------------------------------------- user32
    def _window(self, hwnd: int):
        return self if hwnd == DIALOG else next((c for c in self.children if c.hwnd == hwnd), None)

    def _rect(self, address: int, rect) -> None:
        self.emu.uc.mem_write(address, struct.pack("<4i", *rect))

    def _get_rect(self, address: int) -> list[int]:
        return list(struct.unpack("<4i", bytes(self.emu.uc.mem_read(address, 16))))

    def functions(self) -> dict:
        """user32's functions, by name: (handler, bytes of arguments)."""
        e = self.emu

        def get_prop(_e):
            return self.props.get((e.arg(0), e.wstring(e.arg(1))), 0)

        def set_prop(_e):
            self.props[(e.arg(0), e.wstring(e.arg(1)))] = e.arg(2)
            return 1

        def remove_prop(_e):
            return self.props.pop((e.arg(0), e.wstring(e.arg(1))), 0)

        def get_long(_e):
            w, index = self._window(e.arg(0)), e.read32(e.uc.reg_read(_ESP()) + 8, signed=True)
            if index == -16:
                return w.style
            if index == -20:
                return getattr(w, "exstyle", 0)
            if index == -4:
                return w.proc
            if index == 8 and w is self:
                return self.user
            return 0

        def set_long(_e):
            w, index, value = self._window(e.arg(0)), e.read32(e.uc.reg_read(_ESP()) + 8, signed=True), e.arg(2)
            names = {-16: "style", -20: "exstyle", -4: "proc", 8: "user"}
            old = getattr(w, names.get(index, "_none"), 0)
            if index in names:
                setattr(w, names[index], value)
            self.calls.append(("SetWindowLong", e.arg(0), index, value))
            return old

        def client_rect(_e):
            w = self._window(e.arg(0))
            self._rect(e.arg(1), [0, 0, *self.client] if w is self else [0, 0, w.rect[2] - w.rect[0],
                                                                           w.rect[3] - w.rect[1]])
            return 1

        def metrics(_e):
            return BAR if e.arg(0) in (2, 3, 20, 21) else 0

        def adjust(_e):
            r = self._get_rect(e.arg(0))
            self._rect(e.arg(0), [r[0] - FRAME, r[1] - CAPTION, r[2] + FRAME, r[3] + FRAME])
            return 1

        def monitor_info(_e):
            self._rect(e.arg(1) + 4, [0, 0, 1920, 1080])
            self._rect(e.arg(1) + 20, [0, 0, 1920, 1040])
            return 1

        def set_pos(_e):
            w, h = e.arg(4), e.arg(5)
            self.calls.append(("SetWindowPos", w, h))
            self.client = [w - 2 * FRAME - (BAR if self.style & WS_VSCROLL else 0),
                           h - CAPTION - FRAME - (BAR if self.style & WS_HSCROLL else 0)]
            return 1

        def show_bar(_e):
            self.calls.append(("ShowScrollBar", e.arg(1), e.arg(2)))
            return 1

        def get_window(_e):
            hwnd, cmd = e.arg(0), e.arg(1)
            if cmd == 5:                                                       # GW_CHILD
                return self.children[0].hwnd if hwnd == DIALOG and self.children else 0
            if cmd == 2:                                                       # GW_HWNDNEXT
                hwnds = [c.hwnd for c in self.children]
                i = hwnds.index(hwnd) if hwnd in hwnds else -1
                return hwnds[i + 1] if 0 <= i < len(hwnds) - 1 else 0
            return 0

        def get_info(_e):
            n_min, n_max, page, pos, track = self.bars[e.arg(1)]
            e.uc.mem_write(e.arg(2) + 8, struct.pack("<iiIii", n_min, n_max, page, pos, track))
            return 1

        def set_info(_e):
            which, info = e.arg(1), e.arg(2)
            mask = e.read32(info + 4)
            n_min, n_max, page, pos, _track = struct.unpack("<iiIii", bytes(e.uc.mem_read(info + 8, 20)))
            b = self.bars[which]
            if mask & SIF_RANGE:
                b[0], b[1] = n_min, n_max
            if mask & SIF_PAGE:
                b[2] = page
            if mask & SIF_POS:
                b[3] = pos
            b[3] = max(b[0], min(b[3], b[1] - max(b[2], 1) + 1))               # Windows clamps the position
            self.calls.append(("SetScrollInfo", which, mask))
            return b[3]

        def window_rect(_e):
            w = self._window(e.arg(0))
            self._rect(e.arg(1), w.rect if w is not self else [0, 0, *self.client])   # client at the screen's 0, 0
            return 1

        def offset_rect(_e):
            r = self._get_rect(e.arg(0))
            dx, dy = e.read32(e.uc.reg_read(_ESP()) + 8, signed=True), e.read32(e.uc.reg_read(_ESP()) + 12, signed=True)
            self._rect(e.arg(0), [r[0] + dx, r[1] + dy, r[2] + dx, r[3] + dy])
            return 1

        def scroll_window(_e):
            dx, dy = e.read32(e.uc.reg_read(_ESP()) + 8, signed=True), e.read32(e.uc.reg_read(_ESP()) + 12, signed=True)
            for c in self.children:
                c.rect = [c.rect[0] + dx, c.rect[1] + dy, c.rect[2] + dx, c.rect[3] + dy]
            self.calls.append(("ScrollWindowEx", dx, dy))
            return 1

        def dlg_item(_e):
            c = next((c for c in self.children if c.id == e.arg(1)), None)
            return c.hwnd if c else 0

        def enable(_e):
            w, on = self._window(e.arg(0)), bool(e.arg(1))
            if w is None or w is self:
                return 0
            was_disabled = int(not w.enabled)
            w.enabled = on
            if not on and self.focus == e.arg(0):
                self.focus = 0                                                 # Windows drops it: nowhere
            return was_disabled

        def set_focus(_e):
            old, self.focus = self.focus, e.arg(0)
            return old

        def send(_e):
            if e.arg(0) == DIALOG and e.arg(1) == WM_NEXTDLGCTL and e.arg(3):  # lParam TRUE: wParam is the control
                self.focus = e.arg(2)
            self.calls.append(("SendMessage", e.arg(1), e.arg(2), e.arg(3)))
            return 0

        def record(name):
            return lambda _e: self.calls.append((name,)) or 1

        return {
            "GetPropW": (get_prop, 8), "SetPropW": (set_prop, 12), "RemovePropW": (remove_prop, 8),
            "IsWindowUnicode": (lambda _e: 1, 4), "IsWindow": (lambda _e: 1, 4),
            "GetWindowLongW": (get_long, 8), "SetWindowLongW": (set_long, 12),
            "GetClientRect": (client_rect, 8), "GetSystemMetrics": (metrics, 4), "AdjustWindowRectEx": (adjust, 16),
            "MonitorFromWindow": (lambda _e: 1, 8), "GetMonitorInfoW": (monitor_info, 8),
            "SetWindowPos": (set_pos, 28), "ShowScrollBar": (show_bar, 12), "GetWindow": (get_window, 8),
            "GetScrollInfo": (get_info, 12), "SetScrollInfo": (set_info, 16), "GetWindowRect": (window_rect, 8),
            "MapWindowPoints": (lambda _e: 0, 16), "OffsetRect": (offset_rect, 12),
            "ScrollWindowEx": (scroll_window, 32), "UpdateWindow": (lambda _e: 1, 4),
            "PostMessageW": (lambda _e: self.calls.append(("PostMessage", e.arg(1))) or 1, 16),
            "RegisterWindowMessageW": (lambda _e: REFRESH, 4),
            # scroll_both.h's focus check (a control focused by the keyboard is scrolled into view)
            "GetAncestor": (lambda _e: DIALOG, 8), "IsChild": (lambda _e: int(self._window(e.arg(1)) is not None), 8),
            "GetKeyboardState": (lambda _e: 0, 4),
            "CallWindowProcW": (lambda _e: 0, 20), "DefWindowProcW": (lambda _e: 0, 16),
            "GetDlgItem": (dlg_item, 8), "SetDlgItemTextW": (record("SetDlgItemTextW"), 12),
            "SendDlgItemMessageW": (lambda _e: 0, 20), "SetDlgItemInt": (record("SetDlgItemInt"), 16),
            "SetFocus": (set_focus, 4), "SetForegroundWindow": (lambda _e: 1, 4),
            "GetFocus": (lambda _e: self.focus, 0), "SendMessageW": (send, 16),
            "EnableWindow": (enable, 8), "CheckDlgButton": (lambda _e: 1, 12),
        }


def check_scroll_both(case, emu, call, install, template: int, proc: int, param: int) -> FakeDialog:
    """The dialog the DLL asked for (its template, dialog procedure and parameter) has both scroll bars:
    in its template and, after WM_INITDIALOG, shown (disabled while everything fits), a sizing border,
    the client area kept at the template's size; shrunk, both bars come alive and dragging the vertical
    thumb and clicking the horizontal arrow scroll the controls. `call(address, *args)` runs code,
    `install(name, handler, pop)` answers one user32 import."""
    d = FakeDialog(emu, template)
    for name, (handler, pop) in d.functions().items():
        install(name, handler, pop)
    both = WS_HSCROLL | WS_VSCROLL
    case.assertEqual(d.style & (both | WS_THICKFRAME), both | WS_THICKFRAME, "the template: both bars, resizable")
    opening = (d.px(d.size_units[0]), d.py(d.size_units[1]))
    call(proc, DIALOG, WM_INITDIALOG, 0, param)
    case.assertEqual(d.style & (both | WS_THICKFRAME | WS_MAXIMIZEBOX), both | WS_THICKFRAME | WS_MAXIMIZEBOX)
    case.assertIn(("ShowScrollBar", SB_BOTH, 1), d.calls, "both bars shown")
    case.assertEqual(tuple(d.client), opening, "the window grew by the bars: the controls keep their room")
    sub = d.proc
    case.assertNotEqual(sub, OLD_PROC, "scroll_both.h's window procedure")
    case.assertIn(("PostMessage", REFRESH), d.calls)
    call(sub, DIALOG, REFRESH, 0, 0)                     # the posted refresh, after the controls are placed
    for which in (SB_HORZ, SB_VERT):
        case.assertFalse(d.bar(which)["enabled"], f"bar {which}: nothing overflows, so it is disabled")
    masks = [c[2] for c in d.calls if c[0] == "SetScrollInfo"]
    case.assertTrue(masks and all(m & SIF_DISABLENOSCROLL for m in masks), "never hidden, only disabled")
    # the player shrinks the window: both bars come alive
    d.resize_client(80, 50)
    call(sub, DIALOG, WM_SIZE, 0, 50 << 16 | 80)
    for which in (SB_HORZ, SB_VERT):
        case.assertTrue(d.bar(which)["enabled"], f"bar {which}: the content overflows")
    first = d.children[0]
    top, left = first.rect[1], first.rect[0]
    d.bars[SB_VERT][4] = 20                              # the thumb dragged 20 pixels down
    call(sub, DIALOG, WM_VSCROLL, SB_THUMBTRACK, 0)
    case.assertEqual(d.bar(SB_VERT)["pos"], 20)
    case.assertEqual(first.rect[1], top - 20, "the controls scrolled up")
    call(sub, DIALOG, WM_HSCROLL, SB_LINEDOWN, 0)        # the right arrow
    case.assertEqual(d.bar(SB_HORZ)["pos"], BAR)
    case.assertEqual(first.rect[0], left - BAR, "the controls scrolled left")
    return d


def _ESP():
    from unicorn import x86_const
    return x86_const.UC_X86_REG_ESP
