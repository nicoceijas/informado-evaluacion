"""Busca notas para una edición. Uso: python3 scripts/buscar.py 'regex sin tildes' [horas] [excluye]"""
import json, sys
from comun import *
T = RAIZ / "trabajo"; ns = json.loads((T / "notas.json").read_text()); corte = datetime.fromisoformat((T / "corte.txt").read_text())
r = buscar(ns, corte, sys.argv[1], sys.argv[3] if len(sys.argv) > 3 else None, float(sys.argv[2]) if len(sys.argv) > 2 else 30)
print(len(r), "notas,", len({n["diario"] for n in r}), "diarios")
for n in r: print(n["id"], SIGLAS.get(n["diario"]), hora(n, "%d %H:%M"), n["titulo"], "|", (n.get("bajada") or "")[:230])
