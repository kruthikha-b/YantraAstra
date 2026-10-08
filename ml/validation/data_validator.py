"""
YANTRAASTRA Data Validation Layer
Rigorous schema, physical range, duplicate, and integrity validation for industrial sensor datasets.
"""

from typing import Dict, List, Optional, Tuple, Any
import numpy as np
import pandas as pd


class DataValidationError(Exception):
    """Raised when data validation fails critical integrity checks."""
    pass


class DatasetValidator:
    """Validates raw and ingested datasets against formal schemas and physical constraints."""

    @staticmethod
    def validate_schema(
        df: pd.DataFrame,
        required_columns: List[str],
        dataset_name: str = "Dataset"
    ) -> Dict[str, Any]:
        """Verify that all required columns are present."""
        df_cols = set(df.columns)
        missing = [col for col in required_columns if col not in df_cols]
        if missing:
            raise DataValidationError(
                f"[{dataset_name}] Missing required columns: {missing}"
            )
        return {
            "status": "VALID",
            "dataset_name": dataset_name,
            "total_columns": len(df.columns),
            "required_columns_found": len(required_columns),
        }

    @staticmethod
    def check_missing_values(
        df: pd.DataFrame,
        dataset_name: str = "Dataset"
    ) -> Dict[str, Any]:
        """Compute missing value statistics across all features."""
        null_counts = df.isnull().sum()
        total_missing = int(null_counts.sum())
        cols_with_missing = null_counts[null_counts > 0].to_dict()
        return {
            "dataset_name": dataset_name,
            "total_missing_cells": total_missing,
            "columns_with_missing": cols_with_missing,
            "has_missing": total_missing > 0,
        }

    @staticmethod
    def check_duplicates(
        df: pd.DataFrame,
        subset: Optional[List[str]] = None,
        dataset_name: str = "Dataset"
    ) -> Dict[str, Any]:
        """Identify duplicate records."""
        dup_count = int(df.duplicated(subset=subset).sum())
        return {
            "dataset_name": dataset_name,
            "duplicate_rows": dup_count,
            "subset_checked": subset or "ALL_COLUMNS",
            "has_duplicates": dup_count > 0,
        }

    @staticmethod
    def validate_physical_ranges(
        df: pd.DataFrame,
        range_rules: Dict[str, Tuple[Optional[float], Optional[float]]],
        dataset_name: str = "Dataset"
    ) -> Dict[str, Any]:
        """
        Validate that sensor measurements obey physical laws (e.g., Kelvin > 0, RPM > 0).
        range_rules format: {'column_name': (min_allowed, max_allowed)}
        """
        violations = {}
        for col, (min_val, max_val) in range_rules.items():
            if col not in df.columns:
                continue
            series = df[col].dropna()
            col_violations = 0
            if min_val is not None:
                col_violations += int((series < min_val).sum())
            if max_val is not None:
                col_violations += int((series > max_val).sum())
            if col_violations > 0:
                violations[col] = {
                    "violation_count": col_violations,
                    "min_allowed": min_val,
                    "max_allowed": max_val,
                    "observed_min": float(series.min()),
                    "observed_max": float(series.max()),
                }

        if violations:
            raise DataValidationError(
                f"[{dataset_name}] Physical range violations detected: {violations}"
            )

        return {
            "status": "VALID",
            "dataset_name": dataset_name,
            "rules_checked": len(range_rules),
            "violations": violations,
        }
