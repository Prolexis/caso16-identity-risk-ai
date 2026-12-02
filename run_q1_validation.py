"""Auditoría experimental, reproducibilidad y validación cruzada Q1 de OrphanHunter (CASO16).

Script aislado de solo lectura sobre el código original.
Evita cualquier data leakage encapsulando SimpleImputer y StandardScaler dentro de
sklearn.pipeline.Pipeline en cada pliegue de entrenamiento.
"""
from __future__ import annotations

import hashlib
import json
from datetime import date
from pathlib import Path
import time
import warnings

import numpy as np
import optuna
import pandas as pd
from sklearn.base import clone
from sklearn.ensemble import IsolationForest, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    confusion_matrix,
    f1_score,
    matthews_corrcoef,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import StratifiedKFold, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
import xgboost as xgb

import data_layer as dl
import security
import xai

warnings.filterwarnings("ignore")
optuna.logging.set_verbosity(optuna.logging.WARNING)

SEED = 42
CLASSES = ["Alto", "Bajo", "Crítico", "Medio"]
FEATURE_NAMES = [
    "active",
    "is_admin",
    "justification_verified",
    "is_duplicate",
    "password_never_expires",
    "is_service",
    "days_inactive",
    "days_since_review",
    "role_count",
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _days(value, today: date) -> float:
    if value is None or str(value).strip() in ("NaT", "nan", "None", ""):
        return np.nan
    try:
        return float(max(0, (today - date.fromisoformat(str(value)[:10])).days))
    except Exception:
        return np.nan


def extract_feature_matrix(rows: list[dict], reference_date: date | None = None) -> np.ndarray:
    today = reference_date or date.today()
    matrix = []
    for r in rows:
        roles_str = str(r.get("privileged_roles") or "")
        role_count = float(len([x for x in roles_str.split("|") if x.strip()]))
        is_svc = 1.0 if str(r.get("account_type", "")).lower() == "service" else 0.0
        matrix.append([
            1.0 if r.get("active", True) else 0.0,
            1.0 if r.get("is_admin", False) else 0.0,
            1.0 if r.get("justification_verified", False) else 0.0,
            1.0 if r.get("is_duplicate", False) else 0.0,
            1.0 if r.get("password_never_expires", False) else 0.0,
            is_svc,
            _days(r.get("last_activity"), today),
            _days(r.get("review_at"), today),
            role_count,
        ])
    return np.asarray(matrix, dtype=float)


def compute_all_metrics(y_true: np.ndarray, y_pred: np.ndarray, y_prob: np.ndarray, classes: list[str]) -> dict:
    acc = float(accuracy_score(y_true, y_pred))
    prec_mac = float(precision_score(y_true, y_pred, labels=classes, average="macro", zero_division=0))
    rec_mac = float(recall_score(y_true, y_pred, labels=classes, average="macro", zero_division=0))
    f1_mac = float(f1_score(y_true, y_pred, labels=classes, average="macro", zero_division=0))
    f1_wei = float(f1_score(y_true, y_pred, labels=classes, average="weighted", zero_division=0))
    mcc = float(matthews_corrcoef(y_true, y_pred))

    aucs, aps = [], []
    for i, c in enumerate(classes):
        bin_y = (y_true == c).astype(int)
        if len(np.unique(bin_y)) > 1:
            aucs.append(float(roc_auc_score(bin_y, y_prob[:, i])))
            aps.append(float(average_precision_score(bin_y, y_prob[:, i])))
    roc_auc = float(np.mean(aucs)) if len(aucs) == len(classes) else np.nan
    pr_auc = float(np.mean(aps)) if len(aps) == len(classes) else np.nan

    return {
        "accuracy": acc,
        "precision_macro": prec_mac,
        "recall_macro": rec_mac,
        "f1_macro": f1_mac,
        "f1_weighted": f1_wei,
        "mcc": mcc,
        "roc_auc": roc_auc,
        "pr_auc": pr_auc,
    }


def bootstrap_ci_metrics(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    y_prob: np.ndarray,
    classes: list[str],
    n_resamples: int = 1000,
    seed: int = SEED,
) -> dict[str, tuple[float, float]]:
    rng = np.random.default_rng(seed)
    n = len(y_true)
    buckets: dict[str, list[float]] = {
        k: [] for k in ["accuracy", "precision_macro", "recall_macro", "f1_macro", "f1_weighted", "mcc", "roc_auc", "pr_auc"]
    }
    for _ in range(n_resamples):
        idx = rng.integers(0, n, n)
        m = compute_all_metrics(y_true[idx], y_pred[idx], y_prob[idx], classes)
        for k, v in m.items():
            if not np.isnan(v):
                buckets[k].append(v)
    cis = {}
    for k, vals in buckets.items():
        if vals:
            lo, hi = np.quantile(vals, [0.025, 0.975])
            cis[k] = (float(lo), float(hi))
        else:
            cis[k] = (np.nan, np.nan)
    return cis


def format_cm_markdown(cm: np.ndarray, classes: list[str], normalized: bool = False) -> str:
    header = "| Real \\ Pred | " + " | ".join(classes) + " |"
    sep = "| :--- | " + " | ".join([":---:" for _ in classes]) + " |"
    rows = [header, sep]
    for i, c in enumerate(classes):
        if normalized:
            vals = [f"{v:.3f}" for v in cm[i]]
        else:
            vals = [str(int(v)) for v in cm[i]]
        rows.append(f"| **{c}** | " + " | ".join(vals) + " |")
    return "\n".join(rows)


def evaluate_rules_counts(rows: list[dict]) -> dict:
    today = date.today()
    counts = {r: 0 for r in dl.RULES}
    evidence_counts = {r: {"confirmed": 0, "potential": 0} for r in dl.RULES}
    for row in rows:
        score = dl.compute_score(row)
        last = row.get("last_activity")
        if isinstance(last, str):
            last = date.fromisoformat(last[:10])
        inactive_days = None if last is None else (today - last).days
        if last is None:
            counts["R01"] += 1
            evidence_counts["R01"]["potential"] += 1
        elif inactive_days >= 90:
            counts["R01"] += 1
            evidence_counts["R01"]["confirmed"] += 1
        if row.get("is_admin") and not row.get("justification_verified"):
            counts["R02"] += 1
            evidence_counts["R02"]["confirmed"] += 1
        if row.get("is_admin") and row.get("is_duplicate"):
            counts["R03"] += 1
            evidence_counts["R03"]["potential"] += 1
        if row.get("account_type") == "service" and row.get("password_never_expires"):
            counts["R04"] += 1
            evidence_counts["R04"]["confirmed"] += 1
        u_roles = [x.strip() for x in str(row.get("privileged_roles") or "").split("|") if x.strip()]
        if any(x not in dl.ALLOWED_PRIVILEGES for x in u_roles):
            counts["R05"] += 1
            evidence_counts["R05"]["confirmed"] += 1
        review = row.get("review_at")
        if isinstance(review, str):
            review = date.fromisoformat(review[:10])
        if score >= 60 and (review is None or (today - review).days > 90):
            counts["R06"] += 1
            evidence_counts["R06"]["potential"] += 1
    return {"counts": counts, "evidence": evidence_counts, "total": sum(counts.values())}


def build_rf_pipeline(params: dict) -> Pipeline:
    return Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler()),
        ("clf", RandomForestClassifier(
            n_estimators=int(params["n_estimators"]),
            max_depth=int(params["max_depth"]),
            min_samples_leaf=int(params["min_samples_leaf"]),
            min_samples_split=int(params["min_samples_split"]),
            max_features="sqrt",
            class_weight="balanced",
            random_state=SEED,
            n_jobs=1,
        )),
    ])


