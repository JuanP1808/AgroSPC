"""Vista: Trazabilidad — Registro y gestión de lotes."""
import streamlit as st
import pandas as pd
import time
from datetime import datetime
from database.db import (insertar_lote, obtener_lotes,
                         obtener_lote, eliminar_lote,
                         obtener_mediciones, obtener_atributos,
                         insertar_medicion, eliminar_mediciones,
                         insertar_atributo, eliminar_atributos_lote)
import json
import numpy as np


def render():
    st.markdown('''
    <div class="section-header">
        <h2 class="section-title">Gestión de Lotes</h2>
        <span class="section-subtitle">Registro, seguimiento y carga de datos por lote</span>
    </div>
    ''', unsafe_allow_html=True)

    tab_nuevo, tab_lista, tab_datos = st.tabs([
        "➕ Nuevo Lote", "📋 Lotes Registrados", "📥 Carga de Datos"
    ])

    # Obtener lotes existentes para validaciones
    lotes_existentes = obtener_lotes()

    # ── TAB 1: Nuevo lote ────────────────────────────────────────────
    with tab_nuevo:
        st.markdown("### Crear Lote de Análisis")
        c1, c2 = st.columns(2)
        with c1:
            codigo   = st.text_input("Código del Lote *", placeholder="Ej: LOT-2024-001")
            producto = st.text_input("Nombre del Producto *",
                                     placeholder="Ej: Sábila, Mango, Manzanilla")
            analista = st.text_input("Analista Responsable", placeholder="Nombre completo")
            fecha    = st.date_input("Fecha de Registro", value=datetime.today())
        with c2:
            tipo     = st.selectbox("Tipo de Análisis *",
                                    ["variable", "atributo"],
                                    format_func=lambda x: "📈 Variable Continua" if x == "variable"
                                                          else "🔢 Atributo Discreto")
            variable = st.text_input("Variable o Atributo a Medir *",
                                     placeholder="Ej: Peso (g), pH, Frutos podridos")
            unidad   = st.text_input("Unidad de Medida", placeholder="g, cm, %, ppm")
            subgrupo = st.number_input("Tamaño del Subgrupo", min_value=2,
                                       max_value=25, value=5, step=1)

        mostrar_limites = tipo == "variable"
        lec_inf = lec_sup = lec_nominal = None
        if mostrar_limites:
            st.markdown("**Especificaciones del Proceso** *(opcional — necesario para Cp/Cpk)*")
            lc1, lc2, lc3 = st.columns(3)
            with lc1: lec_inf     = st.number_input("Límite Inferior (LEI)", value=None,
                                                     format="%g", key="lei")
            with lc2: lec_nominal = st.number_input("Nominal / Target",     value=None,
                                                     format="%g", key="nom")
            with lc3: lec_sup     = st.number_input("Límite Superior (LES)", value=None,
                                                     format="%g", key="les")

        notas = st.text_area("Notas Adicionales", placeholder="Observaciones del lote...",
                             height=80)

        if st.button("✅ Registrar Lote", type="primary", use_container_width=False):
            # 1. Validar campos obligatorios
            if not codigo or not producto or not variable:
                st.error("⚠ Por favor completa los campos obligatorios (*).")
            
            # 2. Validar si el código ya existe antes de insertar
            elif any(l['codigo'].strip().upper() == codigo.strip().upper() for l in lotes_existentes):
                st.warning(f"⚠ El código '{codigo}' ya está registrado. Por favor usa un código diferente para este lote.")
            
            else:
                try:
                    insertar_lote({
                        "codigo": codigo.strip(),
                        "producto": producto.strip(),
                        "tipo": tipo,
                        "variable": variable.strip(),
                        "unidad": unidad.strip() if unidad else "",
                        "analista": analista.strip() if analista else "",
                        "lec_inf": lec_inf,
                        "lec_sup": lec_sup,
                        "lec_nominal": lec_nominal,
                        "subgrupo": int(subgrupo),
                        "fecha": str(fecha),
                        "notas": notas.strip() if notas else "",
                    })
                    
                    # Confirmación visual potente
                    st.toast(f"✅ Lote {codigo} registrado con éxito", icon="🌿")
                    st.success(f"¡Excelente! El lote '{codigo}' para {producto} ha sido guardado exitosamente.")
                    st.balloons()
                    
                    # Pequeña pausa para que el usuario vea el mensaje antes del refresh
                    time.sleep(2)
                    st.rerun()
                    
                except Exception as e:
                    st.error(f"Error inesperado al guardar: {e}")

    # ── TAB 2: Lista de lotes ────────────────────────────────────────
    with tab_lista:
        if not lotes_existentes:
            st.markdown('<div class="empty-state"><div class="icon">📋</div><p>No hay lotes registrados.</p></div>',
                        unsafe_allow_html=True)
        else:
            df = pd.DataFrame(lotes_existentes)
            show = df[["codigo","producto","tipo","variable","unidad",
                        "analista","subgrupo","fecha"]].copy()
            show.columns = ["Código","Producto","Tipo","Variable","Unidad",
                            "Analista","Subgrupo","Fecha"]
            show["Tipo"] = show["Tipo"].map({"variable":"📈 Variable",
                                             "atributo":"🔢 Atributo"})
            st.dataframe(show, use_container_width=True, hide_index=True)

            st.markdown("---")
            st.markdown("**Eliminar Lote**")
            opciones_del = {f"{l['codigo']} — {l['producto']}": l["id"] for l in lotes_existentes}
            sel_del = st.selectbox("Seleccionar lote a eliminar", list(opciones_del.keys()))
            if st.button("🗑 Eliminar Lote Seleccionado", type="secondary"):
                lid = opciones_del[sel_del]
                eliminar_mediciones(lid)
                eliminar_atributos_lote(lid)
                eliminar_lote(lid)
                st.toast("Lote eliminado correctamente", icon="🗑")
                st.rerun()

    # ── TAB 3: Carga de datos ────────────────────────────────────────
    with tab_datos:
        if not lotes_existentes:
            st.markdown('<div class="alert-info">ℹ Primero debes registrar un lote en la pestaña anterior.</div>',
                        unsafe_allow_html=True)
            return

        opciones_data = {f"{l['codigo']} — {l['producto']} ({l['tipo']})": l for l in lotes_existentes}
        sel_nombre = st.selectbox("Seleccionar Lote para Cargar Datos", list(opciones_data.keys()),
                                   key="sel_lote_datos")
        lote_sel = opciones_data[sel_nombre]

        st.markdown(f"**Lote:** `{lote_sel['codigo']}` | **Producto:** {lote_sel['producto']} | "
                    f"**Variable:** {lote_sel['variable']} {lote_sel['unidad']} | "
                    f"**Subgrupo:** {lote_sel['subgrupo']} observaciones")

        if lote_sel["tipo"] == "variable":
            _cargar_variable(lote_sel)
        else:
            _cargar_atributo(lote_sel)


