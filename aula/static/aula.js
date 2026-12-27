{
const $ = (s) => document.querySelector(s);
const csrf = $('meta[name=csrf]').content;

// Botón de copiar y confirmaciones del panel
document.addEventListener('click', async (e) => {
  const b = e.target.closest('[data-copiar]');
  if (!b) return;
  const t = $(b.dataset.copiar);
  try { await navigator.clipboard.writeText(t.value); } catch { t.select(); document.execCommand('copy'); }
  b.textContent = 'Copiado';
});
document.addEventListener('submit', (e) => {
  if (e.target.dataset.confirmar && !confirm(e.target.dataset.confirmar)) e.preventDefault();
});

// Avance del video. El servidor decide cuánto se vio; aquí solo se reporta.
const caja = $('.vid[data-url]');
if (caja) {
  let max = +caja.dataset.max, hecho = caja.dataset.hecho === '1', seg = max, dur = 0, ultimo = 0;
  const libre = caja.dataset.libre === '1';
  async function reportar() {
    ultimo = Date.now();
    try {
      const r = await fetch(caja.dataset.url, { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-CSRF': csrf }, body: JSON.stringify({ seg: max, dur }) });
      if (!r.ok) throw 0;
      if ((await r.json()).hecho && !hecho) {
        hecho = true;
        $('#sig').classList.remove('off'); $('#sig').removeAttribute('aria-disabled');
        $('#nota').textContent = 'Video completado. Ya podés seguir.';
      }
    } catch { $('#nota').textContent = 'No se pudo guardar tu avance. Revisá tu internet y recargá la página.'; }
  }
  // Devuelve a dónde regresar si la persona intentó adelantar
  function tiempo(s, d) {
    if (d > 0) dur = d;
    if (!libre && !hecho && s > max + 3) return max;
    seg = s; max = Math.max(max, s);
    if (Date.now() - ultimo > 5000) reportar();
    return null;
  }
  const inicio = hecho || libre ? 0 : max;
  const v = caja.querySelector('video'), f = caja.querySelector('iframe');
  if (v) {
    v.addEventListener('loadedmetadata', () => { if (inicio) v.currentTime = inicio; });
    v.addEventListener('timeupdate', () => { if (v.seeking) return; const x = tiempo(v.currentTime, v.duration); if (x !== null) v.currentTime = x; });
    v.addEventListener('seeking', () => { if (!libre && !hecho && v.currentTime > max + 3) v.currentTime = max; });
    v.addEventListener('pause', reportar); v.addEventListener('ended', reportar);
  } else if (f && window.playerjs) {
    const p = new playerjs.Player(f);
    p.on('ready', () => {
      if (inicio) p.setCurrentTime(inicio);
      p.on('timeupdate', (t) => { if (typeof t === 'string') t = JSON.parse(t); const x = tiempo(t.seconds, t.duration); if (x !== null) p.setCurrentTime(x); });
      p.on('pause', reportar); p.on('ended', reportar);
    });
  }
}
}
