import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import rom_cleaner as app


class ScanTests(unittest.TestCase):
    def options(self):
        return {"regions": True, "alternates": True, "revisions": True,
                "hacks": False, "custom_tags": []}

    def test_normalize_title(self):
        title, tags = app.normalize_title("Super Mario World (USA) [!].sfc")
        self.assertEqual(title, "super mario world")
        self.assertEqual(tags, ["USA", "!"])

    def test_region_alternate_revision_tags(self):
        self.assertTrue(app.has_region_variant(app.RomFile(Path("x"), "x", ["Europe"])))
        self.assertTrue(app.has_alternate_tag(app.RomFile(Path("x"), "x", ["a2"])))
        self.assertTrue(app.has_revision_tag(app.RomFile(Path("x"), "x", ["Rev 1"])))

    def test_unique_non_usa_title_is_not_flagged(self):
        with tempfile.TemporaryDirectory() as temp:
            (Path(temp) / "Solo Game (Europe).nes").write_bytes(b"rom")
            roms = app.find_roms(Path(temp))
            self.assertEqual(app.scan_variants(roms, self.options(), "fast"), [])

    def test_fast_scan_does_not_hash(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "Same Game (USA).nes").write_bytes(b"one")
            (root / "Same Game (Europe).nes").write_bytes(b"two")
            roms = app.find_roms(root)
            results = app.scan_variants(roms, self.options(), "fast")
            self.assertEqual(len(results), 1)
            self.assertTrue(all(rom.sha256 is None for rom in roms))

    def test_deep_scan_finds_identical_content(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "First.nes").write_bytes(b"identical bytes")
            (root / "Second.nes").write_bytes(b"identical bytes")
            (root / "Different.nes").write_bytes(b"other bytes!!")
            results = app.scan_variants(app.find_roms(root), self.options(), "deep")
            self.assertEqual(len(results), 1)
            self.assertEqual(results[0].category, "Exact duplicate")
            self.assertIsNotNone(results[0].sha256)
            self.assertEqual(results[0].duplicate_of, root / "First.nes")

    def test_deep_scan_only_hashes_matching_sizes(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "A.nes").write_bytes(b"same")
            (root / "B.nes").write_bytes(b"same")
            (root / "C.nes").write_bytes(b"different size")
            roms = app.find_roms(root)
            with patch.object(app, "get_hash", wraps=app.get_hash) as hasher:
                app.scan_variants(roms, self.options(), "deep")
                self.assertEqual(hasher.call_count, 2)


class DeleteTests(unittest.TestCase):
    def test_delete_warns_filename_flags_may_not_be_duplicates(self):
        output = io.StringIO()
        with patch("builtins.input", return_value="n"), patch("sys.stdout", output):
            deleted = app.remove_results([
                app.RomFile(Path("alternate.nes"), "alternate", [], "Alternate dump")
            ])
        self.assertFalse(deleted)
        self.assertIn("filename tags are clues, not proof", output.getvalue())
        self.assertIn("Only items marked [Exact duplicate]", output.getvalue())

    def test_three_bad_confirmations_leave_file_and_cancel(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "keep.nes"
            path.write_bytes(b"keep")
            rom = app.RomFile(path, "keep", [], "test")
            answers = iter(["y", "delete", "Delete", "nope"])
            with patch("builtins.input", side_effect=lambda _="": next(answers)):
                deleted = app.remove_results([rom])
            self.assertFalse(deleted)
            self.assertTrue(path.exists())

    def test_exact_uppercase_confirmation_deletes(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "remove.nes"
            path.write_bytes(b"remove")
            rom = app.RomFile(path, "remove", [], "test")
            answers = iter(["y", "DELETE"])
            with patch("builtins.input", side_effect=lambda _="": next(answers)):
                deleted = app.remove_results([rom])
            self.assertTrue(deleted)
            self.assertFalse(path.exists())

    def test_successful_delete_leaves_action_menu_and_finishes_scan(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            rom_path = root / "remove.nes"
            rom_path.write_bytes(b"remove")
            rom = app.RomFile(rom_path, "remove", [], "Exact duplicate")
            answers = iter([str(root), "2"])
            with (
                patch("builtins.input", side_effect=lambda _="": next(answers)),
                patch.object(app, "clear_screen"),
                patch.object(app, "boot_animation"),
                patch.object(app, "choose_scan_mode", return_value="deep"),
                patch.object(app, "choose_scan_options", return_value={}),
                patch.object(app, "find_roms", return_value=[rom]),
                patch.object(app, "scan_variants", return_value=[rom]),
                patch.object(app, "show_results"),
                patch.object(app, "export_report"),
                patch.object(app, "remove_results", return_value=True) as remove,
                patch.object(app, "pause") as pause,
            ):
                app.run_scan()
            remove.assert_called_once_with([rom])
            pause.assert_called_once_with("Press Enter to return to the main menu...")


class ReportTests(unittest.TestCase):
    def test_csv_report_writes_scan_results(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            rom_path = root / "Game (Europe).nes"
            rom_path.write_bytes(b"rom-data")
            rom = app.RomFile(rom_path, "game", [], "Exact duplicate",
                              sha256="should-not-appear-in-report", duplicate_of=root / "Original.nes")
            report_path = root / "report.csv"
            answers = iter(["y", str(report_path)])
            with patch("builtins.input", side_effect=lambda _="": next(answers)):
                app.export_report([rom], "deep")
            import csv
            with report_path.open(newline="", encoding="utf-8-sig") as stream:
                rows = list(csv.reader(stream))
            self.assertEqual(rows[0], ["File", "Category", "Duplicate of", "Size (bytes)", "Scan mode"])
            self.assertEqual(rows[1][1], "Exact duplicate")
            self.assertEqual(rows[1][2], str(root / "Original.nes"))
            self.assertEqual(rows[1][3], str(len(b"rom-data")))
            self.assertEqual(rows[1][4], "In-depth hash scan")
            self.assertNotIn("should-not-appear-in-report", report_path.read_text(encoding="utf-8-sig"))

    def test_csv_directory_input_saves_report_inside_directory(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            rom_path = root / "Game.nes"
            rom_path.write_bytes(b"rom")
            rom = app.RomFile(rom_path, "game", [], "Exact duplicate")
            answers = iter(["y", str(root)])
            with patch("builtins.input", side_effect=lambda _="": next(answers)):
                app.export_report([rom], "deep")
            reports = list(root.glob("rom-cleaner-report-*.csv"))
            self.assertEqual(len(reports), 1)


if __name__ == "__main__":
    unittest.main()
