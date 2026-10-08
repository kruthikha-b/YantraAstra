"""
YANTRAASTRA Phase B Pipeline Execution Script
Executes full data ingestion, validation, feature engineering, leakage-safe splitting,
and artifact serialization across AI4I, CNC Milling, and PRONOSTIA datasets.
"""

import os
import sys
import json
import numpy as np
import pandas as pd

# Add repository root to python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from ml.validation.data_validator import DatasetValidator
from ml.features.ai4i_features import AI4IFeatureEngineer
from ml.features.cnc_features import CNCMillingFeatureEngineer
from ml.features.pronostia_features import PronostiaFeatureEngineer
from ml.splitting.leakage_safe_split import LeakageSafeSplitter
from ml.preprocessing.base_preprocessor import ScalerPreprocessor


def run_ai4i_pipeline(raw_path: str, output_dir: str) -> dict:
    print("\n" + "=" * 60)
    print("EXECUTING PIPELINE: AI4I 2020 Predictive Maintenance Dataset")
    print("=" * 60)

    # 1. Load
    df = pd.read_csv(raw_path)
    print(f"Loaded AI4I: {df.shape[0]} rows, {df.shape[1]} columns")

    # 2. Validate
    schema_res = DatasetValidator.validate_schema(
        df,
        required_columns=[
            "UDI", "Product ID", "Type", "Air temperature [K]",
            "Process temperature [K]", "Rotational speed [rpm]",
            "Torque [Nm]", "Tool wear [min]", "Machine failure"
        ],
        dataset_name="AI4I_2020",
    )
    missing_res = DatasetValidator.check_missing_values(df, dataset_name="AI4I_2020")
    dup_res = DatasetValidator.check_duplicates(df, subset=["UDI"], dataset_name="AI4I_2020")
    range_res = DatasetValidator.validate_physical_ranges(
        df,
        range_rules={
            "Air temperature [K]": (270.0, 350.0),
            "Process temperature [K]": (270.0, 350.0),
            "Rotational speed [rpm]": (500.0, 5000.0),
            "Torque [Nm]": (0.0, 150.0),
            "Tool wear [min]": (0.0, 400.0),
        },
        dataset_name="AI4I_2020",
    )

    # 3. Feature Engineering
    X, y, modes = AI4IFeatureEngineer.transform(df)
    print(f"Engineered feature matrix X: {X.shape[1]} features")
    print(f"Target distribution (Machine failure): {y.value_counts().to_dict()}")

    # 4. Leakage-Safe Stratified Split (70% train, 15% val, 15% test)
    X_train, X_val, X_test, y_train, y_val, y_test = (
        LeakageSafeSplitter.stratified_train_val_test_split(
            X, y, train_ratio=0.70, val_ratio=0.15, test_ratio=0.15, random_state=42
        )
    )

    modes_train = modes.loc[X_train.index]
    modes_val = modes.loc[X_val.index]
    modes_test = modes.loc[X_test.index]

    leakage_audit = LeakageSafeSplitter.audit_leakage(
        train_indices=X_train.index.values, test_indices=X_test.index.values
    )
    print(f"Leakage audit: {leakage_audit}")

    # 5. Preprocessing (Fit strictly on train)
    scaler = ScalerPreprocessor(method="standard")
    X_train_scaled = scaler.fit_transform(X_train)
    X_val_scaled = scaler.transform(X_val)
    X_test_scaled = scaler.transform(X_test)

    # 6. Save Artifacts
    proc_dir = os.path.join(output_dir, "ai4i")
    os.makedirs(proc_dir, exist_ok=True)
    scaler_path = "ml/artifacts/scalers/ai4i_scaler.pkl"
    scaler.save(scaler_path)

    # Save processed parquets
    X_train_scaled.to_parquet(os.path.join(proc_dir, "X_train.parquet"))
    X_val_scaled.to_parquet(os.path.join(proc_dir, "X_val.parquet"))
    X_test_scaled.to_parquet(os.path.join(proc_dir, "X_test.parquet"))

    y_train.to_frame().to_parquet(os.path.join(proc_dir, "y_train.parquet"))
    y_val.to_frame().to_parquet(os.path.join(proc_dir, "y_val.parquet"))
    y_test.to_frame().to_parquet(os.path.join(proc_dir, "y_test.parquet"))

    modes_train.to_parquet(os.path.join(proc_dir, "modes_train.parquet"))
    modes_val.to_parquet(os.path.join(proc_dir, "modes_val.parquet"))
    modes_test.to_parquet(os.path.join(proc_dir, "modes_test.parquet"))

    print(f"AI4I splits saved to {proc_dir}")
    print(f"Train: {X_train.shape[0]}, Val: {X_val.shape[0]}, Test: {X_test.shape[0]}")

    return {
        "dataset": "AI4I_2020",
        "total_rows": len(df),
        "features": list(X.columns),
        "num_features": len(X.columns),
        "split_counts": {
            "train": len(X_train),
            "val": len(X_val),
            "test": len(X_test),
        },
        "leakage_audit": leakage_audit,
        "scaler_artifact": scaler_path,
    }


