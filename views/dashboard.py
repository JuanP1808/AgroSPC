"""Vista: Dashboard Principal — KPIs y resumen global."""
import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
import json
from database.db import obtener_lotes, obtener_mediciones, obtener_atributos
from utils.estadistica import calcular_cp_cpk


def render():
    st.markdown('''
    <div class="section-header">
        <h2 class="section-title">Panel de Control</h2>
        <span class="section-subtitle">Resumen ejecutivo de todos los lotes registrados</span>
    </div>
    ''', unsafe_allow_html=True)

    lotes = obtener_lotes()

    if not lotes:
        st.markdown('''
        <div class="empty-state">
            <div class="icon">🌱</div>
            <p><strong>Sin lotes registrados aún.</strong><br>
            Dirígete a <em>Trazabilidad</em> para crear tu primer lote de análisis.</p>
        </div>
        ''', unsafe_allow_html=True)
        return

    df_lotes = pd.DataFrame(lotes)

    # ─── Filtro global por producto ──────────────────────────────────
    productos = ["Todos"] + sorted(df_lotes["producto"].unique().tolist())
    col_f1, col_f2 = st.columns([2, 5])
    with col_f1:
        filtro_prod = st.selectbox("Filtrar por producto", productos,
                                   key="dash_filtro_prod")

    if filtro_prod != "Todos":
        df_lotes = df_lotes[df_lotes["producto"] == filtro_prod]

    lotes_var = df_lotes[df_lotes["tipo"] == "variable"]
    lotes_atr = df_lotes[df_lotes["tipo"] == "atributo"]

    # ─── KPIs principales ────────────────────────────────────────────
    total = len(df_lotes)
    n_var = len(lotes_var)
    n_atr = len(lotes_atr)

    # Determinar estados de control básico
    en_control = 0
    fuera_control = 0
    sin_datos = 0

    for _, lot in lotes_var.iterrows():
        meds = obtener_mediciones(lot["id"])
        if not meds:
            sin_datos += 1
            continue
        try:
            vals = []
            for m in meds:
                vals.extend(json.loads(m["valores"]))
            import numpy as np
            arr = np.array(vals, dtype=float)
            if lot["lec_inf"] is not None and lot["lec_sup"] is not None:
                cp, cpk, _, _ = calcular_cp_cpk(
                    arr, lot["lec_inf"], lot["lec_sup"])
                if cpk is not None and cpk >= 1.0:
                    en_control += 1
                else:
                    fuera_control += 1
            else:
                en_control += 1  # sin límites definidos
        except Exception:
            sin_datos += 1

    k1, k2, k3, k4, k5 = st.columns(5)

    def kpi(col, label, value, sub="", badge_type=None, badge_text=""):
        badge_html = ""
        if badge_text:
            badge_html = f'<span class="kpi-badge-{badge_type}">{badge_text}</span>'
        col.markdown(f'''
        <div class="kpi-card">
            <div class="kpi-label">{label}</div>
            <div class="kpi-value">{value}</div>
            <div class="kpi-sub">{sub} {badge_html}</div>
        </div>
        ''', unsafe_allow_html=True)

    kpi(k1, "Lotes Totales", total, "registrados")
    kpi(k2, "Variables", n_var, "lotes continuos")
    kpi(k3, "Atributos", n_atr, "lotes discretos")
    kpi(k4, "En Control", en_control, badge_type="green", badge_text="✓ Cpk ≥ 1.0")
    kpi(k5, "Fuera de Control", fuera_control, badge_type="red", badge_text="⚠ Revisar")

    st.markdown("<br>", unsafe_allow_html=True)

    # ─── Gráficos de resumen ──────────────────────────────────────────
    col_g1, col_g2 = st.columns(2)

    with col_g1:
        st.markdown('''<div class="section-header">
            <span class="section-title" style="font-size:1rem;">Distribución por Producto</span>
        </div>''', unsafe_allow_html=True)

        prod_counts = df_lotes["producto"].value_counts().reset_index()
        prod_counts.columns = ["Producto", "Lotes"]
        fig_bar = px.bar(
            prod_counts, x="Lotes", y="Producto",
            orientation="h", text="Lotes",
            color="Lotes",
            color_continuous_scale=["#C8E6C9", "#3D7A3A"],
        )
        fig_bar.update_layout(
            height=320, margin=dict(l=0, r=20, t=10, b=10),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            showlegend=False,
            coloraxis_showscale=False,
            yaxis=dict(title="", gridcolor="#E2E5DC"),
            xaxis=dict(title="", gridcolor="#E2E5DC"),
            font=dict(family="DM Sans", color="#1C2B1A"),
        )
        fig_bar.update_traces(textposition="outside", marker_line_width=0)
        st.plotly_chart(fig_bar, use_container_width=True)

    with col_g2:
        st.markdown('''<div class="section-header">
            <span class="section-title" style="font-size:1rem;">Estado de Capacidad del Proceso</span>
        </div>''', unsafe_allow_html=True)

        estados = {
            "En Control": en_control,
            "Fuera de Control": fuera_control,
            "Sin Datos": sin_datos + n_atr,
        }
        fig_pie = go.Figure(go.Pie(
            labels=list(estados.keys()),
            values=list(estados.values()),
            hole=0.55,
            marker_colors=["#3D7A3A", "#E53935", "#D4D9CF"],
            textinfo="label+percent",
            textfont_size=12,
        ))
        fig_pie.update_layout(
            height=320, margin=dict(l=0, r=0, t=10, b=10),
            paper_bgcolor="rgba(0,0,0,0)",
            showlegend=False,
            font=dict(family="DM Sans", color="#1C2B1A"),
        )
        st.plotly_chart(fig_pie, use_container_width=True)

    # ─── Tabla de lotes recientes ─────────────────────────────────────
    st.markdown('''<div class="section-header">
        <span class="section-title" style="font-size:1rem;">Lotes Recientes</span>
    </div>''', unsafe_allow_html=True)

    display = df_lotes[["codigo","producto","tipo","variable","analista","fecha"]].copy()
    display.columns = ["Código","Producto","Tipo","Variable/Atributo","Analista","Fecha"]
    display["Tipo"] = display["Tipo"].map({"variable":"📈 Variable","atributo":"🔢 Atributo"})
    st.dataframe(display.head(20), use_container_width=True, hide_index=True)
