"""Tests unitaires pour etl/schemas.py."""
import os; os.environ["DISABLE_PANDERA_IMPORT_WARNING"] = "True"
import pytest
import pandas as pd
import pandera.pandas as pa
from etl.schemas import validate


class TestValidateDataReel:
    def test_valid_df_passes(self, sample_data_reel):
        from etl.transform import transform_data_reel
        transformed = transform_data_reel(sample_data_reel)
        result = validate(transformed, "transactional", "data_reel")
        assert result is not None and len(result) == len(transformed)

    def test_month_out_of_range_raises(self):
        df = pd.DataFrame({"partner": ["A"], "channel": ["D"],
                           "month": [13.0], "year": [2023.0], "amount": [1000.0]})
        with pytest.raises(pa.errors.SchemaErrors):
            validate(df, "transactional", "data_reel_bad")

    def test_no_schema_for_generic_passes(self):
        df = pd.DataFrame({"anything": [1, 2, 3]})
        result = validate(df, "generic", "test")
        assert len(result) == 3


class TestValidateBudget:
    def test_valid_budget_passes(self, sample_budget):
        from etl.transform import transform_budget
        transformed = transform_budget(sample_budget, label="test")
        result = validate(transformed, "budget", "budget_test")
        assert "budget_type" in result.columns


class TestValidateAging:
    def test_valid_aging_passes(self, sample_aging):
        from etl.transform import transform_aging
        transformed = transform_aging(sample_aging, entity_type="client")
        result = validate(transformed, "aging", "clients")
        assert "entity_type" in result.columns

    def test_invalid_entity_type_raises(self):
        df = pd.DataFrame({"name": ["A"], "entity_type": ["unknown"], "0_30": [0.0]})
        with pytest.raises(pa.errors.SchemaErrors):
            validate(df, "aging", "bad_aging")
