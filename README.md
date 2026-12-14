# `pixels-nyc/chainofgeneration`

**Provider-agnostic cryptographic provenance ledgers for AI-generated code (`CHAINOFGENERATION/1.0`, MIT License).**

Part of the **Pixels NYC** public-interest non-profit mission: open-sourcing high-quality MIT code templates, open legal research, and public-interest IP defense tools to protect developers from predatory copyright and property claims.

## Protocol Invariants

| Invariant | Value |
|---|---|
| `aigenerated` | **`true`** (universal constant across every entry) |
| Provider / Model / Vendor | **Never recorded** (100% provider-agnostic) |
| Tracked Variable | **`humanintheloop = true \| false`** only (action-boundary definition) |
| Human Identity Verification | **None** (no names, emails, keys, or personal data) |
| Entity Separation | **LLMs are treated as separate entities** from the humans steering them regardless of `humanintheloop` |
| Proof of Existence | **SHA-256 hash chain** + **Git tree anchoring** + optional **OpenTimestamps (`.ots`)** |

## Quickstart (Zero Dependencies — Python 3 stdlib only)

```bash
# 1. Initialize a ledger in any repository
python3 cog.py init --repository my-org/my-repo --license MIT

# 2. Record a checkpoint (human prompted/reviewed/approved -> true; autonomous -> false)
python3 cog.py append --humanintheloop true --note "Initial release" README.md src/main.py

# 3. Verify invariants, SHA-256 hash chain, and on-disk files
python3 cog.py verify CHAINOFGENERATION.json

# 4. Optional: anchor head_hash to Bitcoin via OpenTimestamps
python3 cog.py stamp CHAINOFGENERATION.json
```

## Files

- [`SPEC.md`](SPEC.md) — Formal `CHAINOFGENERATION/1.0` specification
- [`schema.json`](schema.json) — Machine-checkable JSON Schema (Draft 2020-12)
- [`cog.py`](cog.py) — Zero-dependency Python 3 CLI (`init`, `append`, `verify`, `stamp`)
- [`CHAINOFGENERATION.json`](CHAINOFGENERATION.json) — This repository's own self-verified ledger
- [`CHAINOFGENERATION.md`](CHAINOFGENERATION.md) — Human-readable ledger table
- [`LICENSE`](LICENSE) — MIT License

> **Non-UPL Notice:** Pixels NYC publishes open legal research, compliance templates, and cryptographic provenance standards for educational and public-interest purposes. Nothing in this repository constitutes legal advice or creates an attorney–client relationship (NY Judiciary Law § 478).
