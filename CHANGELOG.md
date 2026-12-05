# Changelog

## 0.1.0 - Initial development release

- First interactive terminal prototype.
- Folder scanning and filename-based variant grouping.
- Region, alternate dump, revision and hack tag checks.
- SHA-256 exact duplicate detection.
- Preview results before moving or deleting files.
- Main menu, splash screen and About screen.

This is an early development build. Detection rules and file-handling behavior are still being tested.

## 0.2.0 - Terminal and scan feedback

- Replaced the oversized ASCII splash with a cleaner green terminal header.
- Added a progress bar tied to files actually being checked.
- Added separate progress for title comparison and SHA-256 hashing.
- Expanded the About screen with features, file types and safety notes.

## 0.2.1 - Splash screen

- Replaced the previous header with large block lettering, matching the style used in RECON.
- Removed the tagline. The splash now only shows the tool name, creator credit and version.

## 0.2.2 - Splash screen cleanup

- Reworked the splash using the same boxed, block-letter terminal layout as RECON.
- Added the short startup animation used by RECON.
- Fixed ANSI color handling so escape codes render as colors instead of visible text.
- Removed the tagline; the splash only shows the tool name, creator credit and version.

## 0.2.3 - Startup behavior

- Removed the generated terminal preview image from the project.
- Removed the preview image from the README.
- Startup animation now runs once when the program launches and again when a scan begins, not when returning to the menu or opening About.
