#!/usr/bin/env python3
"""Conservative privacy cleaner for Houdini files.

Edits are byte-preserving: matched ASCII/UTF-8 values are replaced with spaces
of the same byte length, keeping Houdini container offsets and file size stable.
The tool writes a new file by default and produces a verification report.
"""

from __future__ import annotations

import argparse
import hashlib
import os
import re
import shutil
import socket
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path


@dataclass
class Match:
    label: str
    count: int
    examples: list[str]


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def redact_regex(data: bytearray, label: str, pattern: bytes, limit: int = 8) -> Match:
    matches = list(re.finditer(pattern, data, flags=re.IGNORECASE))
    examples = []
    for match in matches[:limit]:
        value = match.group(0).decode("utf-8", errors="replace")
        examples.append(value[:180].replace("\r", " ").replace("\n", " "))
    for match in reversed(matches):
        data[match.start() : match.end()] = b" " * (match.end() - match.start())
    return Match(label, len(matches), examples)


def redact_exact(data: bytearray, label: str, text: str, limit: int = 8) -> Match:
    if not text:
        return Match(label, 0, [])
    needle = text.encode("ascii", errors="strict")
    positions = []
    start = 0
    while True:
        pos = data.find(needle, start)
        if pos < 0:
            break
        positions.append(pos)
        start = pos + len(needle)
    for pos in reversed(positions):
        data[pos : pos + len(needle)] = b" " * len(needle)
    return Match(label, len(positions), [text[:180]] if positions else [])


def unique(values: list[str | None]) -> list[str]:
    result: list[str] = []
    seen: set[str] = set()
    for value in values:
        if value and value not in seen:
            result.append(value)
            seen.add(value)
    return result


def clean_bytes(data: bytes, args: argparse.Namespace) -> tuple[bytes, list[Match]]:
    work = bytearray(data)
    report: list[Match] = []
    users = unique([args.user, os.environ.get("USERNAME"), os.environ.get("USER")])
    machines = unique([args.machine, os.environ.get("COMPUTERNAME"), socket.gethostname()])

    for user in users:
        for machine in machines:
            report.append(redact_exact(work, "author user@machine", f"{user}@{machine}"))
        report.append(redact_exact(work, "Windows user path", f"C:/Users/{user}"))
        report.append(redact_exact(work, "Windows user path", f"C:\\Users\\{user}"))
    for machine in machines:
        report.append(redact_exact(work, "machine name", machine))

    report.append(redact_regex(work, "HIP save timestamp", rb"(?i)(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun)\s+[A-Z][a-z]{2}\s+\d{1,2}\s+\d{2}:\d{2}:\d{2}\s+\d{4}"))
    report.append(redact_regex(work, "Houdini generated timestamp", rb"(?i)Created by Houdini[^\x00\r\n]{0,100}"))

    profile = args.profile.lower()
    remove_paths = args.remove_paths or profile in {"portable", "maximum"}
    if remove_paths:
        if args.confirm_paths:
            path_matches = list(re.finditer(rb"(?i)(?:[A-Z]:[\\/]|\\\\)[^\x00\r\n\"'<>|]{2,240}", data))
            if path_matches:
                print("Detected absolute paths:")
                for match in path_matches[:12]:
                    print("  " + match.group(0).decode("utf-8", errors="replace")[:240])
                answer = input("Remove these paths from the output? [y/N] ").strip().lower()
                if answer not in {"y", "yes"}:
                    remove_paths = False
                    print("Path removal declined; paths were preserved.")
        if remove_paths:
            report.append(redact_regex(work, "absolute path", rb"(?i)(?:[A-Z]:[\\/]|\\\\)[^\x00\r\n\"'<>|]{2,240}"))

    for root in args.path_root:
        report.append(redact_exact(work, "configured path/token", root))

    if profile == "maximum":
        report.append(redact_regex(work, "email address", rb"[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}"))
        report.append(redact_regex(work, "URL", rb"https?://[^\x00\r\n\"'<> ]+"))
        report.append(redact_regex(work, "UUID/GUID", rb"\{?[0-9a-f]{8}-[0-9a-f]{4}-[1-5][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}\}?"))
        report.append(redact_regex(work, "SideFX license block", rb"(?is)alias[ \t]+-u[ \t]+['\"]__sesi_license__['\"][ \t]+['\"]?\{[^}]{0,2000}\}['\"]?"))
        report.append(redact_regex(work, "license/serial-like value", rb"(?i)(?:license|licence|license_id|licence_id|serial|hostid|host_id|machineid|machine_id|softwareid|software_id|clientid|client_id|verification_id|fingerprint|lock)[ \t]*(?:[:=]|[ \t])[ \t]*['\"]?[A-Z0-9._@-]{6,}"))

    return bytes(work), report


def output_name(source: Path) -> str:
    return f"{source.stem}.privacy-cleaned{source.suffix}"


