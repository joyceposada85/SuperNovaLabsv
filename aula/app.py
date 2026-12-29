"""Aula virtual de SuperNova Lab: videos con avance, pruebas y certificado verificable."""
import hashlib, json, os, random, re, secrets, sqlite3, sys, time
from datetime import date, timedelta
from functools import wraps
from pathlib import Path
from urllib.parse import quote, urlparse
from flask import (Blueprint, Flask, abort, flash, g, jsonify, redirect, render_template, request,
                   send_file, send_from_directory, session, url_for)
from werkzeug.middleware.proxy_fix import ProxyFix
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename
import certificado
from curso import CURSO, FINAL, HORAS, LECCIONES, MINIMO_VIDEO, MODULOS, minimo_prueba

DATOS = Path(os.environ.get("DATA_DIR", Path(__file__).parent / "datos"))
BASE = os.environ.get("BASE_URL", "http://localhost:8010").rstrip("/")
SEGURO = BASE.startswith("https://")
if SEGURO and not os.environ.get("SECRET_KEY"):
    sys.exit("Falta SECRET_KEY en el archivo .env")
DIAS_ACCESO, DIAS_ENLACE = 365, 14
HOSTS_VIDEO = {"player.mediadelivery.net", "iframe.mediadelivery.net"}
EXTENSIONES = {".xlsx", ".docx", ".pptx", ".pdf", ".csv", ".txt", ".zip"}
CLAVE_FALSA = generate_password_hash("x")

app = Flask(__name__, static_folder=None)
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)
app.config.update(SECRET_KEY=os.environ.get("SECRET_KEY") or secrets.token_hex(32), MAX_CONTENT_LENGTH=50 * 1024 * 1024,
                  SESSION_COOKIE_NAME="aula_sn", SESSION_COOKIE_PATH="/aula", SESSION_COOKIE_HTTPONLY=True,
                  SESSION_COOKIE_SAMESITE="Lax", SESSION_COOKIE_SECURE=SEGURO, PERMANENT_SESSION_LIFETIME=timedelta(days=30))
bp = Blueprint("aula", __name__, url_prefix="/aula", static_folder="static", static_url_path="/static")

ESQUEMA = """
CREATE TABLE IF NOT EXISTS alumnos(id INTEGER PRIMARY KEY, nombre TEXT NOT NULL, correo TEXT NOT NULL UNIQUE, clave TEXT,
  admin INTEGER NOT NULL DEFAULT 0, activo INTEGER NOT NULL DEFAULT 1, token TEXT, token_vence REAL, vence TEXT, version INTEGER NOT NULL DEFAULT 1);
CREATE TABLE IF NOT EXISTS lecciones(n INTEGER PRIMARY KEY, modulo INTEGER NOT NULL, titulo TEXT NOT NULL, minutos INTEGER NOT NULL,
  descripcion TEXT NOT NULL, video TEXT NOT NULL DEFAULT '', segundos REAL NOT NULL DEFAULT 0, archivo TEXT NOT NULL DEFAULT '', gratis INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS avance(alumno INTEGER, n INTEGER, maximo REAL NOT NULL DEFAULT 0, latido REAL NOT NULL, hecho INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(alumno, n));
CREATE TABLE IF NOT EXISTS preguntas(id INTEGER PRIMARY KEY, modulo INTEGER NOT NULL, pregunta TEXT NOT NULL, correcta TEXT NOT NULL, otras TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS pruebas(id INTEGER PRIMARY KEY, alumno INTEGER, modulo INTEGER, correctas INTEGER, total INTEGER, aprobada INTEGER, fecha TEXT);
CREATE TABLE IF NOT EXISTS certificados(codigo TEXT PRIMARY KEY, alumno INTEGER UNIQUE, nombre TEXT NOT NULL, curso TEXT NOT NULL, fecha TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS ajustes(clave TEXT PRIMARY KEY, valor TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS intentos(llave TEXT, momento REAL);
"""

# ---------- Base de datos ----------
def conectar():
    c = sqlite3.connect(DATOS / "aula.db", timeout=15)
    c.row_factory = sqlite3.Row
    return c