def build_xgb_pipeline(params: dict) -> Pipeline:
    return Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler()),
        ("clf", xgb.XGBClassifier(
            n_estimators=int(params.get("n_estimators", 300)),
            max_depth=int(params["max_depth"]),
            learning_rate=float(params["learning_rate"]),
            subsample=float(params["subsample"]),
            colsample_bytree=float(params["colsample_bytree"]),
            reg_lambda=float(params["reg_lambda"]),
            random_state=SEED,
            eval_metric="mlogloss",
            n_jobs=1,
        )),
    ])


def tune_rf_optuna(X_tr, y_tr, X_val, y_val, n_trials: int = 15, seed: int = SEED) -> dict:
    study = optuna.create_study(direction="maximize", sampler=optuna.samplers.TPESampler(seed=seed))
    def objective(trial: optuna.Trial) -> float:
        params = {
            "n_estimators": trial.suggest_int("n_estimators", 100, 600, step=50),
            "max_depth": trial.suggest_int("max_depth", 4, 24),
            "min_samples_leaf": trial.suggest_int("min_samples_leaf", 1, 10),
            "min_samples_split": trial.suggest_int("min_samples_split", 2, 20),
        }
        pipe = build_rf_pipeline(params)
        pipe.fit(X_tr, y_tr)
        preds = pipe.predict(X_val)
        return float(f1_score(y_val, preds, average="macro", zero_division=0))
    study.optimize(objective, n_trials=n_trials)
    return study.best_params


