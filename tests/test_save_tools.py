"""Save tools: player slots and renaming. Synthetic save folders
laid out like the games' own (see src/save_tools.py), so no game is needed."""

from __future__ import annotations

from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock
import zlib

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import save_backup  # noqa: E402
import save_tools  # noqa: E402
import unicode_data  # noqa: E402


class NoGame:
    """A process list with the game not running."""

    def find(self, exe_name):
        return []

SIZES = {"fish": (0xE8, 0x1E3C8), "plant": (0xC0, 0x53FB0)}


def ldw(size: int) -> bytearray:
    data = bytearray(24 + size)
    data[:4] = b"ldwg"
    data[0x10:0x14] = size.to_bytes(4, "little")
    return data


def make_folder(root: Path, game_id: str, names: list[str], folder: str | None = None) -> Path:
    fmt = save_tools.FORMATS[game_id]
    settings_size, slot_size = SIZES[game_id]
    path = root / "LDW" / (folder or fmt.title)
    path.mkdir(parents=True)
    settings = ldw(settings_size)
    for i, name in enumerate(names):
        at = fmt.names_offset + i * fmt.name_stride
        settings[at: at + len(name)] = name.encode()
    settings[-4:] = b"TAIL"
    (path / f"{fmt.title}0.ldw").write_bytes(bytes(settings))
    for i, name in enumerate(names, start=1):
        for extra in fmt.slot_file_offsets:
            slot = ldw(slot_size)
            slot[fmt.slot_name_offset: fmt.slot_name_offset + len(name)] = name.encode()
            slot[fmt.slot_name_offset + 40] = 0x7A          # data after the name field
            (path / f"{fmt.title}{i + extra}.ldw").write_bytes(bytes(slot))
    return path


class SaveToolTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.backups = self.root / "backups"

    def tearDown(self) -> None:
        self.temp.cleanup()

    def test_slot_names_are_read_for_both_games(self) -> None:
        for game_id in save_tools.FORMATS:
            folder = make_folder(self.root, game_id, ["Ana", "NEW PLAYER", "Bo", "", "Cy"], f"{game_id} saves")
            self.assertEqual(save_tools.read_slot_names(game_id, folder), ["Ana", "NEW PLAYER", "Bo", "", "Cy"])

    def test_save_folders_lists_the_game_and_its_copies(self) -> None:
        make_folder(self.root, "fish", ["A"] * 5, "Fish Tycoon")
        make_folder(self.root, "fish", ["A"] * 5, "Fish Tycoon - Modded")
        make_folder(self.root, "plant", ["A"] * 5, "Plant Tycoon")
        (self.root / "LDW" / "Fish Tycoon Empty").mkdir()
        found = [p.name for p in save_tools.save_folders("fish", self.root)]
        self.assertEqual(found, ["Fish Tycoon", "Fish Tycoon - Modded"])

    def test_the_tools_list_only_the_patchers_copies(self) -> None:
        make_folder(self.root, "fish", ["A"] * 5, "Fish Tycoon")
        make_folder(self.root, "fish", ["A"] * 5, "Fish Tycoon - Modded")
        make_folder(self.root, "fish", ["A"] * 5, "Fish Tycoon - Modded Upgrades")
        make_folder(self.root, "fish", ["A"] * 5, "Fish Tycoon - Copy")
        found = [p.name for p in save_tools.modded_save_folders("fish", self.root)]
        self.assertEqual(found, ["Fish Tycoon - Modded", "Fish Tycoon - Modded Upgrades"])
        self.assertTrue(save_tools.is_save_folder("fish", self.root / "LDW" / "Fish Tycoon"))
        self.assertFalse(save_tools.is_save_folder("plant", self.root / "LDW" / "Fish Tycoon"))

    def test_rename_changes_the_list_and_the_slot_files_only(self) -> None:
        for game_id in save_tools.FORMATS:
            fmt = save_tools.FORMATS[game_id]
            folder = make_folder(self.root, game_id, ["Ana", "Bo", "Cy", "Di", "Ed"], f"{game_id} r")
            before = {p.name: p.read_bytes() for p in folder.iterdir()}
            report = save_tools.rename_slot(game_id, folder, 2, "Robert Fishkeeper", NoGame())
            self.assertEqual(report["old_name"], "Bo")
            self.assertEqual(save_tools.read_slot_names(game_id, folder), ["Ana", "Robert Fishkeeper", "Cy", "Di", "Ed"])
            expected = {f"{fmt.title}0.ldw"} | {f"{fmt.title}{2 + extra}.ldw" for extra in fmt.slot_file_offsets}
            self.assertEqual(set(report["changed"]), expected)
            for name, data in before.items():
                after = (folder / name).read_bytes()
                self.assertEqual(len(after), len(data))
                if name not in expected:
                    self.assertEqual(after, data, f"{name} must not change")
            slot = (folder / f"{fmt.title}2.ldw").read_bytes()
            self.assertTrue(slot[fmt.slot_name_offset:].startswith(b"Robert Fishkeeper\0"))
            self.assertEqual(slot[fmt.slot_name_offset + 40], 0x7A, "data after the name field is kept")
            self.assertTrue((folder / f"{fmt.title}0.ldw").read_bytes().endswith(b"TAIL"))
            self.assertTrue(Path(report["backup"]).is_dir())
            self.assertTrue(Path(report["backup"]).name.endswith("(before rename)"))

    def test_rename_leaves_a_file_whose_name_does_not_match(self) -> None:
        fmt = save_tools.FORMATS["fish"]
        folder = make_folder(self.root, "fish", ["Ana", "Bo", "Cy", "Di", "Ed"])
        other = folder / f"{fmt.title}22.ldw"
        data = bytearray(other.read_bytes())
        data[fmt.slot_name_offset: fmt.slot_name_offset + 4] = b"Zed\0"
        other.write_bytes(bytes(data))
        report = save_tools.rename_slot("fish", folder, 2, "Bea", NoGame())
        self.assertIn(other.name, report["skipped"])
        self.assertEqual(other.read_bytes(), bytes(data))

    def test_bad_names_are_refused_before_anything_changes(self) -> None:
        folder = make_folder(self.root, "fish", ["Ana", "Bo", "Cy", "Di", "Ed"])
        for bad in ("", " Ana", "x" * 32, "Zoë", "tab\there", "NEW PLAYER", "New Player"):
            with self.assertRaises(save_tools.SaveToolError, msg=bad):
                save_tools.rename_slot("fish", folder, 1, bad, NoGame())
        self.assertFalse((folder / "Backups").exists())
        self.assertEqual(save_tools.read_slot_names("fish", folder)[0], "Ana")

    def test_latin1_names_only_where_the_copy_has_the_unicode_setting(self) -> None:
        """Render Unicode with In-Game Fonts: its DLL leaves "<Game> Fix Patcher Data\\Unicode Text.ini"
        in the save folder; there, and only there, names may use Latin-1 (one byte a letter, as
        the game keeps them), and they are read back and copied as such."""
        for game_id in save_tools.FORMATS:
            fmt = save_tools.FORMATS[game_id]
            folder = make_folder(self.root, game_id, ["Ana", "Bo", "Cy", "Di", "Ed"], f"{game_id} u")
            self.assertFalse(save_tools.unicode_names(game_id, folder))
            with self.assertRaisesRegex(save_tools.SaveToolError, "Render Unicode with In-Game Fonts"):
                save_tools.rename_slot(game_id, folder, 1, "Renée", NoGame())
            data = folder / f"{fmt.title} Fix Patcher Data"
            data.mkdir()
            (data / "Unicode Text.ini").write_text("on")
            self.assertTrue(save_tools.unicode_names(game_id, folder))
            report = save_tools.rename_slot(game_id, folder, 1, "Renée Ørsted", NoGame())
            self.assertEqual(report["new_name"], "Renée Ørsted")
            self.assertEqual(save_tools.read_slot_names(game_id, folder)[0], "Renée Ørsted")
            slot = (folder / f"{fmt.title}1.ldw").read_bytes()
            self.assertTrue(slot[fmt.slot_name_offset:].startswith("Renée Ørsted".encode("latin-1") + b"\0"))
            self.assertEqual(save_tools.players(game_id, folder)[0], (1, "Renée Ørsted"))
            copied = save_tools.copy_slot(game_id, folder, 1, 2, "Zoë", NoGame(), overwrite=True)
            self.assertEqual(copied["new_name"], "Zoë")
            self.assertEqual(save_tools.read_slot_names(game_id, folder)[1], "Zoë")
            self.assertEqual(save_tools.player_name(game_id, folder, 1, "NEW PLAYER"), "Renée Ørsted")
            # still only what the game takes: no letters past U+00FF, no C1 controls
            for bad in ("Łukasz", "€uro", "a\x85b", "x" * (save_tools.NAME_BOX_BYTES + 1)):
                with self.assertRaises(save_tools.SaveToolError, msg=bad):
                    save_tools.validate_name(game_id, bad, unicode=True)

    def test_long_names_keep_a_short_form_and_the_full_name_beside_the_save(self) -> None:
        """With Unicode Text.dll a name takes up to NAME_BOX_BYTES bytes as stored, no character cap
        (docs/UNICODE_SPEC.md section 2): the game's fields keep a name that fits as it is (the write
        rule: a Windows-1252 byte a letter, else UTF-8), a longer one as its short form (its start of
        whole characters and "..."), and "<Game> Fix Patcher Data\\Names <slot>.dat" gets the shared
        format's record, which the tools read back and Copy Player Slot carries."""
        long_name = "Bartholomew Montgomery Fitzgerald the Third of Ørsted"
        for game_id in save_tools.FORMATS:
            fmt = save_tools.FORMATS[game_id]
            folder = make_folder(self.root, game_id, ["Ana", "Bo", "Cy", "Di", "Ed"], f"{game_id} long")
            self.assertEqual(save_tools.name_limit(game_id, folder), 31)
            with self.assertRaises(save_tools.SaveToolError):
                save_tools.rename_slot(game_id, folder, 1, long_name, NoGame())
            data = folder / f"{fmt.title} Fix Patcher Data"
            data.mkdir()
            (data / "Unicode Text.ini").write_text("Render Unicode with In-Game Fonts: this copy types and draws "
                                                   "Latin-1 names.")
            self.assertEqual(save_tools.unicode_level(game_id, folder), save_tools.LATIN1)
            self.assertEqual(save_tools.name_limit(game_id, folder), save_tools.NAME_BOX_BYTES)
            report = save_tools.rename_slot(game_id, folder, 1, long_name, NoGame())
            self.assertEqual((report["old_name"], report["new_name"]), ("Ana", long_name))
            short = b"Bartholomew Montgomery Fitzg..."
            self.assertEqual(len(short), 31)
            self.assertEqual(save_tools.read_slot_fields(game_id, folder)[0], short)
            slot = (folder / f"{fmt.title}1.ldw").read_bytes()
            self.assertEqual(slot[fmt.slot_name_offset: fmt.slot_name_offset + 32], short.ljust(32, b"\0"))
            body = f"{short.decode()}\t31\t{long_name}".encode("utf-8")
            line = body + b"\t" + f"{zlib.crc32(body):08X}".encode() + b"\n"
            self.assertEqual((data / "Names 1.dat").read_bytes(), b"FTFP Names 1\n" + line)
            self.assertEqual(save_tools.players(game_id, folder)[0], (1, long_name))
            # Copy Player Slot: the source's file carried, with the copy's own record
            second = "Second " + long_name
            copied = save_tools.copy_slot(game_id, folder, 1, 3, second, NoGame(), overwrite=True)
            self.assertEqual(copied["old_name"], long_name)
            names3 = save_tools.parse_names((data / "Names 3.dat").read_bytes())
            self.assertEqual([(r.short, r.whole) for r in names3],
                             [(short.decode(), long_name), ("Second Bartholomew Montgomer...", second)])
            self.assertEqual(save_tools.read_slot_fields(game_id, folder)[2], b"Second Bartholomew Montgomer...")
            self.assertEqual(dict(save_tools.players(game_id, folder))[3], second)
            # renamed by a copy of the game without the DLL: the field is its own name
            settings = bytearray((folder / f"{fmt.title}0.ldw").read_bytes())
            settings[fmt.names_offset: fmt.names_offset + 5] = b"Zed\0\0"
            (folder / f"{fmt.title}0.ldw").write_bytes(bytes(settings))
            self.assertEqual(dict(save_tools.players(game_id, folder))[1], "Zed")
            # once the copy draws UTF-8: any script; a name that fits is kept as it is, by the write rule
            (data / "Unicode Text.ini").write_text("Render Unicode with In-Game Fonts: this copy types and draws "
                                                   "names in any script (UTF-8).")
            self.assertEqual(save_tools.unicode_level(game_id, folder), save_tools.ANY_SCRIPT)
            save_tools.rename_slot(game_id, folder, 2, "山田 🐟 Ölçer", NoGame())
            self.assertEqual(save_tools.read_slot_fields(game_id, folder)[1],
                             "山田 🐟 ".encode("utf-8") + "Ölçer".encode("cp1252"))
            self.assertEqual(save_tools.read_slot_names(game_id, folder)[1], "山田 🐟 Ölçer")
            self.assertFalse((data / "Names 2.dat").exists(), "a name that fits needs no record")
            # a longer one: whole characters, never a cut UTF-8 letter
            save_tools.rename_slot(game_id, folder, 2, "山田 太郎 山田 太郎 🐟 Ölçer", NoGame())
            self.assertEqual(save_tools.read_slot_fields(game_id, folder)[1], "山田 太郎 山田 太郎...".encode("utf-8"))
            self.assertEqual(dict(save_tools.players(game_id, folder))[2], "山田 太郎 山田 太郎 🐟 Ölçer")
            for bad in ("tab\there", "a\x85b", "a\ud800b", "x" * (save_tools.NAME_BOX_BYTES + 1)):
                with self.assertRaises(save_tools.SaveToolError, msg=bad[:9]):
                    save_tools.validate_name(game_id, bad, save_tools.ANY_SCRIPT)

    def test_the_name_limit_is_bytes_as_stored_with_no_character_cap(self) -> None:
        """NAME_BOX_BYTES bytes as the game stores them: up to that many plain letters (no 300 cap),
        a Windows-1252 letter one byte, any other its UTF-8 bytes; cuts keep whole characters."""
        limit = save_tools.NAME_BOX_BYTES
        self.assertEqual(save_tools.validate_name("fish", "x" * limit, save_tools.ANY_SCRIPT), "x" * limit)
        self.assertEqual(save_tools.validate_name("fish", "é" * limit, save_tools.ANY_SCRIPT), "é" * limit)
        with self.assertRaises(save_tools.SaveToolError):
            save_tools.validate_name("fish", "山" * (limit // 3 + 1), save_tools.ANY_SCRIPT)
        self.assertEqual(save_tools.name_bytes("Zoë 山 🐟"), 3 + 1 + 3 + 1 + 4)
        self.assertEqual(save_tools.name_characters("é\U0001F468‍\U0001F469 🇯🇵"), 4)
        self.assertEqual(unicode_data.cut_game_bytes("ab" + "é" * 3, 5), "abé")
        text, over = save_tools.counter_text("fish", None, "Ann")
        self.assertEqual((text, over), ("3 / 31 characters", False))
        # the tools' counter where the copy has Unicode Text.dll: bytes, characters, the short form
        folder = make_folder(self.root, "fish", ["Ana", "Bo", "Cy", "Di", "Ed"], "fish counter")
        (folder / "Fish Tycoon Fix Patcher Data").mkdir()
        (folder / "Fish Tycoon Fix Patcher Data" / "Unicode Text.ini").write_text("names in any script (UTF-8).")
        self.assertEqual(save_tools.counter_text("fish", folder, "Zoë 🐟", 1),
                         (f"8 / {limit:,} bytes, 5 characters", False))
        text, over = save_tools.counter_text("fish", folder, "Bartholomew Montgomery Fitzgerald", 1)
        self.assertEqual(text, f"33 / {limit:,} bytes, 33 characters; the save keeps the short form "
                               "\"Bartholomew Montgomery Fitzg...\"")
        self.assertFalse(over)
        self.assertTrue(save_tools.counter_text("fish", folder, "x" * (limit + 1), 1)[1])

    def test_short_forms_are_unique_and_reused(self) -> None:
        """Two long names starting alike: "...", then "2..."; a name that already has a short form keeps
        it; a name that fits but equals another's short form becomes a short form itself."""
        a = "Wilhelmina Charlotte Augusta of Anhalt"
        b = "Wilhelmina Charlotte Augusta of Brandenburg"
        taken: dict[bytes, str] = {}
        sa = save_tools.short_form(a, 31, taken)
        self.assertEqual(sa, b"Wilhelmina Charlotte Augusta...")
        taken[sa] = a
        sb = save_tools.short_form(b, 31, taken)
        self.assertEqual(sb, b"Wilhelmina Charlotte August2...")
        taken[sb] = b
        self.assertEqual(save_tools.short_form(a, 31, taken), sa)
        self.assertEqual(save_tools.short_form("Wilhelmina Charlotte Augusta...", 31, taken),
                         b"Wilhelmina Charlotte August3...")
        # trailing spaces before the mark are dropped
        self.assertEqual(save_tools.short_form("Abcdefghijklmnopqrstuvwxyz1 3456789", 31), b"Abcdefghijklmnopqrstuvwxyz1...")
        # the write rule's fallback: a "Ã" then "©" would read as "é", so every non-ASCII letter is UTF-8
        self.assertEqual(save_tools.short_form("Ã©"), "Ã©".encode("utf-8"))

    def test_rename_twice_keeps_both_records_and_the_first_wins(self) -> None:
        fmt = save_tools.FORMATS["fish"]
        folder = make_folder(self.root, "fish", ["Ana", "Bo", "Cy", "Di", "Ed"])
        data = folder / f"{fmt.title} Fix Patcher Data"
        data.mkdir()
        (data / "Unicode Text.ini").write_text("names in any script (UTF-8).")
        a = "Bartholomew Montgomery Fitzgerald Alpha"
        b = "Bartholomew Montgomery Fitzgerald Beta"
        save_tools.rename_slot("fish", folder, 1, a, NoGame())
        save_tools.rename_slot("fish", folder, 1, b, NoGame())
        self.assertEqual(save_tools.read_slot_fields("fish", folder)[0], b"Bartholomew Montgomery Fitz2...")
        records = save_tools.read_names("fish", folder, 1)
        self.assertEqual([r.whole for r in records], [a, b], "records are never removed")
        self.assertEqual(save_tools.players("fish", folder)[0], (1, b))
        self.assertEqual(save_tools.full_name("fish", folder, 1, "Bartholomew Montgomery Fitzg..."), a)
        # back to the first name: its short form is used again, no new record
        save_tools.rename_slot("fish", folder, 1, a, NoGame())
        self.assertEqual(save_tools.read_slot_fields("fish", folder)[0], b"Bartholomew Montgomery Fitzg...")
        self.assertEqual(len(save_tools.read_names("fish", folder, 1)), 2)

    def test_names_file_records_are_checked(self) -> None:
        """A cut or merged record, a wrong CRC, no mark, too long for its room, a control character or
        more than NAME_BOX_BYTES bytes: left out. The first record of a short form wins. A v1.0.25
        file ("short NUL full NUL", "?" for other letters) is still read."""
        good = save_tools.NameRecord("Abc...", 31, "Abcdefghijklmnopqrstuvwxyz0123456789")
        line = save_tools.record_line(good)
        later = save_tools.record_line(save_tools.NameRecord("Abc...", 31, "Another whole name for Abc"))
        bad_crc = line[:-3] + b"0\n" if not line.endswith(b"0\n") else line[:-3] + b"1\n"
        nomark = save_tools.record_line(save_tools.NameRecord("Abc", 31, "Abcdefghij"))
        toolong = save_tools.record_line(save_tools.NameRecord("A" * 31 + "...", 31, "A" * 40))
        control = save_tools.record_line(save_tools.NameRecord("Ctl...", 31, "Ctl\x07name"))
        huge = save_tools.record_line(save_tools.NameRecord("Big...", 31, "x" * (save_tools.NAME_BOX_BYTES + 1)))
        # a cut record (no LF of its own: merged with the next), a cut one alone, then the good one
        data = (b"FTFP Names 1\n" + bad_crc + line[:15] + later + line[:20] + b"\n" + line + later + nomark + toolong + control + huge
                + b"garbage\n" + line[:-1])
        self.assertEqual(save_tools.parse_names(data), [good])
        self.assertEqual(save_tools.parse_names(b"FTFP Names 9\n" + line), [])
        self.assertEqual(save_tools.parse_names(b"\xff\xfe junk"), [])
        legacy = "Renée Ørsted 山田 and a much longer tail"
        old = save_tools.old_short_form(legacy).encode("latin-1")
        self.assertEqual(old, b"Ren\xe9e \xd8rsted ?? and a much long")
        records = save_tools.parse_names(old + b"\0" + legacy.encode("utf-8") + b"\0")
        self.assertEqual([(r.short.encode("latin-1"), r.whole) for r in records], [(old, legacy)])
        # a new record added to a v1.0.25 file: the shared format, the old record kept first
        out = save_tools.render_names(old + b"\0" + legacy.encode("utf-8") + b"\0", [good])
        self.assertEqual(save_tools.parse_names(out), records + [good])
        self.assertTrue(out.startswith(b"FTFP Names 1\n"))

    def test_a_v1025_names_file_is_still_read(self) -> None:
        fmt = save_tools.FORMATS["plant"]
        legacy = "Maximilian Alexander von Hohenstein-Waldburg"
        old = save_tools.old_short_form(legacy).encode("latin-1")
        folder = make_folder(self.root, "plant", ["x", "Bo", "Cy", "Di", "Ed"])
        settings = bytearray((folder / f"{fmt.title}0.ldw").read_bytes())
        settings[fmt.names_offset: fmt.names_offset + 32] = old.ljust(32, b"\0")
        (folder / f"{fmt.title}0.ldw").write_bytes(bytes(settings))
        data = folder / f"{fmt.title} Fix Patcher Data"
        data.mkdir()
        (data / "Unicode Text.ini").write_text("names in any script (UTF-8).")
        (data / "Names 1.dat").write_bytes(old + b"\0" + legacy.encode("utf-8") + b"\0")
        self.assertEqual(save_tools.players("plant", folder)[0], (1, legacy))

    def test_a_failed_rename_puts_the_names_file_back(self) -> None:
        fmt = save_tools.FORMATS["fish"]
        folder = make_folder(self.root, "fish", ["Ana", "Bo", "Cy", "Di", "Ed"])
        data = folder / f"{fmt.title} Fix Patcher Data"
        data.mkdir()
        (data / "Unicode Text.ini").write_text("names in any script (UTF-8).")
        before = {p.relative_to(folder): p.read_bytes() for p in folder.rglob("*") if p.is_file()}
        real = Path.replace
        calls = []

        def failing(self_path, target):
            calls.append(target)
            if str(target).endswith("Fish Tycoon21.ldw"):
                raise OSError("disk full")
            return real(self_path, target)

        with mock.patch.object(Path, "replace", failing):
            with self.assertRaises(OSError):
                save_tools.rename_slot("fish", folder, 1, "Bartholomew Montgomery Fitzgerald Alpha", NoGame())
        self.assertFalse((data / "Names 1.dat").exists(), "the Names file written first is undone")
        for rel, body in before.items():
            self.assertEqual((folder / rel).read_bytes(), body, rel)
        self.assertFalse(list(folder.glob("*.tmp")))

    def test_only_slots_with_a_saved_game_can_be_renamed(self) -> None:
        fmt = save_tools.FORMATS["plant"]
        folder = make_folder(self.root, "plant", ["Ana", "NEW PLAYER", "", "Di", "Ed"])
        (folder / f"{fmt.title}4.ldw").unlink()            # listed, but its game is gone
        for slot in (2, 3, 4):
            with self.assertRaises(save_tools.SaveToolError, msg=f"slot {slot}"):
                save_tools.rename_slot("plant", folder, slot, "Someone", NoGame())
        self.assertFalse((folder / "Backups").exists(), "nothing is backed up or written")
        self.assertEqual(save_tools.read_slot_names("plant", folder), ["Ana", "NEW PLAYER", "", "Di", "Ed"])
        self.assertTrue(save_tools.slot_is_active("plant", folder, 1, "Ana"))
        self.assertEqual(save_tools.rename_slot("plant", folder, 5, "Edna", NoGame())["new_name"], "Edna")

    def test_rename_refuses_while_the_game_runs(self) -> None:
        class Running:
            def find(self, exe_name):
                return [1234]

        folder = make_folder(self.root, "fish", ["Ana", "Bo", "Cy", "Di", "Ed"], "Fish Tycoon - Modded")
        with self.assertRaises(save_tools.SaveToolError):
            save_tools.rename_slot("fish", folder, 1, "Zed", Running())
        self.assertEqual(save_tools.read_slot_names("fish", folder)[0], "Ana")


    # ------------------------------------------------------------ copy a slot

    def side_files(self, folder: Path, game_id: str, slot: int) -> dict[str, bytes]:
        fmt = save_tools.FORMATS[game_id]
        data = folder / f"{fmt.title} Fix Patcher Data"
        data.mkdir(exist_ok=True)
        made = {f"Extra Tanks {slot}.dat": b"tanks%d" % slot, f"Tank Animals {slot}.previous.dat": b"prev%d" % slot,
                f"DS Fish {slot}.tmp": b"tmp", f"Tank Animals {slot}.unreadable-1.dat": b"aside"}
        for name, body in made.items():
            (data / name).write_bytes(body)
        return made

    def test_copy_makes_the_empty_slot_a_copy_under_the_new_name(self) -> None:
        for game_id in save_tools.FORMATS:
            fmt = save_tools.FORMATS[game_id]
            folder = make_folder(self.root, game_id, ["Ana", "Bo", "Cy", "Di", "Ed"], f"{game_id} c")
            for extra in fmt.slot_file_offsets:
                (folder / f"{fmt.title}{4 + extra}.ldw").unlink()
            names = save_tools.read_slot_names(game_id, folder)
            settings = bytearray((folder / f"{fmt.title}0.ldw").read_bytes())
            at = fmt.names_offset + 3 * fmt.name_stride
            settings[at: at + fmt.name_stride] = b"NEW PLAYER".ljust(fmt.name_stride, b"\0")
            settings[fmt.started_offset + 1] = 1                  # Bo's game is started; slot 4's is not
            (folder / f"{fmt.title}0.ldw").write_bytes(bytes(settings))
            self.side_files(folder, game_id, 2)
            data = folder / f"{fmt.title} Fix Patcher Data"
            before = {p.relative_to(folder): p.read_bytes() for p in folder.rglob("*") if p.is_file()}
            report = save_tools.copy_slot(game_id, folder, 2, 4, "Bo Again", NoGame())
            self.assertEqual((report["old_name"], report["new_name"]), ("Bo", "Bo Again"))
            self.assertEqual(save_tools.read_slot_names(game_id, folder), [names[0], "Bo", "Cy", "Bo Again", "Ed"])
            self.assertTrue(save_tools.slot_is_active(game_id, folder, 4, "Bo Again"))
            started = (folder / f"{fmt.title}0.ldw").read_bytes()[fmt.started_offset: fmt.started_offset + 5]
            self.assertEqual(started[3], 1, "the copy is marked as a started game, else the game starts anew")
            for extra in fmt.slot_file_offsets:
                source = (folder / f"{fmt.title}{2 + extra}.ldw").read_bytes()
                copy = (folder / f"{fmt.title}{4 + extra}.ldw").read_bytes()
                self.assertEqual(len(copy), len(source))
                self.assertTrue(copy[fmt.slot_name_offset:].startswith(b"Bo Again\0"))
                field = fmt.slot_name_offset + fmt.max_name + 1
                self.assertEqual(copy[:fmt.slot_name_offset], source[:fmt.slot_name_offset])
                self.assertEqual(copy[field:], source[field:], "everything but the name is the same")
            self.assertEqual((data / "Extra Tanks 4.dat").read_bytes(), b"tanks2")
            self.assertEqual((data / "Tank Animals 4.previous.dat").read_bytes(), b"prev2")
            self.assertFalse((data / "DS Fish 4.tmp").exists(), "temporary files are not copied")
            self.assertFalse((data / "Tank Animals 4.unreadable-1.dat").exists(), "set-aside files are not copied")
            for rel, body in before.items():
                if rel.name != f"{fmt.title}0.ldw":
                    self.assertEqual((folder / rel).read_bytes(), body, f"{rel} must not change")
            backup = Path(report["backup"])
            self.assertTrue(backup.name.endswith("(before copy)"))
            self.assertFalse((backup / f"{fmt.title}4.ldw").exists(), "the backup is from before the copy")
            self.assertFalse(list(folder.glob("*.tmp")))

    def test_copy_replaces_an_empty_slots_leftovers(self) -> None:
        fmt = save_tools.FORMATS["plant"]
        folder = make_folder(self.root, "plant", ["Ana", "Bo", "NEW PLAYER", "Di", "Ed"])
        (folder / f"{fmt.title}41.ldw").unlink()               # Ana has no third file
        old = self.side_files(folder, "plant", 3)                # an old player's files on slot 3
        self.side_files(folder, "plant", 1)
        (folder / f"{fmt.title} Fix Patcher Data" / "Extra Tanks 1.dat").unlink()
        report = save_tools.copy_slot("plant", folder, 1, 3, "Ana Two", NoGame())
        data = folder / f"{fmt.title} Fix Patcher Data"
        self.assertFalse((folder / f"{fmt.title}43.ldw").exists(), "slot 3's old third file is gone")
        self.assertFalse((data / "Extra Tanks 3.dat").exists(), "and its old patcher data")
        self.assertEqual((data / "Tank Animals 3.previous.dat").read_bytes(), b"prev1")
        self.assertIn(f"{fmt.title}43.ldw", report["removed"])
        aside = Path(report["set_aside"])
        self.assertEqual(aside.parent, folder / "Backups")
        self.assertRegex(aside.name, r"^Replaced by copy \d{4}-\d\d-\d\d \d\d-\d\d-\d\d - Player 3 - NEW PLAYER$")
        self.assertEqual((aside / f"{fmt.title} Fix Patcher Data" / "Extra Tanks 3.dat").read_bytes(),
                         old["Extra Tanks 3.dat"], "the leftovers are set aside, not deleted")
        self.assertTrue((aside / f"{fmt.title}43.ldw").is_file())
        self.assertEqual([b.folder.name for b in save_backup.list_backups("plant", folder)],
                         [Path(report["backup"]).name], "the set-aside folder is not a backup")
        backup = Path(report["backup"])
        self.assertEqual((backup / f"{fmt.title} Fix Patcher Data" / "Extra Tanks 3.dat").read_bytes(),
                         old["Extra Tanks 3.dat"], "the leftovers are in the backup")

    def test_copy_over_a_player_only_when_asked_and_keeps_theirs(self) -> None:
        for game_id in save_tools.FORMATS:
            fmt = save_tools.FORMATS[game_id]
            folder = make_folder(self.root, game_id, ["Ana", "Bo", "Cy", "Di", "Ed"], f"{game_id} o")
            old = self.side_files(folder, game_id, 3)
            self.side_files(folder, game_id, 1)
            cy = {extra: (folder / f"{fmt.title}{3 + extra}.ldw").read_bytes() for extra in fmt.slot_file_offsets}
            with self.assertRaises(save_tools.SaveToolError):
                save_tools.copy_slot(game_id, folder, 1, 3, "Ana Two", NoGame())
            self.assertFalse((folder / "Backups").exists(), "refused before anything is written")
            report = save_tools.copy_slot(game_id, folder, 1, 3, "Ana Two", NoGame(), overwrite=True)
            self.assertEqual(report["replaced"], "Cy")
            self.assertEqual(save_tools.players(game_id, folder),
                             [(1, "Ana"), (2, "Bo"), (3, "Ana Two"), (4, "Di"), (5, "Ed")])
            aside = Path(report["set_aside"])
            self.assertTrue(aside.name.endswith(" - Player 3 - Cy"), aside.name)
            for extra, body in cy.items():
                self.assertEqual((aside / f"{fmt.title}{3 + extra}.ldw").read_bytes(), body)
            self.assertEqual((aside / f"{fmt.title} Fix Patcher Data" / "Extra Tanks 3.dat").read_bytes(),
                             old["Extra Tanks 3.dat"])
            self.assertEqual((folder / f"{fmt.title} Fix Patcher Data" / "Extra Tanks 3.dat").read_bytes(),
                             b"tanks1", "the copy's own patcher data is in place")

    def test_a_failed_copy_puts_the_replaced_files_back(self) -> None:
        fmt = save_tools.FORMATS["fish"]
        folder = make_folder(self.root, "fish", ["Ana", "Bo", "Cy", "Di", "Ed"], "fish f")
        before = {p.relative_to(folder): p.read_bytes() for p in folder.rglob("*") if p.is_file()}
        real_replace = Path.replace

        def failing(self, target):
            if Path(self).name == f"{fmt.title}0.ldw.tmp":
                raise OSError("disk full")
            return real_replace(self, target)

        with mock.patch.object(Path, "replace", failing):
            with self.assertRaises(OSError):
                save_tools.copy_slot("fish", folder, 1, 3, "Ana Two", NoGame(), overwrite=True)
        after = {p.relative_to(folder): p.read_bytes() for p in folder.rglob("*")
                 if p.is_file() and p.relative_to(folder).parts[0] != "Backups"}
        self.assertEqual(after, before, "Cy is back and nothing of the copy is left")

    def test_the_slot_files_decide_which_slots_are_players(self) -> None:
        for game_id in save_tools.FORMATS:
            fmt = save_tools.FORMATS[game_id]
            folder = make_folder(self.root, game_id, ["Ana", "NEW PLAYER", "NEW PLAYER", "Di", "Ed"],
                                 f"{game_id} e")
            for extra in fmt.slot_file_offsets:
                (folder / f"{fmt.title}{3 + extra}.ldw").unlink()
                (folder / f"{fmt.title}{4 + extra}.ldw").unlink()
            settings = bytearray((folder / f"{fmt.title}0.ldw").read_bytes())
            settings[fmt.started_offset + 3] = 1        # slot 4: listed as Di and started, but no "<Game>4.ldw"
            (folder / f"{fmt.title}0.ldw").write_bytes(bytes(settings))
            # Slot 2: "NEW PLAYER" in the list, but its save holds a player ("Bo"), as seen in a vanilla
            # Fish Tycoon folder: a player, under the name inside the save.
            data = bytearray((folder / f"{fmt.title}2.ldw").read_bytes())
            data[fmt.slot_name_offset: fmt.slot_name_offset + 3] = b"Bo\0"
            (folder / f"{fmt.title}2.ldw").write_bytes(bytes(data))
            self.assertEqual([save_tools.slot_is_empty(game_id, folder, s) for s in range(1, 6)],
                             [False, False, True, True, False])
            self.assertEqual(save_tools.players(game_id, folder), [(1, "Ana"), (2, "Bo"), (5, "Ed")])
            for target in (2, 5):
                with self.assertRaises(save_tools.SaveToolError, msg=target):
                    save_tools.copy_slot(game_id, folder, 1, target, "Ann", NoGame())
            self.assertFalse((folder / "Backups").exists())
            report = save_tools.copy_slot(game_id, folder, 2, 4, "Bo Two", NoGame())
            self.assertEqual(report["old_name"], "Bo")
            self.assertEqual(save_tools.players(game_id, folder), [(1, "Ana"), (2, "Bo"), (4, "Bo Two"), (5, "Ed")])
            copied = (folder / f"{fmt.title}4.ldw").read_bytes()
            self.assertEqual(copied[fmt.slot_name_offset: fmt.slot_name_offset + 7], b"Bo Two\0")

    def test_copy_is_refused_before_anything_changes(self) -> None:
        folder = make_folder(self.root, "fish", ["Ana", "Bo", "NEW PLAYER", "Di", "Ed"])
        fmt = save_tools.FORMATS["fish"]
        (folder / f"{fmt.title}3.ldw").unlink()
        (folder / f"{fmt.title}23.ldw").unlink()

        class Running:
            def find(self, exe_name):
                return [1234]

        cases = ((1, 2, "Ann", NoGame()), (3, 1, "Ann", NoGame()), (1, 1, "Ann", NoGame()), (1, 6, "Ann", NoGame()),
                 (1, 3, "NEW PLAYER", NoGame()), (1, 3, "x" * 32, NoGame()), (1, 3, "Ann", Running()))
        before = {p.name: p.read_bytes() for p in folder.iterdir()}
        for source, target, name, processes in cases:
            with self.assertRaises(save_tools.SaveToolError, msg=(source, target, name)):
                save_tools.copy_slot("fish", folder, source, target, name, processes)
        self.assertFalse((folder / "Backups").exists())
        self.assertEqual({p.name: p.read_bytes() for p in folder.iterdir()}, before)
        self.assertEqual(save_tools.copy_slot("fish", folder, 1, 3, "Ann", NoGame())["target"], 3)

class ToolsTabWiringTests(unittest.TestCase):
    def test_move_and_delete_act_only_on_the_files_shown(self) -> None:
        """The signature is taken with the plan, before any question: a file that changes while a question is
        open stops the move or delete."""
        tools = (ROOT / "src" / "tools_tab.py").read_text(encoding="utf-8")
        for start, end in (("def start_move(", "def start_delete("), ("def start_delete(", "def start() -> None:")):
            body = tools[tools.index(start):tools.rindex(end)]
            self.assertLess(body.index("shown = plan.signature()"), body.index("ask_preview("))
            self.assertNotIn("askyesno", body[:body.index("shown = plan.signature()")])
            self.assertEqual(body.count("plan.signature()"), 1)
            self.assertIn("expected=shown", body)
            self.assertIn("save_backup.BackupError) as exc", body)

    def test_gui_has_the_tools_tab_and_ships_the_module(self) -> None:
        source = (ROOT / "src" / "tycoon_fix_patcher_gui.py").read_text(encoding="utf-8")
        self.assertIn('notebook.add(tools, text="Tools")', source)
        self.assertIn("tools_tab.ToolsTab(self, tab)", source)
        tools = (ROOT / "src" / "tools_tab.py").read_text(encoding="utf-8")
        for handler in ("back_up", "restore", "rename", "copy_player", "mechanics", "show_help"):
            self.assertIn(f"    def {handler}(", tools)
        release = (ROOT / "scripts" / "build_release.py").read_text(encoding="utf-8")
        self.assertIn('"src/save_tools.py"', release)
        self.assertIn('"src/save_backup.py"', release)
        self.assertIn('"src/tools_tab.py"', release)


if __name__ == "__main__":
    unittest.main()