def iniciar():
    (DATOS / "materiales").mkdir(parents=True, exist_ok=True)
    c = conectar()
    c.execute("PRAGMA journal_mode=WAL")
    c.executescript(ESQUEMA)
    for i, (m, t, mi, d) in enumerate(LECCIONES, 1):
        c.execute("INSERT OR IGNORE INTO lecciones(n,modulo,titulo,minutos,descripcion) VALUES(?,?,?,?,?)", (i, m, t, mi, d))
    # El curso dejó de incluir ChatGPT: actualiza solo los textos que nadie haya editado
    c.execute("UPDATE lecciones SET titulo=? WHERE titulo=?", ("La misma tarea en las tres herramientas", "La misma tarea en las cuatro herramientas"))
    c.execute("UPDATE preguntas SET pregunta=? WHERE pregunta=?", ("¿Cómo comparás tres herramientas de forma justa?", "¿Cómo comparás cuatro herramientas de forma justa?"))
    c.commit(); c.close()

def db():
    if "db" not in g:
        g.db = conectar()
    return g.db

@app.teardown_appcontext
def cerrar(_):
    if "db" in g:
        g.pop("db").close()

def uno(q, *a): return db().execute(q, a).fetchone()
def todos(q, *a): return db().execute(q, a).fetchall()
def guardar(q, *a):
    with db():
        return db().execute(q, a)
def ajuste(k):
    f = uno("SELECT valor FROM ajustes WHERE clave=?", k)
    return f["valor"] if f else ""
huella = lambda t: hashlib.sha256(t.encode()).hexdigest()

# ---------- Sesión y seguridad ----------
@app.before_request
def antes():
    g.yo = None
    if session.get("id"):
        a = uno("SELECT * FROM alumnos WHERE id=? AND activo=1", session["id"])
        if a and a["version"] == session.get("v"):
            g.yo = a
        else:
            session.clear()
    if request.method == "POST":
        enviado = request.form.get("csrf") or request.headers.get("X-CSRF", "")
        if not secrets.compare_digest(enviado.encode(), session.get("csrf", "-").encode()):
            abort(400, "La página estuvo abierta mucho tiempo. Volvé atrás, recargala e intentá de nuevo.")

@app.context_processor
def comunes():
    session.setdefault("csrf", secrets.token_urlsafe(24))
    return dict(yo=g.get("yo"), csrf=session["csrf"], CURSO=CURSO, MODULOS=MODULOS, FINAL=FINAL)

@app.after_request
def cabeceras(r):
    r.headers["Content-Security-Policy"] = ("default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; media-src 'self' https:" + ("" if SEGURO else " http:") + "; "
        "frame-src https://player.mediadelivery.net https://iframe.mediadelivery.net; object-src 'none'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'")
    if request.endpoint != "aula.static":
        r.headers["Cache-Control"] = "private, no-store"
    return r

def vencido(a): return bool(a["vence"]) and a["vence"] < date.today().isoformat()

def entrar_requerido(f):
    @wraps(f)
    def w(*a, **k):
        if not g.yo:
            return redirect(url_for("aula.entrar"))
        if not g.yo["admin"] and vencido(g.yo):
            return render_template("aviso.html", titulo="Tu acceso venció", texto="Escribinos por WhatsApp al +503 6295-3409 si querés renovarlo. Tu certificado sigue siendo válido."), 403
        return f(*a, **k)
    return w

def admin_requerido(f):
    @wraps(f)
    def w(*a, **k):
        if not g.yo:
            return redirect(url_for("aula.entrar"))
        if not g.yo["admin"]:
            abort(404)
        return f(*a, **k)
    return w

@app.errorhandler(400)
@app.errorhandler(404)
@app.errorhandler(413)
def error(e):
    t = {404: "No encontramos esa página.", 413: "El archivo pesa más de 50 MB."}.get(e.code, e.description)
    return render_template("aviso.html", titulo="Algo no salió bien", texto=t), e.code

