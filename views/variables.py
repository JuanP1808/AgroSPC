"""Vista: Análisis de Variables Continuas."""
import streamlit as st
import pandas as pd
import numpy as np
import json
import plotly.graph_objects as go
import plotly.figure_factory as ff
from database.db import obtener_lotes, obtener_mediciones, obtener_lote
from utils.estadistica import (
    prueba_shapiro, prueba_anderson,
    calcular_xbar_r, calcular_xbar_s,
    calcular_cp_cpk, calcular_pp_ppk,
    reglas_western_electric,
    detectar_outliers_iqr,
)
import scipy.stats as stats


COLORES = {
    "linea":  "#3D7A3A",
    "ucl":    "#E53935",
    "lcl":    "#1976D2",
    "cl":     "#F9A825",
    "punto":  "#3D7A3A",
    "viol":   "#E53935",
}


def render():
    st.markdown('''
    <div class="section-header">
        <h2 class="section-title">Análisis de Variables Continuas</h2>
        <span class="section-subtitle">Normalidad · Gráficos de Control · Capacidad del Proceso</span>
    </div>
    ''', unsafe_allow_html=True)

    lotes_var = obtener_lotes("variable")
    if not lotes_var:
        st.markdown('<div class="empty-state"><div class="icon">📈</div>'
                    '<p>No hay lotes de variables registrados.<br>'
                    'Crea uno en la sección <strong>Trazabilidad</strong>.</p></div>',
                    unsafe_allow_html=True)
        return

    opciones = {f"{l['codigo']} — {l['producto']} / {l['variable']}": l
                for l in lotes_var}
    sel = st.selectbox("Seleccionar Lote", list(opciones.keys()), key="var_sel_lote")
    lote = opciones[sel]

    meds = obtener_mediciones(lote["id"])
    if len(meds) < 2:
        st.markdown('<div class="alert-info">ℹ Necesitas al menos 2 subgrupos cargados '
                    'para generar el análisis. Ve a <strong>Trazabilidad → Carga de Datos</strong>.</div>',
                    unsafe_allow_html=True)
        return

    # ─── Construir arrays ─────────────────────────────────────────────
    subgrupos = [json.loads(m["valores"]) for m in meds]
    n         = len(subgrupos[0])
    todos     = np.array([v for sg in subgrupos for v in sg], dtype=float)
    medias    = np.array([np.mean(sg) for sg in subgrupos])
    rangos    = np.array([np.max(sg) - np.min(sg) for sg in subgrupos])
    desv      = np.array([np.std(sg, ddof=1) if len(sg) > 1 else 0 for sg in subgrupos])
    k         = len(subgrupos)
    indices   = np.arange(1, k + 1)

    # ─── Tabs de análisis ─────────────────────────────────────────────
    (tab_norm, tab_ctrl, tab_cap, tab_out) = st.tabs([
        "🧪 Normalidad", "📊 Control X̄-R / X̄-S",
        "⚙ Capacidad Cp/Cpk", "🔍 Datos Atípicos",
    ])

    # ──────────────────────────────────────────────────────────────────
    with tab_norm:
        st.markdown("#### Pruebas de Normalidad")
        _normalidad(todos, lote)

    # ──────────────────────────────────────────────────────────────────
    with tab_ctrl:
        tipo_carta = st.radio("Tipo de Carta", ["X̄-R (Rango)", "X̄-S (Desviación Estándar)"],
                              horizontal=True, key="var_tipo_carta")
        if tipo_carta == "X̄-R (Rango)":
            _carta_xbar_r(medias, rangos, indices, n, lote)
        else:
            _carta_xbar_s(medias, desv, indices, n, lote)

    # ──────────────────────────────────────────────────────────────────
    with tab_cap:
        _capacidad(todos, lote)

    # ──────────────────────────────────────────────────────────────────
    with tab_out:
        _outliers(todos, lote)


