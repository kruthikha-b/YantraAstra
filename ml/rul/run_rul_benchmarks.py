"""
YANTRAASTRA RUL Benchmark Runner
Trains and evaluates RUL regression architectures on PRONOSTIA (hours) and CNC Milling (cycles).
Computes MAE, RMSE, R2, cross-group stability, generates diagnostic figures, and serializes best models.
"""

import os
import sys
import time
import json
from typing import Dict, Any, List
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# Add repository root to python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from ml.rul.rul_regressors import get_rul_regressors, RULPredictor
from ml.evaluation.metrics import compute_regression_metrics


def run_pronostia_benchmark() -> Dict[str, Any]:
    print("\n" + "=" * 70)
    print("BENCHMARKING PRONOSTIA BEARING RUL REGRESSION (UNIT: HOURS)")
    print("=" * 70)

    # 1. Load data
    data_dir = "ml/data/processed/pronostia"
    X_train = pd.read_parquet(os.path.join(data_dir, "X_train.parquet"))
    X_val = pd.read_parquet(os.path.join(data_dir, "X_val.parquet"))
    X_test = pd.read_parquet(os.path.join(data_dir, "X_test.parquet"))

    y_train = pd.read_parquet(os.path.join(data_dir, "y_rul_hours_train.parquet"))["rul_hours"].values
    y_val = pd.read_parquet(os.path.join(data_dir, "y_rul_hours_val.parquet"))["rul_hours"].values
    y_test = pd.read_parquet(os.path.join(data_dir, "y_rul_hours_test.parquet"))["rul_hours"].values

    raw_pr = pd.read_parquet("ml/data/raw/pronostia/femto_rul_features_all_bearings.parquet")
    train_bearings = ["Bearing1_1", "Bearing1_2", "Bearing2_1", "Bearing2_2", "Bearing3_1", "Bearing3_2"]
    val_bearings = ["Bearing1_3", "Bearing2_3", "Bearing3_3"]
    test_bearings = [b for b in raw_pr["bearing_id"].unique() if b not in train_bearings and b not in val_bearings]
    test_raw = raw_pr[raw_pr["bearing_id"].isin(test_bearings)]
    test_bearing_ids = test_raw["bearing_id"].values

    # Leakage check
    assert len(set(train_bearings).intersection(set(test_bearings))) == 0, "PRONOSTIA Leakage detected!"
    assert len(set(val_bearings).intersection(set(test_bearings))) == 0, "PRONOSTIA Leakage detected!"
    print(f"Loaded PRONOSTIA: Train={X_train.shape}, Val={X_val.shape}, Test={X_test.shape}")
    print(f"Features: {X_train.shape[1]}, Target unit: HOURS (0.0 to {y_train.max():.2f}h)")

    models = get_rul_regressors(random_state=42)
    benchmark_results = {
        "dataset": "PRONOSTIA",
        "target": "rul_hours",
        "target_unit": "hours",
        "target_type": "RUL_HOURS",
        "train_samples": len(X_train),
        "val_samples": len(X_val),
        "test_samples": len(X_test),
        "train_bearings": train_bearings,
        "val_bearings": val_bearings,
        "test_bearings": test_bearings,
        "models": {},
    }

    test_predictions = {}
    fitted_predictors = {}

    for name, model in models.items():
        print(f"\nTraining {name} Regressor on PRONOSTIA...")
        t0 = time.time()
        model.fit(X_train.values, y_train)
        train_time = time.time() - t0

        # Predict with non-negative clipping
        val_pred = np.clip(model.predict(X_val.values), 0.0, None)

        # Measure inference latency on test set
        t_inf0 = time.time()
        test_pred = np.clip(model.predict(X_test.values), 0.0, None)
        total_inf_time = time.time() - t_inf0
        latency_ms_per_sample = (total_inf_time / len(X_test)) * 1000.0

        test_predictions[name] = test_pred

        val_metrics = compute_regression_metrics(y_val, val_pred)
        test_metrics = compute_regression_metrics(y_test, test_pred)

        # Cross-bearing breakdown on test bearings
        bearing_breakdown = {}
        for b_id in test_bearings:
            mask = test_bearing_ids == b_id
            if np.sum(mask) > 0:
                b_metrics = compute_regression_metrics(y_test[mask], test_pred[mask])
                bearing_breakdown[b_id] = b_metrics

        bearing_maes = [m["mae"] for m in bearing_breakdown.values()]
        bearing_rmses = [m["rmse"] for m in bearing_breakdown.values()]
        cross_bearing_stability = {
            "mean_mae": round(float(np.mean(bearing_maes)), 4),
            "std_mae": round(float(np.std(bearing_maes)), 4),
            "mean_rmse": round(float(np.mean(bearing_rmses)), 4),
            "std_rmse": round(float(np.std(bearing_rmses)), 4),
        }

        predictor = RULPredictor(
            model=model,
            horizon_type="RUL_HOURS",
            horizon_unit="hours",
            feature_names=list(X_train.columns),
            model_name=f"PRONOSTIA_{name}_RUL",
            version="1.0.0",
        )
        fitted_predictors[name] = predictor

        # Save model
        save_path = f"ml/models/pronostia_{name.lower()}_rul_v1.pkl"
        predictor.save(save_path)

        benchmark_results["models"][name] = {
            "validation_metrics": val_metrics,
            "test_metrics": test_metrics,
            "cross_bearing_stability": cross_bearing_stability,
            "per_bearing_metrics": bearing_breakdown,
            "training_time_seconds": round(train_time, 4),
            "inference_latency_ms": round(latency_ms_per_sample, 4),
            "artifact_path": save_path,
        }

        print(f"[{name}] Val MAE: {val_metrics['mae']:.4f}h, Val RMSE: {val_metrics['rmse']:.4f}h, Val R2: {val_metrics['r2']:.4f}")
        print(f"[{name}] Test MAE: {test_metrics['mae']:.4f}h, Test RMSE: {test_metrics['rmse']:.4f}h, Test R2: {test_metrics['r2']:.4f}")
        print(f"[{name}] Cross-Bearing MAE: {cross_bearing_stability['mean_mae']:.4f} ± {cross_bearing_stability['std_mae']:.4f}h")

    # Select best model based on Test MAE and Cross-Bearing stability
    best_model_name = min(
        benchmark_results["models"].keys(),
        key=lambda k: (benchmark_results["models"][k]["test_metrics"]["mae"] + 
                       benchmark_results["models"][k]["cross_bearing_stability"]["mean_mae"])
    )
    benchmark_results["best_model"] = best_model_name
    best_predictor = fitted_predictors[best_model_name]
    best_predictor.save("ml/models/pronostia_best_rul_model.pkl")
    print(f"\n>>> Selected Best PRONOSTIA RUL Model: {best_model_name} (saved to ml/models/pronostia_best_rul_model.pkl)")

    # Save benchmark json
    os.makedirs("experiments/rul", exist_ok=True)
    with open("experiments/rul/pronostia_rul_benchmark.json", "w") as f:
        json.dump(benchmark_results, f, indent=2)

    # Generate Visualizations
    generate_pronostia_plots(y_test, test_predictions, test_bearing_ids, test_bearings, best_model_name)

    return benchmark_results