# ---------- Recorrido del curso ----------
def recorrido(aid):
    """Videos y pruebas en orden, con lo hecho y lo abierto para cada alumno."""
    hechos = {f["n"] for f in todos("SELECT n FROM avance WHERE alumno=? AND hecho=1", aid)}
    ok = {f["modulo"] for f in todos("SELECT DISTINCT modulo FROM pruebas WHERE alumno=? AND aprobada=1", aid)}
    lec, pasos = todos("SELECT * FROM lecciones ORDER BY n"), []
    for m in range(1, FINAL + 1):
        for l in lec:
            if l["modulo"] == m:
                pasos.append(dict(tipo="video", m=m, n=l["n"], titulo=l["titulo"], dato=f"{l['minutos']} min", hecho=l["n"] in hechos, url=url_for("aula.leccion", n=l["n"])))
        pasos.append(dict(tipo="prueba", m=m, titulo="Examen final" if m == FINAL else "Prueba del módulo", dato="", hecho=m in ok, url=url_for("aula.prueba", m=m)))
    abierto = True
    for p in pasos:
        p["abierto"] = abierto or p["hecho"]
        abierto = abierto and p["hecho"]
    return pasos

def paso_abierto(tipo, x):
    pasos = recorrido(g.yo["id"])
    i = next((i for i, p in enumerate(pasos) if p["tipo"] == tipo and p["n" if tipo == "video" else "m"] == x), None)
    if i is None:
        abort(404)
    return pasos, i, pasos[i]["abierto"] or bool(g.yo["admin"])

def avance_pct(pasos): return round(100 * sum(p["hecho"] for p in pasos) / len(pasos))

def fuente_video(l):
    """Devuelve (tipo, dirección). A los videos de Bunny se les agrega un permiso que vence en 6 horas."""
    u = urlparse(l["video"])
    if u.hostname in HOSTS_VIDEO:
        clave, vid, extra = ajuste("bunny"), u.path.rstrip("/").split("/")[-1], ""
        if clave:
            hasta = int(time.time()) + 6 * 3600
            extra = f"?token={huella(f'{clave}{vid}{hasta}')}&expires={hasta}"
        return "bunny", f"https://{u.hostname}{u.path}{extra}"
    return ("archivo", l["video"]) if l["video"] else ("", "")

@bp.route("/")
@entrar_requerido
def inicio():
    if g.yo["admin"]:
        return redirect(url_for("aula.panel"))
    pasos = recorrido(g.yo["id"])
    sig = next((p for p in pasos if not p["hecho"]), None)
    return redirect(sig["url"] if sig else url_for("aula.mi_certificado"))

@bp.route("/video/<int:n>")
@entrar_requerido
def leccion(n):
    pasos, i, abierto = paso_abierto("video", n)
    if not abierto:
        return redirect(url_for("aula.inicio"))
    l = uno("SELECT * FROM lecciones WHERE n=?", n)
    guardar("INSERT INTO avance(alumno,n,latido) VALUES(?,?,?) ON CONFLICT(alumno,n) DO UPDATE SET latido=excluded.latido", g.yo["id"], n, time.time())
    a = uno("SELECT * FROM avance WHERE alumno=? AND n=?", g.yo["id"], n)
    tipo, src = fuente_video(l)
    return render_template("video.html", l=l, a=a, pasos=pasos, pct=avance_pct(pasos), actual=pasos[i]["url"], sig=pasos[i + 1], tipo=tipo, src=src)

@bp.route("/muestra/<int:n>")
def muestra(n):
    l = uno("SELECT * FROM lecciones WHERE n=? AND gratis=1 AND video<>''", n) or abort(404)
    tipo, src = fuente_video(l)
    return render_template("muestra.html", l=l, tipo=tipo, src=src)

@bp.route("/avance/<int:n>", methods=["POST"])
@entrar_requerido
def avance(n):
    if not paso_abierto("video", n)[2]:
        abort(404)
    l, a = uno("SELECT * FROM lecciones WHERE n=?", n), uno("SELECT * FROM avance WHERE alumno=? AND n=?", g.yo["id"], n)
    try:
        seg, dur = float(request.json["seg"]), float(request.json.get("dur") or 0)
    except (TypeError, ValueError, KeyError):
        abort(400, "Dato inválido")
    if not a or not (0 <= seg < 86400) or not l["video"]:
        abort(400, "Dato inválido")
    if g.yo["admin"] and 1 < dur < 86400:  # la duración real la fija la administradora al abrir el video
        guardar("UPDATE lecciones SET segundos=? WHERE n=?", dur, n)
        l = uno("SELECT * FROM lecciones WHERE n=?", n)
    ahora = time.time()
    # Nadie puede avanzar más rápido que el doble de la velocidad normal
    tope = a["maximo"] + min(ahora - a["latido"], 1200) * 2.1 + 3
    maximo = max(a["maximo"], min(seg, tope))
    hecho = int(a["hecho"] or maximo >= MINIMO_VIDEO * (l["segundos"] or l["minutos"] * 60))
    guardar("UPDATE avance SET maximo=?, latido=?, hecho=? WHERE alumno=? AND n=?", maximo, ahora, hecho, g.yo["id"], n)
    return jsonify(hecho=bool(hecho), maximo=maximo)

