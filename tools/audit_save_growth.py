"""Read-only save-growth attribution. Never deletes, compacts, repairs or launches a game.

snapshot --root host=PATH --root world=PATH --out snapshot.json
compare before.json after.json --out comparison.json
Snapshots contain local paths and should not be published without review.
"""
import argparse
from collections import defaultdict
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import stat

FORMAT = 1
ARCHIVES = {"checkpoint", "repair", "recycle", "moved-old", "stale-aside"}


def linked(path):
    info = path.lstat()
    return path.is_symlink() or bool(getattr(info, "st_file_attributes", 0) &
                                    getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0))


def classify(relative):
    parts = [part.lower() for part in Path(relative).parts]
    name = parts[-1]
    tier = next((part for part in parts[:-1] if part in ARCHIVES), "live")
    if any(part.endswith(".part") for part in parts[:-1]) or name.endswith((".tmp", ".rebuild", ".part")):
        tier = "temporary"
    elif tier == "live" and name.endswith(".prev"):
        tier = "previous"
    bare = name.removesuffix(".prev").removesuffix(".tmp")
    if bare.endswith(".area"):
        family = "area-state"
    elif bare.endswith(".log") or ".log." in bare:
        family = "diagnostic-log"
    elif bare.endswith(".rec"):
        family = "own-record"
    elif "index" in bare:
        family = "index"
    elif bare.endswith(".meta"):
        family = "metadata"
    elif bare.endswith(".zone"):
        family = "engine-area"
    elif bare.endswith(".platoon"):
        # The world server uses .platoon for area/box/etc payloads too; the suffix alone is not a squad count.
        prefix = bare.split(".", 1)[0]
        family = "world-" + prefix if prefix in {"zone", "box", "piece", "door", "ground", "item", "cage", "bldg"} else "squad-or-engine-platoon"
    elif bare == "world_relations.txt":
        family = "faction-relations"
    elif bare.endswith(".save"):
        family = "engine-save"
    else:
        family = "other"
    return tier, family


def read_file(path):
    """Hash a stable opened file; reject concurrent replace/write rather than claim a valid sample."""
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        before = os.fstat(stream.fileno())
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
        after = os.fstat(stream.fileno())
    current = path.stat()
    keys = ("st_size", "st_mtime_ns", "st_ino", "st_dev")
    if any(getattr(before, key) != getattr(other, key) for key in keys for other in (after, current)):
        raise OSError("file changed while sampling")
    return before.st_size, digest.hexdigest()


def aggregate(files):
    groups = defaultdict(lambda: {"files": 0, "bytes": 0})
    for row in files:
        group = groups[(row["root"], row["tier"], row["family"])]
        group["files"] += 1
        group["bytes"] += row["bytes"]
    return [dict(root=key[0], tier=key[1], family=key[2], **value)
            for key, value in sorted(groups.items())]


def snapshot(roots, output):
    output = Path(output).resolve()
    resolved = {}
    for label, value in roots.items():
        path = Path(value).absolute()
        if not label or linked(path) or not path.is_dir():
            raise ValueError("root must be a real, existing directory: " + str(path))
        path = path.resolve()
        if output == path or path in output.parents:
            raise ValueError("snapshot output must be outside all measured roots")
        if any(path == other or path in other.parents or other in path.parents for other in resolved.values()):
            raise ValueError("measured roots must not overlap")
        resolved[label] = path
    files, errors, links = [], [], []
    for label, root in sorted(resolved.items()):
        def walk_error(error):
            errors.append(dict(root=label, path=str(error.filename), error=str(error)))
        for directory, dirs, names in os.walk(root, followlinks=False, onerror=walk_error):
            for name in dirs[:]:
                path = Path(directory) / name
                if linked(path):
                    dirs.remove(name)
                    links.append(dict(root=label, path=str(path.relative_to(root))))
            for name in sorted(names):
                path = Path(directory) / name
                relative = path.relative_to(root).as_posix()
                try:
                    if linked(path):
                        links.append(dict(root=label, path=relative))
                        continue
                    size, digest = read_file(path)
                    tier, family = classify(relative)
                    files.append(dict(root=label, path=relative, bytes=size, sha256=digest,
                                      tier=tier, family=family))
                except OSError as error:
                    errors.append(dict(root=label, path=relative, error=str(error)))
    files.sort(key=lambda row: (row["root"], row["path"]))
    return dict(format=FORMAT, captured_utc=datetime.now(timezone.utc).isoformat(),
                roots={key: str(value) for key, value in sorted(resolved.items())},
                complete=not errors and not links, errors=errors, skipped_links=links,
                files=files, groups=aggregate(files),
                total_bytes=sum(row["bytes"] for row in files))


