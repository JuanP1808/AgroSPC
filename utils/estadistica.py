"""
Núcleo estadístico — SPC, pruebas de normalidad, capacidad del proceso.
Todas las funciones son puras (sin efectos secundarios).
"""
import numpy as np
import scipy.stats as stats
from typing import Tuple, Dict, List


# ══════════════════════════════════════════════════
#  NORMALIDAD
# ══════════════════════════════════════════════════

def prueba_shapiro(datos: np.ndarray) -> Tuple[float, float, bool]:
    """Retorna (W, p_valor, es_normal)."""
    datos = np.asarray(datos, dtype=float)
    w, p = stats.shapiro(datos[:5000])  # límite shapiro
    return float(w), float(p), p > 0.05


def prueba_anderson(datos: np.ndarray) -> Tuple[float, float, bool]:
    """Retorna (estadístico, valor_critico_5%, es_normal)."""
    datos = np.asarray(datos, dtype=float)
    result = stats.anderson(datos, dist="norm")
    stat   = float(result.statistic)
    # índice 2 = nivel de significancia 5%
    critico = float(result.critical_values[2])
    return stat, critico, stat < critico


# ══════════════════════════════════════════════════
#  CONSTANTES SPC
# ══════════════════════════════════════════════════

# Tabla de constantes para carta X̄-R y X̄-S (n = 2..25)
_A2 = {2:1.880,3:1.023,4:0.729,5:0.577,6:0.483,7:0.419,8:0.373,
       9:0.337,10:0.308,11:0.285,12:0.266,13:0.249,14:0.235,
       15:0.223,16:0.212,17:0.203,18:0.194,19:0.187,20:0.180,
       21:0.173,22:0.167,23:0.162,24:0.157,25:0.153}

_D3 = {2:0,3:0,4:0,5:0,6:0,7:0.076,8:0.136,9:0.184,10:0.223,
       11:0.256,12:0.284,13:0.308,14:0.329,15:0.348,16:0.364,
       17:0.379,18:0.392,19:0.404,20:0.414,21:0.425,22:0.434,
       23:0.443,24:0.452,25:0.459}

_D4 = {2:3.267,3:2.574,4:2.282,5:2.114,6:2.004,7:1.924,8:1.864,
       9:1.816,10:1.777,11:1.744,12:1.717,13:1.693,14:1.672,
       15:1.652,16:1.636,17:1.621,18:1.608,19:1.597,20:1.586,
       21:1.575,22:1.566,23:1.557,24:1.548,25:1.541}

_A3 = {2:2.659,3:1.954,4:1.628,5:1.427,6:1.287,7:1.182,8:1.099,
       9:1.032,10:0.975,11:0.927,12:0.886,13:0.850,14:0.817,
       15:0.789,16:0.763,17:0.739,18:0.718,19:0.698,20:0.680,
       21:0.663,22:0.647,23:0.633,24:0.619,25:0.606}

_B3 = {2:0,3:0,4:0,5:0,6:0.030,7:0.118,8:0.185,9:0.239,10:0.284,
       11:0.321,12:0.354,13:0.382,14:0.406,15:0.428,16:0.448,
       17:0.466,18:0.482,19:0.497,20:0.510,21:0.523,22:0.534,
       23:0.545,24:0.555,25:0.565}

_B4 = {2:3.267,3:2.568,4:2.266,5:2.089,6:1.970,7:1.882,8:1.815,
       9:1.761,10:1.716,11:1.679,12:1.646,13:1.618,14:1.594,
       15:1.572,16:1.552,17:1.534,18:1.518,19:1.503,20:1.490,
       21:1.477,22:1.466,23:1.455,24:1.445,25:1.435}

_d2 = {2:1.128,3:1.693,4:2.059,5:2.326,6:2.534,7:2.704,8:2.847,
       9:2.970,10:3.078,11:3.173,12:3.258,13:3.336,14:3.407,
       15:3.472,16:3.532,17:3.588,18:3.640,19:3.689,20:3.735,
       21:3.778,22:3.819,23:3.858,24:3.895,25:3.931}

_c4 = {2:0.7979,3:0.8862,4:0.9213,5:0.9400,6:0.9515,7:0.9594,
       8:0.9650,9:0.9693,10:0.9727,11:0.9754,12:0.9776,13:0.9794,
       14:0.9810,15:0.9823,16:0.9835,17:0.9845,18:0.9854,19:0.9862,
       20:0.9869,21:0.9876,22:0.9882,23:0.9887,24:0.9892,25:0.9896}


def _get_const(table, n, default=1.0):
    return table.get(int(n), default)


# ══════════════════════════════════════════════════
#  CARTAS X̄-R y X̄-S
# ══════════════════════════════════════════════════

def calcular_xbar_r(medias: np.ndarray, rangos: np.ndarray, n: int) -> Dict:
    xbar = float(np.mean(medias))
    rbar = float(np.mean(rangos))
    a2   = _get_const(_A2, n)
    d3   = _get_const(_D3, n)
    d4   = _get_const(_D4, n)
    return {
        "CL_X": xbar,
        "UCL_X": xbar + a2 * rbar,
        "LCL_X": max(0.0, xbar - a2 * rbar),
        "CL_R": rbar,
        "UCL_R": d4 * rbar,
        "LCL_R": d3 * rbar,
    }


def calcular_xbar_s(medias: np.ndarray, desv: np.ndarray, n: int) -> Dict:
    xbar = float(np.mean(medias))
    sbar = float(np.mean(desv))
    a3   = _get_const(_A3, n)
    b3   = _get_const(_B3, n)
    b4   = _get_const(_B4, n)
    return {
        "CL_X": xbar,
        "UCL_X": xbar + a3 * sbar,
        "LCL_X": max(0.0, xbar - a3 * sbar),
        "CL_S": sbar,
        "UCL_S": b4 * sbar,
        "LCL_S": b3 * sbar,
    }