@bp.route("/material/<int:n>")
@entrar_requerido
def material(n):
    if not paso_abierto("video", n)[2]:
        abort(404)
    l = uno("SELECT archivo FROM lecciones WHERE n=?", n)
    if not l["archivo"]:
        abort(404)
    return send_from_directory(DATOS / "materiales", l["archivo"], as_attachment=True)

@bp.route("/prueba/<int:m>", methods=["GET", "POST"])
@entrar_requerido
def prueba(m):
    pasos, i, abierto = paso_abierto("prueba", m)
    if not abierto:
        return redirect(url_for("aula.inicio"))
    pregs = todos("SELECT * FROM preguntas WHERE modulo=? ORDER BY id", m)
    minimo = minimo_prueba(m, len(pregs))
    if request.method == "POST" and pregs:
        bien = sum(request.form.get(f"p{p['id']}") == p["correcta"] for p in pregs)
        ok = bien >= minimo
        guardar("INSERT INTO pruebas(alumno,modulo,correctas,total,aprobada,fecha) VALUES(?,?,?,?,?,?)", g.yo["id"], m, bien, len(pregs), int(ok), date.today().isoformat())
        flash(f"Tuviste {bien} de {len(pregs)} correctas. " + ("¡Aprobado!" if ok else "Repasá el video e intentalo de nuevo."))
        return redirect(url_for("aula.prueba", m=m))
    azar = random.SystemRandom()
    lista = [dict(id=p["id"], texto=p["pregunta"], ops=azar.sample(o := [p["correcta"], *json.loads(p["otras"])], len(o))) for p in pregs]
    return render_template("prueba.html", m=m, lista=lista, minimo=minimo, hecho=pasos[i]["hecho"], pasos=pasos, pct=avance_pct(pasos), actual=pasos[i]["url"],
                           sig=pasos[i + 1] if i + 1 < len(pasos) else None)

# ---------- Certificado ----------
def emitir(a):
    """Solo se emite cuando todos los videos y pruebas están completos."""
    c = uno("SELECT * FROM certificados WHERE alumno=?", a["id"])
    if c or not all(p["hecho"] for p in recorrido(a["id"])):
        return c
    codigo = "SN-" + "".join(secrets.choice("ABCDEFGHJKMNPQRSTUVWXYZ23456789") for _ in range(10))
    guardar("INSERT OR IGNORE INTO certificados VALUES(?,?,?,?,?)", codigo, a["id"], a["nombre"], CURSO, date.today().isoformat())
    return uno("SELECT * FROM certificados WHERE alumno=?", a["id"])

@bp.route("/certificado")
@entrar_requerido
def mi_certificado():
    pasos = recorrido(g.yo["id"])
    c = emitir(g.yo)
    if not c:
        return redirect(url_for("aula.inicio"))
    return render_template("certificado.html", c=c, fecha=certificado.fecha_larga(c["fecha"]), enlace=f"{BASE}/aula/verificar/{c['codigo']}")

@bp.route("/certificado.pdf")
@entrar_requerido
def certificado_pdf():
    c = emitir(g.yo) or abort(404)
    pdf = certificado.crear(c["nombre"], c["curso"], HORAS, c["fecha"], c["codigo"], f"{BASE}/aula/verificar/{c['codigo']}")
    return send_file(pdf, mimetype="application/pdf", as_attachment=True, download_name=f"Certificado-{c['codigo']}.pdf")

