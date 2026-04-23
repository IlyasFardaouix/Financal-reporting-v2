"""
Fixtures pytest partagées entre tous les modules de test.
Configure sys.path pour que les imports du projet fonctionnent.
"""
import sys
from pathlib import Path

# Ajouter la racine du projet au PYTHONPATH
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import pytest
import pandas as pd
import sqlite3
import tempfile


@pytest.fixture
def sample_data_reel() -> pd.DataFrame:
    """DataFrame factice représentant des données réelles de ventes."""
    return pd.DataFrame({
        "partner":  ["PartnerA", "PartnerA", "PartnerB", "PartnerC"],
        "brand":    ["BrandX", "BrandX", "BrandY", "BrandZ"],
        "channel":  ["Direct", "Indirect", "Direct", "Direct"],
        "machine":  ["M1", "M2", "M1", "M3"],
        "month":    [1, 2, 1, 3],
        "year":     [2023, 2023, 2023, 2023],
        "amount":   [10000.0, 20000.0, 15000.0, 8000.0],
    })


@pytest.fixture
def sample_budget() -> pd.DataFrame:
    """DataFrame factice représentant un budget."""
    return pd.DataFrame({
        "partner": ["PartnerA", "PartnerB"],
        "channel": ["Direct", "Indirect"],
        "month":   [1, 2],
        "amount":  [12000.0, 18000.0],
    })


@pytest.fixture
def sample_wide_bilan() -> pd.DataFrame:
    """DataFrame factice en format large (balance sheet) avant melt."""
    return pd.DataFrame({
        "account_code": ["101", "201"],
        "level_1":      ["Actif", "Passif"],
        "2023-01-01":   [100000.0, 50000.0],
        "2023-02-01":   [110000.0, 55000.0],
        "2023-03-01":   [105000.0, 52000.0],
    })


@pytest.fixture
def sample_aging() -> pd.DataFrame:
    """DataFrame factice pour l'aging clients."""
    return pd.DataFrame({
        "client_name": ["Client A", "Client B", "Client C"],
        "0_30":  [5000.0, 2000.0, 0.0],
        "31_60": [1000.0, 3000.0, 500.0],
        "61_90": [0.0, 0.0, 1500.0],
        "90+":   [0.0, 0.0, 2000.0],
    })


@pytest.fixture
def tmp_db():
    """Base SQLite temporaire pour les tests de chargement."""
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = Path(f.name)
    yield db_path
    if db_path.exists():
        db_path.unlink()
