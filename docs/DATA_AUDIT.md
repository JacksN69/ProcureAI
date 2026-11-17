# Source data audit

## Source and scope

The project copy is `data/raw/ocel2-p2p.sqlite`. The file header reads `SQLite format 3`. All counts below describe this simulation, not a live SAP system. The two registry tables identify events and objects. The two mapping tables connect business labels to physical detail tables. [Dataset record, version 1.0](https://zenodo.org/records/8412920)

## Feasibility by business question

The downloaded file's MD5 matches Zenodo's SQLite entry, `1a4238260019939239488b0b4befb515`. The publisher describes a three-way match and several simulated exceptions. The file labels the activity `Perform Two-Way Match`. Use that stored label for counts. Treat repeated payment executions and skipped milestones as candidate exceptions until business rules distinguish duplicates, partial payments and incomplete coverage. [Publisher description and checksums](https://zenodo.org/records/8412920)

| Question | Perspective and calculation | Interpretation |
|---|---|---|
| How long until a PO is approved? | For each directly linked PO, subtract creation time from approval time. Each of 1,598 POs has exactly one of each. Rounded to minutes, the observed range is 1 to 36,495. | Calendar elapsed time. It includes any waiting and does not measure staff effort. |
| How often is requisition approval delegated? | Count 122 distinct delegation events. For a rate define the cohort first. Only 729 of 927 requisitions have a directly linked creation event. | Delegation and approval are distinct labels. An absent approval does not establish rejection. |
| How quickly are goods received? | Per PO, measure creation to first or last directly linked receipt creation and report the chosen endpoint. Count distinct event IDs for workload, distinct receipt IDs for documents. | 4,042 receipt creation events link to 1,941 goods receipts. Repetition alone cannot establish rework. |
| What happens between invoice receipt, match and payment? | Project directly onto invoice receipt ID. Measure first receipt to first subsequent payment with eligible, ambiguous and unmatched denominators. Use distinct events for match frequency. | Multiple receipts, matches or payments can touch one invoice. A match event records execution, with no explicit pass/fail outcome. |
| Where does elapsed time accumulate? | Compare distributions of paired milestones by object type. Report ties, missing endpoints and sample size. | Candidates for investigation. Work duration, queue length, cause and staffing capacity require additional evidence. |
| Can spend, late payments or savings be reported? | Material has quantity and net price. Invoice and payment have amount fields, some stored as text with sparse changes. | Currency, due dates, payment terms, operating costs and a counterfactual baseline are absent. Monetary totals, overdue rates and realised savings are unsupported without additional definitions and data. |

Quotation is a direct perspective for RFQ creation and PO creation/approval. Goods receipt connects receipt, invoice, match and payment activities. Payment IDs support execution frequency. Material IDs provide partial upstream traces. A requisition-to-payment trace requires explicit traversal through related objects and an allocation rule. A global case ID cannot be inferred from this graph.

**Flattening example.** The 1,166 payment events produce 1,992 PO-event links and 2,437 goods-receipt-event links. Summing those traces would overcount executions. Conversely, PO-only traces omit invoice creation and matching, which have no direct PO links. Sorting events from several related invoices together can imply a sequence between unrelated items. Keep original IDs, qualifier and direction. Record simultaneous timestamps separately from established order.

**Integrity exception.** Of 20,402 object edges, 18,374 have both endpoints registered. Each of the two invoice-target qualifiers below has 1,014 additional edges to missing targets. They refer to the same 1,014 distinct IDs. The resolved-edge table below omits these by construction. Preserve the raw edges and report excluded counts before graph traversal. All 489 objects lacking direct event links are materials. Omitting them changes the material denominator.

**Attribute history.** Object rows can hold an initial snapshot (observed examples use the Unix epoch) or a sparse update named by `ocel_changed_field`. For example, payment change rows include a blank changed amount while other columns are NULL. Treat blank, NULL and numeric zero separately. An epoch snapshot is unsuitable as a business creation time. Validate effective values before segmenting by vendor or summing amounts.

**Compliance and simulation.** PO approval ordering can be tested against an explicitly proposed rule. Release statuses and role labels are available, but the log lacks named actors, a policy version, approval limits and evidence of individual segregation of duties. A faster-approval scenario would be a model result under stated assumptions. It could not establish attainable savings or a real-company improvement.

**PM4Py.** Import reconciliation identifies 489 material objects and 3,645 object links missing from the importer output. DuckDB retains the source rows. [Reconciliation by record type](PM4PY_COMPATIBILITY.md)

## Reproducible profile

Run `python -X utf8 scripts/inspect_ocel.py data/raw/ocel2-p2p.sqlite` from the project root. The reader opens SQLite in immutable read-only mode.

File `ocel2-p2p.sqlite` (13,746,176 bytes). SHA-256 `0017c34aeecdcb7712004d4364b11b372f2cc1a9cf2639ffe295f95a0df1ee74`.

SQLite integrity check returned `ok`.

| Registry or relation | Rows | Extra rows at ID or qualified edge grain |
|---|---|---|
| event | 14671 | 0 |
| object | 9543 | 0 |
| event_object | 35927 | 0 |
| object_object | 20402 | 0 |

- event_object.ocel_event_id → event.ocel_id has 0 unresolved endpoints.
- event_object.ocel_object_id → object.ocel_id has 0 unresolved endpoints.
- object_object.ocel_source_id → object.ocel_id has 0 unresolved endpoints.
- object_object.ocel_target_id → object.ocel_id has 2028 unresolved endpoints.

| Type | Registered | Detail rows | Detail IDs | Unmatched rows | IDs lacking detail |
|---|---|---|---|---|---|
| Approve Purchase Order | 1598 | 1598 | 1598 | 0 | 0 |
| Approve Purchase Requisition | 607 | 607 | 607 | 0 | 0 |
| Create Goods Receipt | 4042 | 4042 | 4042 | 0 | 0 |
| Create Invoice Receipt | 1941 | 1941 | 1941 | 0 | 0 |
| Create Purchase Order | 1598 | 1598 | 1598 | 0 | 0 |
| Create Purchase Requisition | 729 | 729 | 729 | 0 | 0 |
| Create Request for Quotation | 927 | 927 | 927 | 0 | 0 |
| Delegate Purchase Requisition Approval | 122 | 122 | 122 | 0 | 0 |
| Execute Payment | 1166 | 1166 | 1166 | 0 | 0 |
| Perform Two-Way Match | 1941 | 1941 | 1941 | 0 | 0 |
| goods receipt | 1941 | 11966 | 1941 | 0 | 0 |
| invoice receipt | 927 | 8691 | 927 | 0 | 0 |
| material | 2296 | 2296 | 2296 | 0 | 0 |
| payment | 927 | 3259 | 927 | 0 | 0 |
| purchase_order | 1598 | 9588 | 1598 | 0 | 0 |
| purchase_requisition | 927 | 2583 | 927 | 0 | 0 |
| quotation | 927 | 4635 | 927 | 0 | 0 |

Parsed 14,671 event timestamps. Range 2022-04-01T09:26:00+00:00 through 2024-10-31T20:28:00+00:00.

| Lifecycle | Resource | Events |
|---|---|---|
| complete | Finance/Account Department | 5048 |
| complete | Manufacturing Department | 851 |
| complete | Procurement Department | 2525 |
| complete | Procurement Order Manager | 1598 |
| complete | Procurement Requisition Manager | 607 |
| complete | Warehouse Department | 4042 |

### Direct event coverage by perspective

| Activity | Object type | Qualifier | Edges | Events | Objects |
|---|---|---|---|---|---|
| Approve Purchase Order | purchase_order | purchase_order | 1598 | 1598 | 1598 |
| Approve Purchase Order | quotation | quotation | 1598 | 1598 | 927 |
| Approve Purchase Requisition | material | material | 1499 | 607 | 1499 |
| Approve Purchase Requisition | purchase_requisition | purchase_requisition | 607 | 607 | 607 |
| Create Goods Receipt | goods receipt | goods receipt | 4042 | 4042 | 1941 |
| Create Goods Receipt | purchase_order | purchase_order | 4042 | 4042 | 1598 |
| Create Invoice Receipt | goods receipt | goods receipt | 1941 | 1941 | 1941 |
| Create Invoice Receipt | invoice receipt | invoice receipt | 1941 | 1941 | 927 |
| Create Purchase Order | purchase_order | purchase_order | 1598 | 1598 | 1598 |
| Create Purchase Order | quotation | quotation | 1598 | 1598 | 927 |
| Create Purchase Requisition | material | material | 1807 | 729 | 1807 |
| Create Purchase Requisition | purchase_requisition | purchase_requisition | 729 | 729 | 729 |
| Create Request for Quotation | purchase_requisition | purchase_requisition | 927 | 927 | 927 |
| Create Request for Quotation | quotation | quotation | 927 | 927 | 927 |
| Delegate Purchase Requisition Approval | material | material | 308 | 122 | 308 |
| Delegate Purchase Requisition Approval | purchase_requisition | purchase_requisition | 122 | 122 | 122 |
| Execute Payment | goods receipt | goods receipt | 2437 | 1166 | 1941 |
| Execute Payment | invoice receipt | invoice receipt | 1166 | 1166 | 927 |
| Execute Payment | payment | payment | 1166 | 1166 | 927 |
| Execute Payment | purchase_order | purchase_order | 1992 | 1166 | 1598 |
| Perform Two-Way Match | goods receipt | goods receipt | 1941 | 1941 | 1941 |
| Perform Two-Way Match | invoice receipt | invoice receipt | 1941 | 1941 | 927 |

| From | To | Qualifier | Edges |
|---|---|---|---|
| goods receipt | invoice receipt | Invoice Receipt of Goods Receipt | 927 |
| goods receipt | material | Materials of Goods Receipt | 700 |
| goods receipt | payment | goods_receipt_pm | 1941 |
| goods receipt | purchase_order | Good Receipts of Purchase Order | 1941 |
| invoice receipt | payment | invoice_receipt_pm | 927 |
| purchase_order | invoice receipt | Invoice Receipts of Purchase Order | 927 |
| purchase_order | material | Materials of Purchase Order | 2296 |
| purchase_order | payment | order_pm | 1598 |
| purchase_requisition | material | assigned_materials of PR | 2296 |
| purchase_requisition | quotation | Quotation of PR | 927 |
| quotation | material | Materials of Quotation | 2296 |
| quotation | purchase_order | Purchase Order of Quotation | 1598 |

- event IDs without direct event-object links: 0.
- object IDs without direct event-object links: 489.

### Physical schema and missingness

Counts in parentheses give SQL NULLs and blank non-null values, respectively. Object detail rows include attribute changes.

| Table | Columns with declared types and missing counts |
|---|---|
| event | ocel_id TEXT (0, 0); ocel_type TEXT (0, 0) |
| event_ApprovePurchaseOrder | ocel_id TEXT (0, 0); ocel_time TIMESTAMP (0, 0); lifecycle TEXT (0, 0); resource TEXT (0, 0) |
| event_ApprovePurchaseRequisition | ocel_id TEXT (0, 0); ocel_time TIMESTAMP (0, 0); lifecycle TEXT (0, 0); resource TEXT (0, 0) |
| event_CreateGoodsReceipt | ocel_id TEXT (0, 0); ocel_time TIMESTAMP (0, 0); lifecycle TEXT (0, 0); resource TEXT (0, 0) |
| event_CreateInvoiceReceipt | ocel_id TEXT (0, 0); ocel_time TIMESTAMP (0, 0); lifecycle TEXT (0, 0); resource TEXT (0, 0) |
| event_CreatePurchaseOrder | ocel_id TEXT (0, 0); ocel_time TIMESTAMP (0, 0); lifecycle TEXT (0, 0); resource TEXT (0, 0) |
| event_CreatePurchaseRequisition | ocel_id TEXT (0, 0); ocel_time TIMESTAMP (0, 0); lifecycle TEXT (0, 0); resource TEXT (0, 0) |
| event_CreateRequestforQuotation | ocel_id TEXT (0, 0); ocel_time TIMESTAMP (0, 0); lifecycle TEXT (0, 0); resource TEXT (0, 0) |
| event_DelegatePurchaseRequisitionApproval | ocel_id TEXT (0, 0); ocel_time TIMESTAMP (0, 0); lifecycle TEXT (0, 0); resource TEXT (0, 0) |
| event_ExecutePayment | ocel_id TEXT (0, 0); ocel_time TIMESTAMP (0, 0); lifecycle TEXT (0, 0); resource TEXT (0, 0) |
| event_PerformTwoWayMatch | ocel_id TEXT (0, 0); ocel_time TIMESTAMP (0, 0); lifecycle TEXT (0, 0); resource TEXT (0, 0) |
| event_map_type | ocel_type TEXT (0, 0); ocel_type_map TEXT (0, 0) |
| event_object | ocel_event_id TEXT (0, 0); ocel_object_id TEXT (0, 0); ocel_qualifier TEXT (0, 0) |
| object | ocel_id TEXT (0, 0); ocel_type TEXT (0, 0) |
| object_goodsreceipt | ocel_id TEXT (0, 0); ocel_time TIMESTAMP (0, 0); InvoiceReceiptMSEGWEAHR TEXT (8084, 1941); MovementTypeMSEGBWART TEXT (5983, 4042); new_value TEXT (10025, 1941); PostingDateMKPFBLDAT TEXT (5983, 4042); ocel_changed_field TEXT (1941, 0) |
| object_invoicereceipt | ocel_id TEXT (0, 0); ocel_time TIMESTAMP (0, 0); CreditAmountBSEGWRBTR TEXT (5823, 1941); DebitAmountBSEGDMBTR TEXT (5823, 1941); PaymentBlockRSEGZLSPR TEXT (3882, 4809); new_value TEXT (7764, 927); ocel_changed_field TEXT (927, 0) |
| object_map_type | ocel_type TEXT (0, 0); ocel_type_map TEXT (0, 0) |
| object_material | ocel_id TEXT (0, 0); ocel_time TIMESTAMP (0, 0); NetPriceEKPONETPR REAL (0, 0); QuantityEKPOMENGE REAL (0, 0); DeliveryDateEKPOBEDAT TIMESTAMP (0, 0); PlantEKPOWERKS TEXT (0, 0); MaterialEKPOMATNR TEXT (0, 0); StorageLocationEKPOLGORT TEXT (0, 0); ocel_changed_field TEXT (2296, 0) |
| object_object | ocel_source_id TEXT (0, 0); ocel_target_id TEXT (0, 0); ocel_qualifier TEXT (0, 0) |
| object_payment | ocel_id TEXT (0, 0); ocel_time TIMESTAMP (0, 0); PaymentMethodZLSCH TEXT (1166, 1166); AmountDMBTR TEXT (1166, 1166); new_value TEXT (2332, 927); ocel_changed_field TEXT (927, 0) |
| object_purchase_order | ocel_id TEXT (0, 0); ocel_time TIMESTAMP (0, 0); PurchasingGroupEKKOEKGRP TEXT (6392, 1598); PurchasingOrganizationEKKOEKORG TEXT (6392, 1598); DocumentTypeEKKOBSART TEXT (6392, 1598); ReleaseStatusEKKOFRGZU TEXT (6392, 1598); VendorEKKOLIFNR TEXT (6392, 1598); new_value TEXT (7990, 1598); ocel_changed_field TEXT (1598, 0) |
| object_purchase_requisition | ocel_id TEXT (0, 0); ocel_time TIMESTAMP (0, 0); PurchasingGroupEBANEKGRP TEXT (1656, 0); ReleaseIndicatorEBANFRGZU TEXT (0, 1656); new_value TEXT (1656, 927); ocel_changed_field TEXT (927, 0) |
| object_quotation | ocel_id TEXT (0, 0); ocel_time TIMESTAMP (0, 0); PurchasingGroupEBANEKGRP TEXT (2781, 927); RFQTypeEBANBSART TEXT (2781, 927); PurchasingOrganizationEBANEKORG TEXT (2781, 927); VendorEBANLIFNR TEXT (2781, 927); new_value TEXT (3708, 927); ocel_changed_field TEXT (927, 0) |