@bp.route("/verificar/")
@bp.route("/verificar/<codigo>")
def verificar(codigo=""):
    codigo = (codigo or request.args.get("codigo", "")).strip().upper()
    c = uno("SELECT * FROM certificados WHERE codigo=?", codigo) if codigo else None
    return render_template("verificar.html", codigo=codigo, c=c, fecha=certificado.fecha_larga(c["fecha"]) if c else "")

# ---------- Entrada ----------
@bp.route("/entrar", methods=["GET", "POST"])
def entrar():
    if request.method == "POST":
        correo, ahora = request.form.get("correo", "").strip().lower(), time.time()
        llave = huella(f"{correo}|{request.remote_addr}")
        guardar("DELETE FROM intentos WHERE momento<?", ahora - 900)
        if uno("SELECT COUNT(*) c FROM intentos WHERE llave=?", llave)["c"] >= 8:
            flash("Demasiados intentos. Esperá 15 minutos.")
            return render_template("entrar.html", correo=correo), 429
        a = uno("SELECT * FROM alumnos WHERE correo=? AND activo=1", correo)
        if check_password_hash(a["clave"] if a and a["clave"] else CLAVE_FALSA, request.form.get("clave", "")) and a and a["clave"]:
            guardar("DELETE FROM intentos WHERE llave=?", llave)
            abrir_sesion(a)
            return redirect(url_for("aula.inicio"))
        guardar("INSERT INTO intentos VALUES(?,?)", llave, ahora)
        flash("El correo o la contraseña no coinciden.")
        return render_template("entrar.html", correo=correo), 401
    return redirect(url_for("aula.inicio")) if g.yo else render_template("entrar.html", correo="")

def abrir_sesion(a):
    session.clear()
    session.permanent = True
    session["id"], session["v"] = a["id"], a["version"]

@bp.route("/salir", methods=["POST"])
def salir():
    session.clear()
    return redirect(url_for("aula.entrar"))

@bp.route("/activar/<token>", methods=["GET", "POST"])
def activar(token):
    a = uno("SELECT * FROM alumnos WHERE token=? AND token_vence>? AND activo=1", huella(token), time.time())
    if not a:
        return render_template("aviso.html", titulo="Este enlace ya no sirve", texto="Ya se usó o venció. Escribinos por WhatsApp al +503 6295-3409 y te mandamos otro."), 404
    if request.method == "POST":
        c = request.form.get("clave", "")
        if len(c) < 8:
            flash("La contraseña debe tener al menos 8 caracteres.")
        elif c != request.form.get("clave2"):
            flash("Las contraseñas no son iguales.")
        else:
            vence = a["vence"] or (None if a["admin"] else (date.today() + timedelta(days=DIAS_ACCESO)).isoformat())
            guardar("UPDATE alumnos SET clave=?, token=NULL, token_vence=NULL, vence=?, version=version+1 WHERE id=?", generate_password_hash(c), vence, a["id"])
            abrir_sesion(uno("SELECT * FROM alumnos WHERE id=?", a["id"]))
            return redirect(url_for("aula.inicio"))
    return render_template("activar.html", a=a)

# ---------- Panel de administración ----------
def nuevo_enlace(aid):
    t = secrets.token_urlsafe(24)
    guardar("UPDATE alumnos SET token=?, token_vence=? WHERE id=?", huella(t), time.time() + DIAS_ENLACE * 86400, aid)
    a = uno("SELECT * FROM alumnos WHERE id=?", aid)
    msj = (f"¡Hola, {a['nombre'].split()[0]}! Ya está listo tu acceso al curso \"{CURSO}\".\n\n1. Entrá aquí y creá tu contraseña: {BASE}/aula/activar/{t}\n"
           f"2. Tu usuario es tu correo: {a['correo']}\n\nEl enlace sirve por {DIAS_ENLACE} días y solo se usa una vez. Tu certificado saldrá a nombre de {a['nombre']}; si hay algo que corregir, avisanos.")
    return render_template("enlace.html", a=a, msj=msj, wa="https://wa.me/?text=" + quote(msj))

