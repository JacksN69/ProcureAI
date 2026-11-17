# Release verification

Published on 17 November 2026 at [JacksN69/ProcureAI](https://github.com/JacksN69/ProcureAI). The initial commit 7d8a1c808e29d7587f23306c1658431a73e659e3 passed both hosted Windows and Ubuntu jobs. [Successful workflow run](https://github.com/JacksN69/ProcureAI/actions/runs/44164370211)

The following records describe the verification and publication preparation before that initial push.

## Verification results

### Runtime verification

Initially, Docker client 29.9.3 selected the correct desktop-linux context, but its Linux engine pipe was absent and Desktop status was unavailable. WSL 2.6.3 had a registered, stopped docker-desktop distribution using WSL2. The WSL and compute services were running. A bounded Desktop start restored the Linux daemon. No reset, WSL reinstallation, system-setting change or reboot was needed.

The first image built successfully. Filesystem inspection found setuptools build output, a source egg-info directory and copied Python caches. The Dockerfile now builds from a temporary mount, and .dockerignore explicitly excludes those cache and metadata directories. Rebuilding with `docker build -t procureai:verification .` succeeded. The final local linux/amd64 image ID was `sha256:e288ae48a7e8d3daac0ce6bcfc82370c93f9a72bfe054d465c8c7bdad984bf9f`.

| Runtime check | Observed result |
|---|---|
| Image contents and identity | The application directory contained only app/streamlit_app.py and .streamlit/config.toml. The package was installed in site-packages. The analyst home contained standard shell defaults. Both containers ran as UID 10001. |
| Read-only input | Docker inspect confirmed the single database file at /data/procureai.duckdb had RW=false. No reports mount or API key was supplied. Edge displayed 1,598 orders, median approval 68.02 h and 752 above threshold. |
| Analysis | Local deterministic mode answered the approval question with 68.02 h. Selecting expedited approvals showed 1,031 unique events moved. |
| Without data | Edge displayed the missing-input warning and ingestion command. The median KPI was absent. |
| Health and logs | Both containers reached Docker healthy and returned ok at /_stcore/health on loopback. The container logs had no recognized credential patterns. Each verification container was removed by its own ID. |

### CI and data integrity

The workflow parsed as YAML. Each command runs as its own step and propagates failure. The matrix selects Python 3.14 on windows-latest and ubuntu-latest. Direct package versions are pinned in pyproject.toml. Transitive dependencies resolve on the runner. Checkout v4 and setup-python v5 are major-version action tags, not immutable commit pins. Permissions are contents:read. No user secrets, deployment step or failure suppression are configured.

Windows began with 58 passing tests. The final project run, `.\.venv\Scripts\python -m pytest -q`, passed 58 with zero failures and skips. A clean Windows installation passed pip check and compilation, then 50 portable tests. All eight real-data tests explicitly skipped when the files were absent. A fresh Zenodo download matched the original source fingerprint. Ingestion, validation, discovery, KPIs, compliance and simulation generated the expected local reports. Coverage included 1,598 orders and 15,068 compliance evaluations.

The eight real-data tests passed on the freshly ingested Windows database. The new checkout launched Streamlit and its HTTP health endpoint returned ok. Zenodo metadata confirmed CC BY 4.0 and the published SQLite MD5.

On Ubuntu 24.04 in a disposable local container, Python 3.14.10 installed the same extras, passed pip check and compiled the source. Without data, 50 portable tests passed and the eight real-data tests skipped. An initial read-only mount renamed the source to raw.sqlite, causing the audit filename assertion to fail. Preserving the published filename fixed the verification setup. The full Ubuntu rerun with both inputs mounted read-only passed **58 tests in 48.01 seconds**, zero failures or skips. No application code, workflow or test assertions changed.

| Original input | SHA-256 before and after |
|---|---|
| SQLite | `0017c34aeecdcb7712004d4364b11b372f2cc1a9cf2639ffe295f95a0df1ee74` |
| DuckDB | `42c80709d84ab88b541434090181d98aade13336287b7b54ab1ff2670e21d8e8` |

### Git state

The working tree began with 71 publication candidates, an empty Git index, no commits on the unborn `master` branch and no remote. The release report adds one file. An authenticated, account-scoped GitHub lookup found no matching ProcureAI repository. There is no remote revision, configured visibility or hosted workflow run for this candidate. The GitHub connector was authenticated; the local GitHub CLI was unavailable. HTTPS push credentials are a separate local concern.

Suggested repository name: **ProcureAI**. Description: “Explore simulated SAP purchasing events with object-centric process mining, traceable compliance checks and what-if analysis.” Topics: `process-mining`, `ocel`, `procure-to-pay`, `duckdb`, `streamlit`, `python`. Suggested first commit: **Add ProcureAI purchasing process analysis and dashboard**.

The following command prints the exact file list for review, one path per line. The same index and ignore rules were used for the publication scan. Inspect it again if the working tree changes.

```powershell
git ls-files --cached --others --exclude-standard
```

Raw data, the validated database, generated reports, caches, environments, credentials and personal working notes are excluded. The published screenshot and the synthetic question fixtures are included. The dataset is downloaded separately with attribution to its creators. [Dataset and setup](../README.md)

All 30 relative Markdown targets resolved within the 72-file candidate. The 1440 × 1000 overview PNG decoded successfully and was the largest file at 103,994 bytes. Scanning the candidate found no matching credential patterns, personal home paths, email addresses or development prompt transcripts.

### File inventory

| Directory | Files in the candidate |
|---|---|
| . | `.dockerignore`, `.env.example`, `.gitignore`, `Dockerfile`, `README.md`, `pyproject.toml`, `requirements-windows.lock` |
| .github/workflows | `ci.yml` |
| .streamlit | `config.toml` |
| app | `streamlit_app.py` |
| docs | `AI_ARCHITECTURE.md`, `AI_EVALUATION.md`, `AI_LIMITATIONS.md`, `ARCHITECTURE.md`, `COMPLIANCE_FINDINGS.md`, `COMPLIANCE_RULES.md`, `DASHBOARD_ARCHITECTURE.md`, `DATA_AUDIT.md`, `DECISIONS.md`, `DEMO_GUIDE.md`, `DEPLOYMENT_READINESS.md`, `FINAL_AUDIT.md`, `PHASE1_USAGE.md`, `PHASE2_USAGE.md`, `PHASE3_USAGE.md`, `PHASE4_USAGE.md`, `PHASE5_USAGE.md`, `PHASE6_USAGE.md`, `PM4PY_COMPATIBILITY.md`, `PORTFOLIO_DE.md`, `PROCESS_FINDINGS.md`, `RELEASE_VERIFICATION.md` |
| docs/images | `overview.png` |
| scripts | `capture_dashboard.py`, `inspect_ocel.py` |
| src/procureai | `__init__.py`, `__main__.py`, `ai_analyst.py`, `ai_evidence.py`, `ai_provider.py`, `ai_questions.py`, `ai_tools.py`, `bottlenecks.py`, `compatibility.py`, `compliance_engine.py`, `compliance_reporting.py`, `compliance_rules.py`, `compliance_rules.toml`, `ingestion.py`, `process_comparison.py`, `process_discovery.py`, `process_kpis.py`, `process_projection.py`, `process_reports.py`, `process_visualization.py`, `reporting.py`, `scenario_config.py`, `simulation.py`, `simulation_reporting.py`, `storage.py`, `validation.py` |
| src/procureai/dashboard | `__init__.py`, `data.py`, `ui.py` |
| tests | `test_phase0_audit.py`, `test_phase1.py`, `test_phase2.py`, `test_phase3.py`, `test_phase4.py`, `test_phase5.py`, `test_phase6.py` |
| tests/fixtures | `ai_questions.json` |

## Hosted verification after publication approval

Choose the destination owner and visibility. In GitHub, create an empty repository named ProcureAI with that visibility. Leave README, license and ignore-file initialization off to preserve the reviewed initial tree. From the project root, use the chosen owner in the following commands.

```powershell
$owner = Read-Host 'GitHub repository owner'
git add --dry-run .
git add .
git diff --cached --name-only
git diff --cached --check
git commit -m "Add ProcureAI purchasing process analysis and dashboard"
git branch -M main
git remote add origin "https://github.com/$owner/ProcureAI.git"
git push -u origin main
git rev-parse HEAD
git ls-remote origin refs/heads/main
```

Review the staged paths and resolve any reported issues before committing. Compare the last two commit IDs. Open **Actions → Verify ProcureAI** on GitHub and select the push run for that exact SHA. Inspect both operating-system jobs and their pytest summaries. In a checkout without data, the eight published-baseline tests should appear as skips. Record the run URL, SHA and job conclusions before marking hosted CI verified.
