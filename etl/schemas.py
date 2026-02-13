"""
AMÉLIORATION 1 : Validation de schéma avec Pandera v2.
Chaque transform_type dispose d'un DataFrameSchema Pandera.
"""
from __future__ import annotations
import logging
import os
os.environ.setdefault("DISABLE_PANDERA_IMPORT_WARNING", "True")

import pandas as pd
import pandera.pandas as pa
from pandera.pandas import Column, DataFrameSchema, Check

logger = logging.getLogger(__name__)

DATA_REEL_SCHEMA = DataFrameSchema(
    {
        "partner": Column(str,   nullable=False, coerce=True),
        "channel": Column(str,   nullable=False, coerce=True),
        "month":   Column(float, checks=[Check.in_range(1, 12)], nullable=True, coerce=True),
        "year":    Column(float, checks=[Check.in_range(2000, 2100)], nullable=True, coerce=True),
        "amount":  Column(float, nullable=True, coerce=True),
    },
    strict=False, coerce=True, name="data_reel",
)

BUDGET_SCHEMA = DataFrameSchema(
    {"amount": Column(float, nullable=True, coerce=True),
     "budget_type": Column(str, nullable=False, coerce=True)},
    strict=False, coerce=True, name="budget",
)

BILAN_SCHEMA = DataFrameSchema(
    {"amount": Column(float, nullable=True, coerce=True)},
    strict=False, coerce=True, name="data_bilan",
)

MAPPING_SCHEMA = DataFrameSchema(
    {"account_code": Column(str, nullable=False, coerce=True)},
    strict=False, coerce=True, name="mapping",
)

AGING_SCHEMA = DataFrameSchema(
    {
        "name": Column(str, nullable=False, coerce=True),
        "entity_type": Column(str,
                              checks=[Check.isin(["client", "supplier"])],
                              nullable=False, coerce=True),
    },
    strict=False, coerce=True, name="aging",
)

_SCHEMA_MAP: dict[str, DataFrameSchema] = {
    "transactional": DATA_REEL_SCHEMA,
    "budget":        BUDGET_SCHEMA,
    "balance_sheet": BILAN_SCHEMA,
    "mapping":       MAPPING_SCHEMA,
    "aging":         AGING_SCHEMA,
}


def validate(df: pd.DataFrame, transform_type: str, table_name: str = "") -> pd.DataFrame:
    """Valide le DataFrame et retourne le DataFrame (éventuellement coercé)."""
    schema = _SCHEMA_MAP.get(transform_type)
    if schema is None:
        return df
    try:
        validated = schema.validate(df, lazy=True)
        logger.info("✅ Schéma validé pour '%s' (%s)", transform_type, table_name)
        return validated
    except pa.errors.SchemaErrors as exc:
        try:
            summary = exc.failure_cases[["column", "check", "failure_case"]].head(10).to_string(index=False)
        except Exception:
            summary = str(exc)
        msg = (f"\n{'='*60}\nERREUR DE VALIDATION — table: '{table_name}', type: '{transform_type}'\n"
               f"{'-'*60}\n{summary}\n{'='*60}\n"
               "Vérifiez le fichier Excel source et la configuration SOURCES.")
        logger.error(msg)
        raise
