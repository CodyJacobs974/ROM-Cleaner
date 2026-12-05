#!/usr/bin/env python3
"""ROM Cleaner - interactive ROM collection review tool. Python 3.10+, standard library only."""

from __future__ import annotations

import hashlib
import os
import re
import shutil
import sys
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

APP_NAME = "ROM CLEANER"
VERSION = "0.2.3"
SUPPORTED_EXTENSIONS = {
    ".nes", ".sfc", ".smc", ".gb", ".gbc", ".gba", ".n64", ".z64",
    ".v64", ".nds", ".3ds", ".iso", ".chd", ".cue", ".bin", ".zip",
    ".7z", ".rar", ".gz",
}
REGION_TAGS = {
    "e", "europe", "european", "j", "japan", "w", "world", "a",
    "australia", "k", "korea", "b", "brazil", "f", "france",
    "g", "germany", "s", "spain", "i", "italy", "nl", "netherlands",
    "sweden", "asia", "china", "taiwan", "uk", "canada",
}
ACCEPTED_REGION_TAGS = {"u", "us", "usa"}
REGION_TAG_RE = re.compile(r"^\(?\s*([A-Za-z]+)\s*\)?$")
BRACKET_TAG_RE = re.compile(r"[\[(]([^\])]+)[\])]")

@dataclass
class RomFile:
    path: Path
    title_key: str
    tags: list[str]
    category: str | None = None
    sha256: str | None = None

def clear_screen() -> None:
    os.system("cls" if os.name == "nt" else "clear")

def paint(text: str, color: str) -> str:
    if sys.stdout.isatty() and os.environ.get("NO_COLOR") is None:
        return f"{color}{text}\033[0m"
    return text


def boot_animation() -> None:
    if not sys.stdout.isatty() or os.environ.get("NO_ANIMATION") is not None:
        return
    green = "\033[92m"
    dim = "\033[2m"
    frames = ("[          ]", "[==        ]", "[====      ]",
              "[======    ]", "[========  ]", "[==========]")
    print(paint("  INITIALIZING ROM CLEANER", green))
    for frame in frames:
        sys.stdout.write("\r  " + paint(frame, green) + paint("  starting...", dim))
        sys.stdout.flush()
        import time
        time.sleep(0.07)
    sys.stdout.write("\r  " + paint("[ READY      ]", green) + "                 \n")
    sys.stdout.flush()


def splash() -> None:
    cyan = "\033[96m"
    green = "\033[92m"
    dim = "\033[2m"
    reset = "\033[0m"
    font = {
        "R": ["████ ", "█   █", "████ ", "█  █ ", "█   █"],
        "O": [" ███ ", "█   █", "█   █", "█   █", " ███ "],
        "M": ["█   █", "██ ██", "█ █ █", "█   █", "█   █"],
        "C": [" ████", "█    ", "█    ", "█    ", " ████"],
        "L": ["█    ", "█    ", "█    ", "█    ", "█████"],
        "E": ["█████", "█    ", "████ ", "█    ", "█████"],
        "A": [" ███ ", "█   █", "█████", "█   █", "█   █"],
        "N": ["█   █", "██  █", "█ █ █", "█  ██", "█   █"],
    }
    title = "ROM CLEANER"
    rows = [" ".join(font[ch][row] for ch in title if ch != " ") for row in range(5)]
    width = max(len(row) for row in rows)
    box_width = width + 4
    border = "═" * box_width
    print(paint("  ╔" + border + "╗", cyan))
    for row in rows:
        print(paint("  ║  " + row.ljust(width) + "  ║", cyan))
    print(paint("  ║" + " " * box_width + "║", cyan))
    credit = "CREATED BY CODY JACOBS"
    print(paint("  ║" + credit.center(box_width) + "║", cyan))
    print(paint("  ╚" + border + "╝", cyan))
    print(paint(f"  v{VERSION}", green))
    print()

def pause(message: str = "Press Enter to continue...") -> None:
    input(f"\n{message}")

def ask_yes_no(prompt: str, default: bool = False) -> bool:
    suffix = " [Y/n]: " if default else " [y/N]: "
    while True:
        answer = input(prompt + suffix).strip().lower()
        if not answer:
            return default
        if answer in {"y", "yes"}:
            return True
        if answer in {"n", "no"}:
            return False
        print("Please enter Y or N.")

def normalize_title(filename: str) -> tuple[str, list[str]]:
    stem = Path(filename).stem
    tags = BRACKET_TAG_RE.findall(stem)
    title = BRACKET_TAG_RE.sub(" ", stem)
    title = re.sub(r"\s+", " ", title).strip(" ._-").lower()
    return title, tags

def tag_is_region(tag: str) -> bool:
    match = REGION_TAG_RE.match(tag.strip())
    return bool(match and match.group(1).lower() in REGION_TAGS | ACCEPTED_REGION_TAGS)

def region_rank(rom: RomFile) -> int:
    tags = [t.strip().lower() for t in rom.tags if tag_is_region(t)]
    if not tags:
        return 0
    if "u" in tags:
        return 1
    if "us" in tags:
        return 2
    if "usa" in tags:
        return 3
    return 99

