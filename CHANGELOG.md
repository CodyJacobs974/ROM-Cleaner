# Changelog

## 0.3.1 - Reliability fixes

- Fixed the scan-complete flow after a successful deletion.
- Fixed saving CSV reports by entering an existing folder.
- Configured UTF-8 console output so the interface works with Windows terminal encodings.
- Expanded automated coverage for deletion and CSV report behavior.
- Updated GitHub Actions dependencies and added an executable verification step.

## 0.3.0 - Scan and project improvements

- Added a choice between a fast filename scan and an in-depth hash scan.
- The deep scan checks file sizes first and hashes only files that could be identical.
- Added three attempts for the exact, case-sensitive DELETE confirmation.
- Failed delete confirmation now returns to the action menu without leaving the scan.
- Simplified the About screen.
- Added optional CSV scan reports.
- Added unit tests and a GitHub Actions workflow for tests and a Windows executable build.
