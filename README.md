# Forensic Custody Witness Lab

**AI-assisted independent synthetic technical demonstration.** No real evidence, client data, credentials, professional opinion or license grant. The checks illustrate integrity controls for an evidence-transfer workflow, not legal admissibility.

A hash chain can show that a sequence is internally consistent, while still failing to prove that the sequence is the expected original record. This offline full-stack lab compares payload hashing and event-chain verification, semantic custody checks, and a signed witness checkpoint. Its forensic review queue makes the reason for HOLD visible rather than treating cryptography as a binary certificate.

## Run on your machine

Python 3.12 recommended. Installation may require dependency downloads; inference and the application run offline without external services.

```bash
python -m venv .venv
# Windows PowerShell .venv\Scripts\Activate.ps1
# Linux/macOS: source .venv/bin/activate
python -m pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:8017. Select a case, see the four gates, inconsistent events, custody timeline and fictional payload/checkpoint details. Filter by HOLD or CONSISTENT, page through results, export the current filter as CSV. No uploads, identities, data persistence, external API, or automated case decisions.

```bash
python custody.py
python -m unittest -v test_custody
node --check ui.js
```

## Architecture and trust model

```
synthetic package (payload + case events + checkpoint)
    --> SHA-256 payload comparison
    --> stable canonical demo JSON / per-event digest / sequence and prior link
    --> semantic custody continuity / timestamp order / case binding
    --> Ed25519 signed checkpoint / known witness public key
    --> independent gate results / HOLD queue / evidence review CSV
```

- Payload hash: compare the actual UTF-8 bytes against the hash declared in each event.
- Event hash chain: SHA-256 of sorted compact JSON excluding the digest itself; sequence and previous-digest linkage must connect to a fixed genesis. For real interoperable signatures, choose a standardized canonicalization and versioned schema; Python sorted JSON is solely a demo convention.
- Custody semantics: initial collection, matching predecessor custodian, valid transfer/examination, nondecreasing UTC timestamps and matching case identifier. This checks internal stated continuity; recorded timestamps and actor labels are not verified real identities.
- Witness: a separately trusted public key verifies an Ed25519 signature over case ID, count, final event digest and payload digest. Compare all checkpoint fields to the package; missing checkpoint is HOLD. The synthetic signing key is deliberately derived from a published fixed seed to make the benchmark reproducible. It is **NOT a secret, real witness, production signing key or evidence that the witness is organizationally independent**. The fixture simulates an uncompromised witness using an existing checkpoint; the demo cannot resist an adversary who can derive this test key.

The app evaluates immutable fixture copies and returns explanation codes and descriptive details; verification does not change a case. CONSISTENT means these implemented checks pass, not that the evidence is genuine. The witness gate also cannot detect replay of an earlier still-valid checkpoint for the same case unless a trusted external latest-version record or timestamp is independently available.

## Synthetic evaluation

Deterministic fixture seed 2715 shuffles 180 fictional cases with four initial events each. 60 clean controls and 15 each of eight deliberately constructed HOLD scenarios (120). No learned classifier or real-world error prevalence. The comparisons isolate what the gates test.

| Fictional scenario (15 each except clean) | Hash-only HOLD | + custody HOLD | + witness HOLD |
|---|---:|---:|---:|
| Payload inconsistency | 15 | 15 | 15 |
| Event inconsistency | 15 | 15 | 15 |
| Missing terminal event | 0 | 0 | 15 |
| Internally consistent alternative history | 0 | 0 | 15 |
| Checkpoint belongs to another case | 0 | 0 | 15 |
| Missing checkpoint | 0 | 0 | 15 |
| Signed timestamp contradiction | 0 | 15 | 15 |
| Signed custodian contradiction | 0 | 15 | 15 |
| Clean controls (60) | 0 | 0 | 0 |
| Total HOLD among 120 predefined nonclean cases | 30 | 60 | 120 |

The hash-only comparator holds 30/120 injected cases (25%); custody semantics raises that to 60/120 (50%); adding witness checks holds all 120/120, with zero of 60 clean controls held across all comparators. Because fixtures are explicitly shaped to these checks, this is **not an independent detection-rate estimate**. Missing checkpoints indicate insufficient verification rather than proved tampering. Signed contradictions demonstrate that an authentic signature alone does not establish truthful or policy-consistent content.

## API

- GET /api/cases?decision=HOLD&offset=0&limit=24 → paginated case metadata and gates.
- GET /api/cases/E-0001 → actual fictional payload, event records, witness and gate explanations.
- GET /api/benchmark → deterministic comparison results.
- GET /api/export?decision=HOLD → CSV verification summary.

Typed parameter validation (422) and unavailable case handling (404). Labels are available in the benchmark scenario aggregate, not the review queue.

## Production readiness gaps

Independent evidence intake and write-protected original storage, actual trusted acquisition and timestamps, independently held and rotated signing keys, external latest checkpoint publication/anti-rollback, verifier key governance, identity-backed authorization, formal custody policy, verified chronology and timezone handling, secure schemas and parsing limits for untrusted files, comprehensive audit logs, integrity/version checks for the evidence frame, and independent review. Never use the reproducible test seed in real workflows. A cryptographic check is not proof of admissibility, truth or responsible handling.

**Verification:** 18 automated unit/API/integration tests passed, including payload, chain, terminal deletion, alternative history, checkpoint binding, invalid and unknown-key signatures, signed semantic conflicts, no mutation, paginated filtering, invalid inputs and CSV. JavaScript syntax and static assets/API serving checked; independent interactive browser rendering not verified. Public source is visible for inspection, not an open-source/commercial reuse grant. Dependency licenses remain separate.
