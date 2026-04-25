"""
TRANSFORM – v2 refactorisé avec validation de schéma intégrée.

CHANGEMENTS v2 :
1. _transform_wide_to_long() générique remplace les deux fonctions dupliquées.
   IMPORTANT : la détection des colonnes-dates se fait AVANT clean_column_names
   pour préserver le format "2023-01-01" parsable par pd.Timestamp.
2. Validation de schéma Pandera après chaque transformation.
3. Paramètre table_name pour messages d'erreur précis.
"""
from __future__ import annotations
import logging
import pandas as pd
from config.settings import DROP_FULL_NA_ROWS

logger = logging.getLogger(__name__)


def clean_column_names(df: pd.DataFrame) -> pd.DataFrame:
    df.columns = (
        df.columns.astype(str).str.strip().str.lower()
          .str.replace(r"[^\w]+", "_", regex=True).str.strip("_")
    )
    return df


def drop_empty_rows(df: pd.DataFrame) -> pd.DataFrame:
    if DROP_FULL_NA_ROWS:
        before = len(df)
        df = df.dropna(how="all")
        dropped = before - len(df)
        if dropped:
            logger.info("  Suppression de %d lignes entièrement vides", dropped)
    return df


def deduplicate(df: pd.DataFrame) -> pd.DataFrame:
    before = len(df)
    df = df.drop_duplicates()
    if before - len(df):
        logger.info("  Suppression de %d doublons", before - len(df))
    return df


def _transform_wide_to_long(df: pd.DataFrame, value_name: str = "amount") -> pd.DataFrame:
    """
    [REFACTORISÉ v2] Transformation générique wide→long pour bilan et RH.
    La détection des colonnes-dates est effectuée AVANT clean_column_names
    afin de préserver les formats comme '2023-01-01' qui sont parsables par pd.Timestamp.
    """
    # Détection AVANT normalisation des noms
    id_cols: list[str] = []
    date_cols: list[str] = []
    for c in df.columns:
        # strip trailing time component SQLite sometimes adds: "2023-01-01 00:00:00"
        c_clean = str(c).split(" ")[0].split("T")[0]
        try:
            pd.Timestamp(c_clean)
            date_cols.append(c)
        except (ValueError, TypeError):
            id_cols.append(c)

    df = drop_empty_rows(df)

    if date_cols:
        df_long = df.melt(
            id_vars=id_cols, value_vars=date_cols,
            var_name="date", value_name=value_name,
        )
        # Maintenant on peut normaliser les noms (les dates sont en valeurs, pas en colonnes)
        non_date_cols = [c for c in df_long.columns if c not in ("date", value_name)]
        rename_map = {}
        for c in non_date_cols:
            new_name = str(c).strip().lower()
            import re
            new_name = re.sub(r"[^\w]+", "_", new_name).strip("_")
            rename_map[c] = new_name
        df_long = df_long.rename(columns=rename_map)
        df_long["date"] = pd.to_datetime(df_long["date"], errors="coerce")
        df_long[value_name] = pd.to_numeric(df_long[value_name], errors="coerce")
        if value_name == "amount":
            df_long[value_name] = df_long[value_name].fillna(0)
        return df_long

    return clean_column_names(df)


def transform_data_reel(df: pd.DataFrame) -> pd.DataFrame:
    df = clean_column_names(df)
    rename = {"partenaire": "partner", "marque": "brand", "channel": "channel",
              "machine": "machine", "mois": "month", "year": "year", "amount": "amount"}
    df = df.rename(columns={k: v for k, v in rename.items() if k in df.columns})
    df = drop_empty_rows(df)
    for col in ("month", "year"):
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    if "amount" in df.columns:
        df["amount"] = pd.to_numeric(df["amount"], errors="coerce").fillna(0)
    valid_mask = df["year"].notna() & df["month"].notna()
    df.loc[valid_mask, "date"] = pd.to_datetime(
        df.loc[valid_mask, "year"].astype(int).astype(str) + "-"
        + df.loc[valid_mask, "month"].astype(int).astype(str).str.zfill(2) + "-01"
    )
    for col in ("partner", "brand", "channel", "machine"):
        if col in df.columns:
            df[col] = df[col].astype(str).str.strip()
    return deduplicate(df)