# ─── Normalidad ──────────────────────────────────────────────────────
def _normalidad(datos, lote):
    col_sw, col_ad = st.columns(2)

    # Shapiro-Wilk
    with col_sw:
        st.markdown("**Shapiro-Wilk**")
        if len(datos) > 3:
            stat, p_val, normal = prueba_shapiro(datos)
            color = "green" if normal else "red"
            badge = "alert-success" if normal else "alert-error"
            verdict = "Distribución Normal ✓" if normal else "No Normal ✗"
            st.markdown(f'<div class="alert-info">W = {stat:.4f} | p-valor = {p_val:.4f}</div>',
                        unsafe_allow_html=True)
            st.markdown(f'<div class="{badge}">{verdict} (α = 0.05)</div>',
                        unsafe_allow_html=True)
        else:
            st.info("Se necesitan al menos 4 observaciones.")

    # Anderson-Darling
    with col_ad:
        st.markdown("**Anderson-Darling**")
        if len(datos) >= 8:
            stat, critico, normal = prueba_anderson(datos)
            badge = "alert-success" if normal else "alert-error"
            verdict = "Distribución Normal ✓" if normal else "No Normal ✗"
            st.markdown(f'<div class="alert-info">A² = {stat:.4f} | Crítico 5% = {critico:.4f}</div>',
                        unsafe_allow_html=True)
            st.markdown(f'<div class="{badge}">{verdict} (α = 5%)</div>',
                        unsafe_allow_html=True)
        else:
            st.info("Se necesitan al menos 8 observaciones.")

    st.markdown("---")
    col_h, col_qq = st.columns(2)

    with col_h:
        st.markdown("**Histograma con Curva Normal**")
        mu, sigma = datos.mean(), datos.std(ddof=1)
        fig = go.Figure()
        fig.add_trace(go.Histogram(
            x=datos, nbinsx=max(10, int(np.sqrt(len(datos)))),
            name="Datos", marker_color="#A5D6A7", opacity=0.8,
            histnorm="probability density",
        ))
        x_range = np.linspace(datos.min(), datos.max(), 200)
        fig.add_trace(go.Scatter(
            x=x_range, y=stats.norm.pdf(x_range, mu, sigma),
            mode="lines", name="Normal teórica",
            line=dict(color="#3D7A3A", width=2.5),
        ))
        _style_fig(fig, "Histograma de Datos", lote["variable"], "Densidad")
        st.plotly_chart(fig, use_container_width=True)

    with col_qq:
        st.markdown("**Q-Q Plot**")
        (osm, osr), (slope, intercept, r) = stats.probplot(datos, dist="norm")
        fig2 = go.Figure()
        fig2.add_trace(go.Scatter(
            x=osm, y=osr, mode="markers",
            marker=dict(color="#3D7A3A", size=7, opacity=0.8),
            name="Cuantiles observados",
        ))
        line_y = slope * np.array([osm[0], osm[-1]]) + intercept
        fig2.add_trace(go.Scatter(
            x=[osm[0], osm[-1]], y=line_y,
            mode="lines", name="Línea teórica",
            line=dict(color="#E53935", width=2, dash="dash"),
        ))
        _style_fig(fig2, "Q-Q Plot Normal", "Cuantiles Teóricos", "Cuantiles Observados")
        st.plotly_chart(fig2, use_container_width=True)


# ─── Carta X̄-R ──────────────────────────────────────────────────────
def _carta_xbar_r(medias, rangos, indices, n, lote):
    res = calcular_xbar_r(medias, rangos, n)
    viol_xbar = reglas_western_electric(medias, res["UCL_X"], res["LCL_X"], res["CL_X"])
    viol_r    = reglas_western_electric(rangos, res["UCL_R"], res["LCL_R"], res["CL_R"])

    _mostrar_limite_badges(res)

    col1, col2 = st.columns(2)
    with col1:
        fig = _build_control_chart(indices, medias, res["UCL_X"], res["LCL_X"],
                                   res["CL_X"], viol_xbar,
                                   f"Carta X̄ — {lote['variable']}", "Subgrupo", "Media")
        st.plotly_chart(fig, use_container_width=True)
    with col2:
        fig2 = _build_control_chart(indices, rangos, res["UCL_R"], res["LCL_R"],
                                    res["CL_R"], viol_r,
                                    f"Carta R — {lote['variable']}", "Subgrupo", "Rango")
        st.plotly_chart(fig2, use_container_width=True)

    _mostrar_violaciones(viol_xbar, viol_r, "Rangos")


# ─── Carta X̄-S ──────────────────────────────────────────────────────
def _carta_xbar_s(medias, desv, indices, n, lote):
    res = calcular_xbar_s(medias, desv, n)
    viol_xbar = reglas_western_electric(medias, res["UCL_X"], res["LCL_X"], res["CL_X"])
    viol_s    = reglas_western_electric(desv,  res["UCL_S"], res["LCL_S"], res["CL_S"])

    _mostrar_limite_badges(res)

    col1, col2 = st.columns(2)
    with col1:
        fig = _build_control_chart(indices, medias, res["UCL_X"], res["LCL_X"],
                                   res["CL_X"], viol_xbar,
                                   f"Carta X̄ — {lote['variable']}", "Subgrupo", "Media")
        st.plotly_chart(fig, use_container_width=True)
    with col2:
        fig2 = _build_control_chart(indices, desv, res["UCL_S"], res["LCL_S"],
                                    res["CL_S"], viol_s,
                                    f"Carta S — {lote['variable']}", "Subgrupo", "Desv. Est.")
        st.plotly_chart(fig2, use_container_width=True)

    _mostrar_violaciones(viol_xbar, viol_s, "Desv. Est.")


