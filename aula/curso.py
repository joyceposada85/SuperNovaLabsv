"""Contenido inicial del curso. Después todo se edita desde el panel del aula."""
CURSO = "IA para el trabajo: ChatGPT, Claude, Gemini y Copilot"
HORAS = "2.5 horas"
MODULOS = ["Empezá con buen pie", "ChatGPT para el día a día", "Claude para documentos e informes",
           "Gemini con las herramientas de Google", "Copilot con Microsoft", "¿Cuál uso?", "Proyecto final"]
FINAL = len(MODULOS)  # la prueba del último módulo es el examen final
# (módulo, título, minutos, descripción)
LECCIONES = [
    (1, "Qué puede hacer la IA por vos y qué datos no pegar", 12, "Reconocer tareas donde sí ayuda y quitar datos personales de un texto."),
    (1, "Cómo pedirle bien las cosas", 12, "Escribir un prompt con contexto, tarea y formato, y mejorarlo."),
    (2, "Correos difíciles y planes de trabajo", 12, "Responder a un cliente molesto y convertir una idea en tareas con fechas."),
    (2, "Analizá un archivo de Excel", 12, "Sacar conclusiones de una tabla y comprobar los números."),
    (3, "Del documento largo al informe", 13, "Sacar puntos clave de un PDF y convertirlos en un informe claro."),
    (3, "Compará cotizaciones y creá una página sencilla", 12, "Ordenar tres ofertas en una tabla y hacer una página informativa sin programar."),
    (4, "Investigá y verificá las fuentes", 11, "Buscar un tema y confirmar que el dato sea cierto."),
    (4, "Gemini con Gmail y Drive", 12, "Resumir una conversación y hacer preguntas sobre un documento guardado."),
    (5, "Word y Outlook: escribí y respondé más rápido", 12, "Redactar una carta, mejorarla y preparar respuestas a correos."),
    (5, "Excel: fórmulas sin sufrir", 12, "Pedir una fórmula, entenderla y probarla."),
    (6, "La misma tarea en las cuatro herramientas", 15, "Convertir una lista desordenada de gastos en un resumen y comparar resultados."),
    (7, "De los datos al informe, revisado y listo", 15, "Analizar un archivo, redactar el informe y detectar errores con una lista de control."),
]
MINIMO_VIDEO = 0.90
def minimo_prueba(modulo, total):
    """Módulos: 2 de 3. Examen final: 8 de 10."""
    return -(-total * 8 // 10) if modulo == FINAL else -(-total * 2 // 3)