def run_cnc_pipeline(raw_path: str, output_dir: str) -> dict:
    print("\n" + "=" * 60)
    print("EXECUTING PIPELINE: CNC Milling Dataset (FeatureAndMetadata_Milling)")
    print("=" * 60)

    # 1. Load (semicolon separated, comma decimal)
    df = pd.read_csv(raw_path, sep=";", decimal=",", header=1)
    print(f"Loaded CNC Milling: {df.shape[0]} cuts, {df.shape[1]} columns")

    # 2. Validate
    schema_res = DatasetValidator.validate_schema(
        df,
        required_columns=[
            "TollIndex", "NumberOfCycle", "CycleToFailure", "CycleToFailureNormalized"
        ],
        dataset_name="CNC_Milling",
    )
    missing_res = DatasetValidator.check_missing_values(df, dataset_name="CNC_Milling")
    dup_res = DatasetValidator.check_duplicates(df, subset=["TollIndex", "NumberOfCycle"], dataset_name="CNC_Milling")

    # 3. Feature Engineering & Strict Leakage Removal
    X, y_class, y_cycle_rul, groups = CNCMillingFeatureEngineer.transform(df)
    print(f"Clean predictor matrix X: {X.shape[1]} features (all progression proxies dropped)")
    print(f"Tool condition classes: {y_class.value_counts().to_dict()}")
    print(f"Total physical tools: {len(np.unique(groups))} tools: {np.unique(groups).tolist()}")

    # 4. Leakage-Safe Group-Aware Split across 14 tools (approx 10 train, 2 val, 2 test)
    (
        X_train, X_val, X_test,
        y_train, y_val, y_test,
        grp_train, grp_val, grp_test
    ) = LeakageSafeSplitter.group_train_val_test_split(
        X, y_class, groups=groups, train_ratio=0.70, val_ratio=0.15, test_ratio=0.15, random_state=42
    )

    y_cycle_train = y_cycle_rul.loc[X_train.index]
    y_cycle_val = y_cycle_rul.loc[X_val.index]
    y_cycle_test = y_cycle_rul.loc[X_test.index]

    leakage_audit = LeakageSafeSplitter.audit_leakage(
        train_indices=X_train.index.values,
        test_indices=X_test.index.values,
        train_groups=grp_train,
        test_groups=grp_test,
    )
    print(f"CNC Group Leakage audit: {leakage_audit}")
    print(f"Train tools: {sorted(list(set(grp_train)))}")
    print(f"Val tools:   {sorted(list(set(grp_val)))}")
    print(f"Test tools:  {sorted(list(set(grp_test)))}")

    # 5. Preprocessing (Fit strictly on train tools)
    scaler = ScalerPreprocessor(method="robust")
    X_train_scaled = scaler.fit_transform(X_train)
    X_val_scaled = scaler.transform(X_val)
    X_test_scaled = scaler.transform(X_test)

    # 6. Save Artifacts
    proc_dir = os.path.join(output_dir, "cnc_milling")
    os.makedirs(proc_dir, exist_ok=True)
    scaler_path = "ml/artifacts/scalers/cnc_scaler.pkl"
    scaler.save(scaler_path)

    X_train_scaled.to_parquet(os.path.join(proc_dir, "X_train.parquet"))
    X_val_scaled.to_parquet(os.path.join(proc_dir, "X_val.parquet"))
    X_test_scaled.to_parquet(os.path.join(proc_dir, "X_test.parquet"))

    y_train.to_frame().to_parquet(os.path.join(proc_dir, "y_class_train.parquet"))
    y_val.to_frame().to_parquet(os.path.join(proc_dir, "y_class_val.parquet"))
    y_test.to_frame().to_parquet(os.path.join(proc_dir, "y_class_test.parquet"))

    y_cycle_train.to_frame().to_parquet(os.path.join(proc_dir, "y_cycle_train.parquet"))
    y_cycle_val.to_frame().to_parquet(os.path.join(proc_dir, "y_cycle_val.parquet"))
    y_cycle_test.to_frame().to_parquet(os.path.join(proc_dir, "y_cycle_test.parquet"))

    print(f"CNC splits saved to {proc_dir}")
    print(f"Train cuts: {len(X_train)}, Val cuts: {len(X_val)}, Test cuts: {len(X_test)}")

    return {
        "dataset": "CNC_Milling",
        "total_rows": len(df),
        "features": list(X.columns),
        "num_features": len(X.columns),
        "split_counts": {
            "train": len(X_train),
            "val": len(X_val),
            "test": len(X_test),
        },
        "train_tools": sorted(list(set(grp_train))),
        "val_tools": sorted(list(set(grp_val))),
        "test_tools": sorted(list(set(grp_test))),
        "leakage_audit": leakage_audit,
        "scaler_artifact": scaler_path,
    }


