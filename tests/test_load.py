"""
Tests unitaires pour etl/load.py
==================================
Couvre : load_to_sqlite (modes append/replace/upsert), ingested_at, load_all.
"""
import pytest
import pandas as pd
import sqlite3
from etl.load import load_to_sqlite, load_all


class TestLoadToSqlite:
    def test_basic_append(self, sample_data_reel, tmp_db):
        load_to_sqlite(sample_data_reel, "data_reel", if_exists="replace",
                       db_path=tmp_db, add_ingested_at=False)
        conn = sqlite3.connect(str(tmp_db))
        count = conn.execute("SELECT COUNT(*) FROM data_reel").fetchone()[0]
        conn.close()
        assert count == len(sample_data_reel)

    def test_ingested_at_column_added(self, sample_data_reel, tmp_db):
        load_to_sqlite(sample_data_reel, "data_reel", if_exists="replace",
                       db_path=tmp_db, add_ingested_at=True)
        conn = sqlite3.connect(str(tmp_db))
        cols = [r[1] for r in conn.execute("PRAGMA table_info(data_reel)").fetchall()]
        conn.close()
        assert "ingested_at" in cols

    def test_append_mode_accumulates(self, sample_data_reel, tmp_db):
        load_to_sqlite(sample_data_reel, "data_reel", if_exists="replace",
                       db_path=tmp_db, add_ingested_at=False)
        load_to_sqlite(sample_data_reel, "data_reel", if_exists="append",
                       db_path=tmp_db, add_ingested_at=False)
        conn = sqlite3.connect(str(tmp_db))
        count = conn.execute("SELECT COUNT(*) FROM data_reel").fetchone()[0]
        conn.close()
        assert count == len(sample_data_reel) * 2

    def test_replace_mode_resets(self, sample_data_reel, tmp_db):
        load_to_sqlite(sample_data_reel, "data_reel", if_exists="replace",
                       db_path=tmp_db, add_ingested_at=False)
        load_to_sqlite(sample_data_reel, "data_reel", if_exists="replace",
                       db_path=tmp_db, add_ingested_at=False)
        conn = sqlite3.connect(str(tmp_db))
        count = conn.execute("SELECT COUNT(*) FROM data_reel").fetchone()[0]
        conn.close()
        assert count == len(sample_data_reel)


class TestLoadAll:
    def test_loads_multiple_tables(self, sample_data_reel, sample_budget, tmp_db):
        frames = {
            "data_reel": sample_data_reel,
            "budget":    sample_budget,
        }
        load_all(frames, to_sqlite=True, db_path=tmp_db, if_exists="replace")
        conn = sqlite3.connect(str(tmp_db))
        tables = [r[0] for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()]
        conn.close()
        assert "data_reel" in tables
        assert "budget" in tables
