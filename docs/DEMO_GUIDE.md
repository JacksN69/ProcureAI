# Five-Minute Purchasing Analysis Walkthrough

Start Streamlit with the validated DuckDB snapshot and default rule registry, then open the **Executive overview**. The full walkthrough runs in local mode without an API key (see [README](../README.md) and [Dashboard](DASHBOARD.md)).

| Time | Page | What to show |
|---|---|---|
| 0:00–0:30 | Executive overview | Introduce the business question: how long purchase-order approval takes and how to trace a slow order to source records. Note that the source is a simulated SAP OCEL 2.0 log where one order can have multiple receipts or payments. |
| 0:30–1:10 | Data quality & methodology | Show the `14,671` events and `9,543` registered objects, plus the `2,028` relationships pointing to `1,014` unregistered invoice IDs. Explain how missing references limit invoice-level conclusions and why DuckDB is authoritative over the partial PM4Py graph. |
| 1:10–1:50 | Process explorer | Switch the directly-follows graph from **Frequency** to **Elapsed time**. Filter by a variant to show its sequence and order count. Note that one shared payment execution can appear on multiple order timelines. |
| 1:50–2:25 | Executive overview | Highlight the observed median approval time of `68.02` calendar hours (`P90 = 187.53 h`) and `752` of `1,598` eligible orders exceeding the configurable `72`-hour comparison threshold. Clarify that a contractual SLA breach requires an applicable policy and working calendar. |
| 2:25–3:35 | Compliance & anomalies | Search for `purchase_order:1037`. Open an approval finding and jump to the order timeline: `event:18758` (creation) and `event:19835` (approval) are `608.25` hours apart, and both the fixed-threshold and P95 outlier rules share those witness events. |
| 3:35–4:30 | What-if simulation | Select **Expedited approvals** with the default `48`-hour cap. Show that the simulated median approval time drops to `48.00 h` (`1,031` unique events moved), while median overall order span remains `364.12 h` because downstream timestamps stay fixed. |
| 4:30–5:00 | Conclusion | Summarize the evidence chain from KPI back to exact event IDs and name one decision the log alone cannot support (for example, escalating a delayed approval requires approval authority, working calendars, and exception rules). |

Optional AI step: Open **AI process analyst** and ask `"Why was purchase_order:1037 flagged?"`, then compare the witness event IDs in the structured response with the order timeline.
