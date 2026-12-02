# AUDITORÍA EXPERIMENTAL, REPRODUCIBILIDAD Y VALIDACIÓN CRUZADA Q1 — ORPHANHUNTER (CASO16)

## 1. Huella Criptográfica y Auditoría de Datos

- **Archivo dataset principal:** `data/sharphound_public_dataset.csv`
- **SHA-256 completo (64 caracteres):** `3f67dbe1ab24b96442cb553df8ae6fbbe67bf6d405d68374ebfe3a8e494dd813`
- **Dimensiones CSV:** `113` filas × `16` columnas
- **Dimensiones tabla `directory_accounts` (`data/caso16.db`):** `113` filas × `17` columnas
- **Construcción de la variable objetivo (`target`):** En `training_engine.py` (`get_severity`) y `data_layer.py` (`classify_risk`), la etiqueta proviene de discretizar el puntaje determinista `risk_score` (calculado por `compute_score(row)` en `[0, 100]`) en 4 clases ordinales: `Crítico` (`>= 80`), `Alto` (`60–79`), `Medio` (`35–59`) y `Bajo` (`0–34`). No entra `risk_score` ni ninguna salida de regla en la matriz de características `X` (9 variables).

| Clase (`target`) | Conteo Exacto ($n=113$) | Porcentaje |
| :--- | :---: | :---: |
| **Crítico** | 32 | 28.32% |
| **Alto** | 32 | 28.32% |
| **Medio** | 26 | 23.01% |
| **Bajo** | 23 | 20.35% |

### Activación de Reglas R01–R06 y Severidad Asignada

| Regla | Descripción | Severidad (`SEVERITY_BY_RULE`) | Activaciones Totales | Confirmadas | Potenciales |
| :---: | :--- | :---: | :---: | :---: | :---: |
| **R01** | Inactividad prolongada | **Medio** | 84 | 27 | 57 |
| **R02** | Privilegio administrativo sin justificación | **Alto** | 32 | 32 | 0 |
| **R03** | Cuenta administrativa duplicada | **Medio** | 37 | 0 | 37 |
| **R04** | Contraseña de servicio no expira | **Alto** | 17 | 17 | 0 |
| **R05** | Privilegios inconsistentes | **Crítico** | 44 | 44 | 0 |
| **R06** | Riesgo alto sin revisión | **Alto** | 59 | 0 | 59 |

- **Total de hallazgos evaluados:** `273`

## 2. Reproducción de la Partición Original (79 / 17 / 17, `random_state=42`)

- **Partición:** Train = `79` | Val = `17` | Test = `17`
- **M1 (Random Forest) Hiperparámetros óptimos (Optuna, 15 trials):** `{"n_estimators": 300, "max_depth": 23, "min_samples_leaf": 8, "min_samples_split": 13}` (fijos: `max_features='sqrt'`, `class_weight='balanced'`, `random_state=42`)
- **M2 (XGBoost) Hiperparámetros óptimos (Optuna, 15 trials):** `{"max_depth": 5, "learning_rate": 0.17254716573280354, "subsample": 0.892797576724562, "colsample_bytree": 0.8394633936788146, "reg_lambda": 0.004688574837063985}` (fijos: `n_estimators=300`, `eval_metric='mlogloss'`, `random_state=42`)
- **M3 (Isolation Forest) Configuración:** `{"n_estimators": 300, "max_samples": "auto", "contamination": "auto", "max_features": 1.0, "random_state": 42}`

### Métricas en Conjunto de Prueba Reservado ($n=17$)

| Métrica | M1 (Random Forest) | M2 (XGBoost) |
| :--- | :---: | :---: |
| **Accuracy** | 0.6471 | 0.7059 |
| **Precision macro** | 0.5304 | 0.5429 |
| **Recall macro** | 0.6500 | 0.7000 |
| **F1 macro** | 0.5707 | 0.6040 |
| **F1 weighted** | 0.5764 | 0.6156 |
| **MCC** | 0.5561 | 0.6466 |
| **ROC-AUC** | 0.8740 | 0.9407 |
| **PR-AUC** | 0.7809 | 0.8771 |

