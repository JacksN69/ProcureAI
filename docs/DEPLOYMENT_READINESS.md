# Local demonstration and deployment readiness

| Environment | Evidence | Remaining check |
|---|---|---|
| Windows local application | Python 3.14 clean install, pip dependency check, local server, actual Edge screenshot and interactive Streamlit tests | Ready for a local portfolio walkthrough with the validated snapshot |
| Clean checkout | Synthetic ingestion and dashboard tests run separately from the published-data assertions. The latter report explicit skips when inputs are absent. | A checkout needs the published input or a validated snapshot for the real demonstration |
| Linux container | Built the final image on Docker Desktop. Both runs reached Docker healthy and HTTP health returned ok. Edge verified the mounted-data overview, local analyst and simulation, and the empty-data setup screen. Runtime UID was 10001. | Ready for local Docker use |
| Hosted CI | Workflow equivalents ran locally on Windows and Ubuntu. A clean checkout reports portable tests separately from missing-data skips. | Both hosted jobs passed for initial commit 7d8a1c8. See the linked run in release verification. |
| Optional external analyst | The default mode works offline. Provider failure and invalid responses are exercised through mocks. | Live provider connectivity remains unverified |

To repeat the container checks, use the build and mount commands in the README. Visit the overview, check the 1,598-order population, then request `http://127.0.0.1:8501/_stcore/health`. Launch once without the mount to check the setup screen. [Verification evidence and publication procedure](RELEASE_VERIFICATION.md)
