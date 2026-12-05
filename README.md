# ROM Cleaner

![ROM Cleaner terminal preview](docs/terminal-preview.svg)

A small Windows-friendly terminal tool for sorting through a ROM collection.

ROM Cleaner scans a folder, groups files with matching titles, and flags selected variants for review. It shows the results before you choose what to do with them.

## Current features

- Scan a folder and its subfolders for supported ROM and archive extensions.
- Flag non-USA region variants, alternate dumps, revisions, hacks and custom tags.
- Find exact byte-for-byte duplicates using SHA-256.
- Preview flagged files before making changes.
- Move flagged files to another folder, permanently delete them, or leave them alone.
- No third-party Python packages required.

## Run it

Requires Python 3.10 or newer.

1. Download or clone this repository.
2. Open PowerShell in the project folder.
3. Run:

```powershell
python rom_cleaner.py
```

## A few things to know

- Start with a copy of your ROM collection. This is still an early version.
- Moving files keeps their folder structure under the destination.
- The delete option permanently deletes files. It does not send them to the Recycle Bin.
- Region and variant detection depends on filename tags. It is not a database lookup and may need tuning for unusual naming styles.
- The scanner currently supports common cartridge, disc-image and archive extensions.

## Development

This is an ongoing project. The goal is to make managing a large ROM collection less tedious without silently changing or renaming files.

Created by **Cody Jacobs**.

## Screenshots

The terminal preview above shows the startup screen and main menu. The scan progress display updates as files are actually compared and hashed; it is not a timed animation.

## Project status

This is an early work in progress. Expect changes as the filename matching rules get tested against real collections.