@bp.route("/panel", methods=["GET", "POST"])
@admin_requerido
def panel():
    if request.method == "POST":
        nombre, correo = " ".join(request.form.get("nombre", "").split()), request.form.get("correo", "").strip().lower()
        if len(nombre.split()) < 2 or len(nombre) > 70 or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", correo):
            flash("Escribí nombre y apellido, y un correo válido.")
        elif uno("SELECT 1 FROM alumnos WHERE correo=?", correo):
            flash("Ese correo ya tiene acceso. Buscalo en la lista.")
        else:
            return nuevo_enlace(guardar("INSERT INTO alumnos(nombre,correo) VALUES(?,?)", nombre, correo).lastrowid)
        return redirect(url_for("aula.panel"))
    lista = []
    for a in todos("SELECT a.*, c.codigo FROM alumnos a LEFT JOIN certificados c ON c.alumno=a.id WHERE a.admin=0 ORDER BY a.id DESC"):
        estado = "Suspendido" if not a["activo"] else "Sin activar" if not a["clave"] else "Vencido" if vencido(a) else "Activo"
        lista.append(dict(a, pct=avance_pct(recorrido(a["id"])), estado=estado))
    faltan = [uno("SELECT COUNT(*) c FROM lecciones WHERE video=''")["c"], FINAL - uno("SELECT COUNT(DISTINCT modulo) c FROM preguntas")["c"]]
    return render_template("panel.html", lista=lista, faltan=faltan)

@bp.route("/panel/alumno/<int:aid>", methods=["POST"])
@admin_requerido
def panel_alumno(aid):
    a, que = uno("SELECT * FROM alumnos WHERE id=? AND admin=0", aid) or abort(404), request.form.get("que")
    if que == "enlace":
        return nuevo_enlace(aid)
    if que == "estado":
        guardar("UPDATE alumnos SET activo=1-activo, version=version+1 WHERE id=?", aid)
    elif que == "renovar":
        base = max(date.today(), date.fromisoformat(a["vence"]) if a["vence"] else date.today())
        guardar("UPDATE alumnos SET vence=? WHERE id=?", (base + timedelta(days=DIAS_ACCESO)).isoformat(), aid)
    elif que == "nombre":
        n = " ".join(request.form.get("nombre", "").split())
        if not 2 < len(n) <= 70:
            flash("Revisá el nombre.")
            return redirect(url_for("aula.panel"))
        guardar("UPDATE alumnos SET nombre=? WHERE id=?", n, aid)
        guardar("UPDATE certificados SET nombre=? WHERE alumno=?", n, aid)
    flash("Cambio guardado.")
    return redirect(url_for("aula.panel"))

@bp.route("/panel/videos", methods=["GET", "POST"])
@admin_requerido
def panel_videos():
    if request.method == "POST":
        f = request.form
        l = uno("SELECT * FROM lecciones WHERE n=?", f.get("n", type=int)) or abort(404)
        video = f.get("video", "").strip()
        src = re.search(r'src="([^"]+)"', video)  # acepta el código <iframe> completo o solo el enlace
        video = (src.group(1) if src else video).replace("&amp;", "&")
        u = urlparse(video)
        bunny = u.hostname in HOSTS_VIDEO and re.fullmatch(r"/(embed|play)/\d+/[\w-]+/?", u.path)
        propio = u.path.lower().endswith((".mp4", ".webm")) and (u.scheme == "https" or not SEGURO)
        minutos, arch = f.get("minutos", type=int) or 0, request.files.get("archivo")
        ext = Path(arch.filename).suffix.lower() if arch and arch.filename else ""
        if video and not (bunny or propio):
            flash("Ese enlace no es de Bunny Stream. Copiá el que dice Embed.")
        elif not f.get("titulo", "").strip() or not 0 < minutos < 300:
            flash("Revisá el título y los minutos.")
        elif ext and ext not in EXTENSIONES:
            flash("Ese tipo de archivo no se permite.")
        else:
            if bunny:
                video = f"https://{u.hostname}{u.path.replace('/play/', '/embed/')}"
            nombre = l["archivo"]
            if ext:
                nombre = secure_filename(arch.filename)
                if uno("SELECT 1 FROM lecciones WHERE archivo=? AND n<>?", nombre, l["n"]):
                    flash("Otro video ya usa un archivo con ese nombre. Cambiale el nombre.")
                    return redirect(url_for("aula.panel_videos") + f"#v{l['n']}")
                arch.save(DATOS / "materiales" / nombre)
            guardar("UPDATE lecciones SET titulo=?, minutos=?, descripcion=?, video=?, segundos=?, archivo=?, gratis=? WHERE n=?", f["titulo"].strip(), minutos,
                    f.get("descripcion", "").strip(), video, l["segundos"] if video == l["video"] else 0, nombre, int("gratis" in f), l["n"])
            flash(f"Video {l['n']} guardado." + (" Abrilo una vez para que el aula mida su duración." if video and video != l["video"] else ""))
        return redirect(url_for("aula.panel_videos") + f"#v{l['n']}")
    return render_template("panel_videos.html", lecciones=todos("SELECT * FROM lecciones ORDER BY n"), llave=bool(ajuste("bunny")))

