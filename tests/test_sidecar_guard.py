"""Every add-on's own save file goes through native/common/sidecar_guard.h: a file that is there but does not
open (another program has it for a moment) is waited for, and never taken for a missing one and written over.
The behaviour is tested with each DLL (test_extra_tanks, test_extra_greenhouses, test_ds_store_animals,
test_unicode_names); this keeps a new file from leaving the guard out."""
from __future__ import annotations

from pathlib import Path
import re
import unittest

NATIVE = Path(__file__).resolve().parents[1] / "native"
# Files that are only read (settings, pictures, a translation), never a save slot's.
READ_ONLY = {"difficulty_sliders.h", "hd_art.h", "unicode_config.h", "upscaled_art.h", "ftfp_translations.c",
             "save_root.h", "sidecar_guard.h"}


class SidecarGuard(unittest.TestCase):
    def sources(self):
        for path in sorted(NATIVE.rglob("*.[ch]")):
            if "harness" not in path.name:
                yield path, path.read_text(encoding="utf-8", errors="replace")

    def test_save_files_are_opened_through_the_guard(self) -> None:
        found = {path.name for path, text in self.sources() if "OPEN_EXISTING" in text}
        self.assertLessEqual(found, READ_ONLY)

    def test_every_guarded_file_is_kept_before_it_is_written(self) -> None:
        guarded = [(path, text) for path, text in self.sources()
                   if "sc_open(" in text and path.name != "sidecar_guard.h"]
        self.assertGreaterEqual(len(guarded), 12)
        for path, text in guarded:
            with self.subTest(path.name):
                self.assertTrue("sc_keep(" in text or "sc_last_busy" in text)
                self.assertRegex(text, r'#include "(\.\./common/)?(sidecar_guard|side_path)\.h"|auto_owned')
                self.assertIsNone(re.search(r"MoveFileExW\(temp, path, MOVEFILE_REPLACE_EXISTING\)", text))


if __name__ == "__main__":
    unittest.main()
