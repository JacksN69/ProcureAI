# Five-minute purchasing analysis walkthrough

Start Streamlit with the validated dataset and default rule registry. Open the executive overview. The entire walkthrough works in local mode. [Setup](../README.md)

| Time | Open | What to show |
|---|---|---|
| 0:00–0:30 | Executive overview | Ask how long approval takes and how to investigate a slow order. The source is a simulated SAP purchasing log. Each order can have several receipts or payments. |
| 0:30–1:10 | Data quality & methodology | Show the 14,671 events and 9,543 registered objects. There are 2,028 relationships pointing to 1,014 missing invoice IDs. Explain how that limits invoice-level conclusions. |
| 1:10–1:50 | Process explorer | Switch the directly-follows graph from frequency to elapsed time. Filter a variant and show its sequence and order count. One shared payment execution can appear on several order timelines. |
| 1:50–2:25 | Executive overview | The median approval interval is 68.02 calendar hours. Of 1,598 eligible orders, 752 exceeded the configurable 72-hour threshold. A contractual breach would require the applicable policy and calendar. |
| 2:25–3:35 | Compliance & anomalies | Search for **purchase_order:1037**. Open an approval finding and follow it to the order timeline. Creation **event:18758** and approval **event:19835** are 608.25 hours apart. The threshold and percentile findings share that evidence. |
| 3:35–4:30 | What-if simulation | Select **Expedited approvals** and leave the cap at 48 hours. The simulated median approval time becomes 48 hours. The median order span stays at 364.12 hours because this scenario holds the later timestamps fixed. |
| 4:30–5:00 | Conclusion | Trace the result back to its two events and name one decision the log alone cannot support. For example, deciding whether to escalate a delayed approval requires approval authority, working calendars and exception rules. |

For a question about AI, open **AI process analyst** and ask “Why was purchase_order:1037 flagged?” Compare the answer's event IDs with the timeline.