@bp.route("/panel/llave", methods=["POST"])
@admin_requerido
def panel_llave():
    guardar("INSERT INTO ajustes VALUES('bunny',?) ON CONFLICT(clave) DO UPDATE SET valor=excluded.valor", request.form.get("llave", "").strip())
    flash("Llave guardada.")
    return redirect(url_for("aula.panel_videos"))

@bp.route("/panel/preguntas", methods=["GET", "POST"])
@admin_requerido
def panel_preguntas():
    if request.method == "POST":
        if request.files.get("archivo"):
            try:
                filas = [(int(p["modulo"]), p["pregunta"].strip(), p["correcta"].strip(), json.dumps([o.strip() for o in p["otras"]], ensure_ascii=False)) for p in json.load(request.files["archivo"])]
                assert filas and all(1 <= m <= FINAL and p and c and len(o) >= 1 and c not in o and all(o) for m, p, c, o in ((a, b, d, json.loads(e)) for a, b, d, e in filas))
            except (ValueError, KeyError, TypeError, AttributeError, AssertionError):
                flash("El archivo no tiene el formato correcto. No se cambió nada.")
            else:
                with db():
                    db().execute("DELETE FROM preguntas")
                    db().executemany("INSERT INTO preguntas(modulo,pregunta,correcta,otras) VALUES(?,?,?,?)", filas)
                flash(f"{len(filas)} preguntas cargadas.")
        else:
            f = request.form
            otras = [f.get(k, "").strip() for k in ("o1", "o2")]
            if not all([f.get("pregunta", "").strip(), f.get("correcta", "").strip(), *otras]) or f["correcta"].strip() in otras:
                flash("Completá la pregunta y las tres respuestas, sin repetir.")
            else:
                guardar("UPDATE preguntas SET pregunta=?, correcta=?, otras=? WHERE id=?", f["pregunta"].strip(), f["correcta"].strip(), json.dumps(otras, ensure_ascii=False), f.get("id", type=int))
                flash("Pregunta guardada.")
        return redirect(url_for("aula.panel_preguntas"))
    return render_template("panel_preguntas.html", pregs=[dict(p, otras=json.loads(p["otras"])) for p in todos("SELECT * FROM preguntas ORDER BY modulo,id")])

app.register_blueprint(bp)

if __name__ == "__main__":
    orden = sys.argv[1] if len(sys.argv) > 1 else ""
    iniciar()
    if orden == "admin":  # crea a la administradora o le da un enlace nuevo
        correo, t, c = sys.argv[2].lower(), secrets.token_urlsafe(24), conectar()
        c.execute("INSERT INTO alumnos(nombre,correo,admin) VALUES('Administración SuperNova Lab',?,1) ON CONFLICT(correo) DO UPDATE SET admin=1, activo=1", (correo,))
        c.execute("UPDATE alumnos SET token=?, token_vence=? WHERE correo=?", (huella(t), time.time() + 86400, correo))
        c.commit()
        print(f"{BASE}/aula/activar/{t}")
    elif orden == "respaldo":
        carpeta = DATOS / "respaldos"
        carpeta.mkdir(exist_ok=True)
        d = sqlite3.connect(carpeta / f"aula-{date.today()}.db")
        conectar().backup(d); d.close()
        for v in sorted(carpeta.glob("aula-*.db"))[:-14]:
            v.unlink()
    elif not orden:
        app.run(port=8010)
else:
    iniciar()