def has_region_variant(rom: RomFile) -> bool:
    return region_rank(rom) == 99 and any(tag_is_region(t) for t in rom.tags)

def has_alternate_tag(rom: RomFile) -> bool:
    return any(re.fullmatch(r"a\d*", t.strip(), re.IGNORECASE) for t in rom.tags)

def has_revision_tag(rom: RomFile) -> bool:
    return any(
        re.match(r"(?i)^(rev|revision)\b", t.strip())
        or re.match(r"(?i)^v\d+(?:[._-]\d+)*$", t.strip())
        for t in rom.tags
    )

def has_hack_tag(rom: RomFile, custom_tags: list[str]) -> bool:
    known = {"h", "hack", "cr", "crack", "t", "trainer", "p", "pirate", "bootleg"}
    tags = {t.strip().lower() for t in rom.tags}
    return bool(tags & known or any(t.lower() in tags for t in custom_tags))

def find_roms(folder: Path) -> list[RomFile]:
    found = []
    for path in folder.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in SUPPORTED_EXTENSIONS:
            continue
        if "_ROM_REVIEW" in path.parts:
            continue
        title, tags = normalize_title(path.name)
        if title:
            found.append(RomFile(path, title, tags))
    return found

def get_hash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()

def choose_scan_options() -> dict:
    clear_screen()
    print("SCAN OPTIONS")
    print("─" * 62)
    print("Choose which variants to flag within duplicate-title groups.")
    print("Unique titles are left alone by these checks.\n")
    options = {
        "regions": ask_yes_no("Non-USA regions (Europe, Japan, World, etc.)?", True),
        "alternates": ask_yes_no("Alternate dumps ([a], [a1], [a2], etc.)?", True),
        "revisions": ask_yes_no("Revisions ((Rev 1), (Rev A), (v1.1), etc.)?", True),
        "hacks": ask_yes_no("Hacks / cracks / trainers / bootlegs?", False),
        "exact": ask_yes_no("Exact byte-for-byte duplicates (SHA-256)?", True),
    }
    custom = []
    if options["hacks"] and ask_yes_no("Add your own custom tags?", False):
        raw = input("Enter tags separated by commas (without brackets): ").strip()
        custom = [x.strip().strip("[]()").lower() for x in raw.split(",") if x.strip()]
    options["custom_tags"] = custom
    return options

def draw_progress(done: int, total: int, label: str) -> None:
    total = max(total, 1)
    width = 34
    fraction = min(done / total, 1.0)
    filled = int(width * fraction)
    bar = "█" * filled + "░" * (width - filled)
    percent = int(fraction * 100)
    print(f"\r  {label:<20} [{bar}] {percent:3d}%  {done}/{total}", end="", flush=True)
    if done >= total:
        print()


def scan_variants(roms: list[RomFile], options: dict) -> list[RomFile]:
    groups = defaultdict(list)
    for rom in roms:
        groups[rom.title_key].append(rom)

    keepers = {}
    for group in groups.values():
        if len(group) > 1:
            keepers[group[0].title_key] = sorted(
                group, key=lambda r: (region_rank(r), r.path.name.lower())
            )[0].path

    flagged = {}
    total = len(roms)
    if total:
        print("\nChecking title variants...")
    for index, rom in enumerate(roms, 1):
        if len(groups[rom.title_key]) > 1 and rom.path != keepers[rom.title_key]:
            reasons = []
            if options["regions"] and has_region_variant(rom):
                reasons.append("Non-USA region")
            if options["alternates"] and has_alternate_tag(rom):
                reasons.append("Alternate dump")
            if options["revisions"] and has_revision_tag(rom):
                reasons.append("Revision")
            if options["hacks"] and has_hack_tag(rom, options["custom_tags"]):
                reasons.append("Hack / crack / custom tag")
            if reasons:
                rom.category = ", ".join(reasons)
                flagged[str(rom.path)] = rom
        draw_progress(index, total, "Comparing titles")

    if options["exact"]:
        hashes = defaultdict(list)
        if total:
            print("Hashing files (SHA-256)...")
        for index, rom in enumerate(roms, 1):
            try:
                rom.sha256 = get_hash(rom.path)
                hashes[rom.sha256].append(rom)
            except OSError as exc:
                print(f"\nWarning: couldn't hash {rom.path.name}: {exc}")
            draw_progress(index, total, "Hashing files")
        for copies in hashes.values():
            if len(copies) < 2:
                continue
            copies.sort(key=lambda r: (str(r.path) in flagged, str(r.path).lower()))
            for duplicate in copies[1:]:
                duplicate.category = "Exact duplicate"
                flagged[str(duplicate.path)] = duplicate

    return sorted(flagged.values(), key=lambda r: (r.category or "", str(r.path).lower()))

