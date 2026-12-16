import os
import requests
from datetime import datetime, timedelta

# --- CONFIGURACIÓN ---
TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN")
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID")
GROQ_API_KEY = os.environ.get("GROQ_API_KEY")

# Fuentes a consultar
FUENTES = [
    "https://turismo.buenosaires.gob.ar/es/que-hacer-en-la-ciudad",
    "https://www.alternativateatral.com/",
    "https://buenosaires.gob.ar/gcaba_historico/cultura/patrimonio-de-la-ciudad/agenda",
    "https://buenosaires.gob.ar/gcaba_historico/programas-publicos-2026",
]

def obtener_contenido_fuentes():
    """Descarga el texto de las fuentes."""
    contenido_total = ""
    headers = {"User-Agent": "Mozilla/5.0 (ClippingBot/1.0)"}
    
    for url in FUENTES:
        try:
            respuesta = requests.get(url, headers=headers, timeout=10)
            if respuesta.status_code == 200:
                contenido_total += f"\n--- FUENTE: {url} ---\n"
                contenido_total += respuesta.text[:3000]
        except Exception as e:
            contenido_total += f"\n--- ERROR en {url}: {str(e)} ---\n"
    
    return contenido_total

def armar_clipping_con_groq(contenido_crudo, tipo_envio):
    """Le pasa el contenido a Groq y le pide que arme el clipping según el tipo de envío."""
    
    proximo_lunes = (datetime.now() + timedelta(days=(7 - datetime.now().weekday()) % 7)).strftime("%d/%m/%Y")
    
    # Prompts diferentes según el día de envío
    if tipo_envio == "miercoles":
        tipo_mensaje = "PLANIFICÁ TU LUNES"
        instruccion_tipo = """
        Este es el envío del MIÉRCOLES. Incluí SOLO eventos que requieran:
        - Inscripción previa obligatoria
        - Compra de entradas anticipadas
        - Reserva con deadline
        
        Para cada evento, destacá:
        - Deadline de inscripción (si aplica)
        - Link directo de inscripción/compra
        - Precio con escala de $ ($ económico, $$ medio, $$$ caro)
        """
    elif tipo_envio == "viernes":
        tipo_mensaje = "IMPROVISÁ TU LUNES"
        instruccion_tipo = """
        Este es el envío del VIERNES. Incluí SOLO eventos:
        - Gratuitos sin reserva
        - Entrada libre
        - Última hora / under / alternativas flexibles
        - Que no requieran preparación previa
        
        Para cada evento, destacá:
        - Horario y lugar
        - Precio (casi siempre Gratis o $)
        - Si hay que llegar temprano para entrar
        """
    else:  # domingo
        tipo_mensaje = "MAÑANA ES LUNES"
        instruccion_tipo = """
        Este es el RECORDATORIO DEL DOMINGO. Armá una lista COMPACTA tipo checklist:
        - Solo horario, lugar y emoji
        - Sin descripciones largas
        - Sin links (ya están en los mensajes anteriores)
        - Máximo 18-20 eventos
        
        Formato ejemplo:
        🎷 20hs - Jazzvoyeur (Palermo) - $
        🎭 21hs - Galpón de Guevara - $$
        👟 15hs - Visita guiada Patrimonio BA - Gratis
        """
    
    prompt = f"""Eres un curador cultural experto en la Ciudad de Buenos Aires.
Tu tarea es armar un CLIPPING para el LUNES {proximo_lunes}.

{instruccion_tipo}

REGLAS GENERALES:
- Solo actividades válidas para el LUNES (o que abran los lunes, como MALBA).
- Usá emojis específicos según el tipo de actividad:
  * 🎭 Teatro / Stand up / Comedy
  * 🎷 Jazz / Música en vivo
  * 🎙️ Humor / Monólogos
  * 👟 Recorridos caminados / Visitas guiadas (NO autoguiados)
  * 🎨 Museos / Arte / Exposiciones
  * 💃 Tango / Danza
  * 🎬 Cine
  * 🎉 Fiestas / After / Noche
  * 📚 Talleres / Workshops
  * 🌳 Aire libre / Parques / Ecoparque
- Indicá el precio con escala de $:
  * $ = económico (hasta $15000)
  * $$ = medio ($15000-$80000)
  * $$$ = caro (más de $80000)
  * Gratis = sin costo
- NO incluyas recorridos autoguiados (solo visitas con guía humano).
- Si requiere inscripción, poné el link directo.
- Formato limpio, fácil de leer en celular.

FORMATO DE SALIDA:
🗞️ {tipo_mensaje} - LUNES {proximo_lunes}

[Lista de eventos según el tipo de envío]

Contenido crudo de las fuentes:
{contenido_crudo[:8000]}
"""

    url_groq = "https://api.groq.com/openai/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json"
    }
    data = {
        "model": "llama-3.3-70b-versatile",
        "messages": [
            {"role": "system", "content": "Sos un curador cultural de CABA. Respondé siempre en español argentino."},
            {"role": "user", "content": prompt}
        ],
        "temperature": 0.7,
        "max_tokens": 2000
    }
    
    respuesta = requests.post(url_groq, headers=headers, json=data, timeout=30)
    respuesta.raise_for_status()
    
    return respuesta.json()["choices"][0]["message"]["content"]

def enviar_a_telegram(texto):
    """Envía el mensaje al canal de Telegram."""
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": texto,
        "parse_mode": "Markdown",
        "disable_web_page_preview": False
    }
    respuesta = requests.post(url, json=payload, timeout=10)
    respuesta.raise_for_status()
    print("✅ Mensaje enviado a Telegram")

if __name__ == "__main__":
    # Detectar qué día es y enviar el tipo correspondiente
    hoy = datetime.now().weekday()  # 0=lunes, 2=miercoles, 4=viernes, 6=domingo
    
    if hoy == 2:  # Miércoles
        tipo = "miercoles"
    elif hoy == 4:  # Viernes
        tipo = "viernes"
    elif hoy == 6:  # Domingo
        tipo = "domingo"
    else:
        print(f"⚠️ Hoy no es día de envío (weekday={hoy}). Saliendo.")
        exit(0)
    
    print(f"🔍 Obteniendo contenido de fuentes... (tipo: {tipo})")
    contenido = obtener_contenido_fuentes()
    
    print(f"🤖 Armando clipping con Groq... (tipo: {tipo})")
    clipping = armar_clipping_con_groq(contenido, tipo)
    
    print("📤 Enviando a Telegram...")
    enviar_a_telegram(clipping)
    
    print(f"✅ ¡Listo! Clipping de {tipo} enviado.")
