"""Trae los datos de Informado, fija la hora de corte y arma la lectura.

Uso: python3 scripts/preparar.py cero|correccion [horas]
Deja todo en trabajo/ (no se sube): notas.json, codigo.json, titulos.json, notas_semana.json, corte.txt y lectura.txt.
En «cero», lectura.txt no trae secciones, temas ni títulos del código.
"""
import json, re, shutil, subprocess, sys
from comun import *
modo = sys.argv[1]; horas = float(sys.argv[2]) if len(sys.argv) > 2 else 24
T = RAIZ / "trabajo"; shutil.rmtree(T, ignore_errors=True); T.mkdir()
def traer(repo, rama):
    subprocess.run(["git", "clone", "-q", "--depth", "1", "--branch", rama, f"https://github.com/nicoceijas/{repo}", str(T / repo)], check=True)
traer("informado-recolector", "main"); traer("informado-procesamiento", "publicado"); traer("informado-titulos", "publicado")
P = T / "informado-procesamiento"
ns = cargar_notas(T / "informado-recolector/datos/notas")
corte = max(datetime.fromisoformat(n["visto_ultimo"]) for n in ns.values())
for a, b in ((P / "actual.json", "codigo.json"), (P / "notas_semana.json", "notas_semana.json"), (T / "informado-titulos/titulos.json", "titulos.json")): shutil.copyfile(a, T / b)
(T / "notas.json").write_text(json.dumps(ns, ensure_ascii=False)); (T / "corte.txt").write_text(corte.isoformat())
rec = sorted((n for n in ns.values() if 0 <= (corte - fecha(n)).total_seconds() <= horas * 3600), key=lambda n: n["fecha"], reverse=True)
pos = lambda n: n.get("home_mejor_pos") or 999
def linea(n, bajada=False):
    b = (n.get("bajada") or "").replace("\n", " ")
    return f"{n['id']} {SIGLAS.get(n['diario'], n['diario'])} {hora(n, '%d %H:%M')}{f' p{pos(n)}' if pos(n) <= 30 else ''} {n['titulo']}" + (f" | {b[:150]}" if bajada and b else "")
out = [f"CORTE {corte.astimezone(AR):%d/%m %H:%M} · {len(rec)} notas en {horas:g} h"]
if modo == "cero": out += [linea(n, True) for n in rec]
else:
    a = json.loads((T / "codigo.json").read_text()); tt = json.loads((T / "titulos.json").read_text())["titulos"]
    tm = {t["id"]: t for t in a["temas"]}; hs = {h["id"]: h for h in a["historias"]}; vistas = set()
    for i, x in enumerate(a["hoy"]["historias"], 1):
        h = hs[x]; N = sorted((n for k in h["temas"] if k in tm for n in tm[k]["notas"]), key=lambda n: n["fecha"], reverse=True)
        if i > 40: continue
        vistas |= {n["id"] for n in N}
        out.append(f"\n#{i} {x} [{h['seccion']}] {h['n_diarios']}d {h['n_notas']}n | {(tt.get(x) or {}).get('titulo') or 'SIN TÍTULO: ' + h['titulo']}")
        out += ["  " + linea(n) for n in N[:5]]
    otras = [n for n in rec if n["id"] not in vistas]
    out.append("\nEN PORTADA (hasta el puesto 20) Y FUERA DE ESOS TEMAS"); out += [linea(n) for n in otras if pos(n) <= 20]
    # Lo que la prueba del 29/12 mostró que la corrección no veía: hechos que afectan al AMBA y salen en pocos diarios.
    AFECTA = r"\b(paro|corte|marcha|subte|colectivo|tren|trenes|ramal|peaje|telepase|vuelos|aeroparque|feriado|asueto|bancos|tarifa|boleto|prepaga|expensas|vencimiento|alerta (amarilla|naranja|roja)|sin luz|sin agua|apagon|amba)\b"
    out.append("\nPUEDE AFECTAR AL AMBA Y NO ESTÁ ARRIBA"); out += [linea(n) for n in otras if pos(n) > 20 and re.search(AFECTA, sin_tildes(n["titulo"]))]
    previas = sorted((RAIZ / "ediciones").glob("*.json"))
    if previas:
        e = json.loads(previas[-1].read_text()); out.append(f"\nEDICIÓN ANTERIOR ({e['corte']})"); out += [f"{i}. {t['titulo']}" for i, t in enumerate(e["temas"], 1)]
rep = [json.loads(p.read_text()) for p in sorted((RAIZ / "reportes").glob("*.json"))]
rep = [r for r in rep if r["estado"] == "open"]
if rep: out.append("\nREPORTES ABIERTOS DE NICO"); out += [f"#{r['numero']} {r['titulo']}\n{(r['cuerpo'] or '').split('<!--')[0].strip()}" for r in rep]
(T / "lectura.txt").write_text("\n".join(out), encoding="utf-8")
print(corte.astimezone(AR).strftime("%Y-%m-%d-%H%M"), len(rec), "notas ·", len("\n".join(out)), "caracteres")
