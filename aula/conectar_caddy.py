"""Agrega /aula al bloque supernovalabsv.com del Caddyfile. Si no reconoce el bloque, no cambia nada."""
import re, sys

def conectar(texto, puerto):
    m = re.search(r"(?m)^supernovalabsv\.com\s*\{\n(.*?)^\}", texto, re.S)
    if not m:
        sys.exit("No encontré el bloque supernovalabsv.com")
    b = m.group(1)
    b, a = re.subn(r"(?m)^(\s*)header Content-Security-Policy ", r"\1@pagina not path /aula /aula/*\n\1header @pagina Content-Security-Policy ", b)
    b, n = re.subn(r"(?m)^([ \t]*)try_files \{path\} /index\.html\n[ \t]*file_server[ \t]*\n",
                   lambda x: "{0}redir /aula /aula/\n{0}handle /aula/* {{\n{0}{0}reverse_proxy 127.0.0.1:{1}\n{0}}}\n{0}handle {{\n{0}{0}try_files {{path}} /index.html\n{0}{0}file_server\n{0}}}\n".format(x.group(1), puerto), b)
    if n != 1 or a > 1:
        sys.exit("El bloque supernovalabsv.com es distinto a lo esperado")
    return texto[:m.start(1)] + b + texto[m.end(1):]

if __name__ == "__main__":
    ruta = sys.argv[1]
    nuevo = conectar(open(ruta).read(), sys.argv[2])
    open(ruta, "w").write(nuevo)