def unique_destination(path: Path) -> Path:
    if not path.exists():
        return path
    for index in range(2, 10000):
        candidate = path.with_name(f"{path.stem}_{index}{path.suffix}")
        if not candidate.exists():
            return candidate
    raise RuntimeError(f"Could not find a free output name for {path}")


def report_path(destination: Path) -> Path:
    return destination.with_name(destination.name + ".privacy-report.txt")


def write_report(path: Path, source: Path, destination: Path, original: bytes, cleaned: bytes, matches: list[Match], profile: str, path_mode: bool) -> None:
    lines = [
        "HOUDINI PRIVACY CLEANER REPORT",
        "===============================",
        f"Generated UTC: {datetime.now(timezone.utc).isoformat()}",
        f"Source: {source}",
        f"Output: {destination}",
        f"Profile: {profile}",
        f"Absolute-path mode: {path_mode}",
        f"Original size: {len(original)} bytes",
        f"Cleaned size: {len(cleaned)} bytes",
        f"Original SHA-256: {sha256(original)}",
        f"Cleaned SHA-256:  {sha256(cleaned)}",
        "",
        "REDACTIONS",
        "----------",
    ]
    total = 0
    for item in matches:
        if item.count:
            total += item.count
            lines.append(f"{item.label}: {item.count}")
            for example in item.examples:
                lines.append(f"  example: {example}")
    if not total:
        lines.append("No matching privacy tokens found.")
    lines.extend(["", "VERIFICATION", "------------"])
    verification_tokens = ["DESKTOP-", "C:/Users/", "C:\\Users\\", "license", "serial", "hostid", "machineid", "softwareid", "clientid"]
    for token in verification_tokens:
        count = cleaned.lower().count(token.lower().encode("ascii"))
        lines.append(f"{token}: {count} remaining byte matches")
    lines.extend(["", "Review the cleaned file in Houdini. Path removal can break external references."])
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def process(source: Path, args: argparse.Namespace) -> int:
    original = source.read_bytes()
    cleaned, matches = clean_bytes(original, args)
    path_mode = args.remove_paths or args.profile.lower() in {"portable", "maximum"}
    if not any(item.count for item in matches):
        if not args.quiet:
            print(f"{source}: no changes required")
        return 0
    if args.dry_run:
        if not args.quiet:
            print(f"\n{source}\nSize: {len(original):,} bytes")
            for item in matches:
                if item.count:
                    print(f"  {item.label}: {item.count}")
        return 0

    if args.in_place:
        backup = source.with_name(source.name + ".before-cleanup.bak")
        if backup.exists():
            raise RuntimeError(f"Refusing to overwrite existing backup: {backup}")
        shutil.copy2(source, backup)
        destination = source
    else:
        if args.output:
            destination = args.output
        elif args.output_dir:
            relative_parent = Path()
            if args.relative_root:
                try:
                    relative_parent = source.parent.relative_to(args.relative_root.resolve())
                except ValueError:
                    relative_parent = Path()
            destination = args.output_dir / relative_parent / output_name(source)
        else:
            destination = source.with_name(output_name(source))
        destination = unique_destination(destination.resolve())
        destination.parent.mkdir(parents=True, exist_ok=True)

    destination.write_bytes(cleaned)
    if args.normalize_times:
        epoch = 946684800
        os.utime(destination, (epoch, epoch))
    report = report_path(destination)
    write_report(report, source, destination, original, cleaned, matches, args.profile, path_mode)
    if args.manifest:
        args.manifest.parent.mkdir(parents=True, exist_ok=True)
        if not args.manifest.exists():
            args.manifest.write_text("source\toutput\toriginal_sha256\tcleaned_sha256\n", encoding="utf-8")
        with args.manifest.open("a", encoding="utf-8") as manifest:
            manifest.write(f"{source}\t{destination}\t{sha256(original)}\t{sha256(cleaned)}\n")
    if not args.quiet:
        print(f"Written: {destination}")
        print(f"Report:  {report}")
        print(f"SHA-256: {sha256(cleaned)}")
        if args.in_place:
            print(f"Backup:  {backup}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("-o", "--output", type=Path)
    parser.add_argument("--output-dir", type=Path)
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--relative-root", type=Path)
    parser.add_argument("--profile", choices=["safe", "portable", "maximum"], default="safe")
    parser.add_argument("--user")
    parser.add_argument("--machine")
    parser.add_argument("--path-root", action="append", default=[])
    parser.add_argument("--remove-paths", action="store_true")
    parser.add_argument("--confirm-paths", action="store_true")
    parser.add_argument("--normalize-times", action="store_true")
    parser.add_argument("--in-place", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args()
    source = args.source.resolve()
    if not source.is_file():
        parser.error(f"Source file does not exist: {source}")
    if args.in_place and (args.output or args.output_dir):
        parser.error("--in-place cannot be combined with --output or --output-dir")
    if args.output and args.output_dir:
        parser.error("--output and --output-dir cannot be combined")
    try:
        return process(source, args)
    except (OSError, RuntimeError, UnicodeError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
