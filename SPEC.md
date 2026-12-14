# `CHAINOFGENERATION/1.0` Specification

**Status:** Stable Draft (`1.0`) · **License:** MIT · **Steward:** Pixels NYC (Public-Interest Open-Source Mission)

## 1. Purpose

`CHAINOFGENERATION` is a minimal, provider-agnostic cryptographic provenance ledger for AI-generated code and creative artifacts. It establishes a tamper-evident, publicly verifiable SHA-256 hash chain proving **when** an artifact existed and **whether a human was in the loop**, without collecting personal identity or vendor telemetry.

Pixels NYC maintains this specification as part of its **Open Legal Research, Compliance Templates & Public-Interest IP Defense** initiative—protecting developers and the public from predatory copyright and property claims while aligning with evolving tech and IP proceedings.

> **Non-UPL Notice:** Pixels NYC publishes open legal research, technical standards, and MIT compliance templates for educational and public-interest purposes. Nothing in this specification constitutes legal advice or creates an attorney–client relationship (see NY Judiciary Law § 478).

---

## 2. Protocol Invariants (Mandatory)

Every conformant `CHAINOFGENERATION/1.0` ledger **MUST** enforce all five invariants:

1. **`aigenerated = true` (Universal Constant):** Every entry carries `"aigenerated": true`. No entry may set `aigenerated` to `false`.
2. **Provider-Agnostic:** Ledgers **MUST NOT** record LLM model names, weights, API vendors, cloud platforms, or proprietary provider identifiers.
3. **Single Variable (`humanintheloop`):** The ledger tracks **one variable only**: `humanintheloop` (`true` or `false`), defined strictly at the **action boundary**:
   - `true` — A human prompted, reviewed, edited, or approved the artifact before commit.
   - `false` — An autonomous agent/LLM generated and committed the artifact without human intervention.
4. **Zero Human Identity Verification:** The ledger **MUST NOT** record, hash, store, or require human names, emails, keys, signatures, biometrics, or identity proofs.
5. **LLMs as Separate Entities:** Large language models and autonomous systems are treated as **separate entities** from the humans steering them, regardless of whether `humanintheloop` is `true` or `false`.

---

## 3. Canonical Data Model (`CHAINOFGENERATION.json`)

See [`schema.json`](schema.json) for the machine-checkable JSON Schema (Draft 2020-12).

### Top-Level Object

```json
{
  "protocol": "CHAINOFGENERATION/1.0",
  "repository": "pixels-nyc/example",
  "license": "MIT",
  "invariants": {
    "aigenerated": true,
    "provider_agnostic": true,
    "tracked_variables": ["humanintheloop"],
    "human_identity_verification": false,
    "llm_entity_separation": true
  },
  "entries": [ ... ],
  "head_hash": "<64-char lowercase hex sha256>"
}
```

### Entry Object

```json
{
  "seq": 1,
  "timestamp_utc": "2026-12-14T23:00:00Z",
  "aigenerated": true,
  "humanintheloop": true,
  "git_tree_sha": "<40-char git tree sha or null>",
  "note": "Concise description of the recorded generation checkpoint",
  "artifacts": [
    {
      "path": "path/to/file",
      "sha256": "<64-char lowercase hex sha256>",
      "bytes": 1234
    }
  ],
  "prev_hash": "0000000000000000000000000000000000000000000000000000000000000000",
  "entry_hash": "<64-char lowercase hex sha256>"
}
```

---

## 4. Hash Chain & Anchoring Rules

### 4.1 Canonical Entry Hash (`entry_hash`)
For each entry `e`:
1. Sort `artifacts` lexicographically by `path`.
2. Construct the canonical payload object containing all fields of `e` **except** `entry_hash`.
3. Serialize using deterministic compact UTF-8 JSON with sorted keys and no extraneous whitespace:
   `json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)`
4. Compute `entry_hash = sha256(canonical_bytes).hexdigest()` (lowercase 64-character hex).

### 4.2 Chain Linkage
- For `seq == 1`, `prev_hash` **MUST** equal `"0" * 64` (64 ASCII zeroes).
- For `seq > 1`, `prev_hash` **MUST** equal `entries[seq - 2].entry_hash`.
- Top-level `head_hash` **MUST** equal the `entry_hash` of the final entry (or `"0" * 64` when `entries` is empty).

### 4.3 Proof of Existence (Git Tree + Optional OpenTimestamps)
- **Git Tree Anchoring:** `git_tree_sha` records the Git tree object hash (`git write-tree` or `HEAD^{tree}`) when available, anchoring the ledger entry to an immutable Git commit history.
- **OpenTimestamps (`.ots`):** Optional third-party Bitcoin-anchored timestamp proof generated over the raw 32-byte `head_hash` digest (`CHAINOFGENERATION.json.ots`). Independent verification requires no trust in Pixels NYC or any single Git host.

---

## 5. Verification Algorithm

A verifier confirms a ledger is valid if and only if:
1. `protocol == "CHAINOFGENERATION/1.0"` and all 5 `invariants` match the mandatory values.
2. Every entry has `aigenerated === true`, `typeof humanintheloop === "boolean"`, and contains no forbidden identity/provider fields.
3. For every entry `i`, `seq == i + 1`, `prev_hash` matches the prior `entry_hash` (or 64 zeroes for `i == 0`), and recomputed `entry_hash` matches the recorded `entry_hash`.
4. Top-level `head_hash` matches the final `entry_hash`.
5. (When verifying against a working tree) every listed artifact's on-disk SHA-256 and byte length match its entry (for the latest entry referencing that path).
