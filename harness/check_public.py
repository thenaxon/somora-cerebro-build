#!/usr/bin/env python3
"""Fail if an export contains private records, identifiers, or oversized files."""

import argparse
import ipaddress
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOTAL_LIMIT = 100_000_000
FILE_LIMIT = 50_000_000
PRIVATE_DIRS = {".agents", ".aws", ".codex", "tmp", "runs-v1", "failed-start", "aborted-agentic"}
PRIVATE_SUFFIXES = {".log", ".jsonl", ".ndjson", ".key", ".pem"}
IMAGE_SIGNATURES = {".png": b"\x89PNG\r\n\x1a\n", ".webp": b"RIFF"}
RULES = {
    "internal hostname": r"\b(?:[a-z0-9-]+[.])*blackcorner[.]at\b|\b[a-z0-9-]+[.]local\b(?=[:/])",
    "home path": r"(?:file://)?(?:/home/|/Users/|/root/|[A-Z]:[\\/]Users[\\/])[\w.@~/-]+",
    "email address": r"[\w.%+-]+(?:@|&#64;|&#x40;)[\w.-]+[.][a-z]{2,}\b",
    "UUID": r"\b[\da-f]{8}-(?:[\da-f]{4}-){3}[\da-f]{12}\b",
    "private identity field": (
        r"""["'](?:account|organization|organisation|org|conversation|thread|session|user)[_-]?(?:id|uuid|name)["']\s*[:=]\s*["'][^"'\n]+["']"""
    ),
    "credential": (
        r"\b(?:sk-(?:proj-)?[a-z0-9_-]{20,}|gh[pousr]_[a-z0-9]{20,}|github_pat_[a-z0-9_]{20,}|"
        r"hf_[a-z0-9]{20,}|(?:AKIA|ASIA)[A-Z0-9]{16}|Bearer[ \t]+[a-z0-9._~+/-]{16,})\b"
        r"|-----BEGIN [A-Z ]*PRIVATE KEY-----"
    ),
    "literal secret": (
        r"""\b(?:api[_-]?key|access[_-]?token|client[_-]?secret|password)["']?\s*[:=]\s*["'][a-z0-9_+./=-]{12,}["']"""
    ),
}
PATTERNS = {name: re.compile(pattern, re.I) for name, pattern in RULES.items()}
IPV4 = re.compile(r"(?<![\d.])(?:\d{1,3}[.]){3}\d{1,3}(?![\d.])")
PRIVATE_NETWORKS = tuple(
    ipaddress.IPv4Network((int.from_bytes(bytes(octets), "big"), prefix))
    for octets, prefix in (((10, 0, 0, 0), 8), ((172, 16, 0, 0), 12),
                           ((192, 168, 0, 0), 16), ((169, 254, 0, 0), 16))
)


def private_ips(content):
    for match in IPV4.finditer(content):
        try:
            ip = ipaddress.IPv4Address(match.group())
        except ipaddress.AddressValueError:
            continue
        if any(ip in net for net in PRIVATE_NETWORKS):
            yield match


def text_findings(content):
    for name, pattern in PATTERNS.items():
        for match in pattern.finditer(content):
            yield name, match
    for match in private_ips(content):
        yield "private IP", match


def check(root):
    if not root.is_dir():
        print(f"Public hygiene: FAIL (directory missing: {root})")
        return False
    findings = []
    count = total = 0
    for directory, dirs, names in os.walk(root):
        parent = Path(directory)
        for name in sorted(dirs + names):
            path = parent / name
            relative = path.relative_to(root)
            if name == ".git" and parent == root and path.is_dir() and not path.is_symlink():
                dirs.remove(name)
                continue
            if path.is_symlink():
                findings.append(f"{relative} — symlink")
                if name in dirs:
                    dirs.remove(name)
                continue
            if (name.lower() in PRIVATE_DIRS or name.startswith((".env", "BRIEF-"))
                    or path.suffix.lower() in PRIVATE_SUFFIXES):
                findings.append(f"{relative} — private artifact")
                if name in dirs:
                    dirs.remove(name)
                continue
            if path.is_dir():
                continue
            count += 1
            size = path.stat().st_size
            total += size
            if size > FILE_LIMIT:
                findings.append(f"{relative} — exceeds {FILE_LIMIT:,} bytes")
                continue
            signature = IMAGE_SIGNATURES.get(path.suffix.lower())
            if signature:
                with path.open("rb") as file:
                    header = file.read(12)
                if not header.startswith(signature) or (path.suffix == ".webp" and header[8:12] != b"WEBP"):
                    findings.append(f"{relative} — invalid image signature")
                continue
            try:
                content = path.read_text(encoding="utf-8")
            except UnicodeError:
                findings.append(f"{relative} — unexpected binary file")
                continue
            for label, match in text_findings(content):
                line = content.count("\n", 0, match.start()) + 1
                findings.append(f"{relative}:{line} — {label}")
    if total > TOTAL_LIMIT:
        findings.append(f"export exceeds {TOTAL_LIMIT:,} bytes")
    for finding in findings:
        print(finding)
    status = "FAIL" if findings else "PASS"
    print(f"Public hygiene: {status} ({count} files, {total:,} bytes, {len(findings)} findings)")
    return not findings


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", nargs="?", type=Path, default=ROOT)
    raise SystemExit(0 if check(parser.parse_args().root) else 1)
