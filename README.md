# HOS Houdini Privacy Cleaner

`HOS_HOUDINI_PRIVACY_CLEANER` is a portable Windows utility for making privacy-cleaned copies of Houdini scene and asset files.

It preserves file size and byte offsets while replacing detected privacy tokens, writes cleaned copies to `Output`, and creates a per-file privacy report. The original files remain untouched by default.

## Preview

Click the preview image to open the demonstration video:

[![pyHouCleaner preview](preview.png)](https://github.com/re1mon/HOS_HOUDINI_PRIVACY_CLEANER/raw/refs/heads/main/Pyhoucleaner%20Hos%20Re1mon%20Gerardojustel_red.mp4)

[▶ Open the preview video directly](https://github.com/re1mon/HOS_HOUDINI_PRIVACY_CLEANER/raw/refs/heads/main/Pyhoucleaner%20Hos%20Re1mon%20Gerardojustel_red.mp4)

## Use

1. Put `.hip`, `.hiplc`, `.hda`, or `.hdalc` files in `Input`.
2. Edit `houdini_privacy_config.txt` if needed.
3. Run `houdini_privacy_cleaner.bat`, or drag a Houdini file/folder onto it.
4. Review the report and open the cleaned result in Houdini before sharing.

The detailed workflow and limitations are documented in [GUIDE.txt](GUIDE.txt).
The original project documentation is available on [Notion](https://volcano-jar-f61.notion.site/pyHouCleaner-Houdini-Privacy-Cleaner-42a392019a5e807c8082fd70d218e6f0).

## Requirements

- Windows
- Python 3.10 or another compatible Python 3 installation available as `python`
- Houdini for validating cleaned files

## Profiles

- `safe`: metadata-oriented cleanup; functional paths are retained.
- `portable`: also removes detected absolute paths.
- `maximum`: portable cleanup plus emails, URLs, UUIDs, and license-like values.

Path removal can break external references. Keep the original file and review every report.

## Repository layout

```text
houdini_privacy_cleaner.bat    Drag-and-drop launcher
houdini_privacy_config.txt     User-editable configuration
GUIDE.txt                      Detailed usage and limitations
Scripts/                       Cleaner and banner
Input/                         Files to process
Output/                        Generated files and reports
```