def tune_xgb_optuna(X_tr, y_tr_int, X_val, y_val_int, n_trials: int = 15, seed: int = SEED) -> dict:
    study = optuna.create_study(direction="maximize", sampler=optuna.samplers.TPESampler(seed=seed))
    def objective(trial: optuna.Trial) -> float:
        params = {
            "n_estimators": 300,
            "max_depth": trial.suggest_int("max_depth", 3, 10),
            "learning_rate": trial.suggest_float("learning_rate", 0.01, 0.2, log=True),
            "subsample": trial.suggest_float("subsample", 0.6, 1.0),
            "colsample_bytree": trial.suggest_float("colsample_bytree", 0.6, 1.0),
            "reg_lambda": trial.suggest_float("reg_lambda", 1e-3, 20.0, log=True),
        }
        pipe = build_xgb_pipeline(params)
        pipe.fit(X_tr, y_tr_int)
        preds = pipe.predict(X_val)
        return float(f1_score(y_val_int, preds, average="macro", zero_division=0))
    study.optimize(objective, n_trials=n_trials)
    return study.best_params


def precision_at_k(scores: np.ndarray, y_binary: np.ndarray, k: int) -> float:
    order = np.argsort(scores)[::-1][:k]
    return float(np.mean(y_binary[order]))