# ─── Capacidad ───────────────────────────────────────────────────────
def _capacidad(datos, lote):
    lei = lote.get("lec_inf")
    les = lote.get("lec_sup")
    nominal = lote.get("lec_nominal")

    if lei is None or les is None:
        st.markdown('<div class="alert-warning">⚠ El lote no tiene límites de especificación definidos. '
                    'Edita el lote en Trazabilidad para agregar LEI y LES.</div>',
                    unsafe_allow_html=True)
        return

    cp, cpk, cpu, cpl = calcular_cp_cpk(datos, lei, les)
    pp, ppk, ppu, ppl = calcular_pp_ppk(datos, lei, les)

    def badge(val, thr1=1.33, thr2=1.0):
        if val is None: return "—"
        if val >= thr1:  return f'<span class="kpi-badge-green">{val:.3f}</span>'
        if val >= thr2:  return f'<span class="kpi-badge-orange">{val:.3f}</span>'
        return f'<span class="kpi-badge-red">{val:.3f}</span>'

    st.markdown("#### Índices de Capacidad del Proceso")
    kc1, kc2, kc3, kc4 = st.columns(4)

    def kpi_cap(col, label, val, desc):
        col.markdown(f'''<div class="kpi-card">
            <div class="kpi-label">{label}</div>
            <div class="kpi-value" style="font-size:1.5rem">{badge(val)}</div>
            <div class="kpi-sub">{desc}</div>
        </div>''', unsafe_allow_html=True)

    kpi_cap(kc1, "Cp",  cp,  "Capacidad potencial")
    kpi_cap(kc2, "Cpk", cpk, "Capacidad real")
    kpi_cap(kc3, "Pp",  pp,  "Desempeño global")
    kpi_cap(kc4, "Ppk", ppk, "Desempeño real")

    st.markdown("""
    <div class="alert-info" style="margin-top:0.75rem">
    🟢 <strong>≥ 1.33</strong> — Proceso capaz &nbsp;|&nbsp;
    🟡 <strong>1.00 – 1.33</strong> — Marginalmente capaz &nbsp;|&nbsp;
    🔴 <strong>< 1.00</strong> — Proceso no capaz
    </div>
    """, unsafe_allow_html=True)

    # Gráfico de capacidad
    mu, sigma = datos.mean(), datos.std(ddof=1)
    x_plot = np.linspace(min(datos.min(), lei - 3*sigma),
                          max(datos.max(), les + 3*sigma), 400)
    y_plot = stats.norm.pdf(x_plot, mu, sigma)

    fig = go.Figure()
    # Áreas fuera de spec
    mask_low  = x_plot < lei
    mask_high = x_plot > les
    mask_ok   = (x_plot >= lei) & (x_plot <= les)
    fig.add_trace(go.Scatter(x=x_plot[mask_ok],  y=y_plot[mask_ok],
                             fill="tozeroy", fillcolor="rgba(61,122,58,0.18)",
                             line=dict(color="#3D7A3A", width=2), name="Dentro de spec"))
    fig.add_trace(go.Scatter(x=x_plot[mask_low],  y=y_plot[mask_low],
                             fill="tozeroy", fillcolor="rgba(229,57,53,0.18)",
                             line=dict(color="#E53935", width=1.5), name="Fuera de spec (bajo)"))
    fig.add_trace(go.Scatter(x=x_plot[mask_high], y=y_plot[mask_high],
                             fill="tozeroy", fillcolor="rgba(229,57,53,0.18)",
                             line=dict(color="#E53935", width=1.5), name="Fuera de spec (alto)"))
    for lim, col, name in [(lei, "#1976D2", "LEI"), (les, "#E53935", "LES")]:
        fig.add_vline(x=lim, line_dash="dash", line_color=col, line_width=2,
                      annotation_text=name, annotation_position="top")
    if nominal:
        fig.add_vline(x=nominal, line_dash="dot", line_color="#F9A825",
                      line_width=1.5, annotation_text="Nominal")
    fig.add_vline(x=mu, line_dash="solid", line_color="#3D7A3A",
                  annotation_text=f"μ={mu:.3f}", line_width=1.5)
    _style_fig(fig, "Distribución vs. Especificaciones", lote["variable"], "Densidad")
    st.plotly_chart(fig, use_container_width=True)


