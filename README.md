# ROM Cleaner

[![Tests and Windows build](https://github.com/CodyJacobs974/ROM-Cleaner/actions/workflows/build.yml/badge.svg)](https://github.com/CodyJacobs974/ROM-Cleaner/actions/workflows/build.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

A simple Windows-friendly tool for finding and reviewing extra versions in a ROM collection.

ROM Cleaner scans your folders, identifies filename-based variants and (optionally) verifies exact duplicates by comparing file contents. **Nothing is moved or deleted unless you choose an action.**

## What it does

| Feature | What it checks |
| --- | --- |
| Region variants | Europe, Japan, World and other non-USA region tags |
| Alternate dumps | Tags such as `[a]`, `[a1]` and `[a2]` |
| Revisions | Tags such as `(Rev 1)`, `(Rev A)` and `(v1.1)` |
| Hacks and modified releases | Hack, crack, trainer, pirate and bootleg tags |
| Custom tags | Optional tags you define yourself |
| Exact duplicates | Files with identical contents, verified with SHA-256 |

Filename checks only flag tagged files when another file has the same normalized title. Unique titles are left alone by the filename scan.

## Two scan modes

**Fast filename scan**
- Checks filenames and tags only.
- Does not read or hash file contents.
- Best for a quick review of a collection.

**In-depth hash scan**
- Includes all filename checks.
- Groups files by size, then hashes same-size candidates with SHA-256.
- Identifies exact content matches, even when filenames differ.
- Takes longer, especially with large files.

### Understand the results

A filename tag is a clue, not proof that two ROMs are identical. For example, `[a1]` may indicate an alternate dump that contains different data.

Only a result marked **Exact duplicate** has been confirmed by comparing file contents. Other flagged versions may be worth keeping.

## Review and choose

Every scan shows a preview before offering these actions:

1. **Move** flagged files to another folder, preserving their folder structure.
2. **Permanently delete** flagged files after an additional confirmation.
3. **Leave everything alone**.

> **Deletion is permanent.** ROM Cleaner does not use the Windows Recycle Bin. Before deleting, review the results carefully. You must type `DELETE` in uppercase to confirm.

You can also export the scan results to CSV. Reports include the file path, reason for flagging, duplicate reference (when verified), file size and scan mode.

## Run ROM Cleaner

**Requirements:** Windows, Python 3.10 or newer. No third-party packages are needed to run the script.

1. Download or clone this repository.
2. Open PowerShell in the project folder.
3. Run:

```powershell
python rom_cleaner.py
```

Choose **Start a scan**, enter the ROM folder path, select a scan mode and review the results.

## Supported file types

`.nes` · `.sfc` · `.smc` · `.gb` · `.gbc` · `.gba` · `.n64` · `.z64` · `.v64` · `.nds` · `.3ds` · `.iso` · `.chd` · `.cue` · `.bin` · `.zip` · `.7z` · `.rar` · `.gz`

ROM Cleaner scans files with these extensions. It does not unpack archives or inspect files inside them.

## Development

Run the test suite:

```powershell
python -m unittest discover -s tests -v
```

GitHub Actions tests Python 3.10–3.13 and builds a Windows executable when the test jobs pass.

## License

[MIT License](LICENSE)
