"""Print each thread's 32-bit EIP and stack return addresses (module+offset) of a WoW64 process: wow64_stacks.py <pid>"""
import ctypes, ctypes.wintypes as w, sys

k = ctypes.WinDLL("kernel32", use_last_error=True)
psapi = ctypes.WinDLL("psapi", use_last_error=True)
pid = int(sys.argv[1])
PROCESS_ALL = 0x1F0FFF
hp = k.OpenProcess(PROCESS_ALL, False, pid)

# modules (32-bit)
mods = (w.HMODULE * 1024)()
need = w.DWORD()
psapi.EnumProcessModulesEx(hp, mods, ctypes.sizeof(mods), ctypes.byref(need), 0x01)  # LIST_MODULES_32BIT
modlist = []
class MI(ctypes.Structure):
    _fields_ = [("base", ctypes.c_void_p), ("size", w.DWORD), ("entry", ctypes.c_void_p)]
for i in range(need.value // ctypes.sizeof(w.HMODULE)):
    name = ctypes.create_unicode_buffer(260)
    psapi.GetModuleBaseNameW(hp, mods[i], name, 260)
    mi = MI()
    psapi.GetModuleInformation(hp, mods[i], ctypes.byref(mi), ctypes.sizeof(mi))
    modlist.append((mi.base or 0, mi.size, name.value))

def where(a):
    for b, s, n in modlist:
        if b <= a < b + s:
            return f"{n}+{a - b:#x}"
    return None

class WOW64_CONTEXT(ctypes.Structure):
    _fields_ = [("ContextFlags", w.DWORD), ("Dr", w.DWORD * 6), ("Float", ctypes.c_byte * 112),
                ("SegGs", w.DWORD), ("SegFs", w.DWORD), ("SegEs", w.DWORD), ("SegDs", w.DWORD),
                ("Edi", w.DWORD), ("Esi", w.DWORD), ("Ebx", w.DWORD), ("Edx", w.DWORD), ("Ecx", w.DWORD),
                ("Eax", w.DWORD), ("Ebp", w.DWORD), ("Eip", w.DWORD), ("SegCs", w.DWORD), ("EFlags", w.DWORD),
                ("Esp", w.DWORD), ("SegSs", w.DWORD), ("Ext", ctypes.c_byte * 512)]

class TE(ctypes.Structure):
    _fields_ = [("size", w.DWORD), ("usage", w.DWORD), ("tid", w.DWORD), ("pid", w.DWORD),
                ("base", w.LONG), ("delta", w.LONG), ("flags", w.DWORD)]
snap = k.CreateToolhelp32Snapshot(0x4, 0)
te = TE(); te.size = ctypes.sizeof(te)
ok = k.Thread32First(snap, ctypes.byref(te))
print("modules:", ", ".join(n for _, _, n in modlist))
while ok:
    if te.pid == pid:
        ht = k.OpenThread(0x1FFFFF, False, te.tid)
        k.SuspendThread(ht)
        ctx = WOW64_CONTEXT(); ctx.ContextFlags = 0x10007
        if k.Wow64GetThreadContext(ht, ctypes.byref(ctx)):
            print(f"thread {te.tid}: eip {ctx.Eip:#x} {where(ctx.Eip)}")
            buf = (w.DWORD * 2048)()
            got = ctypes.c_size_t()
            k.ReadProcessMemory(hp, ctypes.c_void_p(ctx.Esp), buf, ctypes.sizeof(buf), ctypes.byref(got))
            shown = 0
            for v in buf[:got.value // 4]:
                m = where(v)
                if m and shown < 25:
                    print("   ", m); shown += 1
        k.ResumeThread(ht)
        k.CloseHandle(ht)
    ok = k.Thread32Next(snap, ctypes.byref(te))
