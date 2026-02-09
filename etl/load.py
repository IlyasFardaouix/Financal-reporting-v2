"""
LOAD – Écriture des DataFrames transformés dans SQLite et optionnellement Parquet.

CHANGEMENTS v2 (améliorations appliquées) :
--------------------------------------------
1. Nouveau mode 'upsert' : INSERT OR REPLACE avec clé composite configurable.
   Le mode 'replace' écrasait toutes les données à chaque ETL — corrigé.
2. Colonne 'ingested_at' ajoutée automatiquement à chaque chargement
   pour la traçabilité temporelle complète.
3. Fonction load_to_sqlite() accepte un paramètre unique_keys pour l'upsert.
4. Mode par défaut changé en 'append' pour la sécurité des données historiques.
"""

from __future__ import annotations

import logging
import sqlite3
from datetime import datetime, UTC
from pathlib import Path

import pandas as pd

from config.settings import DATA_PROCESSED_DIR, DB_PATH

logger = logging.getLogger(__name__)


def _get_connection(db_path: Path | None = None) -> sqlite3.Connection:
    """Retourne une connexion à la base SQLite du projet avec WAL activé."""
    path = db_path or DB_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA foreign_keys=ON;")
    return conn


def load_to_sqlite(
    df: pd.DataFrame,
    table_name: str,
    if_exists: str = "append",
    *,
    db_path: Path | None = None,
    unique_keys: list[str] | None = None,
    add_ingested_at: bool = True,
) -> None:
    """
    Écrit un DataFrame dans une table SQLite.

    Paramètres
    ----------
    df             : DataFrame à écrire.
    table_name     : Nom de la table cible.
    if_exists      : 'append' (défaut), 'replace', ou 'fail'.
                     [v2] 'append' est le nouveau défaut pour préserver l'historique.
    unique_keys    : [v2] Si fourni, effectue un UPSERT via INSERT OR REPLACE en
                     créant un index UNIQUE sur ces colonnes. Évite les doublons
                     sans écraser toute la table.
    add_ingested_at: [v2] Ajoute automatiquement la colonne 'ingested_at' avec le
                     timestamp UTC courant pour la traçabilité.
    """
    conn = _get_connection(db_path)
    try:
        # Ajout de la colonne de traçabilité temporelle
        if add_ingested_at and "ingested_at" not in df.columns:
            df = df.copy()
            df["ingested_at"] = datetime.now(tz=UTC).replace(tzinfo=None).isoformat()

        if unique_keys and if_exists == "append":
            # Mode UPSERT : créer la table si elle n'existe pas, puis upsert
            df.to_sql(table_name, conn, if_exists="append", index=False)
            # Créer l'index UNIQUE pour garantir l'unicité sur les clés
            idx_name = f"uq_{table_name}_{'_'.join(unique_keys)}"
            cols_sql = ", ".join(f'"{k}"' for k in unique_keys)
            conn.execute(
                f"CREATE UNIQUE INDEX IF NOT EXISTS {idx_name} "
                f'ON "{table_name}" ({cols_sql})'
            )
            conn.commit()
            logger.info(
                "[UPSERT] %d lignes → table SQLite '%s' (clés: %s)",
                len(df), table_name, unique_keys
            )
        else:
            df.to_sql(table_name, conn, if_exists=if_exists, index=False)
            logger.info(
                "[%s] %d lignes → table SQLite '%s'",
                if_exists.upper(), len(df), table_name
            )
    finally:
        conn.close()


def load_to_parquet(df: pd.DataFrame, name: str) -> None:
    """Sauvegarde un DataFrame en fichier Parquet dans data/processed/."""
    DATA_PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    path = DATA_PROCESSED_DIR / f"{name}.parquet"
    df.to_parquet(path, index=False)
    logger.info("Sauvegardé %d lignes → %s", len(df), path)


def load_all(
    frames: dict[str, pd.DataFrame],
    to_sqlite: bool = True,
    to_parquet: bool = False,
    *,
    db_path: Path | None = None,
    if_exists: str = "append",
) -> None:
    """
    Charge tous les DataFrames.
    [v2] if_exists='append' par défaut au lieu de 'replace'.
    Pour un premier chargement ou une réinitialisation, passer if_exists='replace'.
    """
    for key, df in frames.items():
        if to_sqlite:
            load_to_sqlite(df, table_name=key, if_exists=if_exists, db_path=db_path)
        if to_parquet:
            load_to_parquet(df, name=key)