#### Matriz de Confusión M1 (Random Forest, $n=17$)

| Real \ Pred | Alto | Bajo | Crítico | Medio |
| :--- | :---: | :---: | :---: | :---: |
| **Alto** | 3 | 0 | 1 | 1 |
| **Bajo** | 0 | 4 | 0 | 0 |
| **Crítico** | 0 | 0 | 4 | 0 |
| **Medio** | 1 | 3 | 0 | 0 |

#### Matriz de Confusión M2 (XGBoost, $n=17$)

| Real \ Pred | Alto | Bajo | Crítico | Medio |
| :--- | :---: | :---: | :---: | :---: |
| **Alto** | 4 | 0 | 1 | 0 |
| **Bajo** | 0 | 4 | 0 | 0 |
| **Crítico** | 0 | 0 | 4 | 0 |
| **Medio** | 1 | 3 | 0 | 0 |

### Importancia de Variables (`feature_importances_`) — M1 Random Forest

| Ranking | Variable | Importancia Exacta | Porcentaje |
| :---: | :--- | :---: | :---: |
| 1 | `is_admin` | 0.287052 | 28.71% |
| 2 | `days_since_review` | 0.223446 | 22.34% |
| 3 | `is_service` | 0.154501 | 15.45% |
| 4 | `is_duplicate` | 0.134090 | 13.41% |
| 5 | `days_inactive` | 0.126492 | 12.65% |
| 6 | `active` | 0.025488 | 2.55% |
| 7 | `justification_verified` | 0.024969 | 2.50% |
| 8 | `password_never_expires` | 0.020609 | 2.06% |
| 9 | `role_count` | 0.003352 | 0.34% |

## 3. Validación Cruzada Anidada Estratificada ($5 \times 3$, $n=113$)

| Métrica | M1 Random Forest (Media ± DE) | M1 IC 95% Bootstrap | M2 XGBoost (Media ± DE) | M2 IC 95% Bootstrap |
| :--- | :---: | :---: | :---: | :---: |
| **Accuracy** | 0.7628 ± 0.1111 | [0.6814, 0.8407] | 0.7542 ± 0.1230 | [0.6637, 0.8319] |
| **Precision macro** | 0.7748 ± 0.1367 | [0.6701, 0.8291] | 0.7496 ± 0.1461 | [0.6470, 0.8121] |
| **Recall macro** | 0.7564 ± 0.1285 | [0.6750, 0.8235] | 0.7443 ± 0.1398 | [0.6501, 0.8119] |
| **F1 macro** | 0.7394 ± 0.1352 | [0.6599, 0.8203] | 0.7305 ± 0.1411 | [0.6417, 0.8071] |
| **F1 weighted** | 0.7471 ± 0.1216 | [0.6697, 0.8339] | 0.7440 ± 0.1293 | [0.6573, 0.8267] |
| **MCC** | 0.6937 ± 0.1471 | [0.5829, 0.7814] | 0.6784 ± 0.1668 | [0.5540, 0.7662] |
| **ROC-AUC** | 0.9162 ± 0.0717 | [0.8811, 0.9562] | 0.9286 ± 0.0462 | [0.8822, 0.9538] |
| **PR-AUC** | 0.8332 ± 0.1246 | [0.7437, 0.8992] | 0.8331 ± 0.0935 | [0.7188, 0.8746] |

#### Matriz de Confusión Agregada M1 ($5 \times 3$, Conteos)

| Real \ Pred | Alto | Bajo | Crítico | Medio |
| :--- | :---: | :---: | :---: | :---: |
| **Alto** | 23 | 0 | 8 | 1 |
| **Bajo** | 0 | 18 | 0 | 5 |
| **Crítico** | 1 | 0 | 31 | 0 |
| **Medio** | 3 | 8 | 1 | 14 |

#### Matriz de Confusión Normalizada M1 ($5 \times 3$)

| Real \ Pred | Alto | Bajo | Crítico | Medio |
| :--- | :---: | :---: | :---: | :---: |
| **Alto** | 0.719 | 0.000 | 0.250 | 0.031 |
| **Bajo** | 0.000 | 0.783 | 0.000 | 0.217 |
| **Crítico** | 0.031 | 0.000 | 0.969 | 0.000 |
| **Medio** | 0.115 | 0.308 | 0.038 | 0.538 |