# ─── Outliers ────────────────────────────────────────────────────────
def _outliers(datos, lote):
    outliers, q1, q3, iqr, lim_inf, lim_sup = detectar_outliers_iqr(datos)
    n_out = len(outliers)

    st.markdown("#### Detección de Datos Atípicos (Método IQR)")

    oc1, oc2, oc3, oc4 = st.columns(4)
    oc1.metric("Q1", f"{q1:.4f}")
    oc2.metric("Q3", f"{q3:.4f}")
    oc3.metric("IQR", f"{iqr:.4f}")
    oc4.metric("Outliers detectados", n_out,
               delta=None if n_out == 0 else f"{n_out} observaciones",
               delta_color="inverse")

    if n_out > 0:
        st.markdown(f'<div class="alert-warning">⚠ Se detectaron {n_out} datos atípicos: '
                    f'{", ".join(f"{v:.4g}" for v in sorted(outliers))}</div>',
                    unsafe_allow_html=True)
    else:
        st.markdown('<div class="alert-success">✅ No se detectaron datos atípicos.</div>',
                    unsafe_allow_html=True)

    # Boxplot
    fig = go.Figure()
    fig.add_trace(go.Box(
        y=datos, name=lote["variable"],
        marker_color="#3D7A3A", boxmean="sd",
        line_color="#2E6B2B",
        marker=dict(
            outliercolor="#E53935",
            size=8,
        ),
        boxpoints="suspectedoutliers",
    ))
    _style_fig(fig, f"Boxplot — {lote['variable']}", "", lote["variable"])
    fig.update_layout(height=380)
    st.plotly_chart(fig, use_container_width=True)


# ─── Helpers ────────────────────────────────────────────────────────
def _build_control_chart(x, y, ucl, lcl, cl, violaciones, title, xlabel, ylabel):
    colors = [COLORES["viol"] if i in violaciones else COLORES["punto"]
              for i in range(len(y))]
    fig = go.Figure()
    fig.add_hline(y=ucl, line_dash="dash", line_color=COLORES["ucl"],
                  line_width=1.5, annotation_text=f"UCL={ucl:.4f}",
                  annotation_position="right")
    fig.add_hline(y=cl,  line_dash="dot",  line_color=COLORES["cl"],
                  line_width=1.5, annotation_text=f"CL={cl:.4f}",
                  annotation_position="right")
    if lcl > 0 or lcl < 0:
        fig.add_hline(y=lcl, line_dash="dash", line_color=COLORES["lcl"],
                      line_width=1.5, annotation_text=f"LCL={lcl:.4f}",
                      annotation_position="right")
    fig.add_trace(go.Scatter(
        x=x, y=y, mode="lines+markers",
        line=dict(color=COLORES["linea"], width=1.8),
        marker=dict(color=colors, size=9, symbol="circle",
                    line=dict(width=1, color="white")),
        name=ylabel,
    ))
    _style_fig(fig, title, xlabel, ylabel)
    fig.update_layout(height=340)
    return fig


def _style_fig(fig, title, xlabel, ylabel):
    fig.update_layout(
        title=dict(text=title, font=dict(family="DM Serif Display", size=15,
                                          color="#1C2B1A"), x=0.0),
        xaxis=dict(title=xlabel, showgrid=True, gridcolor="#E2E5DC",
                   tickfont=dict(family="DM Sans")),
        yaxis=dict(title=ylabel, showgrid=True, gridcolor="#E2E5DC",
                   tickfont=dict(family="DM Sans")),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="DM Sans", color="#1C2B1A"),
        margin=dict(l=0, r=80, t=40, b=30),
        legend=dict(orientation="h", yanchor="bottom", y=1.02,
                    xanchor="right", x=1, font=dict(size=11)),
    )


def _mostrar_limite_badges(res):
    info = " &nbsp;|&nbsp; ".join(
        f"<strong>{k}</strong>: {v:.4f}" for k, v in res.items()
    )
    st.markdown(f'<div class="alert-info">{info}</div>', unsafe_allow_html=True)


def _mostrar_violaciones(viol1, viol2, label2):
    total = len(viol1) + len(viol2)
    if total == 0:
        st.markdown('<div class="alert-success">✅ Ninguna violación a las Reglas de Western Electric detectada.</div>',
                    unsafe_allow_html=True)
    else:
        puntos = sorted(set(viol1) | set(viol2))
        st.markdown(f'<div class="alert-error">⚠ {total} violación(es) detectadas en subgrupos: '
                    f'{", ".join(str(p+1) for p in puntos)}</div>',
                    unsafe_allow_html=True)
