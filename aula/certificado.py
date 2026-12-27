"""PDF del certificado, con el mismo diseño del ejemplo de la página."""
import io, re
from pathlib import Path
from reportlab.graphics import renderPDF
from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics.shapes import Drawing
from reportlab.lib.colors import HexColor, white
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

AQUI = Path(__file__).parent
for p in (500, 700):
    pdfmetrics.registerFont(TTFont(f"G{p}", AQUI / "static" / f"grotesk-{p}.ttf"))
LOGO = (AQUI / "logo.txt").read_text()
MESES = "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split()
W, H = 842, 595

def fecha_larga(iso):
    a, m, d = map(int, iso.split("-"))
    return f"{d} de {MESES[m - 1]} de {a}"

def logo(c, x, y, lado, trazo, centro):
    c.saveState(); c.translate(x, y + lado); c.scale(lado / 100, -lado / 100)
    p = c.beginPath()
    for op, a, b in re.findall(r"([MLZ])(?:([\d.]+),([\d.]+))?", LOGO):
        p.moveTo(float(a), float(b)) if op == "M" else p.lineTo(float(a), float(b)) if op == "L" else p.close()
    c.setFillColor(trazo); c.setStrokeColor(trazo); c.drawPath(p, stroke=0, fill=1, fillMode=0)
    c.circle(12, 80, 7, 0, 1); c.setLineWidth(3); c.circle(86, 20, 13.5, 1, 0)
    c.setFillColor(centro); c.circle(86, 20, 8, 0, 1); c.restoreState()

def crear(nombre, curso, horas, fecha, codigo, enlace):
    b = io.BytesIO(); c = canvas.Canvas(b, pagesize=(W, H)); c.setTitle(f"Certificado {codigo}"); c.setAuthor("SuperNova Lab SV")
    cy, az, tinta, gris = map(HexColor, ("#00E5FF", "#0077DD", "#05070D", "#4B556B"))
    c.setFillColor(HexColor("#080D18")); c.rect(0, 0, 150, H, 0, 1); c.setFillColor(HexColor("#0AA5FF")); c.rect(150, 0, 3, H, 0, 1)
    logo(c, 26, 255, 98, cy, white)
    c.setFillColor(white); c.setFont("G700", 21); c.drawCentredString(75, 226, "SuperNova")
    c.setFillColor(cy); c.setFont("G500", 12); c.drawCentredString(77, 205, "L A B   S V")
    logo(c, 590, 130, 210, HexColor("#EFFCFF"), white)
    c.setStrokeColor(HexColor("#D9DEE6")); c.setLineWidth(.7); c.rect(182, 34, 628, 527)
    x = 496
    def linea(y, t, f, s, col, ancho=560):
        while pdfmetrics.stringWidth(t, f, s) > ancho: s -= .5
        c.setFillColor(col); c.setFont(f, s); c.drawCentredString(x, y, t)
    c.setFillColor(tinta); c.setFont("G700", 45)
    t = "CERTIFICADO"; an = pdfmetrics.stringWidth(t, "G700", 45) + 10 * 5; c.drawString(x - an / 2, 482, t, charSpace=5)
    linea(454, "DE APROBACIÓN", "G500", 17, az)
    linea(400, "SuperNova Lab SV otorga el presente certificado a", "G500", 15, gris)
    linea(338, nombre, "G700", 36, tinta); c.setStrokeColor(HexColor("#B8C4D4")); c.line(280, 324, 712, 324)
    linea(290, "por haber completado y aprobado el curso", "G500", 15, gris)
    linea(254, curso, "G700", 24, az)
    linea(226, f"con una duración de {horas}, modalidad virtual grabada.", "G500", 15, gris)
    c.setStrokeColor(tinta); c.setLineWidth(1); c.line(222, 112, 412, 112); c.line(452, 112, 622, 112)
    for px, a, d in ((317, "Coordinación Académica", "SuperNova Lab SV"), (537, "Fecha de emisión", "El Salvador")):
        c.setFillColor(tinta); c.setFont("G700", 13); c.drawCentredString(px, 95, a); c.setFillColor(gris); c.setFont("G500", 11); c.drawCentredString(px, 79, d)
    c.setFillColor(tinta); c.setFont("G500", 13); c.drawCentredString(537, 119, fecha_larga(fecha))
    q = QrCodeWidget(enlace, barLevel="M", barBorder=2); x0, y0, x1, y1 = q.getBounds(); s = 92
    dib = Drawing(s, s, transform=[s / (x1 - x0), 0, 0, s / (y1 - y0), 0, 0]); dib.add(q)
    c.setFillColor(white); c.rect(686, 74, s, s, 0, 1); renderPDF.draw(dib, c, 686, 74)
    c.setFillColor(gris); c.setFont("G500", 9.5); c.drawCentredString(732, 62, codigo); c.drawCentredString(732, 49, "Verificá este certificado")
    c.drawCentredString(x - 60, 44, "supernovalabsv.com"); c.save(); b.seek(0)
    return b
