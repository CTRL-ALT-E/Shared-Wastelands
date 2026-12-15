"""Check a Setup-installed private test copy against its extracted package manifest."""
import argparse
import hashlib
from pathlib import Path
import re
import sys

LOADER = "SharedWastelandsLoader.dll"
REQUIRED = {LOADER, "SharedWastelands.dll", "SharedWastelandsServer.exe", "SharedWastelandsSetup.exe"}


def verify_file(path, digest, size):
    actual = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            actual.update(chunk)
    if path.stat().st_size != size or actual.hexdigest() != digest.lower():
        raise ValueError(f"Installed file differs from package: {path}")


def verify(game, manifest):
    if not manifest.is_file():
        raise ValueError(f"Missing manifest: {manifest}. Extract PACKAGE-MANIFEST.txt from the test ZIP.")
    raw = manifest.read_bytes()
    header, marker, body = raw.decode("utf-8-sig").partition("# sha256<TAB>bytes<TAB>path<TAB>source")
    rows = body.strip().splitlines()
    if not marker or f"files: {len(rows)}" not in header.splitlines():
        raise ValueError("Incomplete package manifest. Extract it again from the test ZIP.")
    seen = set()
    mod = game / "mods" / "Shared Wastelands"
    for row in rows:
        digest, size, name, _ = row.split("\t", 3)
        if (not re.fullmatch(r"[0-9a-fA-F]{64}", digest)
                or not re.fullmatch(r"[0-9]+", size)
                or not re.fullmatch(r"[\w .-]+(?:/[\w .-]+)*", name)
                or any(part.endswith((".", " ")) for part in name.split("/"))
                or name.casefold() in seen):
            raise ValueError("Invalid package manifest entry.")
        seen.add(name.casefold())
        verify_file(mod / name, digest, int(size))
        if name.casefold() == LOADER.casefold():
            verify_file(game / LOADER, digest, int(size))
    if not {name.casefold() for name in REQUIRED} <= seen:
        raise ValueError("Incomplete package manifest: required program entries are missing.")
    return hashlib.sha256(raw).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game", type=Path, help="Kenshi test folder selected in Setup")
    parser.add_argument("manifest", type=Path, help="PACKAGE-MANIFEST.txt beside the extracted mod folder")
    parser.add_argument("--peer", help="package ID from your friend's successful check")
    args = parser.parse_args()
    try:
        identity = verify(args.game, args.manifest)
        if args.peer is not None and identity != args.peer.strip().lower():
            raise ValueError("Peer package ID differs. Both players should install the same release ZIP and retry.")
    except (OSError, ValueError) as error:
        print(f"Build check failed: {error}", file=sys.stderr)
        return 1
    print(f"Installed package verified. Package ID: {identity}")
    if args.peer is not None:
        print("Peer package IDs match.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