def show_results(results: list[RomFile]) -> None:
    print("\nSCAN RESULTS")
    print("─" * 62)
    print(f"Files flagged for review: {len(results)}")
    if not results:
        print("No files matched the selected scan options.")
        return
    for i, rom in enumerate(results[:15], 1):
        print(f"{i:>3}. [{rom.category}] {rom.path.name}")
    if len(results) > 15:
        print(f"\nShowing first 15 of {len(results)} files.")
        if ask_yes_no("Show the rest of the list?", False):
            for i, rom in enumerate(results[15:], 16):
                print(f"{i:>3}. [{rom.category}] {rom.path}")

def move_results(results: list[RomFile], source: Path) -> None:
    raw = input("Move flagged files to which folder? Enter full destination path: ").strip()
    if not raw:
        print("No destination entered. Nothing moved.")
        return
    destination = Path(raw.strip('"')).expanduser()
    try:
        destination.mkdir(parents=True, exist_ok=True)
        destination = destination.resolve()
    except OSError as exc:
        print(f"Couldn't create destination: {exc}")
        return
    if destination == source or source in destination.parents:
        print("Choose a destination outside the ROM source folder.")
        return
    moved = 0
    for rom in results:
        try:
            target = destination / rom.path.relative_to(source)
            target.parent.mkdir(parents=True, exist_ok=True)
            if target.exists():
                base = target
                n = 1
                while target.exists():
                    target = base.with_name(f"{base.stem}_review_{n}{base.suffix}")
                    n += 1
            shutil.move(str(rom.path), str(target))
            moved += 1
        except (OSError, ValueError) as exc:
            print(f"Couldn't move {rom.path}: {exc}")
    print(f"\nMoved {moved} of {len(results)} files.")

def remove_results(results: list[RomFile]) -> None:
    print("\nWARNING: this permanently deletes files. It does not use the Recycle Bin.")
    if not ask_yes_no(f"Permanently delete all {len(results)} flagged files?", False):
        print("Removal cancelled.")
        return
    if input('Type DELETE to confirm: ').strip() != "DELETE":
        print("Confirmation didn't match. Nothing deleted.")
        return
    deleted = 0
    for rom in results:
        try:
            rom.path.unlink()
            deleted += 1
        except OSError as exc:
            print(f"Couldn't delete {rom.path}: {exc}")
    print(f"\nDeleted {deleted} of {len(results)} files.")

def run_scan() -> None:
    clear_screen()
    boot_animation()
    print("NEW SCAN")
    print("─" * 62)
    source = Path(input("Folder to scan (full path): ").strip().strip('"')).expanduser()
    if not source.exists() or not source.is_dir():
        print("That folder doesn't exist.")
        pause()
        return
    source = source.resolve()
    options = choose_scan_options()
    clear_screen()
    print(f"Scanning: {source}")
    print("Finding ROM files and comparing titles...")
    roms = find_roms(source)
    print(f"Found {len(roms)} supported files.")
    results = scan_variants(roms, options)
    show_results(results)
    if results:
        print("\nACTION")
        print("  1. Move flagged files")
        print("  2. Permanently delete flagged files")
        print("  3. Leave files where they are")
        choice = input("Choose an action [1-3]: ").strip()
        if choice == "1":
            move_results(results, source)
        elif choice == "2":
            remove_results(results)
        else:
            print("No files changed.")
    print("\n" + "─" * 62)
    print("SCAN COMPLETE.")
    pause("Press Enter to return to the main menu...")

def main() -> None:
    boot_animation()
    while True:
        splash()
        print("\nMAIN MENU")
        print("  1. Start a scan")
        print("  2. About")
        print("  3. Exit")
        choice = input("\nSelect an option [1-3]: ").strip()
        if choice == "1":
            run_scan()
        elif choice == "2":
            clear_screen()
            splash()
            print("\nABOUT ROM CLEANER")
            print("─" * 66)
            print("Created by Cody Jacobs")
            print(f"Version {VERSION} | Python 3.10+ | No third-party packages")
            print("\nWHAT IT DOES")
            print("  • Scans a folder and its subfolders for supported ROM files.")
            print("  • Groups files by title after removing bracketed filename tags.")
            print("  • Checks region tags, alternate dumps, revisions and hacks.")
            print("  • Uses SHA-256 to find files with identical contents.")
            print("  • Shows flagged files before you choose what happens next.")
            print("\nYOUR OPTIONS")
            print("  • Move flagged files to a folder you choose.")
            print("  • Permanently delete flagged files (not the Recycle Bin).")
            print("  • Leave everything exactly where it is.")
            print("\nSUPPORTED FILE TYPES")
            print("  NES, SNES, Game Boy, GBA, N64, DS, 3DS, ISO, CHD, ZIP,")
            print("  7Z, RAR, GZ and several common disc-image formats.")
            print("\nA FEW NOTES")
            print("  • Filename matching is tag-based; unusual naming can trip it up.")
            print("  • Variant checks only flag files in groups with matching titles.")
            print("  • Exact duplicate checks compare file contents, not filenames.")
            print("  • This is an early build. Back up your collection before use.")
            pause()
        elif choice == "3":
            print("\nThanks for using ROM Cleaner.")
            break
        else:
            print("Invalid choice.")
            pause()

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nCancelled by user. Exiting.")
        sys.exit(130)
