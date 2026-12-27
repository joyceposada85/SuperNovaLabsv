import { PlayCircle, ListChecks, FileCheck2, Award } from 'lucide-react';
import LogoMark from '../components/common/LogoMark';
import './CursoIA.css';

/* ===== DATOS QUE CAMBIAN: se editan solo aquí ===== */
const PRECIO = '$24.95';
// Enlace de pago de Wompi. Vacío = todavía no se vende y el botón abre WhatsApp.
const LINK_PAGO = '';
const WHATSAPP = `https://wa.me/50362953409?text=${encodeURIComponent(
  'Hola, SuperNova Lab. Quiero que me avisen cuando abra el curso "IA para el trabajo".'
)}`;

const modulos = [
  { nombre: 'Empezá con buen pie', videos: [['Qué puede hacer la IA por vos y qué datos no pegar', 12], ['Cómo pedirle bien las cosas', 12]] },
  { nombre: 'ChatGPT para el día a día', videos: [['Correos difíciles y planes de trabajo', 12], ['Analizá un archivo de Excel', 12]] },
  { nombre: 'Claude para documentos e informes', videos: [['Del documento largo al informe', 13], ['Compará cotizaciones y creá una página sencilla', 12]] },
  { nombre: 'Gemini con las herramientas de Google', videos: [['Investigá y verificá las fuentes', 11], ['Gemini con Gmail y Drive', 12]] },
  { nombre: 'Copilot con Microsoft', videos: [['Word y Outlook: escribí y respondé más rápido', 12], ['Excel: fórmulas sin sufrir', 12]] },
  { nombre: '¿Cuál uso?', videos: [['La misma tarea en las cuatro herramientas', 15]] },
  { nombre: 'Proyecto final', videos: [['De los datos al informe, revisado y listo', 15]] },
];

const herramientas = [
  ['ChatGPT', 'Correos, ideas y análisis de archivos'],
  ['Claude', 'Documentos largos e informes'],
  ['Gemini', 'Búsqueda, Gmail y Drive'],
  ['Copilot', 'Word, Excel y Outlook'],
];

const pasos = [
  [PlayCircle, 'Mirá los videos', 'Al menos el 90 % de cada uno, en orden.'],
  [ListChecks, 'Aprobá las pruebas', '3 preguntas por módulo. Necesitás 2 correctas.'],
  [FileCheck2, 'Pasá el examen final', '10 preguntas. Necesitás 8 correctas.'],
  [Award, 'Recibí tu certificado', 'Se genera al aprobar, con código para verificarlo.'],
];

function BotonCompra() {
  return (
    <a className="btn btn-primary" href={LINK_PAGO || WHATSAPP} target="_blank" rel="noopener noreferrer">
      {LINK_PAGO ? `Comprar por ${PRECIO}` : 'Avisame cuando abra'}
    </a>
  );
}

export default function CursoIA() {
  return (
    <div className="curso">
      <a href="#contenido" className="skip-link">Saltar al contenido principal</a>
      <header className="curso__top">
        <div className="container">
          <a href="/" className="curso__logo"><LogoMark size={36} />SuperNova Lab SV</a>
          <nav className="curso__nav" aria-label="Navegación"><a href="/">Inicio</a><a href="/aula/">Entrar a mi aula</a></nav>
        </div>
      </header>

      <main id="contenido">
        <section className="curso__hero">
          <div className="container">
            <div>
              <h1>IA para el trabajo: aprendé cuál usar y cuándo</h1>
              <p className="curso__intro">
                ChatGPT, Claude, Gemini y Copilot en tareas reales de oficina.
                12 videos, 2 horas y media, a tu ritmo. No necesitás saber programar.
              </p>
              <p className="curso__precio">
                <strong>{PRECIO}</strong>
                <span>Un solo pago.<br />Sin mensualidades</span>
              </p>
              <div className="curso__botones">
                <BotonCompra />
                <a className="btn btn-secondary" href="#temario">Ver el temario</a>
              </div>
            </div>
            <div className="curso__tarea">
              <div><h2>Una sola tarea</h2>“Ordená estos gastos y hacé un resumen para mi jefe”</div>
              {herramientas.map(([nombre, uso]) => (
                <div key={nombre}><h2>{nombre}</h2>{uso}</div>
              ))}
            </div>
          </div>
        </section>

        <section id="temario" className="curso__sec">
          <div className="container">
            <h2>Lo que vas a ver</h2>
            <div className="curso__modulos">
              {modulos.map((m) => (
                <div key={m.nombre}>
                  <h3>{m.nombre}</h3>
                  <ul>
                    {m.videos.map(([titulo, min]) => (
                      <li key={titulo}><span>{titulo}</span><span>{min} min</span></li>
                    ))}
                  </ul>
                </div>
              ))}
            </div>
          </div>
        </section>

        <section className="curso__sec">
          <div className="container">
            <h2>Así conseguís tu certificado</h2>
            <ol className="curso__pasos">
              {pasos.map(([Icono, titulo, texto]) => (
                <li key={titulo}>
                  <Icono size={40} strokeWidth={1.6} aria-hidden="true" />
                  <h3>{titulo}</h3>
                  <p>{texto}</p>
                </li>
              ))}
            </ol>
          </div>
        </section>

        <section className="curso__sec">
          <div className="container">
            <h2>Antes de inscribirte</h2>
            <ul className="curso__notas">
              <li>Incluye archivos de práctica con datos ficticios y prompts listos para copiar.</li>
              <li>Algunas funciones dependen del plan de cada herramienta. Las suscripciones no están incluidas.</li>
              <li>Es un curso independiente, sin afiliación con OpenAI, Anthropic, Google ni Microsoft.</li>
            </ul>
            <BotonCompra />
          </div>
        </section>
      </main>

      <footer className="curso__pie">
        <div className="container">SuperNova Lab SV · info@supernovalabsv.com · +503 6295-3409</div>
      </footer>
    </div>
  );
}
