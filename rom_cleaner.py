#!/usr/bin/env python3
"""ROM Cleaner - interactive ROM collection review tool. Python 3.10+, standard library only."""

from __future__ import annotations

import csv
import hashlib
import os
import re
import shutil
import sys
from datetime import datetime
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

APP_NAME = "ROM CLEANER"
VERSION = "0.3.1"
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
    duplicate_of: Path | None = None

def configure_console() -> None:
    """Use UTF-8 for terminal output so box-drawing characters work on Windows."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            try:
                reconfigure(encoding="utf-8", errors="replace")
            except (OSError, ValueError):
                pass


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

def choose_scan_mode() -> str:
    print("\nSCAN TYPE")
    print("─" * 62)
    print("  1. Fast filename scan")
    print("     Checks names and tags. Best for a quick first pass.")
    print("  2. In-depth hash scan")
    print("     Also checks file contents for exact duplicates. Takes longer.")
    while True:
        choice = input("\nChoose scan type [1-2]: ").strip()
        if choice == "1":
            return "fast"
        if choice == "2":
            return "deep"
        print("Enter 1 or 2.")

def choose_scan_options() -> dict:
    clear_screen()
    print("SCAN OPTIONS")
    print("─" * 62)
    print("Choose which filename variants to flag. Unique titles are left alone.\n")
    options = {
        "regions": ask_yes_no("Non-USA regions (Europe, Japan, World, etc.)?", True),
        "alternates": ask_yes_no("Alternate dumps ([a], [a1], [a2], etc.)?", True),
        "revisions": ask_yes_no("Revisions ((Rev 1), (Rev A), (v1.1), etc.)?", True),
        "hacks": ask_yes_no("Hacks / cracks / trainers / bootlegs?", False),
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
    bar = "#" * filled + "-" * (width - filled)
    percent = int(fraction * 100)
    print(f"\r  {label:<20} [{bar}] {percent:3d}%  {done}/{total}", end="", flush=True)
    if done >= total:
        print()


def scan_variants(roms: list[RomFile], options: dict, scan_mode: str) -> list[RomFile]:
    groups = defaultdict(list)
    for rom in roms:
        groups[rom.title_key].append(rom)

    flagged: dict[str, RomFile] = {}
    total = len(roms)
    if total:
        print("\nChecking filename variants...")
    for index, rom in enumerate(roms, 1):
        group = groups[rom.title_key]
        if len(group) > 1:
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
        draw_progress(index, total, "Filename scan")

    if scan_mode == "deep":
        by_size = defaultdict(list)
        for rom in roms:
            try:
                by_size[rom.path.stat().st_size].append(rom)
            except OSError as exc:
                print(f"\nCouldn't read file size for {rom.path}: {exc}")
        candidates = [rom for same_size in by_size.values() if len(same_size) > 1 for rom in same_size]
        hashes = defaultdict(list)
        if candidates:
            print("\nChecking possible exact duplicates (SHA-256)...")
        for index, rom in enumerate(candidates, 1):
            try:
                rom.sha256 = get_hash(rom.path)
                hashes[rom.sha256].append(rom)
            except OSError as exc:
                print(f"\nCouldn't hash {rom.path.name}: {exc}")
            draw_progress(index, len(candidates), "Hash scan")
        for copies in hashes.values():
            if len(copies) < 2:
                continue
            copies.sort(key=lambda r: str(r.path).lower())
            for duplicate in copies[1:]:
                existing = flagged.get(str(duplicate.path))
                reasons = [x.strip() for x in existing.category.split(",")] if existing and existing.category else []
                if "Exact duplicate" not in reasons:
                    reasons.append("Exact duplicate")
                duplicate.category = ", ".join(reasons)
                duplicate.duplicate_of = copies[0].path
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

def export_report(results: list[RomFile], scan_mode: str) -> None:
    """Offer a CSV copy of the scan results; never changes the ROM files."""
    if not ask_yes_no("\nSave these results to a CSV report?", False):
        return

    default_name = f"rom-cleaner-report-{datetime.now():%Y%m%d-%H%M%S}.csv"
    raw_path = input(f"Report filename or path [{default_name}]: ").strip().strip('"')
    report_path = Path(raw_path).expanduser() if raw_path else Path(default_name)
    if report_path.exists() and report_path.is_dir():
        report_path = report_path / default_name

    try:
        report_path.parent.mkdir(parents=True, exist_ok=True)
        with report_path.open("w", newline="", encoding="utf-8-sig") as report_file:
            writer = csv.writer(report_file)
            writer.writerow(["File", "Category", "Duplicate of", "Size (bytes)", "Scan mode"])
            for rom in results:
                try:
                    size = rom.path.stat().st_size
                except OSError:
                    size = ""
                writer.writerow([
                    str(rom.path),
                    rom.category or "",
                    str(rom.duplicate_of) if rom.duplicate_of else "",
                    size,
                    "In-depth hash scan" if scan_mode == "deep" else "Fast filename scan",
                ])
        print(f"CSV report saved: {report_path.resolve()}")
    except OSError as exc:
        print(f"Couldn't save CSV report: {exc}")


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

def remove_results(results: list[RomFile]) -> bool:
    print("\nIMPORTANT: filename tags are clues, not proof that files are duplicates.")
    print("Only items marked [Exact duplicate] were confirmed by comparing file contents.")
    print("Other flagged versions may contain different data.")
    print("\nWARNING: this permanently deletes files. It does not use the Recycle Bin.")
    if not ask_yes_no(f"Permanently delete all {len(results)} flagged files?", False):
        print("Removal cancelled.")
        return False

    print('\nType DELETE to confirm. This is case-sensitive; "delete" or "Delete" will not work.')
    for attempt in range(1, 4):
        confirmation = input(f"Confirmation ({attempt}/3): ")
        if confirmation == "DELETE":
            break
        remaining = 3 - attempt
        if remaining:
            print(f"That didn't match. DELETE must be entered in all capital letters. {remaining} attempt(s) left.")
    else:
        print("Three incorrect attempts. Nothing was deleted. Returning to the action menu.")
        return False

    deleted = 0
    for rom in results:
        try:
            rom.path.unlink()
            deleted += 1
        except OSError as exc:
            print(f"Couldn't delete {rom.path}: {exc}")
    print(f"\nDeleted {deleted} of {len(results)} files.")
    return True


def run_scan() -> None:
    configure_console()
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
    scan_mode = choose_scan_mode()
    options = choose_scan_options()
    clear_screen()
    print(f"Scanning: {source}")
    print(f"Mode: {'Fast filename scan' if scan_mode == 'fast' else 'In-depth hash scan'}")
    print("Finding supported files...")
    roms = find_roms(source)
    print(f"Found {len(roms)} supported files.")
    results = scan_variants(roms, options, scan_mode)
    print("\nPREVIEW — no files have been changed.")
    show_results(results)
    export_report(results, scan_mode)
    if results:
        while True:
            print("\nACTION")
            print("  1. Move flagged files")
            print("  2. Permanently delete flagged files")
            print("  3. Leave files where they are")
            choice = input("Choose an action [1-3]: ").strip()
            if choice == "1":
                move_results(results, source)
                break
            if choice == "2":
                if remove_results(results):
                    break
                # A cancelled deletion returns here, not to the main menu.
                continue
            if choice == "3":
                print("No files changed.")
                break
            print("Enter 1, 2 or 3.")
    print("\n" + "─" * 62)
    print("SCAN COMPLETE.")
    pause("Press Enter to return to the main menu...")


def main() -> None:
    configure_console()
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
            print("\nABOUT")
            print("─" * 42)
            print("ROM Cleaner scans your ROM folders and")
            print("lists files that may be extra versions.")
            print("\nSCAN MODES")
            print("  Fast   - checks filenames and tags.")
            print("  Deep   - also checks file contents for")
            print("           exact duplicates. Takes longer.")
            print("\nYou choose whether to move, delete, or")
            print("leave the flagged files alone.")
            print("\nDelete is permanent. It does not use the")
            print("Windows Recycle Bin.")
            print("\nCreated by Cody Jacobs.")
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
