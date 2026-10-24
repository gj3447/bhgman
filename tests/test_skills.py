"""Installation must not overwrite another skill owner or leave failed links."""
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

SPEC = importlib.util.spec_from_file_location("bhgman_skills", Path(__file__).resolve().parents[1] / "scripts/skills.py")
skills = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(skills)


class SkillInstallationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="bhgman-skills-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.dest = self.root / "discovery"
        self.dest.mkdir()
        self.items = {}
        for name in ("bhgman", "bhgman-longinus"):
            source = self.root / "source" / name
            source.mkdir(parents=True)
            (source / "SKILL.md").write_text(name)
            self.items[name] = source

    def test_install_readback_and_idempotence(self):
        self.assertEqual(skills.install(self.items, self.dest), list(self.items))
        self.assertEqual(skills.install(self.items, self.dest), [])
        for name, source in self.items.items():
            self.assertEqual((self.dest / name).resolve(), source)
            self.assertEqual((self.dest / name / "SKILL.md").read_text(), name)

    def test_last_item_conflict_prevents_all_writes(self):
        conflict = self.dest / "bhgman-longinus"
        conflict.mkdir()
        marker = conflict / "foreign.txt"
        marker.write_text("preserve")
        with self.assertRaisesRegex(ValueError, "owner conflict"):
            skills.install(self.items, self.dest)
        self.assertFalse((self.dest / "bhgman").exists())
        self.assertEqual(marker.read_text(), "preserve")

    def test_dangling_foreign_link_is_a_conflict(self):
        conflict = self.dest / "bhgman-longinus"
        conflict.symlink_to(self.root / "foreign-missing")
        with self.assertRaisesRegex(ValueError, "owner conflict"):
            skills.install(self.items, self.dest)
        self.assertEqual(conflict.readlink(), self.root / "foreign-missing")
        self.assertFalse((self.dest / "bhgman").exists())

    def test_partial_error_removes_only_new_links(self):
        real_symlink = Path.symlink_to
        def fail_second(path, target, target_is_directory=False):
            if path.name == "bhgman-longinus":
                raise OSError("simulated unavailable destination")
            return real_symlink(path, target, target_is_directory)
        with patch.object(Path, "symlink_to", fail_second):
            with self.assertRaises(OSError):
                skills.install(self.items, self.dest)
        self.assertEqual(list(self.dest.iterdir()), [])

    def test_concurrent_foreign_file_is_preserved(self):
        real_symlink = Path.symlink_to
        def race_second(path, target, target_is_directory=False):
            if path.name == "bhgman-longinus":
                path.write_text("concurrent writer")
            return real_symlink(path, target, target_is_directory)
        with patch.object(Path, "symlink_to", race_second):
            with self.assertRaises(FileExistsError):
                skills.install(self.items, self.dest)
        self.assertFalse((self.dest / "bhgman").exists())
        self.assertEqual((self.dest / "bhgman-longinus").read_text(), "concurrent writer")


if __name__ == "__main__":
    unittest.main()
