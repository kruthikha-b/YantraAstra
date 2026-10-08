"""
YANTRAASTRA Ensemble Engine
Implements Soft Voting, Weighted Probability Fusion, and Leakage-Safe Out-of-Fold (OOF) Stacking.
"""

from typing import Dict, List, Tuple, Any, Optional
import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedKFold
from sklearn.linear_model import LogisticRegression
from sklearn.base import clone


class SoftVotingEnsemble:
    """Combines base models via unweighted probability averaging."""

    def __init__(self, models: Dict[str, Any]):
        self.models = models

    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
        probas = []
        for name, model in self.models.items():
            prob = model.predict_proba(X.values)[:, 1]
            probas.append(prob)
        return np.mean(probas, axis=0)

    def predict(self, X: pd.DataFrame, threshold: float = 0.5) -> np.ndarray:
        return (self.predict_proba(X) >= threshold).astype(int)


class WeightedFusionEnsemble:
    """Combines base models via weighted probability fusion."""

    def __init__(self, models: Dict[str, Any], weights: Optional[List[float]] = None):
        self.models = models
        self.weights = weights or [1.0 / len(models)] * len(models)

    def fit_weights(self, X_val: pd.DataFrame, y_val: pd.Series) -> List[float]:
        """Finds optimal weights on validation set using simplex grid search."""
        probas = [model.predict_proba(X_val.values)[:, 1] for model in self.models.values()]
        best_f1 = -1.0
        best_weights = self.weights

        # Grid search over simplex for 2 or 3 models
        if len(probas) == 2:
            for w1 in np.linspace(0.1, 0.9, 17):
                w2 = 1.0 - w1
                blend = w1 * probas[0] + w2 * probas[1]
                pred = (blend >= 0.5).astype(int)
                from sklearn.metrics import f1_score
                f1 = f1_score(y_val, pred, zero_division=0)
                if f1 > best_f1:
                    best_f1 = f1
                    best_weights = [w1, w2]
        elif len(probas) == 3:
            for w1 in np.linspace(0.1, 0.8, 8):
                for w2 in np.linspace(0.1, 0.8, 8):
                    if w1 + w2 >= 1.0:
                        continue
                    w3 = 1.0 - w1 - w2
                    blend = w1 * probas[0] + w2 * probas[1] + w3 * probas[2]
                    pred = (blend >= 0.5).astype(int)
                    from sklearn.metrics import f1_score
                    f1 = f1_score(y_val, pred, zero_division=0)
                    if f1 > best_f1:
                        best_f1 = f1
                        best_weights = [w1, w2, w3]

        self.weights = best_weights
        return self.weights

    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
        probas = [model.predict_proba(X.values)[:, 1] for model in self.models.values()]
        blend = np.zeros(len(X))
        for w, p in zip(self.weights, probas):
            blend += w * p
        return blend

    def predict(self, X: pd.DataFrame, threshold: float = 0.5) -> np.ndarray:
        return (self.predict_proba(X) >= threshold).astype(int)


class StackingEnsemble:
    """
    Leakage-Safe Out-Of-Fold Stacking Classifier.
    Base models generate meta-features strictly using Stratified K-Fold CV.
    Meta-learner trains strictly on OOF predictions.
    """

    def __init__(self, base_models: Dict[str, Any], n_splits: int = 5, random_state: int = 42):
        self.base_models_spec = base_models
        self.n_splits = n_splits
        self.random_state = random_state
        self.fitted_base_models: Dict[str, Any] = {}
        self.meta_learner = LogisticRegression(C=1.0, random_state=random_state)
        self.model_names = list(base_models.keys())

    def fit(self, X_train: pd.DataFrame, y_train: pd.Series) -> "StackingEnsemble":
        skf = StratifiedKFold(n_splits=self.n_splits, shuffle=True, random_state=self.random_state)
        oof_preds = np.zeros((len(X_train), len(self.model_names)))

        # 1. Generate strictly out-of-fold predictions
        for fold, (train_idx, val_idx) in enumerate(skf.split(X_train, y_train)):
            X_tr, y_tr = X_train.iloc[train_idx], y_train.iloc[train_idx]
            X_va = X_train.iloc[val_idx]

            for m_idx, (name, model) in enumerate(self.base_models_spec.items()):
                fold_model = clone(model)
                fold_model.fit(X_tr.values, y_tr.values)
                oof_preds[val_idx, m_idx] = fold_model.predict_proba(X_va.values)[:, 1]

        # 2. Train meta-learner on OOF predictions
        self.meta_learner.fit(oof_preds, y_train.values)

        # 3. Fit base models on full training data
        for name, model in self.base_models_spec.items():
            full_model = clone(model)
            full_model.fit(X_train.values, y_train.values)
            self.fitted_base_models[name] = full_model

        return self

    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
        meta_features = np.zeros((len(X), len(self.model_names)))
        for m_idx, (name, model) in enumerate(self.fitted_base_models.items()):
            meta_features[:, m_idx] = model.predict_proba(X.values)[:, 1]
        return self.meta_learner.predict_proba(meta_features)[:, 1]

    def predict(self, X: pd.DataFrame, threshold: float = 0.5) -> np.ndarray:
        return (self.predict_proba(X) >= threshold).astype(int)
