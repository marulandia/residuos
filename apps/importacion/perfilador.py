"""
Perfilador de archivos de datos (lectura + análisis de variables).

Reutilizable: dado cualquier archivo (xlsx/xls/xlsb/csv), devuelve su perfil
(hojas, fila de encabezado detectada, columnas, nº de filas, muestra).
Es el paso "lectura/análisis" obligatorio para cada archivo nuevo.
"""
import warnings
warnings.simplefilter("ignore")


def _engine(path):
    p = path.lower()
    if p.endswith(".xlsb"):
        return "pyxlsb"
    if p.endswith(".xls"):
        return "xlrd"
    return "openpyxl"


def detectar_header(df_raw, max_scan=12):
    """Heurística: fila donde empiezan los encabezados (más celdas no nulas y textuales)."""
    mejor, mejor_score = 0, -1
    for i in range(min(max_scan, len(df_raw))):
        fila = df_raw.iloc[i]
        no_nulas = fila.notna().sum()
        textuales = sum(isinstance(v, str) for v in fila)
        score = no_nulas + textuales
        if score > mejor_score:
            mejor, mejor_score = i, score
    return mejor


def perfilar_archivo(path, header="auto", muestra=2):
    import pandas as pd
    p = path.lower()

    if p.endswith(".csv"):
        for enc in ("utf-8-sig", "latin-1"):
            try:
                with open(path, encoding=enc, newline="") as f:
                    primera = f.readline()
                delim = ";" if primera.count(";") > primera.count(",") else ","
                df = pd.read_csv(path, encoding=enc, sep=delim, nrows=5000)
                return {"tipo": "csv", "encoding": enc, "delim": delim,
                        "hojas": [{"nombre": "(csv)", "header_row": 0,
                                   "ncols": df.shape[1], "nfilas_aprox": len(df),
                                   "columnas": [str(c) for c in df.columns],
                                   "muestra": df.head(muestra).to_dict("records")}]}
            except Exception:
                continue
        return {"tipo": "csv", "error": "no se pudo leer"}

    eng = _engine(path)
    try:
        xls = pd.ExcelFile(path, engine=eng)
    except Exception as e:
        return {"tipo": "excel", "error": f"{eng}: {e}"}

    hojas = []
    for sh in xls.sheet_names:
        try:
            crudo = pd.read_excel(xls, sheet_name=sh, header=None, nrows=15)
            hrow = detectar_header(crudo) if header == "auto" else int(header)
            df = pd.read_excel(xls, sheet_name=sh, header=hrow, nrows=5000)
            df = df.dropna(axis=1, how="all")
            hojas.append({"nombre": sh, "header_row": hrow,
                          "ncols": df.shape[1], "nfilas_aprox": len(df),
                          "columnas": [str(c) for c in df.columns][:60],
                          "muestra": df.head(muestra).to_dict("records")})
        except Exception as e:
            hojas.append({"nombre": sh, "error": str(e)})
    return {"tipo": "excel", "engine": eng, "n_hojas": len(xls.sheet_names), "hojas": hojas}