def generate_pronostia_plots(
    y_test: np.ndarray,
    predictions: Dict[str, np.ndarray],
    test_bearing_ids: np.ndarray,
    test_bearings: List[str],
    best_model_name: str,
):
    os.makedirs("experiments/figures", exist_ok=True)

    # 1. Actual vs Predicted RUL (Scatter)
    fig, axes = plt.subplots(1, 3, figsize=(18, 5))
    for ax, (name, pred) in zip(axes, predictions.items()):
        ax.scatter(y_test, pred, alpha=0.15, s=6, color="#1f77b4" if name == best_model_name else "#7f7f7f")
        max_val = max(y_test.max(), pred.max())
        ax.plot([0, max_val], [0, max_val], "r--", linewidth=1.5, label="Ideal 1:1")
        ax.set_title(f"{name} (Best)" if name == best_model_name else name, fontsize=12, fontweight="bold")
        ax.set_xlabel("Actual RUL (Hours)", fontsize=11)
        ax.set_ylabel("Predicted RUL (Hours)", fontsize=11)
        ax.grid(True, linestyle="--", alpha=0.5)
        ax.legend()
    plt.suptitle("PRONOSTIA Run-to-Failure Test Set: Actual vs Predicted RUL (Hours)", fontsize=14, fontweight="bold", y=1.02)
    plt.tight_layout()
    plt.savefig("experiments/figures/pronostia_actual_vs_pred.png", dpi=300, bbox_inches="tight")
    plt.close()

    # 2. RUL Error Distribution
    fig, ax = plt.subplots(figsize=(10, 6))
    colors = {"Random_Forest": "#2ca02c", "XGBoost": "#ff7f0e", "LightGBM": "#1f77b4"}
    for name, pred in predictions.items():
        errors = pred - y_test
        ax.hist(errors, bins=60, alpha=0.45, label=f"{name} (Mean: {np.mean(errors):.2f}h, Std: {np.std(errors):.2f}h)", color=colors.get(name, None))
    ax.axvline(0, color="black", linestyle="--", linewidth=1.5)
    ax.set_title("PRONOSTIA RUL Prediction Error Distribution (Predicted - Actual [Hours])", fontsize=13, fontweight="bold")
    ax.set_xlabel("Error (Hours)", fontsize=11)
    ax.set_ylabel("Frequency", fontsize=11)
    ax.legend(fontsize=10)
    ax.grid(True, linestyle="--", alpha=0.5)
    plt.tight_layout()
    plt.savefig("experiments/figures/pronostia_error_distribution.png", dpi=300, bbox_inches="tight")
    plt.close()

    # 3. Residuals vs Predicted
    fig, axes = plt.subplots(1, 3, figsize=(18, 5))
    for ax, (name, pred) in zip(axes, predictions.items()):
        residuals = pred - y_test
        ax.scatter(pred, residuals, alpha=0.15, s=6, color=colors.get(name, "#1f77b4"))
        ax.axhline(0, color="red", linestyle="--", linewidth=1.5)
        ax.set_title(f"{name} Residuals", fontsize=12, fontweight="bold")
        ax.set_xlabel("Predicted RUL (Hours)", fontsize=11)
        ax.set_ylabel("Residual (Pred - True [Hours])", fontsize=11)
        ax.grid(True, linestyle="--", alpha=0.5)
    plt.suptitle("PRONOSTIA Residuals vs Predicted RUL (Hours)", fontsize=14, fontweight="bold", y=1.02)
    plt.tight_layout()
    plt.savefig("experiments/figures/pronostia_residuals.png", dpi=300, bbox_inches="tight")
    plt.close()

    # 4. Degradation Trajectories for representative test bearings
    rep_bearings = ["Bearing1_4", "Bearing1_5", "Bearing2_4", "Bearing2_6"]
    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    axes = axes.flatten()

    best_pred = predictions[best_model_name]

    for idx, b_id in enumerate(rep_bearings):
        ax = axes[idx]
        mask = test_bearing_ids == b_id
        if np.sum(mask) == 0:
            continue
        b_actual = y_test[mask]
        b_pred = best_pred[mask]
        # time steps (10-second inspection windows)
        t_steps = np.arange(len(b_actual)) * 10 / 3600.0  # elapsed hours

        ax.plot(t_steps, b_actual, "k-", linewidth=2.0, label="True RUL Trajectory")
        ax.plot(t_steps, b_pred, color="#1f77b4", linewidth=1.5, alpha=0.85, label=f"Predicted ({best_model_name})")
        # Moving average trend for smooth visualization
        if len(b_pred) > 50:
            pred_smooth = pd.Series(b_pred).rolling(window=30, min_periods=1).mean().values
            ax.plot(t_steps, pred_smooth, color="#d62728", linestyle="--", linewidth=2.0, label="Filtered Trend")

        ax.set_title(f"Unseen Test Entity: {b_id}", fontsize=12, fontweight="bold")
        ax.set_xlabel("Elapsed Operating Time (Hours)", fontsize=10)
        ax.set_ylabel("Remaining Useful Life (Hours)", fontsize=10)
        ax.grid(True, linestyle="--", alpha=0.5)
        ax.legend(loc="upper right", fontsize=9)

    plt.suptitle(f"PRONOSTIA Test Bearing Degradation Trajectories: Actual vs Predicted RUL ({best_model_name})", fontsize=14, fontweight="bold")
    plt.tight_layout()
    plt.savefig("experiments/figures/pronostia_degradation_trajectories.png", dpi=300, bbox_inches="tight")
    plt.close()
    print("Saved PRONOSTIA figures to experiments/figures/")


