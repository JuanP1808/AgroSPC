"""Vista: Exportación de Reportes."""
import streamlit as st
import pandas as pd
import numpy as np
import json
import io
from openpyxl import Workbook
from openpyxl.styles import (Font, PatternFill, Alignment, Border, Side)
from openpyxl.utils import get_column_letter
from database.db import (obtener_lotes, obtener_mediciones, obtener_atributos,
                          obtener_lote)
from utils.estadistica import calcular_cp_cpk, calcular_pp_ppk


def render():
    st.markdown('''
    <div class="section-header">
        <h2 class="section-title">Centro de Reportes</h2>
        <span class="section-subtitle">Exportación de datos y resúmenes estadísticos en Excel</span>
    </div>
    ''', unsafe_allow_html=True)

    lotes = obtener_lotes()
    if not lotes:
        st.markdown('<div class="empty-state"><div class="icon">📁</div>'
                    '<p>Sin datos para exportar.</p></div>', unsafe_allow_html=True)
        return

    tab_general, tab_lote = st.tabs(["📊 Reporte Global", "🔬 Reporte por Lote"])

    with tab_general:
        _reporte_global(lotes)

    with tab_lote:
        _reporte_lote(lotes)


def _reporte_global(lotes):
    st.markdown("Descarga la sábana completa de todos los lotes registrados.")

    rows = []
    for l in lotes:
        base = {
            "Código": l["codigo"],
            "Producto": l["producto"],
            "Tipo": l["tipo"],
            "Variable": l["variable"],
            "Unidad": l["unidad"],
            "Analista": l["analista"],
            "Subgrupo": l["subgrupo"],
            "LEI": l["lec_inf"],
            "Nominal": l["lec_nominal"],
            "LES": l["lec_sup"],
            "Fecha": l["fecha"],
            "Notas": l["notas"],
        }
        if l["tipo"] == "variable":
            meds = obtener_mediciones(l["id"])
            for m in meds:
                vals = json.loads(m["valores"])
                row  = dict(base)
                row.update({
                    "Subgrupo #": m["subgrupo_n"],
                    "N Observaciones": len(vals),
                    "Media": round(np.mean(vals), 4),
                    "Rango": round(np.max(vals) - np.min(vals), 4),
                    "Desv. Est.": round(np.std(vals, ddof=1) if len(vals)>1 else 0, 4),
                    "Valores": json.dumps(vals),
                })
                rows.append(row)
        else:
            atrs = obtener_atributos(l["id"])
            for a in atrs:
                row = dict(base)
                row.update({
                    "Subgrupo #": a["subgrupo_n"],
                    "N Inspeccionados": a["n_inspecc"],
                    "N Defectos": a["n_defectos"],
                    "Proporción p": round(a["n_defectos"]/a["n_inspecc"], 4),
                    "Tipos Defecto": a["tipos_def"],
                })
                rows.append(row)

    if rows:
        df = pd.DataFrame(rows)
        st.dataframe(df, use_container_width=True, hide_index=True)
        xlsx_bytes = _df_to_xlsx(df, "Datos_Global")
        st.download_button(
            "📥 Descargar Reporte Global (.xlsx)",
            data=xlsx_bytes,
            file_name="AgroSPC_Reporte_Global.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            type="primary",
        )
    else:
        st.markdown('<div class="alert-info">ℹ Los lotes no tienen datos cargados aún.</div>',
                    unsafe_allow_html=True)


