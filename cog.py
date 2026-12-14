#!/usr/bin/env python3
"""
cog.py — Zero-dependency CHAINOFGENERATION/1.0 CLI (MIT License, Pixels NYC).

Protocol invariants:
  - aigenerated = true (universal constant)
  - provider_agnostic = true (no model names, vendors, or platforms)
  - tracked_variables = ["humanintheloop"] (true | false at action boundary)
  - human_identity_verification = false (no identity collection or verification)
  - llm_entity_separation = true (LLMs treated as separate entities)

Subcommands:
  init    Initialize a new CHAINOFGENERATION.json ledger
  append  Hash artifacts, anchor optional Git tree SHA, and append a chained entry
  verify  Verify ledger invariants, SHA-256 hash chain, and on-disk artifact hashes
  stamp   Request an OpenTimestamps (.ots) proof for the current head_hash
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import pathlib
import subprocess
import sys
import urllib.error
import urllib.request
from typing import Any

PROTOCOL = "CHAINOFGENERATION/1.0"
ZERO_HASH = "0" * 64
OTS_CALENDARS = (
    "https://a.pool.opentimestamps.org/digest",
    "https://b.pool.opentimestamps.org/digest",
)
FORBIDDEN_KEYS = {
    "model",
    "provider",
    "vendor",
    "platform",
    "author",
    "author_name",
    "author_email",
    "email",
    "identity",
    "user_id",
    "signature",
    "pubkey",
}


def canonical_json(obj: Any) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: pathlib.Path) -> tuple[str, int]:
    h = hashlib.sha256()
    total = 0
    with path.open("rb") as fh:
        while True:
            chunk = fh.read(65536)
            if not chunk:
                break
            h.update(chunk)
            total += len(chunk)
    return h.hexdigest(), total


def detect_git_tree_sha(root: pathlib.Path) -> str | None:
    try:
        res = subprocess.run(
            ["git", "--no-optional-locks", "-C", str(root), "rev-parse", "HEAD^{tree}"],
            capture_output=True,
            text=True,
            check=False,
        )
        if res.returncode == 0:
            sha = res.stdout.strip()
            if len(sha) in (40, 64) and all(c in "0123456789abcdef" for c in sha):
                return sha
    except FileNotFoundError:
        pass
    return None


def parse_bool(raw: str) -> bool:
    v = raw.strip().lower()
    if v in ("true", "1", "yes"):
        return True
    if v in ("false", "0", "no"):
        return False
    raise argparse.ArgumentTypeError(f"expected true or false, got {raw!r}")


def default_ledger(repository: str, license_id: str) -> dict[str, Any]:
    return {
        "protocol": PROTOCOL,
        "repository": repository,
        "license": license_id,
        "invariants": {
            "aigenerated": True,
            "provider_agnostic": True,
            "tracked_variables": ["humanintheloop"],
            "human_identity_verification": False,
            "llm_entity_separation": True,
        },
        "entries": [],
        "head_hash": ZERO_HASH,
    }


def render_markdown(ledger: dict[str, Any]) -> str:
    lines = [
        f"# CHAINOFGENERATION — `{ledger['repository']}`",
        "",
        f"**Protocol:** `{ledger['protocol']}` · **License:** `{ledger['license']}`  ",
        f"**Head SHA-256:** `{ledger['head_hash']}`",
        "",
        "## Protocol Invariants",
        "- `aigenerated = true` for all entries (universal constant)",
        "- **Provider-agnostic:** zero model names, vendors, or platforms recorded",
        "- **Single variable:** `humanintheloop = true | false` (action-boundary definition)",
        "- **Zero human identity verification:** no names, emails, keys, or personal data",
        "- **LLMs as separate entities** from the humans steering them regardless of `humanintheloop`",
        "",
        "## Ledger Entries",
        "",
        "| Seq | UTC Timestamp | `aigenerated` | `humanintheloop` | Git Tree | Artifacts | Entry SHA-256 |",
        "|---:|---|:---:|:---:|---|---:|---|",
    ]
    for e in ledger["entries"]:
        tree = f"`{e['git_tree_sha'][:10]}`" if e.get("git_tree_sha") else "`null`"
        lines.append(
            f"| {e['seq']} | `{e['timestamp_utc']}` | `{str(e['aigenerated']).lower()}` | "
            f"`{str(e['humanintheloop']).lower()}` | {tree} | {len(e['artifacts'])} | "
            f"`{e['entry_hash'][:16]}…` |"
        )
    lines.extend([
        "",
        "## Artifact Hashes (Latest Checkpoint)",
        "",
    ])
    if ledger["entries"]:
        latest = ledger["entries"][-1]
        lines.append(f"Note: _{latest['note']}_")
        lines.append("")
        lines.append("| Path | Bytes | SHA-256 |")
        lines.append("|---|---:|---|")
        for a in latest["artifacts"]:
            lines.append(f"| `{a['path']}` | {a['bytes']} | `{a['sha256']}` |")
    else:
        lines.append("_No entries recorded yet._")
    lines.extend([
        "",
        "## Verify Independently",
        "",
        "```bash",
        "python3 cog.py verify CHAINOFGENERATION.json",
        "```",
        "",
        "> **Non-UPL Notice:** Published as open technical provenance and legal research under the MIT License. Not formal legal advice (NY Judiciary Law § 478).",
        "",
    ])
    return "\n".join(lines)


def cmd_init(args: argparse.Namespace) -> int:
    ledger_path = pathlib.Path(args.ledger)
    if ledger_path.exists() and not args.force:
        print(f"error: {ledger_path} already exists (pass --force to overwrite)", file=sys.stderr)
        return 1
    ledger = default_ledger(args.repository, args.license)
    ledger_path.write_text(json.dumps(ledger, indent=2) + "\n", encoding="utf-8")
    if args.markdown:
        md_path = pathlib.Path(args.markdown)
        md_path.write_text(render_markdown(ledger), encoding="utf-8")
    print(f"initialized {ledger_path} (head={ledger['head_hash']})")
    return 0


def cmd_append(args: argparse.Namespace) -> int:
    ledger_path = pathlib.Path(args.ledger)
    if not ledger_path.exists():
        print(f"error: {ledger_path} does not exist (run `cog.py init` first)", file=sys.stderr)
        return 1
    root = pathlib.Path(args.root).resolve()
    ledger = json.loads(ledger_path.read_text(encoding="utf-8"))

    artifacts = []
    seen: set[str] = set()
    for raw in args.files:
        p = (root / raw).resolve() if not pathlib.Path(raw).is_absolute() else pathlib.Path(raw).resolve()
        if not p.is_file():
            print(f"error: artifact not found: {raw}", file=sys.stderr)
            return 1
        rel = p.relative_to(root).as_posix()
        if rel in seen:
            continue
        seen.add(rel)
        digest, size = sha256_file(p)
        artifacts.append({"path": rel, "sha256": digest, "bytes": size})
    artifacts.sort(key=lambda item: item["path"])
    if not artifacts:
        print("error: at least one artifact file is required", file=sys.stderr)
        return 1

    prev_hash = ledger["entries"][-1]["entry_hash"] if ledger["entries"] else ZERO_HASH
    seq = len(ledger["entries"]) + 1
    git_tree_sha = None if args.no_git else (args.git_tree_sha or detect_git_tree_sha(root))

    payload = {
        "seq": seq,
        "timestamp_utc": args.timestamp or dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "aigenerated": True,
        "humanintheloop": args.humanintheloop,
        "git_tree_sha": git_tree_sha,
        "note": args.note,
        "artifacts": artifacts,
        "prev_hash": prev_hash,
    }
    entry_hash = sha256_bytes(canonical_json(payload))
    entry = dict(payload, entry_hash=entry_hash)

    ledger["entries"].append(entry)
    ledger["head_hash"] = entry_hash
    ledger_path.write_text(json.dumps(ledger, indent=2) + "\n", encoding="utf-8")

    if args.markdown:
        pathlib.Path(args.markdown).write_text(render_markdown(ledger), encoding="utf-8")

    print(
        f"appended seq={seq} aigenerated=true humanintheloop={str(args.humanintheloop).lower()} "
        f"artifacts={len(artifacts)} entry_hash={entry_hash}"
    )
    return 0


def verify_ledger(ledger: dict[str, Any], root: pathlib.Path | None = None) -> list[str]:
    errors: list[str] = []
    if ledger.get("protocol") != PROTOCOL:
        errors.append(f"invalid protocol: {ledger.get('protocol')!r}")

    inv = ledger.get("invariants")
    expected_inv = {
        "aigenerated": True,
        "provider_agnostic": True,
        "tracked_variables": ["humanintheloop"],
        "human_identity_verification": False,
        "llm_entity_separation": True,
    }
    if inv != expected_inv:
        errors.append(f"invariants mismatch: got {inv!r}")

    entries = ledger.get("entries")
    if not isinstance(entries, list):
        return errors + ["entries must be a list"]

    prev = ZERO_HASH
    latest_by_path: dict[str, tuple[str, int]] = {}
    for idx, entry in enumerate(entries, start=1):
        bad_keys = FORBIDDEN_KEYS.intersection(entry.keys())
        if bad_keys:
            errors.append(f"entry {idx} contains forbidden provider/identity keys: {sorted(bad_keys)}")
        if entry.get("seq") != idx:
            errors.append(f"entry {idx} has wrong seq={entry.get('seq')!r}")
        if entry.get("aigenerated") is not True:
            errors.append(f"entry {idx} violates aigenerated=true")
        if not isinstance(entry.get("humanintheloop"), bool):
            errors.append(f"entry {idx} humanintheloop must be boolean")
        if entry.get("prev_hash") != prev:
            errors.append(f"entry {idx} prev_hash mismatch")

        payload = {k: v for k, v in entry.items() if k != "entry_hash"}
        expected_hash = sha256_bytes(canonical_json(payload))
        if entry.get("entry_hash") != expected_hash:
            errors.append(f"entry {idx} entry_hash mismatch: expected {expected_hash}, got {entry.get('entry_hash')}")
        prev = entry.get("entry_hash", "")

        for art in entry.get("artifacts", []):
            latest_by_path[art["path"]] = (art["sha256"], art["bytes"])

    expected_head = entries[-1]["entry_hash"] if entries else ZERO_HASH
    if ledger.get("head_hash") != expected_head:
        errors.append(f"head_hash mismatch: expected {expected_head}, got {ledger.get('head_hash')}")

    if root is not None:
        for rel, (expected_sha, expected_bytes) in sorted(latest_by_path.items()):
            p = root / rel
            if not p.is_file():
                errors.append(f"missing artifact on disk: {rel}")
                continue
            actual_sha, actual_bytes = sha256_file(p)
            if actual_sha != expected_sha or actual_bytes != expected_bytes:
                errors.append(f"artifact mismatch for {rel}: disk={actual_sha} ({actual_bytes}B) != ledger={expected_sha} ({expected_bytes}B)")

    return errors


def cmd_verify(args: argparse.Namespace) -> int:
    ledger_path = pathlib.Path(args.ledger)
    if not ledger_path.exists():
        print(f"error: {ledger_path} not found", file=sys.stderr)
        return 1
    ledger = json.loads(ledger_path.read_text(encoding="utf-8"))
    root = None if args.ledger_only else pathlib.Path(args.root or ledger_path.parent).resolve()
    errors = verify_ledger(ledger, root=root)
    if errors:
        for err in errors:
            print(f"FAIL: {err}", file=sys.stderr)
        return 1
    print(
        f"OK: {ledger['protocol']} ({ledger['repository']}) — "
        f"{len(ledger['entries'])} entries verified, head={ledger['head_hash']}"
    )
    return 0


def cmd_stamp(args: argparse.Namespace) -> int:
    ledger_path = pathlib.Path(args.ledger)
    if not ledger_path.exists():
        print(f"error: {ledger_path} not found", file=sys.stderr)
        return 1
    ledger = json.loads(ledger_path.read_text(encoding="utf-8"))
    digest_hex = ledger.get("head_hash", "")
    if len(digest_hex) != 64:
        print("error: invalid head_hash", file=sys.stderr)
        return 1
    digest = bytes.fromhex(digest_hex)
    out_path = pathlib.Path(args.output or f"{ledger_path}.ots")

    for url in OTS_CALENDARS:
        req = urllib.request.Request(
            url,
            data=digest,
            headers={
                "Content-Type": "application/x-www-form-urlencoded",
                "Accept": "application/vnd.opentimestamps.v1",
                "User-Agent": "pixels-nyc-cog/1.0",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                commitment = resp.read()
                if commitment:
                    # Standard OpenTimestamps v1 header + SHA256 op (0x08) + 32-byte digest + calendar commitment
                    ots_header = b"\x00OpenTimestamps\x00\x00Proof\x00\xbf\x89\xe2\xe8\x84\xe8\x92\x94\x01\x08"
                    out_path.write_bytes(ots_header + digest + commitment)
                    print(f"stamped head={digest_hex} via {url} -> {out_path}")
                    return 0
        except urllib.error.URLError as exc:
            print(f"warn: {url} failed ({exc})", file=sys.stderr)
    print("error: all OpenTimestamps calendars failed", file=sys.stderr)
    return 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="CHAINOFGENERATION/1.0 cryptographic provenance CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_init = sub.add_parser("init", help="Initialize CHAINOFGENERATION.json")
    p_init.add_argument("--repository", required=True, help="Repository slug (e.g. pixels-nyc/themes)")
    p_init.add_argument("--license", default="MIT", help="SPDX license identifier")
    p_init.add_argument("--ledger", default="CHAINOFGENERATION.json", help="Output ledger JSON path")
    p_init.add_argument("--markdown", default="CHAINOFGENERATION.md", help="Output ledger Markdown path")
    p_init.add_argument("--force", action="store_true", help="Overwrite existing ledger")
    p_init.set_defaults(func=cmd_init)

    p_app = sub.add_parser("append", help="Append a hash-chained checkpoint entry")
    p_app.add_argument("--humanintheloop", type=parse_bool, required=True, help="true or false (action boundary)")
    p_app.add_argument("--note", default="Recorded generation checkpoint", help="Short entry note")
    p_app.add_argument("--ledger", default="CHAINOFGENERATION.json", help="Ledger JSON path")
    p_app.add_argument("--markdown", default="CHAINOFGENERATION.md", help="Markdown summary output path")
    p_app.add_argument("--root", default=".", help="Project root for relative artifact paths")
    p_app.add_argument("--git-tree-sha", default=None, help="Explicit Git tree SHA override")
    p_app.add_argument("--no-git", action="store_true", help="Do not query git for HEAD^{tree}")
    p_app.add_argument("--timestamp", default=None, help="Explicit UTC ISO-8601 timestamp")
    p_app.add_argument("files", nargs="+", help="Artifact file paths to hash and record")
    p_app.set_defaults(func=cmd_append)

    p_ver = sub.add_parser("verify", help="Verify ledger invariants, hash chain, and on-disk files")
    p_ver.add_argument("ledger", nargs="?", default="CHAINOFGENERATION.json", help="Ledger JSON path")
    p_ver.add_argument("--root", default=None, help="Project root (defaults to ledger directory)")
    p_ver.add_argument("--ledger-only", action="store_true", help="Verify chain & invariants without reading disk files")
    p_ver.set_defaults(func=cmd_verify)

    p_ots = sub.add_parser("stamp", help="Create an OpenTimestamps (.ots) proof for head_hash")
    p_ots.add_argument("ledger", nargs="?", default="CHAINOFGENERATION.json", help="Ledger JSON path")
    p_ots.add_argument("--output", default=None, help="Output .ots path (defaults to <ledger>.ots)")
    p_ots.set_defaults(func=cmd_stamp)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
