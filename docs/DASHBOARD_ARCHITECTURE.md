# Dashboard architecture

The entry point app/streamlit_app.py invokes dashboard.ui.main. A sidebar radio selects six views. The selected order and analyst answer belong to Streamlit session state. Drill-downs set a destination and case before the next render.

dashboard.data.source fingerprints the validated database and registry. snapshot opens a short-lived read-only connection, runs project and evaluate against the same snapshot, then closes the connection. measure supplies elapsed times, discover supplies variants and coverage counts the evaluations at their original grain. The presentation code reads these derived tables. Finding details are paginated in groups of 50.

Streamlit caches at most two analytical snapshots and eight scenario results per process. Each key includes both input paths and content hashes. The parameterised scenario uses adjusted_log and measure on derived timelines. No live database connection or personal question is shared through the cache. Hashing the file on a rerun incurs sequential I/O.

The explorer verifies the report's source fingerprint, ingestion timestamp, approval threshold and canonical SVG content before display. Otherwise it renders the DFG from the current projection. Simulation diagrams are generated with the process graph renderer using the displayed scenario values. The analyst calls the same restricted evidence tools as the CLI and stores only its rendered answer in the session.

Deployment assumes one trusted local dataset shared by users of the process. Before any multi-user release, review access control, retention, resource limits and the scope of any external provider.