def _reporte_lote(lotes):
    opciones = {f"{l['codigo']} — {l['producto']}": l for l in lotes}
    sel      = st.selectbox("Seleccionar Lote", list(opciones.keys()), key="rep_sel_lote")
    lote     = opciones[sel]

    if lote["tipo"] == "variable":
        meds = obtener_mediciones(lote["id"])
        if not meds:
            st.markdown('<div class="alert-info">ℹ Sin mediciones para este lote.</div>',
                        unsafe_allow_html=True)
            return

        all_vals = []
        for m in meds:
            all_vals.extend(json.loads(m["valores"]))
        arr = np.array(all_vals, dtype=float)

        # Estadística descriptiva
        desc = {
            "N Total Observaciones": len(arr),
            "N Subgrupos": len(meds),
            "Media (x̄)": round(arr.mean(), 4),
            "Mediana": round(np.median(arr), 4),
            "Desv. Estándar (s)": round(arr.std(ddof=1), 4),
            "Varianza": round(arr.var(ddof=1), 4),
            "Mínimo": round(arr.min(), 4),
            "Máximo": round(arr.max(), 4),
            "Rango": round(arr.max() - arr.min(), 4),
            "Asimetría": round(float(pd.Series(arr).skew()), 4),
            "Curtosis": round(float(pd.Series(arr).kurtosis()), 4),
        }

        lei = lote.get("lec_inf")
        les = lote.get("lec_sup")
        if lei is not None and les is not None:
            cp, cpk, cpu, cpl = calcular_cp_cpk(arr, lei, les)
            pp, ppk, ppu, ppl = calcular_pp_ppk(arr, lei, les)
            desc.update({
                "Cp": round(cp, 4) if cp else "—",
                "Cpk": round(cpk, 4) if cpk else "—",
                "Pp": round(pp, 4) if pp else "—",
                "Ppk": round(ppk, 4) if ppk else "—",
            })

        df_desc = pd.DataFrame(list(desc.items()), columns=["Estadístico", "Valor"])
        st.markdown(f"#### Resumen Estadístico — {lote['codigo']}")
        st.dataframe(df_desc, use_container_width=True, hide_index=True)

        # Tabla de mediciones
        rows_m = []
        for m in meds:
            vals = json.loads(m["valores"])
            rows_m.append({
                "Subgrupo": m["subgrupo_n"],
                "Valores": str(vals),
                "Media": round(np.mean(vals), 4),
                "Rango": round(np.max(vals)-np.min(vals), 4),
                "Desv.Est.": round(np.std(vals, ddof=1) if len(vals)>1 else 0, 4),
            })
        df_m = pd.DataFrame(rows_m)

        xlsx_bytes = _build_xlsx_variable(lote, df_desc, df_m)
        st.download_button(
            "📥 Descargar Reporte del Lote (.xlsx)",
            data=xlsx_bytes,
            file_name=f"AgroSPC_{lote['codigo']}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            type="primary",
        )

    else:  # atributo
        atrs = obtener_atributos(lote["id"])
        if not atrs:
            st.markdown('<div class="alert-info">ℹ Sin registros para este lote.</div>',
                        unsafe_allow_html=True)
            return
        rows_a = [{
            "Subgrupo": a["subgrupo_n"],
            "N Inspeccionados": a["n_inspecc"],
            "N Defectos/NC": a["n_defectos"],
            "Proporción p": round(a["n_defectos"]/a["n_inspecc"], 4),
        } for a in atrs]
        df_a = pd.DataFrame(rows_a)
        st.dataframe(df_a, use_container_width=True, hide_index=True)
        xlsx_bytes = _df_to_xlsx(df_a, "Datos")
        st.download_button(
            "📥 Descargar Reporte del Lote (.xlsx)",
            data=xlsx_bytes,
            file_name=f"AgroSPC_{lote['codigo']}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            type="primary",
        )


def _df_to_xlsx(df: pd.DataFrame, sheet_name: str) -> bytes:
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name=sheet_name)
        ws = writer.sheets[sheet_name]
        _format_ws(ws)
    return buf.getvalue()


def _build_xlsx_variable(lote, df_desc, df_meds) -> bytes:
    buf = io.BytesIO()
    wb  = Workbook()

    # Hoja de resumen
    ws1 = wb.active
    ws1.title = "Resumen Estadístico"
    _write_header(ws1, f"AgroSPC — Reporte: {lote['codigo']}  |  {lote['producto']}")
    start = 3
    for col_idx, col_name in enumerate(df_desc.columns, 1):
        cell = ws1.cell(row=start, column=col_idx, value=col_name)
        cell.font = Font(bold=True, color="FFFFFF", name="Calibri")
        cell.fill = PatternFill("solid", fgColor="3D7A3A")
        cell.alignment = Alignment(horizontal="center")
    for r_idx, row in enumerate(df_desc.itertuples(index=False), start+1):
        for c_idx, val in enumerate(row, 1):
            ws1.cell(row=r_idx, column=c_idx, value=val)
    _format_ws(ws1)

    # Hoja de mediciones
    ws2 = wb.create_sheet("Mediciones")
    _write_header(ws2, f"Mediciones — {lote['codigo']}")
    start = 3
    for col_idx, col_name in enumerate(df_meds.columns, 1):
        cell = ws2.cell(row=start, column=col_idx, value=col_name)
        cell.font = Font(bold=True, color="FFFFFF", name="Calibri")
        cell.fill = PatternFill("solid", fgColor="3D7A3A")
        cell.alignment = Alignment(horizontal="center")
    for r_idx, row in enumerate(df_meds.itertuples(index=False), start+1):
        for c_idx, val in enumerate(row, 1):
            ws2.cell(row=r_idx, column=c_idx, value=val)
    _format_ws(ws2)

    buf.seek(0)
    wb.save(buf)
    return buf.getvalue()


def _write_header(ws, title):
    ws.merge_cells("A1:F1")
    c = ws["A1"]
    c.value = title
    c.font = Font(bold=True, size=13, color="1C2B1A", name="Calibri")
    c.fill = PatternFill("solid", fgColor="C8E6C9")
    c.alignment = Alignment(horizontal="left", vertical="center")
    ws.row_dimensions[1].height = 24


def _format_ws(ws):
    for col in ws.columns:
        max_len = 0
        col_letter = get_column_letter(col[0].column)
        for cell in col:
            try:
                if cell.value:
                    max_len = max(max_len, len(str(cell.value)))
            except Exception:
                pass
        ws.column_dimensions[col_letter].width = min(max_len + 4, 50)
