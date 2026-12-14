"""Shared pytest fixtures for ProcureAI tests."""
import sqlite3

import pytest


@pytest.fixture
def small(tmp_path):
    """Build a minimal synthetic OCEL 2.0 SQLite database for portable tests."""
    source = tmp_path / "fixture.sqlite"
    with sqlite3.connect(source) as db:
        db.executescript(
            """
            create table event(ocel_id TEXT, ocel_type TEXT);
            create table object(ocel_id TEXT, ocel_type TEXT);
            create table event_map_type(ocel_type TEXT, ocel_type_map TEXT);
            create table object_map_type(ocel_type TEXT, ocel_type_map TEXT);
            create table event_object(ocel_event_id TEXT, ocel_object_id TEXT, ocel_qualifier TEXT);
            create table object_object(ocel_source_id TEXT, ocel_target_id TEXT, ocel_qualifier TEXT);
            create table event_Create(ocel_id TEXT, ocel_time TIMESTAMP);
            create table object_PO(ocel_id TEXT, ocel_time TIMESTAMP, vendor TEXT, ocel_changed_field TEXT);
            insert into event values ('e01', 'Create');
            insert into object values ('001', 'PO');
            insert into event_map_type values ('Create', 'Create');
            insert into object_map_type values ('PO', 'PO');
            insert into event_Create values ('e01', '2024-01-02T01:00:00+01:00');
            insert into object_PO values
                ('001', '1970-01-01T00:00:00Z', 'A', NULL),
                ('001', '2024-01-02T00:00:00Z', '', 'vendor');
            insert into event_object values ('e01', '001', 'buyer');
            insert into object_object values ('001', 'missing', 'references');
            """
        )
    return source
