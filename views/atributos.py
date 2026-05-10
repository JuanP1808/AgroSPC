"""Vista: Análisis de Atributos Discretos."""
import streamlit as st
import pandas as pd
import numpy as np
import json
import plotly.graph_objects as go
from database.db import obtener_lotes, obtener_atributos
from utils.estadistica import (
    calcular_carta_p, calcular_carta_np,
    calcular_carta_c, calcular_carta_u,
    reglas_western_electric,
)


def render():
    st.markdown('''
    <div class="section-header">
        <h2 class="section-title">Análisis de Atributos Discretos</h2>
        <span class="section-subtitle">Cartas p · np · c · u · Diagrama de Pareto</span>
    </div>
    ''', unsafe_allow_html=True)

    lotes_atr = obtener_lotes("atributo")
    if not lotes_atr:
        st.markdown('<div class="empty-state"><div class="icon">🔢</div>'
                    '<p>No hay lotes de atributos registrados.</p></div>',
                    unsafe_allow_html=True)
        return

    opciones = {f"{l['codigo']} — {l['producto']} / {l['variable']}": l
                for l in lotes_atr}
    sel      = st.selectbox("Seleccionar Lote", list(opciones.keys()), key="atr_sel")
    lote     = opciones[sel]

    registros = obtener_atributos(lote["id"])
    if len(registros) < 2:
        st.markdown('<div class="alert-info">ℹ Necesitas al menos 2 subgrupos. '
                    'Ve a <strong>Trazabilidad → Carga de Datos</strong>.</div>',
                    unsafe_allow_html=True)
        return

    n_i     = np.array([r["n_inspecc"]  for r in registros])
    def_i   = np.array([r["n_defectos"] for r in registros])
    indices = np.arange(1, len(registros) + 1)

    tipo_carta = st.radio(
        "Carta de Control",
        ["p (proporción defectuosos)",
         "np (# defectuosos, n fijo)",
         "c (# defectos, n=1 o fijo)",
         "u (defectos por unidad)"],
        key="atr_tipo_carta",
    )

    tab_ctrl, tab_par = st.tabs(["📊 Carta de Control", "📉 Diagrama de Pareto"])

    with tab_ctrl:
        if "p" in tipo_carta:
            res = calcular_carta_p(n_i, def_i)
            stat = def_i / n_i
            ylabel = "Proporción p"
        elif "np" in tipo_carta:
            res = calcular_carta_np(n_i, def_i)
            stat = def_i.astype(float)
            ylabel = "# Defectuosos"
        elif " c " in tipo_carta:
            res = calcular_carta_c(def_i)
            stat = def_i.astype(float)
            ylabel = "# Defectos"
        else:
            res = calcular_carta_u(n_i, def_i)
            stat = def_i / n_i
            ylabel = "Defectos por unidad (u)"

        viol = reglas_western_electric(stat, res["UCL"], res.get("LCL", 0), res["CL"])

        if viol:
            st.markdown(f'<div class="alert-error">⚠ {len(viol)} punto(s) fuera de control: '
                        f'subgrupos {", ".join(str(v+1) for v in viol)}</div>',
                        unsafe_allow_html=True)
        else:
            st.markdown('<div class="alert-success">✅ Proceso en control estadístico.</div>',
                        unsafe_allow_html=True)

        colors = ["#E53935" if i in viol else "#3D7A3A" for i in range(len(stat))]
        fig = go.Figure()
        fig.add_hline(y=res["UCL"], line_dash="dash", line_color="#E53935",
                      line_width=1.5, annotation_text=f"UCL={res['UCL']:.4f}",
                      annotation_position="right")
        fig.add_hline(y=res["CL"],  line_dash="dot",  line_color="#F9A825",
                      line_width=1.5, annotation_text=f"CL={res['CL']:.4f}",
                      annotation_position="right")
        lcl = res.get("LCL", 0)
        if lcl > 0:
            fig.add_hline(y=lcl, line_dash="dash", line_color="#1976D2",
                          line_width=1.5, annotation_text=f"LCL={lcl:.4f}",
                          annotation_position="right")
        fig.add_trace(go.Scatter(
            x=indices, y=stat, mode="lines+markers",
            line=dict(color="#3D7A3A", width=1.8),
            marker=dict(color=colors, size=9,
                        line=dict(width=1, color="white")),
            name=ylabel,
        ))
        fig.update_layout(
            title=dict(text=f"Carta {tipo_carta.split('(')[0].strip().upper()} — {lote['variable']}",
                       font=dict(family="DM Serif Display", size=15)),
            xaxis=dict(title="Subgrupo", showgrid=True, gridcolor="#E2E5DC"),
            yaxis=dict(title=ylabel, showgrid=True, gridcolor="#E2E5DC"),
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            font=dict(family="DM Sans", color="#1C2B1A"),
            height=380, margin=dict(l=0, r=80, t=40, b=30),
        )
        st.plotly_chart(fig, use_container_width=True)

        # Tabla de datos
        df_tbl = pd.DataFrame({
            "Subgrupo": indices,
            "n inspeccionados": n_i,
            "Defectos/NC": def_i,
            ylabel: np.round(stat, 4),
        })
        st.dataframe(df_tbl, use_container_width=True, hide_index=True)

    with tab_par:
        _pareto(registros, lote)


def _pareto(registros, lote):
    st.markdown("#### Diagrama de Pareto — Clasificación de Defectos")
    conteos: dict = {}
    for r in registros:
        tipos = json.loads(r.get("tipos_def") or "{}")
        for k, v in tipos.items():
            conteos[k] = conteos.get(k, 0) + v

    if not conteos:
        st.markdown('<div class="alert-info">ℹ No se registraron tipos de defecto en este lote.</div>',
                    unsafe_allow_html=True)
        return

    df_p = pd.DataFrame(list(conteos.items()), columns=["Defecto", "Frecuencia"])
    df_p = df_p.sort_values("Frecuencia", ascending=False).reset_index(drop=True)
    df_p["Acum. %"] = (df_p["Frecuencia"].cumsum() / df_p["Frecuencia"].sum() * 100).round(1)

    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=df_p["Defecto"], y=df_p["Frecuencia"],
        name="Frecuencia", marker_color="#3D7A3A",
        opacity=0.85,
    ))
    fig.add_trace(go.Scatter(
        x=df_p["Defecto"], y=df_p["Acum. %"],
        mode="lines+markers", name="% Acumulado",
        yaxis="y2",
        line=dict(color="#8B4513", width=2.5),
        marker=dict(size=8, color="#8B4513"),
    ))
    fig.add_hline(y=80, line_dash="dot", line_color="#F9A825",
                  yref="y2", annotation_text="80%", annotation_position="right")
    fig.update_layout(
        title=dict(text=f"Pareto — {lote['variable']}",
                   font=dict(family="DM Serif Display", size=15)),
        xaxis=dict(title="Tipo de Defecto", showgrid=False),
        yaxis=dict(title="Frecuencia", showgrid=True, gridcolor="#E2E5DC"),
        yaxis2=dict(title="% Acumulado", overlaying="y", side="right",
                    range=[0, 110], showgrid=False, ticksuffix="%"),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="DM Sans", color="#1C2B1A"),
        legend=dict(orientation="h", y=1.08, x=0),
        height=400, margin=dict(l=0, r=60, t=40, b=40),
    )
    st.plotly_chart(fig, use_container_width=True)
    st.dataframe(df_p, use_container_width=True, hide_index=True)
