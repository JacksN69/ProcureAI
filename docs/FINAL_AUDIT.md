# Portfolio release audit

**Disposition:** Ready for a local demonstration and for source publication with the recorded verification limits. The analytical baseline is the simulated SAP OCEL SQLite file and its validated DuckDB snapshot.

## Repository and publication scope

At the start, Git reported zero commits, zero indexed files and an untracked working tree containing the application, documentation and tests. The review used the working files as its baseline. There was no prior committed tree against which to attribute changes.

| Material | Disposition and reason |
|---|---|
| Runtime analyst, provider adapter, question fixtures and evidence checks | Retained. These implement and test the user-facing analytical feature, including unsupported questions and attempts to override its constraints. |
| Architecture, methodology, rule provenance, usage and limitations | Retained. Updated stale plans, historical environment instructions and personal installation paths. Converted eleven links to ignored report files into local export paths and documented how to regenerate them. |
| AGENTS.md and the detailed build log, learning notes and phase plan | Preserved at their existing paths for local use. Excluded the four untracked files from the Git publication set. |
| Diagnostic stack dump | Removed the obsolete local file `reports/apptrace.txt`. It recorded an earlier socket timeout. |
| Generated reports, dataset, environments and caches | Remain local. The Git exclusions and Docker build-context allowlist keep them out of distribution. The README uses the authentic overview screenshot. |

The publication scan covered indexed and non-ignored untracked files, including dotfiles. It found no matching credential assignments, recognizable private keys or token formats, unnecessary email addresses, personal home paths or development prompt transcripts. The example environment has empty provider credentials. Fixtures use synthetic values. A pattern scan is limited to recognizable formats.

The publisher identifies Gyunam Park and Leah Tacke, genannt Unterberg as creators. The Zenodo record API returned `cc-by-4.0`. The README credits the source, links the license and explains attribution and change marking. Download the dataset separately. [Dataset](https://zenodo.org/records/8412920) · [License](https://creativecommons.org/licenses/by/4.0/)

## Verification on Windows, Python 3.14

| Check | Result |
|---|---|
| Starting full suite with local inputs | 58 passed, 0 failed, 0 skipped in 62.10 s |
| Final full suite with local inputs | 58 passed, 0 failed, 0 skipped in 52.16 s |
| Temporary publication copy without data, portable selection | 50 passed, 8 deselected |
| Same copy, real-data selection | 8 explicitly skipped for missing input, 50 deselected |
| Dependencies and modules | `pip check` reported no broken requirements. Python compiled the application, scripts and tests. A fresh temporary Windows environment installed the README extras, passed pip check and imported the dashboard, Streamlit and DuckDB. |
| Application | Streamlit AppTest covered all six pages, the analyst, missing inputs and both scenario calculations. A separate Edge session rendered the overview and chart. The health endpoint returned `ok`. Selecting expedited approvals displayed 1,031 changed events. |
| Documentation | All 28 relative Markdown targets resolved within the 71-file Git publication set. Reviewed the stored screenshot against the live overview. |

The validate, discover, kpis, compliance, ask and simulate commands ran against the existing snapshot. Exports went to a temporary directory. Validation retained the known warnings. Discovery returned 1,598 orders, 8,404 unique events, 9,230 associations and 40 variants. Eight rules returned 15,068 evaluations, including 1,381 order flags on 1,022 distinct orders. The median approval time remained 68.02 hours, with 752 eligible orders above 72 hours.

The default analyst traced 608.25 approval hours on purchase_order:1037 to event:18758 and event:19835. The approval cap moved 1,031 source events. The payment scenario moved 935 distinct executions affecting 1,584 orders. The timing assumptions describe hypothetical outcomes. Invoice completeness, due dates and settlement identity still limit interpretation.

| File | SHA-256 before and after verification |
|---|---|
| ocel2-p2p.sqlite | `0017c34aeecdcb7712004d4364b11b372f2cc1a9cf2639ffe295f95a0df1ee74` |
| procureai.duckdb | `42c80709d84ab88b541434090181d98aade13336287b7b54ab1ff2670e21d8e8` |

## Packaging and continuous integration

Docker client 29.9.3 selected the desktop-linux context. Its engine named pipe was absent. The Dockerfile statically specifies Python 3.14, a non-root user, port 8501 and a loopback health check. Build, mounted-data container startup and in-container health checks remain unverified.

The Actions YAML parsed locally. It requests read-only repository access, Python 3.14 on Windows and Ubuntu, dependency checks, compilation and separate portable and real-data test selections. It contains no deploy job. Hosted runner execution, Linux dependency resolution and live optional provider access remain unverified.

## Change inventory

- Root: README.md and .gitignore.
- Code: removed unused imports in src/procureai/process_kpis.py and tests/test_phase4.py. Updated provider help and visible scenario names in src/procureai/dashboard/ui.py. Scenario identifiers and calculation functions retain their existing behaviour.
- Technical documents: ARCHITECTURE, DECISIONS, AI_ARCHITECTURE, AI_EVALUATION, AI_LIMITATIONS, DATA_AUDIT, DASHBOARD_ARCHITECTURE, COMPLIANCE_RULES, COMPLIANCE_FINDINGS, PROCESS_FINDINGS, PM4PY_COMPATIBILITY, DEPLOYMENT_READINESS and the five CLI usage guides (PHASE1_USAGE through PHASE5_USAGE).
- Portfolio: revised PORTFOLIO_DE and added DEMO_GUIDE and FINAL_AUDIT. Appended verification and learning entries to the local working notes.

The [demonstration guide](DEMO_GUIDE.md) uses a real order from the simulation and the [German interview notes](PORTFOLIO_DE.md) explain the counting choices. The remaining environment checks are recorded in [deployment readiness](DEPLOYMENT_READINESS.md).