def run_pronostia_pipeline(raw_path: str, output_dir: str) -> dict:
    print("\n" + "=" * 60)
    print("EXECUTING PIPELINE: PRONOSTIA (FEMTO-ST) Bearing RUL Dataset")
    print("=" * 60)

    # 1. Load parquet
    df = pd.read_parquet(raw_path)
    print(f"Loaded PRONOSTIA: {df.shape[0]} rows, {df.shape[1]} columns")

    # 2. Validate
    schema_res = DatasetValidator.validate_schema(
        df,
        required_columns=["bearing_id", "rul_seconds", "rul_norm", "ch_h_rms", "ch_v_rms"],
        dataset_name="PRONOSTIA",
    )
    missing_res = DatasetValidator.check_missing_values(df, dataset_name="PRONOSTIA")

    # 3. Feature Engineering
    X, y_rul_hours, y_rul_norm, groups = PronostiaFeatureEngineer.transform(df)
    print(f"Vibration feature matrix X: {X.shape[1]} features")
    print(f"Total run-to-failure bearings: {len(np.unique(groups))} bearings")
    print(f"RUL hours range: {y_rul_hours.min():.2f} to {y_rul_hours.max():.2f} hours")

    # 4. Run-to-Failure Group Split (Standard IEEE PHM 2012 Bearing Allocation)
    train_bearings = ["Bearing1_1", "Bearing1_2", "Bearing2_1", "Bearing2_2", "Bearing3_1", "Bearing3_2"]
    val_bearings = ["Bearing1_3", "Bearing2_3", "Bearing3_3"]
    test_bearings = [b for b in np.unique(groups) if b not in train_bearings and b not in val_bearings]

    train_mask = np.isin(groups, train_bearings)
    val_mask = np.isin(groups, val_bearings)
    test_mask = np.isin(groups, test_bearings)

    X_train, y_train_hr, y_train_norm = X[train_mask], y_rul_hours[train_mask], y_rul_norm[train_mask]
    X_val, y_val_hr, y_val_norm = X[val_mask], y_rul_hours[val_mask], y_rul_norm[val_mask]
    X_test, y_test_hr, y_test_norm = X[test_mask], y_rul_hours[test_mask], y_rul_norm[test_mask]

    leakage_audit = LeakageSafeSplitter.audit_leakage(
        train_indices=np.where(train_mask)[0],
        test_indices=np.where(test_mask)[0],
        train_groups=groups[train_mask],
        test_groups=groups[test_mask],
    )
    print(f"PRONOSTIA Group Leakage audit: {leakage_audit}")
    print(f"Train bearings ({len(train_bearings)}): {train_bearings}")
    print(f"Val bearings   ({len(val_bearings)}):   {val_bearings}")
    print(f"Test bearings  ({len(test_bearings)}):  {test_bearings}")

    # 5. Preprocessing (Fit strictly on train bearings)
    scaler = ScalerPreprocessor(method="robust")
    X_train_scaled = scaler.fit_transform(X_train)
    X_val_scaled = scaler.transform(X_val)
    X_test_scaled = scaler.transform(X_test)

    # 6. Save Artifacts
    proc_dir = os.path.join(output_dir, "pronostia")
    os.makedirs(proc_dir, exist_ok=True)
    scaler_path = "ml/artifacts/scalers/pronostia_scaler.pkl"
    scaler.save(scaler_path)

    X_train_scaled.to_parquet(os.path.join(proc_dir, "X_train.parquet"))
    X_val_scaled.to_parquet(os.path.join(proc_dir, "X_val.parquet"))
    X_test_scaled.to_parquet(os.path.join(proc_dir, "X_test.parquet"))

    y_train_hr.to_frame().to_parquet(os.path.join(proc_dir, "y_rul_hours_train.parquet"))
    y_val_hr.to_frame().to_parquet(os.path.join(proc_dir, "y_rul_hours_val.parquet"))
    y_test_hr.to_frame().to_parquet(os.path.join(proc_dir, "y_rul_hours_test.parquet"))

    y_train_norm.to_frame().to_parquet(os.path.join(proc_dir, "y_rul_norm_train.parquet"))
    y_val_norm.to_frame().to_parquet(os.path.join(proc_dir, "y_rul_norm_val.parquet"))
    y_test_norm.to_frame().to_parquet(os.path.join(proc_dir, "y_rul_norm_test.parquet"))

    print(f"PRONOSTIA splits saved to {proc_dir}")
    print(f"Train rows: {len(X_train)}, Val rows: {len(X_val)}, Test rows: {len(X_test)}")

    return {
        "dataset": "PRONOSTIA",
        "total_rows": len(df),
        "features": list(X.columns),
        "num_features": len(X.columns),
        "split_counts": {
            "train": len(X_train),
            "val": len(X_val),
            "test": len(X_test),
        },
        "train_bearings": train_bearings,
        "val_bearings": val_bearings,
        "test_bearings": test_bearings,
        "leakage_audit": leakage_audit,
        "scaler_artifact": scaler_path,
    }