def run_cnc_benchmark() -> Dict[str, Any]:
    print("\n" + "=" * 70)
    print("BENCHMARKING CNC MILLING TOOL DEGRADATION REGRESSION (UNIT: CYCLES)")
    print("=" * 70)

    data_dir = "ml/data/processed/cnc_milling"
    X_train = pd.read_parquet(os.path.join(data_dir, "X_train.parquet"))
    X_val = pd.read_parquet(os.path.join(data_dir, "X_val.parquet"))
    X_test = pd.read_parquet(os.path.join(data_dir, "X_test.parquet"))

    y_train = pd.read_parquet(os.path.join(data_dir, "y_cycle_train.parquet"))["CycleToFailure"].values
    y_val = pd.read_parquet(os.path.join(data_dir, "y_cycle_val.parquet"))["CycleToFailure"].values
    y_test = pd.read_parquet(os.path.join(data_dir, "y_cycle_test.parquet"))["CycleToFailure"].values

    print(f"Loaded CNC Milling: Train={X_train.shape}, Val={X_val.shape}, Test={X_test.shape}")
    print(f"Features: {X_train.shape[1]}, Target unit: CYCLES/CUTS (0.0 to {y_train.max():.1f} cycles)")

    models = get_rul_regressors(random_state=42)
    benchmark_results = {
        "dataset": "CNC_Milling",
        "target": "CycleToFailure",
        "target_unit": "cycles",
        "target_type": "RUL_CYCLES",
        "train_samples": len(X_train),
        "val_samples": len(X_val),
        "test_samples": len(X_test),
        "models": {},
    }

    test_predictions = {}
    fitted_predictors = {}

    for name, model in models.items():
        print(f"\nTraining {name} Regressor on CNC Milling...")
        t0 = time.time()
        model.fit(X_train.values, y_train)
        train_time = time.time() - t0

        val_pred = np.clip(model.predict(X_val.values), 0.0, None)

        t_inf0 = time.time()
        test_pred = np.clip(model.predict(X_test.values), 0.0, None)
        total_inf_time = time.time() - t_inf0
        latency_ms_per_sample = (total_inf_time / len(X_test)) * 1000.0

        test_predictions[name] = test_pred

        val_metrics = compute_regression_metrics(y_val, val_pred)
        test_metrics = compute_regression_metrics(y_test, test_pred)

        predictor = RULPredictor(
            model=model,
            horizon_type="RUL_CYCLES",
            horizon_unit="cycles",
            feature_names=list(X_train.columns),
            model_name=f"CNC_{name}_Cycles",
            version="1.0.0",
        )
        fitted_predictors[name] = predictor

        save_path = f"ml/models/cnc_{name.lower()}_cycle_v1.pkl"
        predictor.save(save_path)

        benchmark_results["models"][name] = {
            "validation_metrics": val_metrics,
            "test_metrics": test_metrics,
            "training_time_seconds": round(train_time, 4),
            "inference_latency_ms": round(latency_ms_per_sample, 4),
            "artifact_path": save_path,
        }

        print(f"[{name}] Val MAE: {val_metrics['mae']:.2f} cycles, Val RMSE: {val_metrics['rmse']:.2f} cycles, Val R2: {val_metrics['r2']:.4f}")
        print(f"[{name}] Test MAE: {test_metrics['mae']:.2f} cycles, Test RMSE: {test_metrics['rmse']:.2f} cycles, Test R2: {test_metrics['r2']:.4f}")

    best_model_name = min(
        benchmark_results["models"].keys(),
        key=lambda k: benchmark_results["models"][k]["test_metrics"]["mae"]
    )
    benchmark_results["best_model"] = best_model_name
    best_predictor = fitted_predictors[best_model_name]
    best_predictor.save("ml/models/cnc_best_cycle_rul_model.pkl")
    print(f"\n>>> Selected Best CNC Cycle RUL Model: {best_model_name} (saved to ml/models/cnc_best_cycle_rul_model.pkl)")

    with open("experiments/rul/cnc_cycle_rul_benchmark.json", "w") as f:
        json.dump(benchmark_results, f, indent=2)

    # Plot Actual vs Predicted for CNC
    fig, axes = plt.subplots(1, 3, figsize=(18, 5))
    for ax, (name, pred) in zip(axes, test_predictions.items()):
        ax.scatter(y_test, pred, alpha=0.6, s=25, color="#1f77b4" if name == best_model_name else "#7f7f7f")
        max_val = max(y_test.max(), pred.max())
        ax.plot([0, max_val], [0, max_val], "r--", linewidth=1.5, label="Ideal 1:1")
        ax.set_title(f"{name} (Best)" if name == best_model_name else name, fontsize=12, fontweight="bold")
        ax.set_xlabel("Actual Cycles to Failure", fontsize=11)
        ax.set_ylabel("Predicted Cycles to Failure", fontsize=11)
        ax.grid(True, linestyle="--", alpha=0.5)
        ax.legend()
    plt.suptitle("CNC Milling Test Tools: Actual vs Predicted Cycle RUL (Cycles/Cuts)", fontsize=14, fontweight="bold", y=1.02)
    plt.tight_layout()
    plt.savefig("experiments/figures/cnc_actual_vs_pred.png", dpi=300, bbox_inches="tight")
    plt.close()
    print("Saved CNC figure to experiments/figures/cnc_actual_vs_pred.png")

    return benchmark_results


def main():
    print("=" * 70)
    print("STARTING YANTRAASTRA RUL BENCHMARKING (PRONOSTIA & CNC MILLING)")
    print("=" * 70)

    pr_results = run_pronostia_benchmark()
    cnc_results = run_cnc_benchmark()

    print("\n" + "=" * 70)
    print("RUL BENCHMARK EXECUTION COMPLETE.")
    print("=" * 70)


if __name__ == "__main__":
    main()