def compare(before, after):
    if before.get("format") != FORMAT or after.get("format") != FORMAT:
        raise ValueError("unsupported snapshot format")
    if before["roots"] != after["roots"]:
        raise ValueError("snapshots measure different roots; cannot attribute growth")
    old = {(row["root"], row["path"]): row for row in before["files"]}
    new = {(row["root"], row["path"]): row for row in after["files"]}
    changes = []
    for key in sorted(old.keys() | new.keys()):
        a, b = old.get(key), new.get(key)
        if a is not None and b is not None and a["sha256"] == b["sha256"]:
            continue
        row = b or a
        changes.append(dict(root=key[0], path=key[1], tier=row["tier"], family=row["family"],
                            kind="created" if a is None else "deleted" if b is None else "changed",
                            delta_bytes=(b["bytes"] if b else 0) - (a["bytes"] if a else 0)))
    old_groups = {(row["root"], row["tier"], row["family"]): row for row in before["groups"]}
    new_groups = {(row["root"], row["tier"], row["family"]): row for row in after["groups"]}
    groups = []
    for key in sorted(old_groups.keys() | new_groups.keys()):
        a, b = old_groups.get(key, {}), new_groups.get(key, {})
        groups.append(dict(root=key[0], tier=key[1], family=key[2],
                           before_bytes=a.get("bytes", 0), after_bytes=b.get("bytes", 0),
                           delta_bytes=b.get("bytes", 0) - a.get("bytes", 0),
                           delta_files=b.get("files", 0) - a.get("files", 0)))
    return dict(format=FORMAT, complete=bool(before["complete"] and after["complete"]),
                delta_bytes=after["total_bytes"] - before["total_bytes"],
                delta_files=len(after["files"]) - len(before["files"]),
                groups=groups, changes=changes,
                interpretation="Size attribution only; byte growth alone does not prove a defect or load failure.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    snap = commands.add_parser("snapshot")
    snap.add_argument("--root", action="append", required=True, metavar="LABEL=PATH")
    snap.add_argument("--out", required=True)
    diff = commands.add_parser("compare")
    diff.add_argument("before")
    diff.add_argument("after")
    diff.add_argument("--out", required=True)
    args = parser.parse_args()
    if args.command == "snapshot":
        roots = {}
        for value in args.root:
            label, separator, path = value.partition("=")
            if not separator or not label or not path or label in roots:
                parser.error("each root needs a unique LABEL=PATH")
            roots[label] = path
        result = snapshot(roots, args.out)
    else:
        result = compare(json.loads(Path(args.before).read_text(encoding="utf-8")),
                         json.loads(Path(args.after).read_text(encoding="utf-8")))
    if args.command == "compare":
        destination = Path(args.out).resolve()
        if destination in (Path(args.before).resolve(), Path(args.after).resolve()):
            parser.error("comparison output must not overwrite an input snapshot")
        for value in json.loads(Path(args.before).read_text(encoding="utf-8"))["roots"].values():
            root = Path(value).resolve()
            if destination == root or root in destination.parents:
                parser.error("comparison output must be outside all measured roots")
    Path(args.out).write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: value for key, value in result.items()
                      if key in ("complete", "total_bytes", "delta_bytes", "delta_files")}, sort_keys=True))
    return 0 if result["complete"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