# ══════════════════════════════════════════════════
#  CAPACIDAD
# ══════════════════════════════════════════════════

def calcular_cp_cpk(datos: np.ndarray, lei: float, les: float
                    ) -> Tuple[float, float, float, float]:
    datos = np.asarray(datos, dtype=float)
    mu    = datos.mean()
    # sigma estimada por rangos medios (se usa std ddof=1 para Cp a corto plazo)
    sigma = datos.std(ddof=1)
    if sigma == 0:
        return None, None, None, None
    cp  = (les - lei) / (6 * sigma)
    cpu = (les - mu)  / (3 * sigma)
    cpl = (mu  - lei) / (3 * sigma)
    cpk = min(cpu, cpl)
    return cp, cpk, cpu, cpl


def calcular_pp_ppk(datos: np.ndarray, lei: float, les: float
                    ) -> Tuple[float, float, float, float]:
    """Desempeño a largo plazo (usa sigma global ddof=0)."""
    datos = np.asarray(datos, dtype=float)
    mu    = datos.mean()
    sigma = datos.std(ddof=0)
    if sigma == 0:
        return None, None, None, None
    pp  = (les - lei) / (6 * sigma)
    ppu = (les - mu)  / (3 * sigma)
    ppl = (mu  - lei) / (3 * sigma)
    ppk = min(ppu, ppl)
    return pp, ppk, ppu, ppl


# ══════════════════════════════════════════════════
#  WESTERN ELECTRIC — 4 REGLAS BÁSICAS
# ══════════════════════════════════════════════════

def reglas_western_electric(datos: np.ndarray,
                             ucl: float, lcl: float, cl: float) -> List[int]:
    """
    Retorna lista de índices (0-based) que violan alguna de las 4 reglas básicas.
    Regla 1: 1 punto > 3σ
    Regla 2: 9 puntos consecutivos mismo lado
    Regla 3: 6 puntos consecutivos tendencia
    Regla 4: 14 puntos alternando arriba/abajo
    """
    arr = np.asarray(datos, dtype=float)
    sigma = (ucl - cl) / 3 if (ucl - cl) != 0 else 1e-9
    violaciones = set()
    n = len(arr)

    # Regla 1
    for i, v in enumerate(arr):
        if v > ucl or v < lcl:
            violaciones.add(i)

    # Regla 2 — 9 consecutivos al mismo lado de la línea central
    for i in range(8, n):
        ventana = arr[i-8:i+1]
        if all(v > cl for v in ventana) or all(v < cl for v in ventana):
            violaciones.update(range(i-8, i+1))

    # Regla 3 — 6 consecutivos en tendencia monotónica
    for i in range(5, n):
        ventana = arr[i-5:i+1]
        diffs   = np.diff(ventana)
        if all(d > 0 for d in diffs) or all(d < 0 for d in diffs):
            violaciones.update(range(i-5, i+1))

    # Regla 4 — 14 puntos alternando
    for i in range(13, n):
        ventana = arr[i-13:i+1]
        alterna = all((ventana[j] - ventana[j-1]) * (ventana[j+1] - ventana[j]) < 0
                      for j in range(1, len(ventana)-1))
        if alterna:
            violaciones.update(range(i-13, i+1))

    return sorted(violaciones)


# ══════════════════════════════════════════════════
#  CARTAS DE ATRIBUTOS
# ══════════════════════════════════════════════════

def calcular_carta_p(n_i: np.ndarray, def_i: np.ndarray) -> Dict:
    pbar = def_i.sum() / n_i.sum()
    nbar = n_i.mean()
    se   = np.sqrt(pbar * (1 - pbar) / nbar)
    return {
        "CL":  pbar,
        "UCL": min(1.0, pbar + 3 * se),
        "LCL": max(0.0, pbar - 3 * se),
    }


def calcular_carta_np(n_i: np.ndarray, def_i: np.ndarray) -> Dict:
    nbar  = float(np.mean(n_i))
    pbar  = def_i.sum() / n_i.sum()
    npbar = nbar * pbar
    se    = np.sqrt(npbar * (1 - pbar))
    return {
        "CL":  npbar,
        "UCL": npbar + 3 * se,
        "LCL": max(0.0, npbar - 3 * se),
    }


def calcular_carta_c(def_i: np.ndarray) -> Dict:
    cbar = float(np.mean(def_i))
    se   = np.sqrt(cbar)
    return {
        "CL":  cbar,
        "UCL": cbar + 3 * se,
        "LCL": max(0.0, cbar - 3 * se),
    }


def calcular_carta_u(n_i: np.ndarray, def_i: np.ndarray) -> Dict:
    ubar = def_i.sum() / n_i.sum()
    nbar = float(np.mean(n_i))
    se   = np.sqrt(ubar / nbar)
    return {
        "CL":  ubar,
        "UCL": ubar + 3 * se,
        "LCL": max(0.0, ubar - 3 * se),
    }


# ══════════════════════════════════════════════════
#  OUTLIERS
# ══════════════════════════════════════════════════

def detectar_outliers_iqr(datos: np.ndarray
                           ) -> Tuple[np.ndarray, float, float, float, float, float]:
    datos = np.asarray(datos, dtype=float)
    q1    = float(np.percentile(datos, 25))
    q3    = float(np.percentile(datos, 75))
    iqr   = q3 - q1
    lim_inf = q1 - 1.5 * iqr
    lim_sup = q3 + 1.5 * iqr
    outliers = datos[(datos < lim_inf) | (datos > lim_sup)]
    return outliers, q1, q3, iqr, lim_inf, lim_sup