def transform_budget(df: pd.DataFrame, label: str) -> pd.DataFrame:
    df = clean_column_names(df)
    df = drop_empty_rows(df)
    col_map = {}
    for c in df.columns:
        low = c.lower()
        if "partenaire" in low:   col_map[c] = "partner"
        elif "channel" in low:    col_map[c] = "channel"
        elif "mois" in low:       col_map[c] = "month"
        elif "amount" in low:     col_map[c] = "amount"
        elif "comptes" in low:    col_map[c] = "account_code"
    df = df.rename(columns=col_map)
    if "month"  in df.columns: df["month"]  = pd.to_numeric(df["month"],  errors="coerce")
    if "amount" in df.columns: df["amount"] = pd.to_numeric(df["amount"], errors="coerce").fillna(0)
    for col in ("partner", "channel"):
        if col in df.columns:
            df[col] = df[col].astype(str).str.strip()
    df["budget_type"] = label
    return deduplicate(df)


def transform_mapping(df: pd.DataFrame) -> pd.DataFrame:
    df = clean_column_names(df)
    df = drop_empty_rows(df)
    rename = {"comptes": "account_code", "n1": "level_1", "n2": "level_2",
              "n3": "level_3", "n4": "level_4"}
    df = df.rename(columns={k: v for k, v in rename.items() if k in df.columns})
    if "account_code" in df.columns:
        df["account_code"] = df["account_code"].astype(str).str.strip()
    return deduplicate(df)


def transform_aging(df: pd.DataFrame, entity_type: str) -> pd.DataFrame:
    df = clean_column_names(df)
    df = drop_empty_rows(df)
    first_col = df.columns[0]
    df = df.rename(columns={first_col: "name"})
    df["entity_type"] = entity_type
    # Remplir les NaN par 0 sur toutes les colonnes numériques
    for col in df.columns:
        if col not in ("name", "entity_type"):
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)
    if "name" in df.columns:
        df["name"] = df["name"].astype(str).str.strip()
    return deduplicate(df)


_TYPE_DISPATCH = {
    "transactional": lambda df, opts: transform_data_reel(df),
    "budget":        lambda df, opts: transform_budget(df, **opts),
    "balance_sheet": lambda df, opts: _transform_wide_to_long(df, value_name="amount"),
    "mapping":       lambda df, opts: transform_mapping(df),
    "aging":         lambda df, opts: transform_aging(df, **opts),
    "time_series":   lambda df, opts: _transform_wide_to_long(df, value_name="value"),
    "generic":       lambda df, opts: deduplicate(drop_empty_rows(clean_column_names(df))),
}


def transform(df: pd.DataFrame, transform_type: str,
              transform_opts: dict | None = None, table_name: str = "") -> pd.DataFrame:
    from etl.schemas import validate
    opts = transform_opts or {}
    logger.info("Transformation (%s, %d lignes) …", transform_type, len(df))
    func = _TYPE_DISPATCH.get(transform_type)
    df = func(df, opts) if func else deduplicate(drop_empty_rows(clean_column_names(df)))
    df = validate(df, transform_type, table_name=table_name)
    logger.info("  → %d lignes × %d colonnes", len(df), len(df.columns))
    return df


def transform_all(frames: dict[str, tuple[pd.DataFrame, dict]]) -> dict[str, pd.DataFrame]:
    result = {}
    for key, (df, cfg) in frames.items():
        t_type = cfg.get("transform_type", "generic")
        t_opts = cfg.get("transform_opts", {})
        result[key] = transform(df, t_type, t_opts, table_name=key)
    return result
