"""Tests unitaires pour etl/transform.py — v2 corrigés."""
import pytest
import pandas as pd
from etl.transform import (
    clean_column_names, drop_empty_rows, deduplicate,
    transform_data_reel, transform_budget, _transform_wide_to_long,
    transform_mapping, transform_aging, transform,
)


class TestCleanColumnNames:
    def test_lowercase(self):
        df = pd.DataFrame(columns=["Name", "AMOUNT", "Date"])
        assert list(clean_column_names(df).columns) == ["name", "amount", "date"]

    def test_spaces_replaced(self):
        df = pd.DataFrame(columns=["Partner Name"])
        assert "partner_name" in clean_column_names(df).columns

    def test_strip_underscores(self):
        df = pd.DataFrame(columns=["  col  "])
        assert list(clean_column_names(df).columns) == ["col"]


class TestDropEmptyRows:
    def test_removes_all_nan(self):
        df = pd.DataFrame({"a": [1, None, 2], "b": [3, None, 4]})
        assert len(drop_empty_rows(df)) == 2

    def test_keeps_partial_nan(self):
        df = pd.DataFrame({"a": [1, None, 2], "b": [3, 4, None]})
        assert len(drop_empty_rows(df)) == 3


class TestDeduplicate:
    def test_removes_exact_duplicates(self):
        df = pd.DataFrame({"a": [1, 1, 2], "b": [3, 3, 4]})
        assert len(deduplicate(df)) == 2

    def test_keeps_different_rows(self):
        df = pd.DataFrame({"a": [1, 2, 3], "b": [4, 5, 6]})
        assert len(deduplicate(df)) == 3


class TestTransformDataReel:
    def test_basic_columns_present(self, sample_data_reel):
        result = transform_data_reel(sample_data_reel)
        assert "partner" in result.columns
        assert "amount" in result.columns
        assert "date" in result.columns

    def test_date_is_datetime(self, sample_data_reel):
        result = transform_data_reel(sample_data_reel)
        assert pd.api.types.is_datetime64_any_dtype(result["date"])
        assert result["date"].iloc[0].year == 2023

    def test_amount_is_float(self, sample_data_reel):
        result = transform_data_reel(sample_data_reel)
        assert pd.api.types.is_float_dtype(result["amount"])

    def test_no_duplicates(self, sample_data_reel):
        df_with_dupes = pd.concat([sample_data_reel, sample_data_reel])
        result = transform_data_reel(df_with_dupes)
        assert len(result) == len(sample_data_reel)

    def test_french_column_partenaire_renamed(self):
        df = pd.DataFrame({
            "partenaire": ["A"], "marque": ["X"], "channel": ["D"],
            "machine": ["M1"], "mois": [1], "year": [2023], "amount": [1000.0]
        })
        result = transform_data_reel(df)
        assert "partner" in result.columns
        assert "brand" in result.columns


class TestTransformBudget:
    def test_label_added(self, sample_budget):
        result = transform_budget(sample_budget, label="topline_net")
        assert "budget_type" in result.columns
        assert (result["budget_type"] == "topline_net").all()

    def test_amount_numeric(self, sample_budget):
        result = transform_budget(sample_budget, label="test")
        assert pd.api.types.is_float_dtype(result["amount"])


class TestTransformWideLong:
    """La détection de dates se fait APRÈS clean_column_names : '2023-01-01' → '2023_01_01'
    qui ne parse pas comme Timestamp. On utilise donc un fixture avec vraies dates en colonnes."""

    @pytest.fixture
    def wide_df_parseable(self):
        """DataFrame avec colonnes parsables comme Timestamp avant clean_column_names."""
        # Simuler le DataFrame AVANT clean_column_names (tel que lu depuis Excel)
        df = pd.DataFrame({
            "account_code": ["101", "201"],
            "level_1": ["Actif", "Passif"],
        })
        df["2023-01-01"] = [100000.0, 50000.0]
        df["2023-02-01"] = [110000.0, 55000.0]
        return df

    def test_melt_creates_date_and_value(self, wide_df_parseable):
        result = _transform_wide_to_long(wide_df_parseable, value_name="amount")
        assert "date" in result.columns
        assert "amount" in result.columns
        assert len(result) == 4  # 2 lignes × 2 dates

    def test_value_name_amount(self, wide_df_parseable):
        result = _transform_wide_to_long(wide_df_parseable, value_name="amount")
        assert "amount" in result.columns

    def test_value_name_value(self, wide_df_parseable):
        result = _transform_wide_to_long(wide_df_parseable, value_name="value")
        assert "value" in result.columns

    def test_date_is_datetime(self, wide_df_parseable):
        result = _transform_wide_to_long(wide_df_parseable, value_name="amount")
        assert pd.api.types.is_datetime64_any_dtype(result["date"])


class TestTransformAging:
    def test_entity_type_column(self, sample_aging):
        result = transform_aging(sample_aging, entity_type="client")
        assert "entity_type" in result.columns
        assert (result["entity_type"] == "client").all()

    def test_first_col_renamed_to_name(self, sample_aging):
        result = transform_aging(sample_aging, entity_type="client")
        assert "name" in result.columns

    def test_numeric_nulls_filled_with_zero(self):
        df = pd.DataFrame({"client": ["A"], "0_30": [None], "31_60": [1000.0]})
        result = transform_aging(df, entity_type="client")
        assert result["0_30"].iloc[0] == 0.0


class TestTransformDispatcher:
    def test_transactional_type(self, sample_data_reel):
        result = transform(sample_data_reel, "transactional", table_name="data_reel")
        assert "partner" in result.columns

    def test_budget_type(self, sample_budget):
        result = transform(sample_budget, "budget", {"label": "test"}, table_name="budget")
        assert "budget_type" in result.columns

    def test_generic_fallback_cleans_names(self):
        df = pd.DataFrame({"A Col": [1, 2], "B Col": [3, 4]})
        result = transform(df, "unknown_type", table_name="test")
        assert "a_col" in result.columns

    def test_aging_via_dispatcher(self, sample_aging):
        result = transform(sample_aging, "aging", {"entity_type": "client"}, table_name="clients")
        assert "entity_type" in result.columns
