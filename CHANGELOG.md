# Changelog

All notable changes to HOS Houdini Privacy Cleaner are documented here.

## [Unreleased]

- Future changes will be listed here.

## [1.0.1] - 2026-12-07

### Changed

- Added the MIT license to the repository and end-user distribution.
- Added the license reference to the README.

## [1.0.0] - 2026-12-07

Initial public end-user release.

### Included

- Drag-and-drop Windows launcher for `.hip`, `.hiplc`, `.hda`, and `.hdalc` files.
- Editable TXT configuration file for user, machine, path, profile, backup, and report options.
- Safe, portable, and maximum privacy profiles.
- Optional absolute-path removal and custom `PATH_ROOT` tokens.
- Separate cleaned copies by default, with optional in-place cleanup backups.
- Per-file privacy reports with before/after SHA-256 hashes and verification results.
- Optional output manifest and timestamp normalization.
- HOS-branded guide and README for end users.

### Safety notes

- The cleaner uses conservative byte-preserving replacements rather than a Houdini parser.
- Original files remain untouched by default.
- Cleaned files should be reviewed in Houdini before sharing, especially when paths are removed.
