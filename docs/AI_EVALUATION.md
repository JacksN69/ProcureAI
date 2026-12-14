# AI Analyst Evaluation

The analyst's routing grammar, local evidence rendering, and optional OpenAI Responses API adapter are tested with both synthetic fixtures and real-data assertions. The Responses API client is verified offline via a mocked HTTP transport (`httpx2.MockTransport`); live API latency, availability, and billing are not part of automated verification.

## Question Routing and Evidence Contracts

The 24 evaluation cases in [ai_questions.json](../tests/fixtures/ai_questions.json) specify a question, expected intent, required evidence phrase, and prohibited claim. They are exercised by [test_ai_analyst.py](../tests/test_ai_analyst.py) and cover:

- English and German process overview, approval duration, bottleneck, compliance, and shortlist queries.
- Valid and invalid `purchase_order` identifiers and unknown order lookups.
- Shared payment executions and duplicate-payment boundary questions.
- Unresolved invoice references and parameterized `raw.object_object:<rowid>` lookups.
- Unsupported financial-savings, overdue-payment, three-way-match, contractual-SLA, and root-cause questions.
- Ambiguous requests, prompt-override attempts, and SQL-injection strings.

### Verified Real-Data CLI Responses

| Question | Checked local output |
|---|---|
| `What is the median approval time?` | `68.02` median calendar hours across `1,598` eligible orders, with `752` strictly above `72` hours |
| `What are the main bottlenecks?` | `Create Goods Receipt` to `Execute Payment` ranked first by P90 (`99.42 h` median, `215.60 h` P90 across `1,634` pairs) |
| `Why was purchase_order:1037 flagged?` | `608.25` hours between `event:18758` and `event:19835`, with two flags sharing that milestone pair |
| `Are there duplicate payments?` | `315` orders flagged for repeated payment activity (`427` distinct executions in flag evidence); settlement identity remains unknown |
| `How many invoice relationships are unresolved?` | `2,028` source relationship rows, `1,014` distinct missing target IDs, and `582` affected source POs |

Additional real-data tests reconcile projected population counts (`1,598` orders, `8,404` unique events, `9,230` associations, `40` variants), all eight rule counts (`15,068` evaluations, `1,381` order flags, `1,022` affected orders), shared payment links between `purchase_order:350` and `purchase_order:351` (five shared executions linked to `payment:207`), parameterized lookup on `raw.object_object:10015`, and unchanged DuckDB file hashes before and after retrieval.

## Provider Wire-Contract and Fallback Tests

Offline provider tests verify that:

- Requests target `/v1/responses` with `store=false`, no `tools` field, no credential material in the body, and only allowlisted scalar aggregates alongside the normalized intent and two option strings.
- Missing API keys skip the SDK entirely without calling the client.
- Timeouts, non-JSON output, extra JSON keys, invented IDs, or unrecognized choice keys trigger local fallback without leaking credentials or untrusted model text.
- Non-finite fact values (such as `NaN`) are rejected by `Fact` validation.

These tests validate the documented grammar, local rendering contract, and SDK request/response envelope. They do not establish general open-domain NLU or live external provider availability.
