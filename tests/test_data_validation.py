"""
Unit tests for DatasetValidator and integrity checks.
"""

import pytest
import pandas as pd
import numpy as np
from ml.validation.data_validator import DatasetValidator, DataValidationError


def test_validate_schema_success():
    df = pd.DataFrame({"col_a": [1, 2], "col_b": [3, 4]})
    res = DatasetValidator.validate_schema(df, required_columns=["col_a", "col_b"])
    assert res["status"] == "VALID"
    assert res["total_columns"] == 2


def test_validate_schema_failure():
    df = pd.DataFrame({"col_a": [1, 2]})
    with pytest.raises(DataValidationError, match="Missing required columns"):
        DatasetValidator.validate_schema(df, required_columns=["col_a", "missing_col"])


def test_check_missing_values():
    df = pd.DataFrame({"a": [1.0, np.nan, 3.0], "b": [1.0, 2.0, 3.0]})
    res = DatasetValidator.check_missing_values(df)
    assert res["has_missing"] is True
    assert res["total_missing_cells"] == 1
    assert "a" in res["columns_with_missing"]


def test_check_duplicates():
    df = pd.DataFrame({"id": [1, 2, 2, 3], "val": [10, 20, 20, 30]})
    res = DatasetValidator.check_duplicates(df, subset=["id"])
    assert res["has_duplicates"] is True
    assert res["duplicate_rows"] == 1


def test_validate_physical_ranges_success():
    df = pd.DataFrame({
        "temp_K": [290.0, 300.0, 310.0],
        "rpm": [1200.0, 1500.0, 2000.0]
    })
    res = DatasetValidator.validate_physical_ranges(
        df,
        range_rules={"temp_K": (250.0, 350.0), "rpm": (500.0, 3000.0)}
    )
    assert res["status"] == "VALID"


def test_validate_physical_ranges_violation():
    df = pd.DataFrame({
        "temp_K": [-50.0, 300.0], # Kelvin cannot be negative
    })
    with pytest.raises(DataValidationError, match="Physical range violations detected"):
        DatasetValidator.validate_physical_ranges(
            df,
            range_rules={"temp_K": (0.0, 400.0)}
        )