def main():
    print("=" * 70)
    print("STARTING YANTRAASTRA PHASE B PREPROCESSING PIPELINE")
    print("=" * 70)

    os.makedirs("ml/artifacts/scalers", exist_ok=True)
    os.makedirs("ml/data/processed", exist_ok=True)

    manifest = {}

    # Run AI4I
    manifest["ai4i"] = run_ai4i_pipeline(
        raw_path="ml/data/raw/ai4i/ai4i2020.csv",
        output_dir="ml/data/processed"
    )

    # Run CNC Milling
    manifest["cnc_milling"] = run_cnc_pipeline(
        raw_path="ml/data/raw/cnc_milling/FeatureAndMetadata_Milling.csv",
        output_dir="ml/data/processed"
    )

    # Run PRONOSTIA
    manifest["pronostia"] = run_pronostia_pipeline(
        raw_path="ml/data/raw/pronostia/femto_rul_features_all_bearings.parquet",
        output_dir="ml/data/processed"
    )

    # Save manifest
    manifest_path = "ml/artifacts/phase_b_manifest.json"
    with open(manifest_path, "w") as f:
        json.dump(manifest, f, indent=2, default=str)

    print("\n" + "=" * 70)
    print(f"PHASE B COMPLETED SUCCESSFULLY. Manifest written to {manifest_path}")
    print("=" * 70)


if __name__ == "__main__":
    main()
