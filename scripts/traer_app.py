"""Copia la app de Informado y le cambia lo mínimo para que conviva con ella en el mismo celular.

Uso: python3 scripts/traer_app.py RUTA_DE_INFORMADO
El diseño no se toca acá: se cambia en `informado` y se vuelve a traer.
Si algún texto a reemplazar ya no existe, falla y no copia nada.
"""
import json, shutil, sys
from pathlib import Path
from PIL import Image, ImageChops

ORIGEN, DESTINO = Path(sys.argv[1]) / "app", Path(__file__).resolve().parent.parent / "app"
CAMBIOS = {
  "app.js": [
    ("const REPO = 'nicoceijas/informado';", "const REPO = 'nicoceijas/informado-evaluacion';"),
    ("'https://raw.githubusercontent.com/' + REPO + '/tiempo/tiempo.json'", "'https://raw.githubusercontent.com/nicoceijas/informado/tiempo/tiempo.json'"),
    # Las dos apps comparten dirección de base: lo guardado se separa, salvo las preferencias.
    ("const guardar = (k, v) => { try { localStorage.setItem(k,", "const COMPARTIDAS = ['modo_nico', 'mi_nombre', 'diseno', 'poster_estilo', 'poster_min', 'entrada_dia'];\nconst clave = k => COMPARTIDAS.includes(k) ? k : 'espejo:' + k;\nconst guardar = (k, v) => { try { localStorage.setItem(clave(k),"),
    ("JSON.parse(localStorage.getItem(k))", "JSON.parse(localStorage.getItem(clave(k)))"),
  ],
  "index.html": [
    ("<title>Informado</title>", "<title>Informado Espejo</title>\n<meta name=\"robots\" content=\"noindex\">"),
  ],
  "sw.js": [
    ("const CACHE = 'informado-v", "const CACHE = 'espejo-v"),
    # Solo borra copias propias: las de Informado están en el mismo origen.
    ("ks.filter(k => k !== CACHE)", "ks.filter(k => k.startsWith('espejo-') && k !== CACHE)"),
  ],
}
textos = {}
for f, cambios in CAMBIOS.items():
    t = (ORIGEN / f).read_text(encoding="utf-8")
    for a, b in cambios:
        if t.count(a) != 1: sys.exit(f"{f}: se esperaba una vez y está {t.count(a)}: {a[:60]}")
        t = t.replace(a, b)
    textos[f] = t
m = json.loads((ORIGEN / "manifest.webmanifest").read_text(encoding="utf-8"))
m.update(name="Informado Espejo", short_name="Espejo", id="/informado-evaluacion/", description="Informado, editado por Claude.")
textos["manifest.webmanifest"] = json.dumps(m, ensure_ascii=False, indent=2) + "\n"
DESTINO.mkdir(exist_ok=True)
for f in ORIGEN.iterdir():
    if f.name in textos: (DESTINO / f.name).write_text(textos[f.name], encoding="utf-8")
    elif f.suffix == ".png":   # mismo símbolo, con el papel en celeste para distinguirlo en la pantalla de inicio
        im = Image.open(f).convert("RGBA"); a = im.getchannel("A")
        r = ImageChops.multiply(im.convert("RGB"), Image.new("RGB", im.size, (165, 216, 240))); r.putalpha(a); r.save(DESTINO / f.name)
    else: shutil.copyfile(f, DESTINO / f.name)
print("app traída:", len(list(DESTINO.iterdir())), "archivos")
