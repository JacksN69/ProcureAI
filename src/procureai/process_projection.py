"""Direct purchase-order projection over a read-only, reconciled snapshot."""
from .validation import validate

ORDER = ["case_id", "timestamp", "event_id"]


def project(db, *, allow_unlinked=False):
    quality = validate(db)
    if quality["status"] == "error":
        raise ValueError("Snapshot failed validation")
    cases = db.execute(
        "SELECT ocel_id FROM objects WHERE ocel_type = 'purchase_order' ORDER BY 1"
    ).fetchnumpy()["ocel_id"]
    if not len(cases):
        raise ValueError("No purchase_order objects in this snapshot")
    links = db.execute(
        """SELECT r.ocel_object_id AS case_id, r.ocel_event_id AS event_id,
            e.ocel_type AS activity, e.event_time AS timestamp, e.ocel_time AS source_timestamp,
            e.lifecycle, e.resource, r.ocel_qualifier AS qualifier, e.source_table,
            e.source_rowid AS event_rowid, r.source_rowid AS link_rowid, o.source_rowid AS object_rowid
        FROM objects o
        JOIN event_object_relations r ON r.ocel_object_id = o.ocel_id
        JOIN events e ON r.ocel_event_id = e.ocel_id
        WHERE o.ocel_type = 'purchase_order'
        ORDER BY case_id, timestamp, event_id"""
    ).df()
    expected = db.execute(
        """SELECT count(*) FROM event_object_relations WHERE ocel_object_id IN (
            SELECT ocel_id FROM objects WHERE ocel_type = 'purchase_order'
        )"""
    ).fetchone()[0]
    if len(links) != expected or links.duplicated(["case_id", "event_id"]).any():
        raise ValueError("Ambiguous or unreconciled event-to-order associations")
    missing_cases = set(cases) - set(links.case_id)
    if missing_cases and not allow_unlinked:
        raise ValueError(f"{len(missing_cases)} registered orders have no direct events")
    return links, quality


def perspectives(db):
    return db.execute(
        """SELECT o.ocel_type AS object_type, count(DISTINCT o.ocel_id) AS registered,
            count(DISTINCT r.ocel_object_id) AS directly_linked,
            count(DISTINCT r.ocel_event_id) AS unique_events,
            count(r.ocel_event_id) AS associations,
            string_agg(DISTINCT e.ocel_type, ' / ' ORDER BY e.ocel_type) AS activities
        FROM objects o
        LEFT JOIN event_object_relations r ON o.ocel_id = r.ocel_object_id
        LEFT JOIN events e ON e.ocel_id = r.ocel_event_id
        GROUP BY 1 ORDER BY 1"""
    ).df()
