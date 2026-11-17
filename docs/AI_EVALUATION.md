# Analyst evaluation

The Responses client was exercised through a mocked HTTP transport. Live provider access, latency and billing remain unverified.

## Question and evidence tests

The 24 evaluation questions in [ai_questions.json](../tests/fixtures/ai_questions.json) specify intent, a required evidence phrase and a prohibited claim. Each question passed routing and answer-content checks. They cover English/German counts, approval, bottlenecks, compliance, known and unknown order IDs, shared payments, missing invoice references, unsupported financial and causal conclusions, ambiguous requests and attempts to override instructions or run SQL. [Analyst tests](../tests/test_phase4.py)

| Real CLI question | Observed answer checked |
|---|---|
| What is the median approval time? | 68.02 median calendar hours on 1,598 eligible orders, with 752 above 72 hours |
| What are the main bottlenecks? | Receipt to payment ranked first by P90, with median 99.42 and P90 215.60 hours across 1,634 pairs |
| Why was purchase_order:1037 flagged? | 608.25 hours between event:18758 and event:19835, with two flags sharing that exact pair |
| Are there duplicate payments? | 315 orders flagged for repeated activity; 427 distinct executions in flag evidence. Settlement identity remains unknown |
| How many invoice relationships are unresolved? | 2,028 source relationship rows, 1,014 absent target IDs and 582 affected source POs |

Additional real-data assertions reconcile the projected population, variant count, approval distribution, all eight rule counts, 15,068 evaluations, 1,381 order flags and 1,022 distinct affected orders. Order timelines verify that orders 350 and 351 share five execution IDs linked to payment:207. A bound relationship lookup identifies the absent target on raw.object_object:10015. Independent SQL reconciliation and source-fingerprint checks from earlier phases also ran in the regression suite.

## Provider and failure tests

A synthetic evidence packet exercises the OpenAI 3.51.0 Responses request and response envelope offline. The test inspects the request body for the intended aggregate fields, normalization, absence of tools and absence of credential material. Tests cover a missing key, timeout, malformed text, extra fields, invented IDs and numerical claims. Every invalid result falls back to local rendering. The provider can select only an approved interpretation and cannot edit any fact, denominator or unit. One successful mock is evidence of SDK compatibility only.

Local reports use reproducible structured evidence and verify the DuckDB file hash before and after retrieval. The full suite also checks the source SQLite hash. These tests cover the documented grammar and fixture snapshot. They do not establish understanding of every paraphrase, production policy or external provider availability.
