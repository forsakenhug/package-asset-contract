import io
from pathlib import Path
import stat
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory
import unittest
import zipfile
from check_package import findings


class PackTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.archive = Path(temp.name) / "fixture.tgz"

    def pack(self, *entries):
        with tarfile.open(self.archive, "w:gz") as archive:
            for parts in entries:
                name, body, *kind = parts
                entry = tarfile.TarInfo(name)
                entry.type = kind[0] if kind else tarfile.REGTYPE
                entry.size = len(body)
                archive.addfile(entry, io.BytesIO(body))

    def test_three_generated_files_pass(self):
        names = ["dist/query.js", "dist/settings.js", "dist/coach.js"]
        self.pack(*[("package/" + n, b"export {};") for n in names])
        self.assertEqual(findings(self.archive, names), {})

    def test_manifest_and_sourcemap_do_not_count(self):
        self.pack(("package/package.json", b"{}"),
                  ("package/dist/coach.js.map", b"{}"), ("dist/coach.js", b"ok"))
        self.assertEqual(findings(self.archive, ["dist/coach.js"]),
                         {"dist/coach.js": "missing"})

    def test_empty(self):
        self.pack(("package/a.js", b""))
        self.assertEqual(findings(self.archive, ["a.js"]), {"a.js": "empty"})

    def test_duplicate(self):
        self.pack(("package/a.js", b"a"), ("package/a.js", b"b"))
        self.assertEqual(findings(self.archive, ["a.js"]), {"a.js": "duplicate"})

    def test_symlink_and_directory_are_not_files(self):
        self.pack(("package/a.js", b"", tarfile.SYMTYPE),
                  ("package/b.js", b"", tarfile.DIRTYPE))
        self.assertEqual(findings(self.archive, ["a.js", "b.js"]),
                         {"a.js": "not_regular", "b.js": "not_regular"})

    def test_invalid_path(self):
        with self.assertRaises(ValueError):
            findings(self.archive, ["../a.js"])

    def test_cli_exit_for_missing_and_invalid_tarball(self):
        self.pack()
        cmd = [sys.executable, str(Path(__file__).with_name("check_package.py")),
               str(self.archive), "a.js"]
        proc = subprocess.run(cmd, capture_output=True, text=True)
        self.assertEqual(proc.returncode, 1)
        self.assertIn('"a.js": "missing"', proc.stdout)
        self.archive.write_bytes(b"not a tarball")
        self.assertEqual(subprocess.run(cmd, capture_output=True).returncode, 2)


    def test_versioned_root_passes_for_required_docs(self):
        name = "docs/quickstart.md"
        self.pack(("iresiphi-0.1.0/" + name, b"# Quickstart"))
        self.assertEqual(findings(self.archive, [name], root="iresiphi-0.1.0"), {})

    def test_other_roots_do_not_supply_required_docs(self):
        name = "docs/quickstart.md"
        self.pack(("iresiphi-0.1.0/README.md", b"# Project"),
                  ("iresiphi-0.2.0/" + name, b"# Wrong release"))
        self.assertEqual(findings(self.archive, [name], root="iresiphi-0.1.0"),
                         {name: "missing"})

    def test_invalid_archive_roots(self):
        for root in ("", ".", "..", "two/parts", "two" + chr(92) + "parts"):
            with self.subTest(root=root), self.assertRaises(ValueError):
                findings(self.archive, ["README.md"], root=root)

    def test_cli_explicit_root_and_default_do_not_mix(self):
        self.pack(("app-1.0.0/docs/setup.md", b"# Setup"))
        cmd = [sys.executable, str(Path(__file__).with_name("check_package.py"))]
        args = [str(self.archive), "docs/setup.md"]
        self.assertEqual(subprocess.run(cmd + args, capture_output=True).returncode, 1)
        self.assertEqual(subprocess.run(cmd + ["--root", "app-1.0.0"] + args,
                                        capture_output=True).returncode, 0)

    def test_wheel_requires_exact_installed_path(self):
        self.archive = self.archive.with_suffix(".whl")
        name = "sample/mapping/seed_registry.json"
        with zipfile.ZipFile(self.archive, "w") as archive:
            archive.writestr("project-src/" + name, "{}")
            archive.writestr("sample-1.0.dist-info/RECORD", name)
        self.assertEqual(findings(self.archive, [name]), {name: "missing"})
        with zipfile.ZipFile(self.archive, "a") as archive:
            archive.writestr(name, "{}")
        self.assertEqual(findings(self.archive, [name]), {})
        with self.assertRaises(ValueError):
            findings(self.archive, [name], root="project-src")

    def test_wheel_nonregular_and_empty(self):
        self.archive = self.archive.with_suffix(".whl")
        with zipfile.ZipFile(self.archive, "w") as archive:
            entry = zipfile.ZipInfo("sample/link.json")
            entry.create_system = 3
            entry.external_attr = (stat.S_IFLNK | 0o777) << 16
            archive.writestr(entry, "target.json")
            archive.writestr("sample/folder/", "")
            archive.writestr("sample/empty.json", "")
        names = ["sample/link.json", "sample/folder", "sample/empty.json"]
        self.assertEqual(findings(self.archive, names), {
            names[0]: "not_regular", names[1]: "not_regular", names[2]: "empty"})

    def test_wheel_duplicate_and_cli_unreadable(self):
        self.archive = self.archive.with_suffix(".whl")
        name = "sample/data.json"
        with zipfile.ZipFile(self.archive, "w") as archive:
            archive.writestr(name, "{}")
            with self.assertWarns(UserWarning):
                archive.writestr(name, "{}")
        cmd = [sys.executable, str(Path(__file__).with_name("check_package.py")),
               str(self.archive), name]
        result = subprocess.run(cmd, capture_output=True, text=True)
        self.assertEqual(result.returncode, 1)
        self.assertIn('"duplicate"', result.stdout)
        self.archive.write_bytes(b"not a ZIP")
        self.assertEqual(subprocess.run(cmd, capture_output=True).returncode, 2)


if __name__ == "__main__":
    unittest.main()
