#!/usr/bin/env python3
"""Inspect and link the local bhgman skill family; no network or runtime changes."""
import argparse
import json
import os
from pathlib import Path
import re
import sys
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
NAMES = ("bhgman", "bhgman-prometheus", "bhgman-longinus", "bhgman-occam",
         "bhgman-eureka", "bhgman-naesengmoon", "bhgman-jaebaeman", "bhgman-hades")


def bundle(root=ROOT):
    """Check the complete family before changing any discovery path."""
    items = {}
    for name in NAMES:
        folder = root / "skills" / name
        text = (folder / "SKILL.md").read_text(encoding="utf-8")
        front = re.match(r"\A---\n(.*?)\n---\n", text, re.S)
        if not front or not re.search(rf"^name: {re.escape(name)}$", front[1], re.M):
            raise ValueError(f"Skill name/frontmatter mismatch: {name}")
        if not (folder / "agents" / "openai.yaml").is_file():
            raise ValueError(f"Missing native metadata: {name}")
        for doc in folder.rglob("*.md"):
            for target in re.findall(r"\[[^\]]*\]\(([^\s)]+)\)", doc.read_text(encoding="utf-8")):
                url = urlsplit(target)
                if url.scheme or target.startswith("#"):
                    continue
                path = (doc.parent / unquote(url.path)).resolve()
                if not path.is_relative_to(root.resolve()) or not path.exists():
                    raise ValueError(f"Missing/outside package reference in {doc.relative_to(root)}: {target}")
        items[name] = folder.resolve()
    return items


def link_state(path, target):
    if path.is_symlink() and path.resolve() == target:
        return "INSTALLED"
    if os.path.lexists(path):
        return "CONFLICT"
    return "MISSING"


def install(items, destination):
    """Refuse all pre-existing conflicts; never replace a foreign path."""
    conflicts = [name for name, target in items.items()
                 if link_state(destination / name, target) == "CONFLICT"]
    if conflicts:
        raise ValueError("Existing skill owner conflict: " + ", ".join(conflicts))
    destination.mkdir(parents=True, exist_ok=True)
    created = []
    try:
        for name, target in items.items():
            path = destination / name
            if link_state(path, target) == "INSTALLED":
                continue
            # symlink creation fails rather than overwriting a concurrently added path.
            path.symlink_to(target, target_is_directory=True)
            stat = path.lstat()
            created.append((path, stat.st_dev, stat.st_ino))
        if any(link_state(destination / n, t) != "INSTALLED" for n, t in items.items()):
            raise ValueError("Skill links changed during installation")
    except (OSError, ValueError):
        for path, dev, ino in reversed(created):
            try:
                stat = path.lstat()
                if (stat.st_dev, stat.st_ino) == (dev, ino):
                    path.unlink()
            except FileNotFoundError:
                pass
        raise
    return [p.name for p, _, _ in created]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("list", "check", "install"))
    parser.add_argument("--dest", type=Path, help="Native discovery directory; install requires this")
    args = parser.parse_args(argv)
    if args.command == "install" and args.dest is None:
        parser.error("install requires --dest")
    try:
        items = bundle()
        destination = args.dest.expanduser().absolute() if args.dest else None
        created = install(items, destination) if args.command == "install" else []
        rows = [{"name": n, "source": str(t),
                 "state": link_state(destination / n, t) if destination else "PACKAGED"}
                for n, t in items.items()]
        ok = all(r["state"] in {"PACKAGED", "INSTALLED"} for r in rows)
        print(json.dumps({"ok": ok, "skills": rows, "created": created}, ensure_ascii=False, indent=2))
        return 0 if ok or args.command == "list" else 1
    except (OSError, ValueError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