def main() -> None:
    t0 = time.time()
    lines: list[str] = []
    def log(msg: str = "") -> None:
        print(msg)
        lines.append(msg)

    log("# AUDITORÍA EXPERIMENTAL, REPRODUCIBILIDAD Y VALIDACIÓN CRUZADA Q1 — ORPHANHUNTER (CASO16)\n")

    # =========================================================================
    # 1. HUELLA CRIPTOGRÁFICA Y AUDITORÍA DE DATOS
    # =========================================================================
    csv_path = Path("data/sharphound_public_dataset.csv")
    csv_sha256 = sha256_file(csv_path)
    csv_df = pd.read_csv(csv_path)

    acct_df = dl.account_frame()
    rows = acct_df.to_dict("records")
    scores = np.array([dl.compute_score(r) for r in rows], dtype=float)
    y_labels = np.array([dl.classify_risk(int(s)) for s in scores])
    X = extract_feature_matrix(rows)

    cls_counts = {c: int((y_labels == c).sum()) for c in CLASSES}
    rule_audit = evaluate_rules_counts(rows)

    log("## 1. Huella Criptográfica y Auditoría de Datos\n")
    log(f"- **Archivo dataset principal:** `{csv_path.as_posix()}`")
    log(f"- **SHA-256 completo (64 caracteres):** `{csv_sha256}`")
    log(f"- **Dimensiones CSV:** `{csv_df.shape[0]}` filas × `{csv_df.shape[1]}` columnas")
    log(f"- **Dimensiones tabla `directory_accounts` (`data/caso16.db`):** `{acct_df.shape[0]}` filas × `{acct_df.shape[1]}` columnas")
    log("- **Construcción de la variable objetivo (`target`):** En `training_engine.py` (`get_severity`) y `data_layer.py` (`classify_risk`), la etiqueta proviene de discretizar el puntaje determinista `risk_score` (calculado por `compute_score(row)` en `[0, 100]`) en 4 clases ordinales: `Crítico` (`>= 80`), `Alto` (`60–79`), `Medio` (`35–59`) y `Bajo` (`0–34`). No entra `risk_score` ni ninguna salida de regla en la matriz de características `X` (9 variables).\n")

    log("| Clase (`target`) | Conteo Exacto ($n=113$) | Porcentaje |")
    log("| :--- | :---: | :---: |")
    for c in ["Crítico", "Alto", "Medio", "Bajo"]:
        cnt = cls_counts[c]
        log(f"| **{c}** | {cnt} | {cnt / len(rows) * 100:.2f}% |")

    log("\n### Activación de Reglas R01–R06 y Severidad Asignada\n")
    log("| Regla | Descripción | Severidad (`SEVERITY_BY_RULE`) | Activaciones Totales | Confirmadas | Potenciales |")
    log("| :---: | :--- | :---: | :---: | :---: | :---: |")
    for r_id in ["R01", "R02", "R03", "R04", "R05", "R06"]:
        title = dl.RULES[r_id][0]
        sev = dl.SEVERITY_BY_RULE[r_id]
        tot = rule_audit["counts"][r_id]
        conf = rule_audit["evidence"][r_id]["confirmed"]
        pot = rule_audit["evidence"][r_id]["potential"]
        log(f"| **{r_id}** | {title} | **{sev}** | {tot} | {conf} | {pot} |")
    log(f"\n- **Total de hallazgos evaluados:** `{rule_audit['total']}`\n")

    # =========================================================================
    # 2. REPRODUCCIÓN DE LA PARTICIÓN ORIGINAL (79 / 17 / 17, SEED=42)
    # =========================================================================
    idx = np.arange(len(rows))
    tr_idx, temp_idx = train_test_split(idx, test_size=0.30, random_state=SEED, stratify=y_labels, shuffle=True)
    val_idx, te_idx = train_test_split(temp_idx, test_size=0.50, random_state=SEED, stratify=y_labels[temp_idx], shuffle=True)

    X_tr, y_tr = X[tr_idx], y_labels[tr_idx]
    X_val, y_val = X[val_idx], y_labels[val_idx]
    X_te, y_te = X[te_idx], y_labels[te_idx]

    cls_to_int = {c: i for i, c in enumerate(CLASSES)}
    y_tr_int = np.array([cls_to_int[c] for c in y_tr])
    y_val_int = np.array([cls_to_int[c] for c in y_val])

    best_rf_params = tune_rf_optuna(X_tr, y_tr, X_val, y_val, n_trials=15, seed=SEED)
    rf_pipe = build_rf_pipeline(best_rf_params)
    rf_pipe.fit(X_tr, y_tr)
    rf_te_pred = rf_pipe.predict(X_te)
    rf_te_prob = rf_pipe.predict_proba(X_te)
    rf_te_metrics = compute_all_metrics(y_te, rf_te_pred, rf_te_prob, CLASSES)
    rf_te_cm = confusion_matrix(y_te, rf_te_pred, labels=CLASSES)

    best_xgb_params = tune_xgb_optuna(X_tr, y_tr_int, X_val, y_val_int, n_trials=15, seed=SEED)
    xgb_pipe = build_xgb_pipeline(best_xgb_params)
    xgb_pipe.fit(X_tr, y_tr_int)
    xgb_te_pred_int = xgb_pipe.predict(X_te)
    xgb_te_pred = np.array([CLASSES[i] for i in xgb_te_pred_int])
    xgb_te_prob = xgb_pipe.predict_proba(X_te)
    xgb_te_metrics = compute_all_metrics(y_te, xgb_te_pred, xgb_te_prob, CLASSES)
    xgb_te_cm = confusion_matrix(y_te, xgb_te_pred, labels=CLASSES)

    m3_pipe = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler()),
        ("iso", IsolationForest(n_estimators=300, max_samples="auto", contamination="auto", max_features=1.0, random_state=SEED)),
    ])
    m3_pipe.fit(X_tr)

    log("## 2. Reproducción de la Partición Original (79 / 17 / 17, `random_state=42`)\n")
    log(f"- **Partición:** Train = `{len(tr_idx)}` | Val = `{len(val_idx)}` | Test = `{len(te_idx)}`")
    log(f"- **M1 (Random Forest) Hiperparámetros óptimos (Optuna, 15 trials):** `{json.dumps(best_rf_params)}` (fijos: `max_features='sqrt'`, `class_weight='balanced'`, `random_state=42`)")
    log(f"- **M2 (XGBoost) Hiperparámetros óptimos (Optuna, 15 trials):** `{json.dumps(best_xgb_params)}` (fijos: `n_estimators=300`, `eval_metric='mlogloss'`, `random_state=42`)")
    log("- **M3 (Isolation Forest) Configuración:** `{\"n_estimators\": 300, \"max_samples\": \"auto\", \"contamination\": \"auto\", \"max_features\": 1.0, \"random_state\": 42}`\n")

    log("### Métricas en Conjunto de Prueba Reservado ($n=17$)\n")
    log("| Métrica | M1 (Random Forest) | M2 (XGBoost) |")
    log("| :--- | :---: | :---: |")
    for m_key, m_name in [
        ("accuracy", "Accuracy"),
        ("precision_macro", "Precision macro"),
        ("recall_macro", "Recall macro"),
        ("f1_macro", "F1 macro"),
        ("f1_weighted", "F1 weighted"),
        ("mcc", "MCC"),
        ("roc_auc", "ROC-AUC"),
        ("pr_auc", "PR-AUC"),
    ]:
        log(f"| **{m_name}** | {rf_te_metrics[m_key]:.4f} | {xgb_te_metrics[m_key]:.4f} |")

    log("\n#### Matriz de Confusión M1 (Random Forest, $n=17$)\n")
    log(format_cm_markdown(rf_te_cm, CLASSES))
    log("\n#### Matriz de Confusión M2 (XGBoost, $n=17$)\n")
    log(format_cm_markdown(xgb_te_cm, CLASSES))

    importances = rf_pipe.named_steps["clf"].feature_importances_
    imp_pairs = sorted(zip(FEATURE_NAMES, importances), key=lambda x: x[1], reverse=True)
    log("\n### Importancia de Variables (`feature_importances_`) — M1 Random Forest\n")
    log("| Ranking | Variable | Importancia Exacta | Porcentaje |")
    log("| :---: | :--- | :---: | :---: |")
    for rk, (fname, fval) in enumerate(imp_pairs, 1):
        log(f"| {rk} | `{fname}` | {fval:.6f} | {fval * 100:.2f}% |")

    # =========================================================================
    # 3. VALIDACIÓN CRUZADA ANIDADA ESTRATIFICADA (5x3) SOBRE LAS 113 CUENTAS
    # =========================================================================
    outer_cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)
    rf_fold_metrics, xgb_fold_metrics = [], []
    rf_oof_pred = np.empty(len(rows), dtype=object)
    rf_oof_prob = np.zeros((len(rows), len(CLASSES)), dtype=float)
    xgb_oof_pred = np.empty(len(rows), dtype=object)
    xgb_oof_prob = np.zeros((len(rows), len(CLASSES)), dtype=float)
    m3_oof_anom = np.zeros(len(rows), dtype=float)

    rf_cm_agg = np.zeros((len(CLASSES), len(CLASSES)), dtype=int)
    xgb_cm_agg = np.zeros((len(CLASSES), len(CLASSES)), dtype=int)

    for fold, (tr_f, te_f) in enumerate(outer_cv.split(X, y_labels)):
        X_tr_f, y_tr_f = X[tr_f], y_labels[tr_f]
        X_te_f, y_te_f = X[te_f], y_labels[te_f]
        y_tr_f_int = np.array([cls_to_int[c] for c in y_tr_f])

        inner_cv = StratifiedKFold(n_splits=3, shuffle=True, random_state=SEED + fold)

        # Tune RF on 3 inner folds
        rf_study = optuna.create_study(direction="maximize", sampler=optuna.samplers.TPESampler(seed=SEED + fold))
        def rf_inner_obj(trial: optuna.Trial) -> float:
            params = {
                "n_estimators": trial.suggest_int("n_estimators", 100, 600, step=50),
                "max_depth": trial.suggest_int("max_depth", 4, 24),
                "min_samples_leaf": trial.suggest_int("min_samples_leaf", 1, 10),
                "min_samples_split": trial.suggest_int("min_samples_split", 2, 20),
            }
            inner_scores = []
            for itr, ival in inner_cv.split(X_tr_f, y_tr_f):
                p = build_rf_pipeline(params)
                p.fit(X_tr_f[itr], y_tr_f[itr])
                inner_scores.append(f1_score(y_tr_f[ival], p.predict(X_tr_f[ival]), average="macro", zero_division=0))
            return float(np.mean(inner_scores))
        rf_study.optimize(rf_inner_obj, n_trials=15)

        rf_f_pipe = build_rf_pipeline(rf_study.best_params)
        rf_f_pipe.fit(X_tr_f, y_tr_f)
        p_rf = rf_f_pipe.predict(X_te_f)
        pr_rf = rf_f_pipe.predict_proba(X_te_f)
        rf_oof_pred[te_f] = p_rf
        rf_oof_prob[te_f] = pr_rf
        rf_fold_metrics.append(compute_all_metrics(y_te_f, p_rf, pr_rf, CLASSES))
        rf_cm_agg += confusion_matrix(y_te_f, p_rf, labels=CLASSES)

        # Tune XGB on 3 inner folds
        xgb_study = optuna.create_study(direction="maximize", sampler=optuna.samplers.TPESampler(seed=SEED + fold))
        def xgb_inner_obj(trial: optuna.Trial) -> float:
            params = {
                "n_estimators": 300,
                "max_depth": trial.suggest_int("max_depth", 3, 10),
                "learning_rate": trial.suggest_float("learning_rate", 0.01, 0.2, log=True),
                "subsample": trial.suggest_float("subsample", 0.6, 1.0),
                "colsample_bytree": trial.suggest_float("colsample_bytree", 0.6, 1.0),
                "reg_lambda": trial.suggest_float("reg_lambda", 1e-3, 20.0, log=True),
            }
            inner_scores = []
            for itr, ival in inner_cv.split(X_tr_f, y_tr_f_int):
                p = build_xgb_pipeline(params)
                p.fit(X_tr_f[itr], y_tr_f_int[itr])
                inner_scores.append(f1_score(y_tr_f_int[ival], p.predict(X_tr_f[ival]), average="macro", zero_division=0))
            return float(np.mean(inner_scores))
        xgb_study.optimize(xgb_inner_obj, n_trials=15)

        xgb_f_pipe = build_xgb_pipeline(xgb_study.best_params)
        xgb_f_pipe.fit(X_tr_f, y_tr_f_int)
        p_xgb = np.array([CLASSES[i] for i in xgb_f_pipe.predict(X_te_f)])
        pr_xgb = xgb_f_pipe.predict_proba(X_te_f)
        xgb_oof_pred[te_f] = p_xgb
        xgb_oof_prob[te_f] = pr_xgb
        xgb_fold_metrics.append(compute_all_metrics(y_te_f, p_xgb, pr_xgb, CLASSES))
        xgb_cm_agg += confusion_matrix(y_te_f, p_xgb, labels=CLASSES)

        # Fit M3 Isolation Forest strictly on outer train fold
        iso_f_pipe = Pipeline([
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
            ("iso", IsolationForest(n_estimators=300, max_samples="auto", contamination="auto", max_features=1.0, random_state=SEED)),
        ])
        iso_f_pipe.fit(X_tr_f)
        tr_scores = iso_f_pipe.score_samples(X_tr_f)
        te_scores = iso_f_pipe.score_samples(X_te_f)
        # Invert so higher = more anomalous, scaled using train min/max to avoid leakage
        s_min, s_max = float(tr_scores.min()), float(tr_scores.max())
        m3_oof_anom[te_f] = np.clip((s_max - te_scores) / (s_max - s_min + 1e-9), 0.0, 1.0)

    rf_ci = bootstrap_ci_metrics(y_labels, rf_oof_pred, rf_oof_prob, CLASSES, n_resamples=1000, seed=SEED)
    xgb_ci = bootstrap_ci_metrics(y_labels, xgb_oof_pred, xgb_oof_prob, CLASSES, n_resamples=1000, seed=SEED)

    log("\n## 3. Validación Cruzada Anidada Estratificada ($5 \\times 3$, $n=113$)\n")
    log("| Métrica | M1 Random Forest (Media ± DE) | M1 IC 95% Bootstrap | M2 XGBoost (Media ± DE) | M2 IC 95% Bootstrap |")
    log("| :--- | :---: | :---: | :---: | :---: |")
    for m_key, m_name in [
        ("accuracy", "Accuracy"),
        ("precision_macro", "Precision macro"),
        ("recall_macro", "Recall macro"),
        ("f1_macro", "F1 macro"),
        ("f1_weighted", "F1 weighted"),
        ("mcc", "MCC"),
        ("roc_auc", "ROC-AUC"),
        ("pr_auc", "PR-AUC"),
    ]:
        rf_vals = [f[m_key] for f in rf_fold_metrics if not np.isnan(f[m_key])]
        xgb_vals = [f[m_key] for f in xgb_fold_metrics if not np.isnan(f[m_key])]
        rf_ms = f"{np.mean(rf_vals):.4f} ± {np.std(rf_vals, ddof=1):.4f}"
        xgb_ms = f"{np.mean(xgb_vals):.4f} ± {np.std(xgb_vals, ddof=1):.4f}"
        rf_cistr = f"[{rf_ci[m_key][0]:.4f}, {rf_ci[m_key][1]:.4f}]"
        xgb_cistr = f"[{xgb_ci[m_key][0]:.4f}, {xgb_ci[m_key][1]:.4f}]"
        log(f"| **{m_name}** | {rf_ms} | {rf_cistr} | {xgb_ms} | {xgb_cistr} |")

    rf_cm_norm = np.divide(rf_cm_agg, rf_cm_agg.sum(axis=1, keepdims=True), out=np.zeros_like(rf_cm_agg, dtype=float), where=rf_cm_agg.sum(axis=1, keepdims=True) != 0)
    xgb_cm_norm = np.divide(xgb_cm_agg, xgb_cm_agg.sum(axis=1, keepdims=True), out=np.zeros_like(xgb_cm_agg, dtype=float), where=xgb_cm_agg.sum(axis=1, keepdims=True) != 0)

    log("\n#### Matriz de Confusión Agregada M1 ($5 \\times 3$, Conteos)\n")
    log(format_cm_markdown(rf_cm_agg, CLASSES, normalized=False))
    log("\n#### Matriz de Confusión Normalizada M1 ($5 \\times 3$)\n")
    log(format_cm_markdown(rf_cm_norm, CLASSES, normalized=True))

    log("\n#### Matriz de Confusión Agregada M2 ($5 \\times 3$, Conteos)\n")
    log(format_cm_markdown(xgb_cm_agg, CLASSES, normalized=False))
    log("\n#### Matriz de Confusión Normalizada M2 ($5 \\times 3$)\n")
    log(format_cm_markdown(xgb_cm_norm, CLASSES, normalized=True))

    # =========================================================================
    # 4. ESTUDIO DE ABLACIÓN Y PRIORIZACIÓN OPERATIVA (Precision@10, Precision@20)
    # =========================================================================
    idx_alto = CLASSES.index("Alto")
    idx_crit = CLASSES.index("Crítico")

    y_bin_high = np.isin(y_labels, ["Crítico", "Alto"]).astype(int)
    y_bin_crit = (y_labels == "Crítico").astype(int)

    score_det = scores / 100.0
    score_m1_high = rf_oof_prob[:, idx_crit] + rf_oof_prob[:, idx_alto]
    score_m2_high = xgb_oof_prob[:, idx_crit] + xgb_oof_prob[:, idx_alto]
    score_m3 = m3_oof_anom
    score_hybrid = (score_det + score_m1_high + score_m3) / 3.0

    ablation_configs = [
        ("(A) Solo Puntaje Determinista (R01–R06)", score_det),
        ("(B) Solo Random Forest (M1)", score_m1_high),
        ("(C) Solo XGBoost (M2)", score_m2_high),
        ("(D) Solo Isolation Forest (M3)", score_m3),
        ("(E) Enfoque Híbrido (Det + M1 + M3)", score_hybrid),
    ]

    log("\n## 4. Estudio de Ablación y Priorización Operativa (`Precision@10` y `Precision@20`)\n")
    log("| Enfoque Evaluado (OOF 5-Folds) | Precision@10 (Alto+Crítico) | Precision@20 (Alto+Crítico) | Precision@10 (Solo Crítico) | Precision@20 (Solo Crítico) |")
    log("| :--- | :---: | :---: | :---: | :---: |")
    for name, s_vec in ablation_configs:
        p10_h = precision_at_k(s_vec, y_bin_high, 10)
        p20_h = precision_at_k(s_vec, y_bin_high, 20)
        p10_c = precision_at_k(s_vec, y_bin_crit, 10)
        p20_c = precision_at_k(s_vec, y_bin_crit, 20)
        log(f"| {name} | {p10_h:.4f} ({int(round(p10_h*10))}/10) | {p20_h:.4f} ({int(round(p20_h*20))}/20) | {p10_c:.4f} ({int(round(p10_c*10))}/10) | {p20_c:.4f} ({int(round(p20_c*20))}/20) |")

    # =========================================================================
    # 5. VERIFICACIÓN DE xai.py Y SEGURIDAD PBKDF2
    # =========================================================================
    admin_row = next(r for r in rows if r.get("is_admin") and r.get("username") == "andy")
    exp_before = xai.explain_account(admin_row)
    ablation_list = xai.ablate_account(admin_row)
    admin_row_after = dict(admin_row, is_admin=False)
    exp_after = xai.explain_account(admin_row_after)

    log("\n## 5. Verificación de `xai.py` y Seguridad de Autenticación\n")
    log(f"- **Cuenta administrativa real evaluada:** `{admin_row['username']}` (`{admin_row['external_id']}`, `{admin_row['source']}`)")
    log(f"- **Antes de la ablación (`is_admin=True`):** Score = `{exp_before['score']}` (`{exp_before['severity']}`), Raw = `{exp_before['raw_score']}`, Cap adjustment = `{exp_before['cap_adjustment']}`, Reglas disparadas = `{exp_before['triggered_rules']}`")
    log(f"- **Después de retirar `is_admin` (`is_admin=False`):** Score = `{exp_after['score']}` (`{exp_after['severity']}`), Raw = `{exp_after['raw_score']}`, Cap adjustment = `{exp_after['cap_adjustment']}`, Reglas disparadas = `{exp_after['triggered_rules']}`\n")

    log("| Regla | Puntos Raw (Antes) | Puntos Escalados (Antes) | Puntos Raw (Después) | Puntos Escalados (Después) |")
    log("| :---: | :---: | :---: | :---: | :---: |")
    after_map = {c["rule"]: c for c in exp_after["contributions"]}
    for c_before in exp_before["contributions"]:
        r = c_before["rule"]
        c_after = after_map[r]
        log(f"| **{r}** | {c_before['raw_points']} | {c_before['points']:.2f} | {c_after['raw_points']} | {c_after['points']:.2f} |")

    sample_hash = security.hash_password("demo")
    iter_count = sample_hash.split("$")[0].split(":")[-1]
    log(f"\n- **Seguridad (`security.py`):** El hashing `PBKDF2-HMAC-SHA256` está configurado exactamente con **`{int(iter_count):,}` iteraciones** (salt aleatorio de 16 bytes, `hashlib.pbkdf2_hmac('sha256', ..., 120_000)`).")
    log(f"- **Tiempo total de ejecución de la auditoría:** `{time.time() - t0:.2f} segundos`")

    Path("resultados_q1_completos.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n[OK] Resultados guardados en resultados_q1_completos.md")


if __name__ == "__main__":
    main()
