"""
Unit tests for LeakageSafeSplitter across stratified and group-aware strategies.
"""

import pytest
import pandas as pd
import numpy as np
from ml.splitting.leakage_safe_split import LeakageSafeSplitter


def test_stratified_split_proportions_and_no_leak():
    # Synthetic imbalanced classification dataset
    np.random.seed(42)
    n_samples = 1000
    X = pd.DataFrame({"feat1": np.random.randn(n_samples), "feat2": np.random.randn(n_samples)})
    # 5% rare failure rate
    y = pd.Series(np.random.choice([0, 1], size=n_samples, p=[0.95, 0.05]))

    X_train, X_val, X_test, y_train, y_val, y_test = (
        LeakageSafeSplitter.stratified_train_val_test_split(
            X, y, train_ratio=0.70, val_ratio=0.15, test_ratio=0.15, random_state=42
        )
    )

    # Check partition sizes
    assert len(X_train) == 700
    assert len(X_val) == 150
    assert len(X_test) == 150

    # Check zero index overlap
    train_idx = set(X_train.index)
    val_idx = set(X_val.index)
    test_idx = set(X_test.index)
    assert len(train_idx.intersection(val_idx)) == 0
    assert len(train_idx.intersection(test_idx)) == 0
    assert len(val_idx.intersection(test_idx)) == 0

    # Check stratification preservation
    p_orig = y.mean()
    p_train = y_train.mean()
    p_test = y_test.mean()
    assert abs(p_train - p_orig) < 0.015
    assert abs(p_test - p_orig) < 0.02


def test_group_aware_split_tool_isolation():
    # 10 tools, 50 samples each
    np.random.seed(42)
    tool_ids = np.repeat(np.arange(1, 11), 50)
    X = pd.DataFrame({"vibration": np.random.randn(500)})
    y = pd.Series(np.random.choice([0, 1, 2, 3], size=500))

    (
        X_train, X_val, X_test,
        y_train, y_val, y_test,
        grp_train, grp_val, grp_test
    ) = LeakageSafeSplitter.group_train_val_test_split(
        X, y, groups=tool_ids, train_ratio=0.70, val_ratio=0.15, test_ratio=0.15, random_state=42
    )

    train_tools = set(grp_train)
    val_tools = set(grp_val)
    test_tools = set(grp_test)

    # Hard mathematical constraint: Zero tool overlap across sets!
    assert len(train_tools.intersection(val_tools)) == 0
    assert len(train_tools.intersection(test_tools)) == 0
    assert len(val_tools.intersection(test_tools)) == 0

    audit = LeakageSafeSplitter.audit_leakage(
        train_indices=X_train.index.values,
        test_indices=X_test.index.values,
        train_groups=grp_train,
        test_groups=grp_test
    )
    assert audit["is_leak_free"] is True
    assert audit["group_entity_overlap"] == 0
