"""Controla una edición y arma los datos de la app.

Uso: python3 scripts/armar.py ediciones/AAAA-MM-DD-HHMM.json
Si el control encuentra un error, no escribe nada.
"""
import json, re, shutil, sys
from comun import *
E = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")); T = RAIZ / "trabajo"
ns = json.loads((T / "notas.json").read_text()); A = json.loads((T / "codigo.json").read_text())
corte = datetime.fromisoformat(E["corte"]); hoy = corte.astimezone(AR).date()
SEC = {**A["secciones"], "otros": "Otros"}; CTX = {t["id"]: t for t in A["temas"]}; HS = {h["id"]: h for h in A["historias"]}
errores, avisos = [], []
def notas_de(t):
    ids = list(t.get("notas", []))
    for h in t.get("historias", []): ids += [n["id"] for k in HS[h]["temas"] for n in CTX[k]["notas"]] if h in HS else errores.append(f"{t['id']}: no existe la historia {h}") or []
    if t.get("incluye"): ids += [n["id"] for n in buscar(ns, corte, t["incluye"], t.get("excluye"), t.get("horas", 30))]
    if t.get("saca"): ids = [i for i in ids if i in ns and not re.search(t["saca"], sin_tildes(ns[i]["titulo"]))]
    for i in [*t.get("notas", []), t["ultimo"]]:
        if i not in ns: errores.append(f"{t['id']}: no existe la nota {i}")
    return sorted((ns[i] for i in dict.fromkeys([*ids, t["ultimo"]]) if i in ns), key=lambda n: n["fecha"], reverse=True)
def ficha(n): return {**{c: n.get(c) for c in ("id", "diario", "titulo", "url", "fecha", "edicion_impresa", "home_mejor_pos")}, "bajada": n.get("bajada") or ""}
if not 8 <= len(E["temas"]) <= 12: errores.append(f"hay {len(E['temas'])} temas: tienen que ser de 8 a 12")
if len({t["id"] for t in E["temas"]}) != len(E["temas"]): errores.append("hay ids repetidos")
dias = [(hoy - timedelta(days=6 - k)).isoformat() for k in range(7)]
H, TM, TT, dueno = [], [], {}, {}
for i, t in enumerate(E["temas"], 1):
    N = notas_de(t); hid = "ed-" + t["id"]; sec = t["seccion"]
    if errores: continue
    if sec not in SEC: errores.append(f"{t['id']}: sección desconocida {sec}"); continue
    if len(t["titulo"]) > 110: errores.append(f"{t['id']}: título de {len(t['titulo'])} caracteres")
    if not t.get("por_que"): errores.append(f"{t['id']}: falta por_que")
    # Cada cifra del título tiene que estar en las notas. Si está en una sola, se avisa para mirarla (error del 29/12).
    for c in re.findall(r"\d+(?:[.,]\d+)*", t["titulo"]):
        d = lambda s: re.sub(r"(?<=\d)\.(?=\d{3}\b)", "", s)
        q = sum(bool(re.search(rf"(?<![\d,]){re.escape(d(c))}(?![\d])", d(n["titulo"] + " " + (n.get("bajada") or "")))) for n in N)
        if q == 0: (avisos if c in str(t.get("cifra_de", "")) else errores).append(f"{t['id']}: la cifra {c} no está en sus notas" + (f" (fuente declarada: {t.get('cifra_de')})" if t.get("cifra_de") else ""))
        elif q == 1: avisos.append(f"{t['id']}: la cifra {c} está en una sola nota: mirá su bajada")
    for n in N:
        if n["id"] in dueno: avisos.append(f"nota repetida en {dueno[n['id']]} y {t['id']}: {n['titulo'][:70]}")
        dueno[n["id"]] = t["id"]
    dia = lambda n: fecha(n).astimezone(AR).date().isoformat(); cta = [sum(dia(n) == d for n in N) for d in dias]
    feed = [{"dia": d, "eventos": [{"tema": hid, "titulo": n["titulo"], "fecha": n["fecha"], "notas": [n["id"]]} for n in sorted((n for n in N if dia(n) == d), key=lambda n: n["id"] != t["ultimo"])]} for d in sorted({dia(n) for n in N}, reverse=True)]
    if dia(ns[t["ultimo"]]) != hoy.isoformat() and any(dia(n) == hoy.isoformat() for n in N): errores.append(f"{t['id']}: «ultimo» es de otro día y hay notas de hoy: elegí una de hoy")
    diarios = sorted({n["diario"] for n in N}); tapas = len({n["diario"] for n in N if (n.get("home_mejor_pos") or 99) <= 3})
    b = dict(id=hid, titulo=t["rotulo"], seccion=sec, seccion_nombre=t.get("seccion_nombre") or SEC[sec], n_notas=len(N), puntaje=100 - i, convergencia=100 - i, jerarquia=100 - i)
    TM.append(b | dict(terminos=[], diarios=diarios, n_tapas_home=tapas, dias={d: c for d, c in zip(dias, cta) if c}, en_seguimiento=False, activo_hoy=True, puntaje_hoy=100 - i, ultima=N[0]["fecha"], notas=[ficha(n) for n in N]))
    H.append(b | dict(temas=[hid], ultimo=ns[t["ultimo"]]["titulo"], n_diarios=len(diarios), n_dias=sum(c > 0 for c in cta), desde=dia(N[-1]), dias=cta, hoy=cta[-1], tapas=tapas, feed=feed, puesto=i, estado_hecho="", vigencia=100 - i))
    TT[hid] = dict(titulo=t["titulo"], propuesto=t["titulo"], control_ok=True, control_motivos=[], rotulo=t["rotulo"], huella=E["corte"] + hid, foto=[ficha(ns[t["ultimo"]])] if ns[t["ultimo"]].get("bajada") else [], n_notas=len(N), generado=t.get("hecho_nuevo") or (corte - timedelta(days=1)).isoformat(), modelo="edición", anteriores=[])
for p in E["avisos"]:
    for i in p["notas"]:
        if i not in ns: errores.append(f"aviso {p['quien']}: no existe la nota {i}")
for a in avisos: print("AVISO", a)
if errores: print(*("ERROR " + e for e in errores), sep="\n"); sys.exit(1)
ids = [h["id"] for h in H]; A["generado"] = E["corte"]; A.update(historias=H, temas=TM, afecta=[], hoy=dict(fecha=hoy.isoformat(), temas=ids, historias=ids))
A["semana"].update(propuestos=ids, propuestos_temas=ids, afuera=[], hasta=hoy.isoformat())
for c in ("propuestos_cuota", "afuera_cuota"):
    if c in A["semana"]: A["semana"][c] = ids if c[0] == "p" else []
A["tu_dia"]["paros"] = [dict(estado=p["estado"], quien=p["quien"], fecha=p["fecha"], notas=[ficha(ns[i]) for i in p["notas"]]) for p in E["avisos"]]
D = RAIZ / "datos"; D.mkdir(exist_ok=True); J = lambda f, x: (D / f).write_text(json.dumps(x, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
J("actual.json", A); J("titulos.json", dict(generado=E["corte"], temas_de=E["corte"], modelo="edición", pendientes=[], estadisticas={}, errores=[], titulos=TT)); shutil.copyfile(T / "notas_semana.json", D / "notas_semana.json")
for h in H: print(h["puesto"], TT[h["id"]]["titulo"], f"· {h['n_diarios']} diarios, {h['n_notas']} notas")
