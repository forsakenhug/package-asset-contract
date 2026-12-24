"""Check required files in a package archive without extracting or running it."""
import argparse
import json
import stat
import tarfile
import zipfile
from pathlib import Path
from collections import defaultdict


def findings(source, paths, *, root=None):
    wheel = Path(source).suffix.lower() == '.whl'
    if wheel and root is not None:
        raise ValueError('a wheel uses exact paths from archive root; omit --root')
    root = 'package' if root is None else root
    if root in ("", ".", "..") or "/" in root or "\\" in root:
        raise ValueError("expected one archive root directory name")
    wanted = set(paths)
    if not wanted or any(
        "\\" in path or any(p in ("", ".", "..") for p in path.split("/"))
        for path in wanted
    ):
        raise ValueError("expected package-relative POSIX file paths")
    found = defaultdict(list)
    if wheel:
        with zipfile.ZipFile(source) as archive:
            for entry in archive.infolist():
                name = entry.orig_filename.removesuffix("/")
                if name in wanted:
                    unix_type = stat.S_IFMT(entry.external_attr >> 16) if entry.create_system == 3 else 0
                    regular = (not entry.is_dir() and not (entry.external_attr & 0x10)
                               and unix_type in (0, stat.S_IFREG))
                    found[name].append((regular, entry.file_size))
    else:
        with tarfile.open(source, "r|gz") as archive:
            for entry in archive:
                prefix, sep, name = entry.name.partition("/")
                if prefix == root and sep and name in wanted:
                    found[name].append((entry.isfile(), entry.size))
    errors = {}
    for name in sorted(wanted):
        matches = found[name]
        if not matches:
            errors[name] = "missing"
        elif len(matches) != 1:
            errors[name] = "duplicate"
        elif not matches[0][0]:
            errors[name] = "not_regular"
        elif not matches[0][1]:
            errors[name] = "empty"
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", help="tarball root directory (default: package); omit for wheels")
    parser.add_argument("archive")
    parser.add_argument("path", nargs="+", help="exact path, inside archive root")
    args = parser.parse_args()
    try:
        errors = findings(args.archive, args.path, root=args.root)
    except (OSError, EOFError, tarfile.TarError, zipfile.BadZipFile, ValueError) as exc:
        parser.exit(2, f"cannot check package: {exc}\n")
    print(json.dumps({"passed": not errors, "findings": errors}, indent=2))
    return int(bool(errors))


if __name__ == "__main__":
    raise SystemExit(main())
