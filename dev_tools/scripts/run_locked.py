"""Run one heavy job under C:\\Claude Worktrees\\heavy-job.lock (owner rule 2026-12-11): wait until the lock is gone
(a lock whose PID is dead is stale and removed), create it atomically, run, delete it when the job ends."""
import ctypes, os, subprocess, sys, time
from datetime import datetime

LOCK = r"C:\Claude Worktrees\heavy-job.lock"


def alive(pid: int) -> bool:
    h = ctypes.windll.kernel32.OpenProcess(0x1000, False, pid)        # PROCESS_QUERY_LIMITED_INFORMATION
    if not h:
        return False
    code = ctypes.c_ulong()
    ctypes.windll.kernel32.GetExitCodeProcess(h, ctypes.byref(code))
    ctypes.windll.kernel32.CloseHandle(h)
    return code.value == 259                                          # STILL_ACTIVE


def take(job: str) -> None:
    while True:
        try:
            fd = os.open(LOCK, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            try:
                text = open(LOCK, encoding="utf-8", errors="replace").read()
                pid = next((int(w) for w in text.replace(",", " ").split() if w.isdigit()), None)
                if pid is not None and not alive(pid):
                    os.remove(LOCK)
                    print("removed a stale lock:", text.strip(), flush=True)
                    continue
            except OSError:
                pass
            time.sleep(30)
            continue
        os.write(fd, f"FP, {job}, PID {os.getpid()}, started {datetime.now().isoformat(timespec='seconds')}\n".encode())
        os.close(fd)
        return


def main():
    job, cmd = sys.argv[1], sys.argv[2:]
    take(job)
    print("lock taken:", job, flush=True)
    t = time.time()
    try:
        code = subprocess.call(cmd)
    finally:
        os.remove(LOCK)
    print(f"END {job} exit {code} minutes {round((time.time() - t) / 60, 1)}", flush=True)
    sys.exit(code)


if __name__ == "__main__":
    main()
