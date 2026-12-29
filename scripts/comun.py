import json, re, subprocess, unicodedata
from datetime import datetime, timedelta, timezone
from pathlib import Path
RAIZ = Path(__file__).resolve().parent.parent
AR = timezone(timedelta(hours=-3))
SIGLAS = {"lanacion": "LN", "infobae": "IN", "ambito": "AM", "clarin": "CL", "perfil": "PF", "cronista": "CR", "popular": "DP", "ole": "OL", "pagina12": "P12"}
def sin_tildes(s): return "".join(c for c in unicodedata.normalize("NFD", str(s).lower()) if unicodedata.category(c) != "Mn")
def fecha(n): return datetime.fromisoformat(n["fecha"])
def hora(n, f="%H:%M"): return fecha(n).astimezone(AR).strftime(f)
def cargar_notas(carpeta):
    ns = {}
    for p in sorted(Path(carpeta).glob("20*.json"))[-6:]:
        d = json.loads(p.read_text(encoding="utf-8"))
        for n in (d if isinstance(d, list) else d.get("notas", list(d.values()))): ns[n["id"]] = n
    return ns
def buscar(ns, corte, incluye, excluye=None, horas=30):
    r = []
    for n in ns.values():
        if not 0 <= (corte - fecha(n)).total_seconds() <= horas * 3600: continue
        if re.search(incluye, sin_tildes(n["titulo"] + " " + (n.get("bajada") or ""))) and not (excluye and re.search(excluye, sin_tildes(n["titulo"]))): r.append(n)
    return sorted(r, key=lambda n: n["fecha"], reverse=True)
