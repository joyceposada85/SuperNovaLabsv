#!/bin/bash
# Instala o actualiza el aula en supernovalabsv.com/aula.
# No toca n8n ni las otras aulas. Si algo falla en Caddy, deja la configuración como estaba.
set -euo pipefail
RAMA=${1:-main}; DIR=/opt/aula-supernova; DATOS=/var/lib/aula-supernova; CADDY=/etc/caddy/Caddyfile
CORREO=info@supernovalabsv.com; SRV=aula-supernova
# Usa el puerto de la instalación anterior o busca uno libre
PUERTO=$(sed -n 's/^PUERTO=//p' /etc/$SRV.env 2>/dev/null || true)
if [ -z "$PUERTO" ]; then
  OCUPADOS=$(ss -Hltn)
  for p in $(seq 8020 8060); do
    if ! grep -qE ":$p([^0-9]|$)" <<<"$OCUPADOS" && ! grep -qE ":$p([^0-9]|$)" $CADDY; then PUERTO=$p; break; fi
  done
fi
[ -n "$PUERTO" ] || { echo "ERROR: no encontré un puerto libre. No se cambió nada."; exit 1; }
echo ">>> Puerto $PUERTO"
if [ -d $DIR/.git ]; then git -C $DIR fetch -q --depth 1 origin "$RAMA"; git -C $DIR reset -q --hard FETCH_HEAD
else git clone -q --depth 1 -b "$RAMA" https://github.com/joyceposada85/SuperNovaLabsv $DIR; fi
echo ">>> 1/5 Código listo"
[ -x $DIR/venv/bin/pip ] || python3 -m venv $DIR/venv
$DIR/venv/bin/pip install -q -r $DIR/aula/requirements.txt
echo ">>> 2/5 Librerías listas"
id $SRV >/dev/null 2>&1 || useradd --system --home $DATOS --shell /usr/sbin/nologin $SRV
mkdir -p $DATOS; NUEVA=0
if [ ! -f /etc/$SRV.env ]; then NUEVA=1; umask 077
  printf 'SECRET_KEY=%s\nBASE_URL=https://supernovalabsv.com\nDATA_DIR=%s\nPUERTO=%s\n' "$(python3 -c 'import secrets;print(secrets.token_hex(32))')" $DATOS $PUERTO > /etc/$SRV.env; umask 022; fi
chown -R $SRV:$SRV $DATOS; chmod 700 $DATOS
cat > /etc/systemd/system/$SRV.service <<S
[Unit]
Description=Aula SuperNova Lab
After=network.target
[Service]
User=$SRV
WorkingDirectory=$DIR/aula
EnvironmentFile=/etc/$SRV.env
Environment=PYTHONDONTWRITEBYTECODE=1
ExecStart=$DIR/venv/bin/gunicorn --workers 2 --bind 127.0.0.1:$PUERTO --timeout 120 app:app
Restart=always
NoNewPrivileges=true
ProtectSystem=strict
ProtectHome=true
PrivateTmp=true
ReadWritePaths=$DATOS
[Install]
WantedBy=multi-user.target
S
orden() ( set -a; . /etc/$SRV.env; PYTHONDONTWRITEBYTECODE=1; set +a; cd $DIR/aula; runuser -u $SRV -- $DIR/venv/bin/python app.py "$@" )
ENLACE=""; [ $NUEVA = 0 ] || ENLACE=$(orden admin $CORREO)
systemctl daemon-reload; systemctl enable -q $SRV; systemctl restart $SRV; sleep 3
curl -fsS -o /dev/null http://127.0.0.1:$PUERTO/aula/entrar || { echo "ERROR: el aula no encendió. Mandá captura de: journalctl -u $SRV -n 30"; exit 1; }
echo ">>> 3/5 Aula encendida"
cat > /etc/cron.d/$SRV <<S
20 3 * * * $SRV bash -c 'cd $DIR/aula && DATA_DIR=$DATOS PYTHONDONTWRITEBYTECODE=1 $DIR/venv/bin/python app.py respaldo'
S
echo ">>> 4/5 Respaldo diario programado"
if ! grep -q "handle /aula/\*" $CADDY; then
  COPIA=$CADDY.antes-aula; cp $CADDY $COPIA
  if python3 $DIR/aula/conectar_caddy.py $CADDY $PUERTO && caddy validate --config $CADDY --adapter caddyfile >/dev/null 2>&1 && systemctl reload caddy; then :
  else cp $COPIA $CADDY; echo "ERROR en Caddy: se dejó todo como estaba. Mandá captura de: cat $CADDY"; [ -z "$ENLACE" ] || echo "Guardá este enlace: $ENLACE"; exit 1; fi
fi
echo ">>> 5/5 LISTO: https://supernovalabsv.com/aula/"
[ -z "$ENLACE" ] || printf '\nCreá tu contraseña de administradora aquí (sirve 24 horas, no lo compartás):\n%s\n' "$ENLACE"
