# ROM Cleaner

[![Tests and Windows build](https://github.com/CodyJacobs974/ROM-Cleaner/actions/workflows/build.yml/badge.svg)](https://github.com/CodyJacobs974/ROM-Cleaner/actions/workflows/build.yml)

A Windows-friendly terminal tool for reviewing a ROM collection.

It scans a folder, checks filenames for alternate versions, and lets you review the results before moving or deleting anything.

## Run it

Requires Python 3.10 or newer. The project is currently tested on Python 3.10–3.13.

1. Clone or download this repository.
2. Open PowerShell in the project folder.
3. Run:

```powershell
python rom_cleaner.py
```

## Scan types

- **Fast filename scan** checks names and tags. It does not read file contents.
- **In-depth hash scan** also checks for exact duplicates. It checks file sizes first, then hashes only files with a size match. This can take longer.

Both modes show a preview before any files are changed.

## What it checks

- Region tags such as Europe and Japan
- Alternate dump tags such as `[a]` and `[a1]`
- Revision tags such as `(Rev 1)` and `(v1.1)`
- Hack, trainer and bootleg tags
- Exact file duplicates in the in-depth scan

Filename checks only work as well as the names they're given. Tags such as `[a1]` identify a possible alternate dump; they do not prove that two files contain the same data. Only items marked **Exact duplicate** have been confirmed by comparing file contents. Review the results before moving or deleting anything.

## Moving and deleting

Moving keeps the folder structure under the destination.

Deleting is permanent. Files are not sent to the Windows Recycle Bin. Filename-based findings may be different versions, not duplicates. The program displays this warning before deletion and asks for the exact uppercase word `DELETE`, with three attempts.

## CSV reports

After a scan, you can save the results to a CSV file. The report includes the file path, reason it was flagged, the original file for exact duplicates, file size, and scan type.

## Development

Run the tests with:

```powershell
python -m unittest discover -s tests -v
```

GitHub Actions runs the test suite on Python 3.10 through 3.13. When all test jobs pass, it builds a Windows executable and makes it available as a workflow artifact for 14 days.

To build the executable locally:

```powershell
python -m pip install pyinstaller
pyinstaller --clean --onefile --name ROM-Cleaner rom_cleaner.py
```

The executable will be in `dist\ROM-Cleaner.exe`.

## License

ROM Cleaner is released under the [MIT License](LICENSE).

Created by **Cody Jacobs**.
