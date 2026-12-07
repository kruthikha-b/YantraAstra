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
from sklearn.metrics import roc_curve, precision_recall_curve, auc, brier_score_loss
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

        # Validation evaluation (for model selection / validation audit)
        y_val_prob = model.predict_proba(X_va_a.values)[:, 1]
        y_val_pred = (y_val_prob >= 0.5).astype(int)
        val_metrics = compute_classification_metrics(y_val.values, y_val_pred, y_val_prob)

        # Untouched test set evaluation (strictly for final benchmarking)
        t_inf0 = time.time()
        y_test_prob = model.predict_proba(X_te_a.values)[:, 1]
        infer_time = round((time.time() - t_inf0) / len(X_te_a) * 1000.0, 4) # ms per sample
        y_test_pred = (y_test_prob >= 0.5).astype(int)

        metrics = compute_classification_metrics(y_test.values, y_test_pred, y_test_prob)
        metrics["train_time_sec"] = train_time
        metrics["inference_time_ms_per_sample"] = infer_time
        metrics["val_pr_auc"] = val_metrics["pr_auc"]
        metrics["val_f1_score"] = val_metrics["f1_score"]
        results_exp_a[name] = metrics
        print(f"  -> {name} [Raw]: Val PR-AUC={val_metrics['pr_auc']:.4f}, Val F1={val_metrics['f1_score']:.4f} | Test PR-AUC={metrics['pr_auc']:.4f}, Test F1={metrics['f1_score']:.4f}")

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
    val_metrics_exp_b = {}
    trained_models_b = {}
    test_probs_b = {}
    val_probs_b = {}
    models_b = get_benchmark_models(random_state=42)

    for name, model in models_b.items():
        print(f"Training {name} on Enhanced Features...")
        t0 = time.time()
        model.fit(X_tr_b.values, y_train.values)
        train_time = round(time.time() - t0, 4)

        # 1. Validation set evaluation (Used STRICTLY for all model selection decisions)
        y_val_prob = model.predict_proba(X_va_b.values)[:, 1]
        y_val_pred = (y_val_prob >= 0.5).astype(int)
        val_metrics = compute_classification_metrics(y_val.values, y_val_pred, y_val_prob)
        val_metrics["train_time_sec"] = train_time
        val_metrics_exp_b[name] = val_metrics
        val_probs_b[name] = y_val_prob

        # 2. Untouched test set evaluation (Strictly for final reporting)
        t_inf0 = time.time()
        y_test_prob = model.predict_proba(X_te_b.values)[:, 1]
        infer_time = round((time.time() - t_inf0) / len(X_te_b) * 1000.0, 4)
        y_test_pred = (y_test_prob >= 0.5).astype(int)

        metrics = compute_classification_metrics(y_test.values, y_test_pred, y_test_prob)
        metrics["train_time_sec"] = train_time
        metrics["inference_time_ms_per_sample"] = infer_time
        metrics["val_pr_auc"] = val_metrics["pr_auc"]
        metrics["val_f1_score"] = val_metrics["f1_score"]
        results_exp_b[name] = metrics
        trained_models_b[name] = model
        test_probs_b[name] = y_test_prob
        print(f"  -> {name} [Enhanced]: Val PR-AUC={val_metrics['pr_auc']:.4f}, Val F1={val_metrics['f1_score']:.4f} | Test PR-AUC={metrics['pr_auc']:.4f}, Test F1={metrics['f1_score']:.4f}")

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
    print("EVALUATING ENSEMBLE ARCHITECTURES (SELECTION ON VALIDATION SET)")
    print("=" * 60)

    # DYNAMIC MODEL SELECTION FOR ENSEMBLES:
    # Models are ranked and selected strictly on VALIDATION set PR-AUC.
    # The untouched test set is never inspected or snooped for inclusion decisions.
    ranked_by_val_prauc = sorted(
        val_metrics_exp_b.items(),
        key=lambda item: item[1]["pr_auc"],
        reverse=True,
    )
    selected_top_names = [name for name, _ in ranked_by_val_prauc[:3]]
    print("Models selected for ensemble inclusion based strictly on Validation PR-AUC:")
    for rank, (m_name, m_val) in enumerate(ranked_by_val_prauc[:3], 1):
        print(f"  {rank}. {m_name}: Val PR-AUC = {m_val['pr_auc']:.4f} (Val F1 = {m_val['f1_score']:.4f})")

    top_models = {name: trained_models_b[name] for name in selected_top_names}

    # 5.1 Soft Voting
    soft_voter = SoftVotingEnsemble(top_models)
    # Validation evaluation
    soft_val_prob = soft_voter.predict_proba(X_va_b)
    soft_val_pred = soft_voter.predict(X_va_b)
    soft_val_metrics = compute_classification_metrics(y_val.values, soft_val_pred, soft_val_prob)
    # Final evaluation on untouched test set
    soft_prob = soft_voter.predict_proba(X_te_b)
    soft_pred = soft_voter.predict(X_te_b)
    soft_metrics = compute_classification_metrics(y_test.values, soft_pred, soft_prob)
    soft_metrics["val_pr_auc"] = soft_val_metrics["pr_auc"]
    soft_metrics["val_f1_score"] = soft_val_metrics["f1_score"]
    print(f"  -> Soft Voting ({'+'.join(selected_top_names)}): Val PR-AUC={soft_val_metrics['pr_auc']:.4f} | Test PR-AUC={soft_metrics['pr_auc']:.4f}, Test F1={soft_metrics['f1_score']:.4f}")

    # 5.2 Weighted Probability Fusion
    weighted_fusion = WeightedFusionEnsemble(top_models)
    best_weights = weighted_fusion.fit_weights(X_va_b, y_val)
    # Validation evaluation
    weighted_val_prob = weighted_fusion.predict_proba(X_va_b)
    weighted_val_pred = weighted_fusion.predict(X_va_b)
    weighted_val_metrics = compute_classification_metrics(y_val.values, weighted_val_pred, weighted_val_prob)
    # Final evaluation on untouched test set
    weighted_prob = weighted_fusion.predict_proba(X_te_b)
    weighted_pred = weighted_fusion.predict(X_te_b)
    weighted_metrics = compute_classification_metrics(y_test.values, weighted_pred, weighted_prob)
    weighted_metrics["optimal_weights"] = [round(w, 4) for w in best_weights]
    weighted_metrics["val_pr_auc"] = weighted_val_metrics["pr_auc"]
    weighted_metrics["val_f1_score"] = weighted_val_metrics["f1_score"]
    print(f"  -> Weighted Fusion (weights={weighted_metrics['optimal_weights']}): Val PR-AUC={weighted_val_metrics['pr_auc']:.4f} | Test PR-AUC={weighted_metrics['pr_auc']:.4f}, Test F1={weighted_metrics['f1_score']:.4f}")

    # 5.3 Leakage-Safe Out-Of-Fold Stacking
    stacker_base_dict = {
        name: get_benchmark_models(random_state=42)[name]
        for name in selected_top_names
    }
    stacker = StackingEnsemble(
        base_models=stacker_base_dict,
        n_splits=5,
        random_state=42,
    )
    print("Fitting Leakage-Safe Stacking Meta-Learner on Out-Of-Fold Predictions...")
    stacker.fit(X_tr_b, y_train)
    # Validation evaluation
    stack_val_prob = stacker.predict_proba(X_va_b)
    stack_val_pred = stacker.predict(X_va_b)
    stack_val_metrics = compute_classification_metrics(y_val.values, stack_val_pred, stack_val_prob)
    # Final evaluation on untouched test set
    stack_prob = stacker.predict_proba(X_te_b)
    stack_pred = stacker.predict(X_te_b)
    stack_metrics = compute_classification_metrics(y_test.values, stack_pred, stack_prob)
    stack_metrics["val_pr_auc"] = stack_val_metrics["pr_auc"]
    stack_metrics["val_f1_score"] = stack_val_metrics["f1_score"]
    print(f"  -> OOF Stacking (Meta: LogisticRegression): Val PR-AUC={stack_val_metrics['pr_auc']:.4f} | Test PR-AUC={stack_metrics['pr_auc']:.4f}, Test F1={stack_metrics['f1_score']:.4f}")

    ensemble_results = {
        "selected_base_models": selected_top_names,
        "Soft_Voting": soft_metrics,
        "Weighted_Fusion": weighted_metrics,
        "OOF_Stacking": stack_metrics,
    }

    # -------------------------------------------------------------
    # 6. PROBABILITY CALIBRATION BENCHMARKS
    # -------------------------------------------------------------
    print("\n" + "=" * 60)
    print("EVALUATING PROBABILITY CALIBRATION (DECISION ON VALIDATION SET)")
    print("=" * 60)

    # Model selection for calibration: choose best standalone model strictly based on VALIDATION PR-AUC
    best_standalone_name = selected_top_names[0]
    best_model = trained_models_b[best_standalone_name]
    print(f"Best standalone model selected via Validation PR-AUC: {best_standalone_name} (Val PR-AUC={val_metrics_exp_b[best_standalone_name]['pr_auc']:.4f})")

    # Evaluate calibration methods on validation set via 5-fold cross-validation
    # to decide between Platt Sigmoid vs Isotonic without touching test set
    skf_cal = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    cal_val_metrics = {}

    for method in ["sigmoid", "isotonic"]:
        oof_cal_val_probs = np.zeros(len(y_val))
        for tr_idx, va_idx in skf_cal.split(X_va_b, y_val):
            cal_fold = ModelCalibrator(method=method)
            cal_fold.fit(best_model, X_va_b.iloc[tr_idx], y_val.iloc[tr_idx])
            oof_cal_val_probs[va_idx] = cal_fold.predict_proba(X_va_b.iloc[va_idx])

        brier_v = float(brier_score_loss(y_val.values, oof_cal_val_probs))
        from ml.evaluation.metrics import compute_ece
        ece_v = compute_ece(y_val.values, oof_cal_val_probs, n_bins=10)
        cal_val_metrics[method] = {
            "val_brier_score": round(brier_v, 4),
            "val_ece": round(ece_v, 4),
        }
        print(f"  -> Validation Calibration Decision [{method}]: Val Brier={brier_v:.4f}, Val ECE={ece_v:.4f}")

    # Decision: select calibration method with lowest validation Brier score
    selected_cal_method = min(cal_val_metrics.keys(), key=lambda m: cal_val_metrics[m]["val_brier_score"])
    print(f"Selected Calibration Method based on Validation Brier Score: {selected_cal_method.upper()}")

    # Fit calibrators on the full validation set
    calibrator_sig = ModelCalibrator(method="sigmoid").fit(best_model, X_va_b, y_val)
    calibrator_iso = ModelCalibrator(method="isotonic").fit(best_model, X_va_b, y_val)

    # Final evaluation of calibration on the UNTOUCHED TEST SET
    cal_sig_prob = calibrator_sig.predict_proba(X_te_b)
    cal_sig_eval = ModelCalibrator.evaluate_calibration(
        y_test.values, test_probs_b[best_standalone_name], cal_sig_prob, model_name=f"{best_standalone_name}_Platt_Sigmoid"
    )
    cal_sig_eval["validation_decision_metrics"] = cal_val_metrics["sigmoid"]

    cal_iso_prob = calibrator_iso.predict_proba(X_te_b)
    cal_iso_eval = ModelCalibrator.evaluate_calibration(
        y_test.values, test_probs_b[best_standalone_name], cal_iso_prob, model_name=f"{best_standalone_name}_Isotonic"
    )
    cal_iso_eval["validation_decision_metrics"] = cal_val_metrics["isotonic"]

    print(f"  -> Final Test Set Evaluation:")
    print(f"     Raw {best_standalone_name} Test Brier: {cal_sig_eval['raw_brier_score']:.4f}, Test ECE: {cal_sig_eval['raw_ece']:.4f}")
    print(f"     Platt Sigmoid Test Brier: {cal_sig_eval['calibrated_brier_score']:.4f}, Test ECE: {cal_sig_eval['calibrated_ece']:.4f}")
    print(f"     Isotonic Test Brier: {cal_iso_eval['calibrated_brier_score']:.4f}, Test ECE: {cal_iso_eval['calibrated_ece']:.4f}")

    calibration_results = {
        "best_model_evaluated": best_standalone_name,
        "selected_method_via_val": selected_cal_method,
        "validation_calibration_decision": cal_val_metrics,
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

    with open(os.path.join(exp_cls_dir, "benchmark_experiment_b_val.json"), "w") as f:
        json.dump(val_metrics_exp_b, f, indent=2)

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
