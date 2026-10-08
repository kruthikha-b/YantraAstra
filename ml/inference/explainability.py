"""
YANTRAASTRA Production Explainability Service (SHAP)
Computes local feature attributions using TreeSHAP on production tree ensembles.
Strictly frames outputs as mathematical model contributions rather than physical root causes.
"""

from typing import Dict, Any, List, Optional, Union
import shap
import numpy as np
import pandas as pd


class ModelExplainabilityService:
    """
    Computes and ranks feature contributions for individual telemetry predictions using TreeSHAP.
    Caches tree structures on initialization for low-latency operational inference.
    """

    DISCLAIMER = (
        "SHAP values reflect model-internal feature contributions towards the predicted score. "
        "They do NOT constitute causal physical root cause analysis."
    )

    def __init__(self, model: Any, feature_names: List[str]):
        self.model = model
        self.feature_names = feature_names
        # Cache TreeExplainer to avoid re-parsing trees per request
        self.explainer = shap.TreeExplainer(self.model)

    def explain_prediction(
        self,
        X_scaled: Union[pd.DataFrame, np.ndarray],
        top_k: int = 5,
    ) -> Dict[str, Any]:
        """
        Calculates local SHAP contributions for a single instance or row.

        Returns:
            Dictionary with ranked feature contributions and methodological disclaimer.
        """
        if isinstance(X_scaled, pd.DataFrame):
            df_inst = X_scaled[self.feature_names].iloc[[0]]
            X_mat = df_inst.values
            feat_vals = df_inst.iloc[0].to_dict()
        else:
            X_mat = np.asarray(X_scaled).reshape(1, -1)
            feat_vals = {self.feature_names[i]: float(X_mat[0, i]) for i in range(len(self.feature_names))}

        # Compute SHAP values
        raw_shap = self.explainer.shap_values(X_mat)

        # Handle differences across SHAP versions (list of arrays for classes vs 2D array)
        if isinstance(raw_shap, list):
            # Binary classification: class 1 is failure risk
            shap_vec = raw_shap[1][0] if len(raw_shap) > 1 else raw_shap[0][0]
        elif isinstance(raw_shap, np.ndarray):
            if raw_shap.ndim == 3:  # (n_samples, n_features, n_classes)
                shap_vec = raw_shap[0, :, 1]
            elif raw_shap.ndim == 2:
                shap_vec = raw_shap[0]
            else:
                shap_vec = raw_shap
        else:
            shap_vec = np.asarray(raw_shap)

        # Base expected value
        ev = self.explainer.expected_value
        if isinstance(ev, (list, np.ndarray)):
            base_val = float(ev[1] if len(ev) > 1 else ev[0])
        else:
            base_val = float(ev)

        # Format and rank feature contributions
        contributions = []
        for i, name in enumerate(self.feature_names):
            s_val = float(shap_vec[i])
            val = float(feat_vals[name])
            direction = "INCREASES_FAILURE_RISK" if s_val > 0 else "DECREASES_FAILURE_RISK"
            contributions.append({
                "feature_name": name,
                "feature_value": round(val, 4),
                "shap_contribution": round(s_val, 4),
                "abs_contribution": abs(s_val),
                "direction": direction,
            })

        # Sort by absolute SHAP attribution descending
        contributions.sort(key=lambda item: item["abs_contribution"], reverse=True)

        ranked = []
        for rank_idx, item in enumerate(contributions[:top_k], start=1):
            ranked.append({
                "rank": rank_idx,
                "feature_name": item["feature_name"],
                "feature_value": item["feature_value"],
                "shap_contribution": item["shap_contribution"],
                "direction": item["direction"],
                "interpretation": f"Feature contributing rank #{rank_idx} to the model prediction.",
            })

        return {
            "base_expected_value": round(base_val, 4),
            "top_contributors": ranked,
            "all_contributions": {c["feature_name"]: c["shap_contribution"] for c in contributions},
            "methodology_disclaimer": self.DISCLAIMER,
        }
