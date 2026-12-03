"""Vista unificada de Entrenamiento M1/M2/M3, EDA y XAI para Streamlit.

Reutiliza directamente eda_engine.py, training_engine.py, training_reports.py y xai.py
sin duplicar lógica ni depender de servicios externos cuando corre aislado.
"""
from __future__ import annotations

import pandas as pd
import streamlit as st

from analytics_ui import fetch_df
from eda_engine import run_eda
from training_engine import ExperimentConfig, TrainingPipelineEngine
from training_reports import (
    export_experiment_excel,
    export_experiment_pdf,
    export_experiment_word,
)
import xai


def render_ml_center() -> None:
    st.title("Centro de Entrenamiento IA · M1 / M2 / M3")
    st.caption("Pipeline directo sin fuga: EDA → Imputación/Escalado en Train → Partición 70/15/15 → Optuna TPE → Comparación y Reportes.")

    df = fetch_df("/accounts?limit=500")
    rows = df.where(df.notna(), None).to_dict(orient="records")
    if not rows:
        st.warning("No hay cuentas cargadas en la base de datos.")
        return

    tab_eda, tab_train, tab_xai = st.tabs(["1. EDA y Calidad", "2. Entrenar M1/M2/M3 (Optuna)", "3. Explicabilidad XAI"])

    with tab_eda:
        eda = run_eda(rows)
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Identidades AD", eda.get("total_records", len(rows)))
        c2.metric("Duplicados", eda.get("integrity", {}).get("duplicate_external_ids", 0))
        ad_tel = eda.get("active_directory_telemetry", {})
        c3.metric("Sin lastLogon", ad_tel.get("accounts_without_logon", 0))
        c4.metric("Inactivas >=90d", ad_tel.get("accounts_inactive_90_days_or_more", 0))
        if eda.get("columns_summary"):
            st.dataframe(pd.DataFrame(eda["columns_summary"]), hide_index=True, use_container_width=True)

    with tab_train:
        with st.form("streamlit_ml_m123"):
            col1, col2, col3 = st.columns(3)
            run_m1 = col1.checkbox("M1: Random Forest", value=True)
            run_m2 = col2.checkbox("M2: XGBoost", value=True)
            run_m3 = col3.checkbox("M3: Isolation Forest", value=True)
            c_a, c_b, c_c = st.columns(3)
            use_optuna = c_a.checkbox("Optimización Optuna TPE", value=True)
            trials = c_b.number_input("Trials Optuna (M1/M2)", min_value=2, max_value=50, value=10)
            seed = c_c.number_input("Semilla (random_state)", min_value=0, max_value=99999, value=42)
            submitted = st.form_submit_button("Ejecutar Experimento Completo", type="primary")

        if submitted:
            with st.spinner("Entrenando modelos M1/M2/M3 y evaluando en conjunto ciego de prueba..."):
                cfg = ExperimentConfig(
                    run_m1=run_m1,
                    run_m2=run_m2,
                    run_m3=run_m3,
                    use_optuna=use_optuna,
                    optuna_trials_m1=int(trials),
                    optuna_trials_m2=int(trials),
                    optuna_trials_m3=10,
                    seed=int(seed),
                    stratify=True,
                )
                engine = TrainingPipelineEngine()
                result = engine.run_full_experiment(rows, cfg)
                st.session_state["ml_center_result"] = result
                st.success(f"Experimento {result['experiment_id']} completado en {result['elapsed_seconds']}s.")

        result = st.session_state.get("ml_center_result")
        if result:
            st.subheader("Comparación de Modelos (Conjunto de Prueba Ciego)")
            if result.get("comparison_table"):
                st.dataframe(pd.DataFrame(result["comparison_table"]), hide_index=True, use_container_width=True)

            models = result.get("models", {})
            for m_key in ("M1_RandomForest", "M2_XGBoost"):
                if m_key in models:
                    with st.expander(f"Detalle y Matriz de Confusión · {m_key}", expanded=(m_key == "M1_RandomForest")):
                        tm = models[m_key].get("test_metrics", {})
                        st.write(f"**Hiperparámetros:** `{models[m_key].get('hyperparameters')}`")
                        classes = tm.get("classes", [])
                        cm = tm.get("confusion_matrix", [])
                        if classes and cm:
                            st.dataframe(pd.DataFrame(cm, index=classes, columns=classes), use_container_width=True)

            if "M3_IsolationForest" in models:
                with st.expander("Detalle de Anomalías · M3_IsolationForest"):
                    m3 = models["M3_IsolationForest"]
                    st.write(f"Anomalías detectadas: **{m3.get('anomalies_detected')}** ({m3.get('anomaly_rate_pct')}%)")
                    if m3.get("top_anomalies"):
                        st.dataframe(pd.DataFrame(m3["top_anomalies"]), hide_index=True, use_container_width=True)

            st.subheader("Descargar Reporte Científico")
            d1, d2, d3 = st.columns(3)
            exp_id = result["experiment_id"]
            d1.download_button("PDF", data=export_experiment_pdf(result), file_name=f"CASO16_ML_{exp_id}.pdf", mime="application/pdf")
            d2.download_button("Word (.docx)", data=export_experiment_word(result), file_name=f"CASO16_ML_{exp_id}.docx")
            d3.download_button("Excel (.xlsx)", data=export_experiment_excel(result), file_name=f"CASO16_ML_{exp_id}.xlsx")

    with tab_xai:
        idx = st.selectbox(
            "Seleccionar cuenta para explicación fiel (XAI) y ablación",
            range(len(rows)),
            format_func=lambda i: f"{rows[i].get('username')} (Score {rows[i].get('risk_score')})",
        )
        row = rows[idx]
        exp = xai.explain_account(row)
        st.metric("Score determinista", f"{exp['score']} / 100 ({exp['severity']})")
        st.write("**Reglas activadas:**", ", ".join(exp["triggered_rules"]) or "Ninguna")
        st.dataframe(pd.DataFrame(exp["contributions"]), hide_index=True, use_container_width=True)
        st.subheader("Contrafactual / Ablación de Atributos")
        st.dataframe(pd.DataFrame(xai.ablate_account(row)), hide_index=True, use_container_width=True)