#### Matriz de Confusión Agregada M2 ($5 \times 3$, Conteos)

| Real \ Pred | Alto | Bajo | Crítico | Medio |
| :--- | :---: | :---: | :---: | :---: |
| **Alto** | 26 | 0 | 5 | 1 |
| **Bajo** | 0 | 15 | 0 | 8 |
| **Crítico** | 2 | 0 | 30 | 0 |
| **Medio** | 3 | 8 | 1 | 14 |

#### Matriz de Confusión Normalizada M2 ($5 \times 3$)

| Real \ Pred | Alto | Bajo | Crítico | Medio |
| :--- | :---: | :---: | :---: | :---: |
| **Alto** | 0.812 | 0.000 | 0.156 | 0.031 |
| **Bajo** | 0.000 | 0.652 | 0.000 | 0.348 |
| **Crítico** | 0.062 | 0.000 | 0.938 | 0.000 |
| **Medio** | 0.115 | 0.308 | 0.038 | 0.538 |

## 4. Estudio de Ablación y Priorización Operativa (`Precision@10` y `Precision@20`)

| Enfoque Evaluado (OOF 5-Folds) | Precision@10 (Alto+Crítico) | Precision@20 (Alto+Crítico) | Precision@10 (Solo Crítico) | Precision@20 (Solo Crítico) |
| :--- | :---: | :---: | :---: | :---: |
| (A) Solo Puntaje Determinista (R01–R06) | 1.0000 (10/10) | 1.0000 (20/20) | 1.0000 (10/10) | 1.0000 (20/20) |
| (B) Solo Random Forest (M1) | 1.0000 (10/10) | 1.0000 (20/20) | 0.7000 (7/10) | 0.6000 (12/20) |
| (C) Solo XGBoost (M2) | 0.9000 (9/10) | 0.9500 (19/20) | 0.8000 (8/10) | 0.7000 (14/20) |
| (D) Solo Isolation Forest (M3) | 0.9000 (9/10) | 0.6500 (13/20) | 0.9000 (9/10) | 0.6000 (12/20) |
| (E) Enfoque Híbrido (Det + M1 + M3) | 1.0000 (10/10) | 1.0000 (20/20) | 1.0000 (10/10) | 0.9500 (19/20) |

## 5. Verificación de `xai.py` y Seguridad de Autenticación

- **Cuenta administrativa real evaluada:** `andy` (`S-1-5-21-2697957641-2271029196-387917394-2187`, `SharpHound AD (PHANTOM.CORP)`)
- **Antes de la ablación (`is_admin=True`):** Score = `95` (`Crítico`), Raw = `95`, Cap adjustment = `0`, Reglas disparadas = `['R01', 'R02', 'R03', 'R05', 'R06']`
- **Después de retirar `is_admin` (`is_admin=False`):** Score = `70` (`Alto`), Raw = `70`, Cap adjustment = `0`, Reglas disparadas = `['R01', 'R05', 'R06']`

| Regla | Puntos Raw (Antes) | Puntos Escalados (Antes) | Puntos Raw (Después) | Puntos Escalados (Después) |
| :---: | :---: | :---: | :---: | :---: |
| **R01** | 30 | 30.00 | 30 | 30.00 |
| **R02** | 25 | 25.00 | 0 | 0.00 |
| **R03** | 0 | 0.00 | 0 | 0.00 |
| **R04** | 15 | 15.00 | 15 | 15.00 |
| **R05** | 25 | 25.00 | 25 | 25.00 |
| **R06** | 0 | 0.00 | 0 | 0.00 |

- **Seguridad (`security.py`):** El hashing `PBKDF2-HMAC-SHA256` está configurado exactamente con **`120,000` iteraciones** (salt aleatorio de 16 bytes, `hashlib.pbkdf2_hmac('sha256', ..., 120_000)`).
- **Tiempo total de ejecución de la auditoría:** `229.99 segundos`