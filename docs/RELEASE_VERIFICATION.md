# Release Verification

This document records reproducible verification commands, dataset integrity fingerprints, and historical CI/Docker verification results.

## Dataset Integrity

The baseline dataset is the simulated SAP OCEL 2.0 purchase-to-pay log published by Gyunam Park and Leah Tacke, genannt Unterberg (RWTH Aachen University) under CC BY 4.0 ([Zenodo record 8412920](https://zenodo.org/records/8412920)).

| File | Checksum |
|---|---|
| `data/raw/ocel2-p2p.sqlite` (MD5, Zenodo) | `1a4238260019939239488b0b4befb515` |
| `data/raw/ocel2-p2p.sqlite` (SHA-256) | `0017c34aeecdcb7712004d4364b11b372f2cc1a9cf2639ffe295f95a0df1ee74` |
| `data/processed/procureai.duckdb` (SHA-256, baseline build) | `42c80709d84ab88b541434090181d98aade13336287b7b54ab1ff2670e21d8e8` |

Note: Re-running `ingest` updates the `ingested_utc` timestamp inside DuckDB, so a freshly generated DuckDB file will have a different file hash while preserving identical source row digests and analytical metrics.

## Reproducible Verification Commands

Run these commands from the repository root with the project virtual environment activated (or via `.\.venv\Scripts\python` on Windows):

```powershell
python -m pip check
python -m compileall -q src app scripts tests
python -m pytest -m "not real_data" -q
python -m pytest -m real_data -q -rs
```

When `data/raw/ocel2-p2p.sqlite` and `data/processed/procureai.duckdb` are available locally, run the complete suite:

```powershell
python -m pytest -q
```

In a clean checkout without local dataset files, the portable selection passes on synthetic fixtures and the `real_data` tests report explicit skips.

### Expected Baseline Analytical Values

| Check | Expected baseline output |
|---|---|
| Directly represented purchase orders | `1,598` (`8,404` unique source events, `9,230` associations, `40` variants) |
| Median approval elapsed time | `68.02` calendar hours (`P90 = 187.53 h`, `752` orders strictly above `72 h`) |
| Compliance screening evaluations | `15,068` total (`1,381` PO-grain flags across `1,022` distinct orders; `2,028` unresolved invoice-link flags targeting `1,014` missing IDs) |
| Expedited approvals simulation (`48 h` cap) | `1,031` unique approval events moved (`1,031` orders); simulated median `48.00 h`, median PO span unchanged at `364.12 h` |
| Accelerated payments simulation (`24 h` target) | `935` unique payment executions moved (`1,584` orders); simulated median receipt-to-payment `24.00 h` (`494` pairs remain above `24 h`); median PO span falls from `364.12 h` to `296.28 h` |

## Historical Release Verification (Commit `7d8a1c8`)

The following verification results were recorded against the initial published release (`7d8a1c808e29d7587f23306c1658431a73e659e3`, published 17 November 2026 at [JacksN69/ProcureAI](https://github.com/JacksN69/ProcureAI)):

- **Hosted GitHub Actions**: Passed on both `windows-latest` and `ubuntu-latest` with Python 3.14 ([workflow run 44164370211](https://github.com/JacksN69/ProcureAI/actions/runs/44164370211)). CI executes `pip check`, `compileall`, portable tests (`not real_data`), and explicit real-data skip checks with read-only repository permissions (`contents: read`).
- **Windows (Python 3.14.3)**: Clean install passed `pip check`, bytecode compilation, 50 portable tests, and 8 real-data tests (58 passed, 0 failed, 0 skipped). Fresh Zenodo download matched the published MD5/SHA-256 fingerprints and reproduced all CLI reports and Streamlit health checks (`/_stcore/health` returned `ok`).
- **Ubuntu 24.04 (Python 3.14.10, container check)**: Clean install passed 50 portable tests with 8 explicit skips without data, and 58 passed (0 failed, 0 skipped) in `48.01 s` with both baseline inputs mounted read-only.
- **Docker image (`linux/amd64`)**: Built cleanly from `python:3.14-slim` without build caches or egg-info artifacts. Verified running as non-root UID `10001`, Docker `healthy` status, loopback `/_stcore/health` returning `ok`, read-only database mount (`/data/procureai.duckdb`, `RW=false`) displaying the baseline KPIs and simulation counts, and empty-data startup displaying the setup instructions.

## Known Verification Boundaries

- **Optional OpenAI Responses API adapter**: Verified offline via mocked HTTP transport (`httpx2.MockTransport`) checking request payloads, `store=false`, credential isolation, and fallback handling on invalid output or timeouts. Live calls to `api.openai.com` are not part of automated verification.
- **Transitive dependency resolution**: Direct dependencies are pinned in `pyproject.toml`; `requirements-windows.lock` records a historical Windows environment snapshot. CI resolves transitive dependencies on each runner platform.