def _cargar_variable(lote):
    meds = obtener_mediciones(lote["id"])
    n_actual = len(meds)
    siguiente = n_actual + 1
    n = lote["subgrupo"]

    st.markdown("#### Ingreso de Datos")
    
    metodo = st.radio("Método de ingreso:", 
                      ["Manual (Casilla por casilla)", "Masivo (Pegar desde Excel/CSV)"], 
                      horizontal=True)

    if metodo == "Manual (Casilla por casilla)":
        st.markdown(f"**Subgrupo #{siguiente}**")
        cols_inp = st.columns(min(n, 5))
        valores = []
        for i in range(n):
            col = cols_inp[i % 5]
            v = col.number_input(f"Obs. {i+1}", value=None, format="%g",
                                 key=f"var_inp_{i}")
            valores.append(v)

        if st.button("➕ Agregar Subgrupo", type="primary"):
            if any(v is None for v in valores):
                st.error("Completa todas las observaciones del subgrupo.")
            else:
                insertar_medicion({
                    "lote_id": lote["id"],
                    "subgrupo_n": siguiente,
                    "valores": json.dumps(valores),
                    "fecha": datetime.now().isoformat(timespec="seconds"),
                })
                st.toast(f"Subgrupo #{siguiente} agregado", icon="✅")
                st.rerun()

    else:
        st.markdown(f"**Pegado Masivo de Subgrupos** (a partir del #{siguiente})")
        st.info(f"Cada línea será un subgrupo y debe contener exactamente **{n} valores**.")
        
        datos_pegados = st.text_area("Pega tus datos aquí:", height=150, 
                                     placeholder=f"Ejemplo:\n12.1, 11.5, 11.2, 12.3, 12.2\n12.0, 11.4, 11.1, 12.4, 12.1")
        
        if st.button("➕ Cargar Subgrupos Masivamente", type="primary"):
            if datos_pegados.strip():
                lineas = datos_pegados.strip().split('\n')
                nuevos_subgrupos = []
                
                for idx, linea in enumerate(lineas):
                    linea = linea.strip()
                    if not linea: continue
                    
                    if '\t' in linea: partes = linea.split('\t')
                    elif ';' in linea: partes = linea.split(';')
                    else: partes = linea.split(',')
                    
                    partes = [p.strip().replace(',', '.') for p in partes if p.strip()]
                    
                    if len(partes) != n:
                        st.error(f"Línea {idx+1}: Se esperaban {n} valores, se hallaron {len(partes)}.")
                        return
                        
                    try:
                        valores_float = [float(p) for p in partes]
                        nuevos_subgrupos.append({
                            "lote_id": lote["id"],
                            "subgrupo_n": siguiente + len(nuevos_subgrupos),
                            "valores": json.dumps(valores_float),
                            "fecha": datetime.now().isoformat(timespec="seconds"),
                        })
                    except ValueError:
                        st.error(f"Línea {idx+1}: Contiene valores no numéricos.")
                        return
                
                if nuevos_subgrupos:
                    for sg in nuevos_subgrupos:
                        insertar_medicion(sg)
                    st.toast(f"Se cargaron {len(nuevos_subgrupos)} subgrupos", icon="🚀")
                    st.rerun()
            else:
                st.warning("⚠ Pega los datos antes de cargar.")

    st.markdown("---")
    if meds:
        resumen = []
        for m in meds:
            vals = json.loads(m["valores"])
            resumen.append({
                "Subgrupo": m["subgrupo_n"],
                "Valores": " | ".join(f"{v:.3g}" for v in vals),
                "Media (x̄)": f"{np.mean(vals):.4f}",
                "Rango (R)": f"{np.max(vals)-np.min(vals):.4f}",
                "Fecha": m["fecha"],
            })
        st.dataframe(pd.DataFrame(resumen), use_container_width=True, hide_index=True)
        if st.button("🗑 Borrar Todas las Mediciones", type="secondary"):
            eliminar_mediciones(lote["id"])
            st.rerun()


