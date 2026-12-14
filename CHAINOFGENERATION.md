# CHAINOFGENERATION — `pixels-nyc/chainofgeneration`

**Protocol:** `CHAINOFGENERATION/1.0` · **License:** `MIT`  
**Head SHA-256:** `f58a60a157ddb7ca697578e92c038ca642b9f406879b1e7276e4f0880cfd491e`

## Protocol Invariants
- `aigenerated = true` for all entries (universal constant)
- **Provider-agnostic:** zero model names, vendors, or platforms recorded
- **Single variable:** `humanintheloop = true | false` (action-boundary definition)
- **Zero human identity verification:** no names, emails, keys, or personal data
- **LLMs as separate entities** from the humans steering them regardless of `humanintheloop`

## Ledger Entries

| Seq | UTC Timestamp | `aigenerated` | `humanintheloop` | Git Tree | Artifacts | Entry SHA-256 |
|---:|---|:---:|:---:|---|---:|---|
| 1 | `2026-12-14T23:45:53Z` | `true` | `true` | `null` | 5 | `f58a60a157ddb7ca…` |

## Artifact Hashes (Latest Checkpoint)

Note: _Initial CHAINOFGENERATION/1.0 spec, JSON schema, and zero-dependency CLI_

| Path | Bytes | SHA-256 |
|---|---:|---|
| `LICENSE` | 1067 | `e99b0ab9c9419238e384f435ee8258a2f52f2c19f62e30b121be6ff2a44ea44b` |
| `README.md` | 2357 | `89ea0f9bf175834e14a281d5e082938e558ca8abea2c631a7450ff1c08a69ce8` |
| `SPEC.md` | 5350 | `3f0a54c17f2549833d55cee669a55a1e6ac3b158824a00371d2918dc1b1fefa1` |
| `cog.py` | 16110 | `a3cca4ddc1cafed06a71ad5680a3a14ca132c41fa3385b936bcedbe66fa506da` |
| `schema.json` | 3289 | `fb1931cb893a95d7dcc8ea89741d7885129bbe303fbaeceef4734a1e90780bd3` |

## Verify Independently

```bash
python3 cog.py verify CHAINOFGENERATION.json
```

> **Non-UPL Notice:** Published as open technical provenance and legal research under the MIT License. Not formal legal advice (NY Judiciary Law § 478).
