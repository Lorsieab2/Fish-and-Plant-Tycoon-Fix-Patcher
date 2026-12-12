"""Check the built release zip: unpack it, patch both vanilla games with Owner's Defaults exactly as the GUI's preset
sets them (style, strength, sliders), and print what was written (Sharp Picture.ini, DLLs present).
Usage: release_check.py <zip> <work folder>"""
import shutil
import sys
import zipfile
from pathlib import Path

zip_path, work = Path(sys.argv[1]), Path(sys.argv[2])
if work.exists():
    shutil.rmtree(work)
(work / "unpacked").mkdir(parents=True)
with zipfile.ZipFile(zip_path) as z:
    bad = z.testzip()
    print("zip ok" if bad is None else f"BAD member {bad}", len(z.namelist()), "files")
    z.extractall(work / "unpacked")
root = next(p for p in (work / "unpacked").iterdir() if p.is_dir()) if not (work / "unpacked" / "src").exists() else work / "unpacked"
sys.path.insert(0, str(root / "src"))
import difficulty_sliders as sliders  # noqa: E402
import tycoon_fix_patcher as tfp  # noqa: E402
import tycoon_fix_patcher_gui as gui  # noqa: E402

print("from", gui.__file__)
print("OD style", gui.OWNERS_DEFAULTS_PICTURE_STYLE, "OD strength", gui.OWNERS_DEFAULTS_PICTURE_STRENGTH)
V = Path(r"C:\Users\Owner\OneDrive\Desktop\LDW Desktop Games!! And Other Stuff\Current Modded LDW Games\Vanilla Games")
out = work / "patched"
configs = {}
for gid, folder in (("fish", V / "Fish Tycoon"), ("plant", V / "Plant Tycoon")):
    owners = gui.preset_selection("owners_defaults", gid)
    print(gid, "sharp_picture in OD:", "sharp_picture" in owners, "| in Default Patches:",
          "sharp_picture" in gui.preset_selection("default_patches", gid))
    configs[gid] = {
        "vanilla_dir": str(folder), "output_dir": str(tfp.output_dir_at(gid, out)), "enabled": owners,
        "unicode_font": gui.DEFAULT_UNICODE_FONT, "unicode_font_file": "",
        "sharp_picture_fit": "bars", "sharp_picture_style": gui.OWNERS_DEFAULTS_PICTURE_STYLE,
        "sharp_picture_strength": gui.OWNERS_DEFAULTS_PICTURE_STRENGTH,
        "sliders": {s.setting_id: sliders.clean_values(None).get(s.setting_id, 1) for s in sliders.game_sliders(gid)},
    }
tfp.run_games(configs, dry_run=False)
for ini in sorted(out.rglob("Sharp Picture.ini")):
    print(ini.relative_to(out), "->", ini.read_text(encoding="utf-8").replace("\n", " | "))
for dll in sorted(out.rglob("Sharp Picture.dll")):
    print("dll", dll.relative_to(out), dll.stat().st_size)