def _cargar_atributo(lote):
    atrs = obtener_atributos(lote["id"])
    n_actual = len(atrs)
    siguiente = n_actual + 1

    st.markdown(f"#### Registro de Atributos — Subgrupo #{siguiente}")
    c1, c2 = st.columns(2)
    with c1: n_insp = st.number_input("Unidades Inspeccionadas (n)", min_value=1, value=50, key="atr_ninsp")
    with c2: n_def  = st.number_input("Unidades con Defecto", min_value=0, value=0, key="atr_ndef")

    tipos_raw = st.text_area("Desglose de Defectos (Pareto): `Nombre: cantidad`",
                             placeholder="Golpes: 3\nManchas: 2", height=100)

    if st.button("➕ Guardar Subgrupo", type="primary"):
        tipos_dict = {}
        if tipos_raw.strip():
            for line in tipos_raw.strip().splitlines():
                if ":" in line:
                    k, v = line.split(":", 1)
                    try: tipos_dict[k.strip()] = int(v.strip())
                    except: pass

        insertar_atributo({
            "lote_id": lote["id"], "subgrupo_n": siguiente, "n_inspecc": int(n_insp),
            "n_defectos": int(n_def), "tipos_def": json.dumps(tipos_dict),
            "fecha": datetime.now().isoformat(timespec="seconds"),
        })
        st.toast(f"Registro #{siguiente} guardado", icon="🔢")
        st.rerun()

    if atrs:
        df_atr = pd.DataFrame([{
            "Subgrupo": a["subgrupo_n"], "Inspeccionados": a["n_inspecc"],
            "Defectos": a["n_defectos"], "p": f"{a['n_defectos']/a['n_inspecc']:.4f}",
            "Fecha": a["fecha"]
        } for a in atrs])
        st.dataframe(df_atr, use_container_width=True, hide_index=True)
        if st.button("🗑 Borrar Datos", type="secondary"):
            eliminar_atributos_lote(lote["id"])
            st.rerun()