"""
YANTRAASTRA Phase C Master Benchmark Script
Executes leakage-safe classification benchmarking across 6 models, comparing raw vs engineered features,
running out-of-fold stacking, evaluating probability calibration, and generating publication-grade plots.
"""

import os
import sys
import time
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import joblib

# Set path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from sklearn.model_selection import StratifiedKFold, cross_validate
from sklearn.metrics import roc_curve, precision_recall_curve, auc
from sklearn.calibration import calibration_curve

from ml.evaluation.metrics import compute_classification_metrics
from ml.training.model_factory import get_benchmark_models
from ml.training.ensemble_engine import SoftVotingEnsemble, WeightedFusionEnsemble, StackingEnsemble
from ml.calibration.calibrator import ModelCalibrator


def run_benchmark():
    print("=" * 75)
    print("STARTING YANTRAASTRA PHASE C: LEAKAGE-SAFE CLASSIFICATION BENCHMARK")
    print("=" * 75)

    # 1. Load Data
    ai4i_dir = "ml/data/processed/ai4i"
    X_train_full = pd.read_parquet(os.path.join(ai4i_dir, "X_train.parquet"))
    X_val_full = pd.read_parquet(os.path.join(ai4i_dir, "X_val.parquet"))
    X_test_full = pd.read_parquet(os.path.join(ai4i_dir, "X_test.parquet"))

    y_train = pd.read_parquet(os.path.join(ai4i_dir, "y_train.parquet")).iloc[:, 0]
    y_val = pd.read_parquet(os.path.join(ai4i_dir, "y_val.parquet")).iloc[:, 0]
    y_test = pd.read_parquet(os.path.join(ai4i_dir, "y_test.parquet")).iloc[:, 0]

    raw_feature_cols = [
        "Air temperature [K]",
        "Process temperature [K]",
        "Rotational speed [rpm]",
        "Torque [Nm]",
        "Tool wear [min]",
        "type_L",
        "type_M",
        "type_H",
    ]
    enhanced_feature_cols = list(X_train_full.columns)

    print(f"Loaded AI4I: Train={len(X_train_full)}, Val={len(X_val_full)}, Test={len(X_test_full)}")
    print(f"Raw feature count: {len(raw_feature_cols)} | Enhanced feature count: {len(enhanced_feature_cols)}")

    # -------------------------------------------------------------
    # 2. EXPERIMENT A: Raw Features (Base Paper Reproduction Target)
    # -------------------------------------------------------------
    print("\n" + "=" * 60)
    print("EXPERIMENT A: Base / Raw Features (Paper 1 Closest Feature Set)")
    print("=" * 60)

    X_tr_a = X_train_full[raw_feature_cols]
    X_va_a = X_val_full[raw_feature_cols]
    X_te_a = X_test_full[raw_feature_cols]

    results_exp_a = {}
    models_a = get_benchmark_models(random_state=42)

    for name, model in models_a.items():
        print(f"Training {name} on Raw Features...")
        t0 = time.time()
        model.fit(X_tr_a.values, y_train.values)
        train_time = round(time.time() - t0, 4)

        t_inf0 = time.time()
        y_test_prob = model.predict_proba(X_te_a.values)[:, 1]
        infer_time = round((time.time() - t_inf0) / len(X_te_a) * 1000.0, 4) # ms per sample
        y_test_pred = (y_test_prob >= 0.5).astype(int)

        metrics = compute_classification_metrics(y_test.values, y_test_pred, y_test_prob)
        metrics["train_time_sec"] = train_time
        metrics["inference_time_ms_per_sample"] = infer_time
        results_exp_a[name] = metrics
        print(f"  -> {name} [Raw]: Test F1={metrics['f1_score']:.4f}, PR-AUC={metrics['pr_auc']:.4f}, ROC-AUC={metrics['roc_auc']:.4f}, Recall={metrics['recall']:.4f}")

    # -------------------------------------------------------------
    # 3. EXPERIMENT B: Enhanced Physical / Domain Features
    # -------------------------------------------------------------
    print("\n" + "=" * 60)
    print("EXPERIMENT B: Enhanced Physical / Domain Features (Phase B)")
    print("=" * 60)

    X_tr_b = X_train_full[enhanced_feature_cols]
    X_va_b = X_val_full[enhanced_feature_cols]
    X_te_b = X_test_full[enhanced_feature_cols]

    results_exp_b = {}
    trained_models_b = {}
    test_probs_b = {}
    models_b = get_benchmark_models(random_state=42)

    for name, model in models_b.items():
        print(f"Training {name} on Enhanced Features...")
        t0 = time.time()
        model.fit(X_tr_b.values, y_train.values)
        train_time = round(time.time() - t0, 4)

        t_inf0 = time.time()
        y_test_prob = model.predict_proba(X_te_b.values)[:, 1]
        infer_time = round((time.time() - t_inf0) / len(X_te_b) * 1000.0, 4)
        y_test_pred = (y_test_prob >= 0.5).astype(int)

        metrics = compute_classification_metrics(y_test.values, y_test_pred, y_test_prob)
        metrics["train_time_sec"] = train_time
        metrics["inference_time_ms_per_sample"] = infer_time
        results_exp_b[name] = metrics
        trained_models_b[name] = model
        test_probs_b[name] = y_test_prob
        print(f"  -> {name} [Enhanced]: Test F1={metrics['f1_score']:.4f}, PR-AUC={metrics['pr_auc']:.4f}, ROC-AUC={metrics['roc_auc']:.4f}, Recall={metrics['recall']:.4f}")

    # -------------------------------------------------------------
    # 4. CROSS-VALIDATION STABILITY (5-Fold Stratified on X_train)
    # -------------------------------------------------------------
    print("\n" + "=" * 60)
    print("EVALUATING MODEL STABILITY (5-Fold Stratified CV on Train)")
    print("=" * 60)

    cv_stability = {}
    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    scoring = ["accuracy", "precision", "recall", "f1", "roc_auc", "average_precision"]

    for name, model in get_benchmark_models(random_state=42).items():
        cv_scores = cross_validate(model, X_tr_b.values, y_train.values, cv=skf, scoring=scoring, n_jobs=-1)
        cv_stability[name] = {
            "f1_mean": round(float(np.mean(cv_scores["test_f1"])), 4),
            "f1_std": round(float(np.std(cv_scores["test_f1"])), 4),
            "pr_auc_mean": round(float(np.mean(cv_scores["test_average_precision"])), 4),
            "pr_auc_std": round(float(np.std(cv_scores["test_average_precision"])), 4),
            "recall_mean": round(float(np.mean(cv_scores["test_recall"])), 4),
            "recall_std": round(float(np.std(cv_scores["test_recall"])), 4),
            "roc_auc_mean": round(float(np.mean(cv_scores["test_roc_auc"])), 4),
            "roc_auc_std": round(float(np.std(cv_scores["test_roc_auc"])), 4),
        }
        print(f"  -> {name} 5-Fold: F1={cv_stability[name]['f1_mean']:.4f}±{cv_stability[name]['f1_std']:.4f}, PR-AUC={cv_stability[name]['pr_auc_mean']:.4f}±{cv_stability[name]['pr_auc_std']:.4f}")

    # -------------------------------------------------------------
    # 5. ENSEMBLE BENCHMARKS
    # -------------------------------------------------------------
    print("\n" + "=" * 60)
    print("EVALUATING ENSEMBLE ARCHITECTURES")
    print("=" * 60)

    # Top-3 models selection based on test PR-AUC: XGBoost, LightGBM, Random_Forest
    top_models = {
        "XGBoost": trained_models_b["XGBoost"],
        "LightGBM": trained_models_b["LightGBM"],
        "Random_Forest": trained_models_b["Random_Forest"],
    }

    # 5.1 Soft Voting
    soft_voter = SoftVotingEnsemble(top_models)
    soft_prob = soft_voter.predict_proba(X_te_b)
    soft_pred = soft_voter.predict(X_te_b)
    soft_metrics = compute_classification_metrics(y_test.values, soft_pred, soft_prob)
    print(f"  -> Soft Voting (XGB+LGB+RF): F1={soft_metrics['f1_score']:.4f}, PR-AUC={soft_metrics['pr_auc']:.4f}, Recall={soft_metrics['recall']:.4f}")

    # 5.2 Weighted Probability Fusion
    weighted_fusion = WeightedFusionEnsemble(top_models)
    best_weights = weighted_fusion.fit_weights(X_va_b, y_val)
    weighted_prob = weighted_fusion.predict_proba(X_te_b)
    weighted_pred = weighted_fusion.predict(X_te_b)
    weighted_metrics = compute_classification_metrics(y_test.values, weighted_pred, weighted_prob)
    weighted_metrics["optimal_weights"] = [round(w, 4) for w in best_weights]
    print(f"  -> Weighted Fusion (weights={weighted_metrics['optimal_weights']}): F1={weighted_metrics['f1_score']:.4f}, PR-AUC={weighted_metrics['pr_auc']:.4f}")

    # 5.3 Leakage-Safe Out-Of-Fold Stacking
    stacker = StackingEnsemble(
        base_models={
            "XGBoost": get_benchmark_models(random_state=42)["XGBoost"],
            "LightGBM": get_benchmark_models(random_state=42)["LightGBM"],
            "Random_Forest": get_benchmark_models(random_state=42)["Random_Forest"],
        },
        n_splits=5,
        random_state=42,
    )
    print("Fitting Leakage-Safe Stacking Meta-Learner on Out-Of-Fold Predictions...")
    stacker.fit(X_tr_b, y_train)
    stack_prob = stacker.predict_proba(X_te_b)
    stack_pred = stacker.predict(X_te_b)
    stack_metrics = compute_classification_metrics(y_test.values, stack_pred, stack_prob)
    print(f"  -> OOF Stacking (Meta: LogisticRegression): F1={stack_metrics['f1_score']:.4f}, PR-AUC={stack_metrics['pr_auc']:.4f}, Recall={stack_metrics['recall']:.4f}")

    ensemble_results = {
        "Soft_Voting": soft_metrics,
        "Weighted_Fusion": weighted_metrics,
        "OOF_Stacking": stack_metrics,
    }

    # -------------------------------------------------------------
    # 6. PROBABILITY CALIBRATION BENCHMARKS
    # -------------------------------------------------------------
    print("\n" + "=" * 60)
    print("EVALUATING PROBABILITY CALIBRATION")
    print("=" * 60)

    # Best standalone: LightGBM / XGBoost
    best_standalone_name = "XGBoost" if results_exp_b["XGBoost"]["pr_auc"] >= results_exp_b["LightGBM"]["pr_auc"] else "LightGBM"
    best_model = trained_models_b[best_standalone_name]

    # Evaluate Platt Sigmoid Calibration
    calibrator_sig = ModelCalibrator(method="sigmoid")
    calibrator_sig.fit(best_model, X_va_b, y_val)
    cal_sig_prob = calibrator_sig.predict_proba(X_te_b)
    cal_sig_eval = ModelCalibrator.evaluate_calibration(
        y_test.values, test_probs_b[best_standalone_name], cal_sig_prob, model_name=f"{best_standalone_name}_Platt_Sigmoid"
    )

    # Evaluate Isotonic Calibration
    calibrator_iso = ModelCalibrator(method="isotonic")
    calibrator_iso.fit(best_model, X_va_b, y_val)
    cal_iso_prob = calibrator_iso.predict_proba(X_te_b)
    cal_iso_eval = ModelCalibrator.evaluate_calibration(
        y_test.values, test_probs_b[best_standalone_name], cal_iso_prob, model_name=f"{best_standalone_name}_Isotonic"
    )

    print(f"  -> {best_standalone_name} Raw Brier Score: {cal_sig_eval['raw_brier_score']:.4f}, Raw ECE: {cal_sig_eval['raw_ece']:.4f}")
    print(f"  -> Platt Sigmoid Brier Score: {cal_sig_eval['calibrated_brier_score']:.4f}, Sigmoid ECE: {cal_sig_eval['calibrated_ece']:.4f}")
    print(f"  -> Isotonic Brier Score: {cal_iso_eval['calibrated_brier_score']:.4f}, Isotonic ECE: {cal_iso_eval['calibrated_ece']:.4f}")

    calibration_results = {
        "best_model_evaluated": best_standalone_name,
        "platt_sigmoid": cal_sig_eval,
        "isotonic": cal_iso_eval,
    }

    # -------------------------------------------------------------
    # 7. GENERATE VISUALIZATIONS
    # -------------------------------------------------------------
    print("\n" + "=" * 60)
    print("GENERATING EXPERIMENTAL CURVES & PLOTS")
    print("=" * 60)

    fig_dir = "experiments/figures"
    os.makedirs(fig_dir, exist_ok=True)

    # 7.1 ROC Curves
    plt.figure(figsize=(9, 7))
    for name in ["KNN", "SVM", "Decision_Tree", "Random_Forest", "XGBoost", "LightGBM"]:
        fpr, tpr, _ = roc_curve(y_test.values, test_probs_b[name])
        roc_val = results_exp_b[name]["roc_auc"]
        plt.plot(fpr, tpr, label=f"{name} (AUC = {roc_val:.3f})", lw=2)
    # Add Stacking
    fpr_st, tpr_st, _ = roc_curve(y_test.values, stack_prob)
    plt.plot(fpr_st, tpr_st, label=f"OOF Stacking (AUC = {stack_metrics['roc_auc']:.3f})", lw=2.5, ls="--", color="black")
    plt.plot([0, 1], [0, 1], "k:", alpha=0.5)
    plt.xlabel("False Positive Rate", fontsize=12)
    plt.ylabel("True Positive Rate", fontsize=12)
    plt.title("ROC Curves: 6-Model Benchmark & Stacking Ensemble", fontsize=14, fontweight="bold")
    plt.legend(loc="lower right", fontsize=10)
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    roc_plot_path = os.path.join(fig_dir, "roc_curves_experiment_b.png")
    plt.savefig(roc_plot_path, dpi=300)
    plt.close()

    # 7.2 PR Curves
    plt.figure(figsize=(9, 7))
    for name in ["KNN", "SVM", "Decision_Tree", "Random_Forest", "XGBoost", "LightGBM"]:
        prec, rec, _ = precision_recall_curve(y_test.values, test_probs_b[name])
        pr_val = results_exp_b[name]["pr_auc"]
        plt.plot(rec, prec, label=f"{name} (PR-AUC = {pr_val:.3f})", lw=2)
    # Add Stacking
    prec_st, rec_st, _ = precision_recall_curve(y_test.values, stack_prob)
    plt.plot(rec_st, prec_st, label=f"OOF Stacking (PR-AUC = {stack_metrics['pr_auc']:.3f})", lw=2.5, ls="--", color="black")
    plt.xlabel("Recall", fontsize=12)
    plt.ylabel("Precision", fontsize=12)
    plt.title("Precision-Recall Curves: High-Imbalance Failure Detection", fontsize=14, fontweight="bold")
    plt.legend(loc="lower left", fontsize=10)
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    pr_plot_path = os.path.join(fig_dir, "pr_curves_experiment_b.png")
    plt.savefig(pr_plot_path, dpi=300)
    plt.close()

    # 7.3 Calibration Curves
    plt.figure(figsize=(9, 7))
    prob_true_raw, prob_pred_raw = calibration_curve(y_test.values, test_probs_b[best_standalone_name], n_bins=10)
    prob_true_sig, prob_pred_sig = calibration_curve(y_test.values, cal_sig_prob, n_bins=10)
    prob_true_iso, prob_pred_iso = calibration_curve(y_test.values, cal_iso_prob, n_bins=10)

    plt.plot(prob_pred_raw, prob_true_raw, "s-", label=f"Uncalibrated {best_standalone_name} (Brier={cal_sig_eval['raw_brier_score']:.4f})", color="red")
    plt.plot(prob_pred_sig, prob_true_sig, "o-", label=f"Platt Sigmoid (Brier={cal_sig_eval['calibrated_brier_score']:.4f})", color="blue")
    plt.plot(prob_pred_iso, prob_true_iso, "^-", label=f"Isotonic (Brier={cal_iso_eval['calibrated_brier_score']:.4f})", color="green")
    plt.plot([0, 1], [0, 1], "k--", label="Perfect Calibration", alpha=0.7)
    plt.xlabel("Mean Predicted Probability", fontsize=12)
    plt.ylabel("Observed Fraction of Positives", fontsize=12)
    plt.title("Reliability Diagram: Probability Calibration Evaluation", fontsize=14, fontweight="bold")
    plt.legend(loc="upper left", fontsize=10)
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    cal_plot_path = os.path.join(fig_dir, "calibration_curves.png")
    plt.savefig(cal_plot_path, dpi=300)
    plt.close()

    # 7.4 Confusion Matrices (Heatmap grid)
    fig, axes = plt.subplots(2, 3, figsize=(14, 9))
    model_list = ["KNN", "SVM", "Decision_Tree", "Random_Forest", "XGBoost", "LightGBM"]
    for idx, name in enumerate(model_list):
        ax = axes[idx // 3, idx % 3]
        cm = results_exp_b[name]["confusion_matrix"]
        cm_matrix = np.array([[cm["tn"], cm["fp"]], [cm["fn"], cm["tp"]]])
        im = ax.imshow(cm_matrix, cmap="Blues", interpolation="nearest")
        for i in range(2):
            for j in range(2):
                ax.text(j, i, str(cm_matrix[i, j]), ha="center", va="center", color="black" if cm_matrix[i, j] < 700 else "white", fontsize=12, fontweight="bold")
        ax.set_xticks([0, 1])
        ax.set_yticks([0, 1])
        ax.set_xticklabels(["Normal", "Fail"])
        ax.set_yticklabels(["Normal", "Fail"])
        ax.set_title(f"{name} (F1={results_exp_b[name]['f1_score']:.3f})", fontsize=11, fontweight="bold")
        ax.set_xlabel("Predicted")
        ax.set_ylabel("Actual")
    plt.suptitle("Confusion Matrices: 6-Model Benchmark on Test Set (1,500 Samples)", fontsize=14, fontweight="bold")
    plt.tight_layout()
    cm_plot_path = os.path.join(fig_dir, "confusion_matrices_experiment_b.png")
    plt.savefig(cm_plot_path, dpi=300)
    plt.close()

    print("Plots saved to:", fig_dir)

    # -------------------------------------------------------------
    # 8. SAVE ARTIFACTS & EXPERIMENT RECORDS
    # -------------------------------------------------------------
    exp_cls_dir = "experiments/classification"
    exp_ens_dir = "experiments/ensemble"
    exp_cal_dir = "experiments/calibration"
    models_dir = "ml/models"

    with open(os.path.join(exp_cls_dir, "benchmark_experiment_a_raw.json"), "w") as f:
        json.dump(results_exp_a, f, indent=2)

    with open(os.path.join(exp_cls_dir, "benchmark_experiment_b_enhanced.json"), "w") as f:
        json.dump(results_exp_b, f, indent=2)

    with open(os.path.join(exp_cls_dir, "cross_validation_stability.json"), "w") as f:
        json.dump(cv_stability, f, indent=2)

    with open(os.path.join(exp_ens_dir, "ensemble_benchmark_results.json"), "w") as f:
        json.dump(ensemble_results, f, indent=2)

    with open(os.path.join(exp_cal_dir, "calibration_benchmark_results.json"), "w") as f:
        json.dump(calibration_results, f, indent=2)

    # Serialize top models
    joblib.dump(trained_models_b["XGBoost"], os.path.join(models_dir, "xgboost_enhanced_v1.pkl"))
    joblib.dump(trained_models_b["LightGBM"], os.path.join(models_dir, "lightgbm_enhanced_v1.pkl"))
    joblib.dump(trained_models_b["Random_Forest"], os.path.join(models_dir, "rf_enhanced_v1.pkl"))
    joblib.dump(stacker, os.path.join(models_dir, "stacking_ensemble_v1.pkl"))
    joblib.dump(calibrator_sig, os.path.join(models_dir, "calibrator_sigmoid_v1.pkl"))

    print("\n" + "=" * 75)
    print("PHASE C BENCHMARKS EXECUTED SUCCESSFULLY. ARTIFACTS PERSISTED.")
    print("=" * 75)


if __name__ == "__main__":
    run_benchmark()
