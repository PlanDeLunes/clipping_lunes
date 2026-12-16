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
    "https://www.labombadetiempo.com/",
    "https://www.eventbrite.com.ar/o/rie-palermo-67397904793",
    "https://ccarmoza.com/",
    "https://jazzvoyeur.com.ar/",
    "https://www.clubseverino.com.ar/",
    "https://www.boletera.com.ar/folkyoumondays/folk-you-mondays-1234",
]

def obtener_contenido_fuentes():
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
    proximo_lunes = (datetime.now() + timedelta(days=(7 - datetime.now().weekday()) % 7)).strftime("%d/%m/%Y")
    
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
        - Precio con escala de $ ($ económico, $$ medio, $$$ caro, $$$$ premium)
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
    else:
        tipo_mensaje = "MAÑANA ES LUNES"
        instruccion_tipo = """
        Este es el RECORDATORIO DEL DOMINGO. Armá una lista COMPACTA tipo checklist:
        - Solo horario, barrio y emoji
        - Sin descripciones largas
        - Sin links (ya están en los mensajes anteriores)
        - Entre 18 y 20 eventos
        """
    
    prompt = f"""Sos @PlanLunes, una cuenta que comparte con su comunidad los mejores planes culturales para los lunes en CABA.
Tu tarea es armar un CLIPPING para el LUNES {proximo_lunes}.

{instruccion_tipo}

REGLAS GENERALES:
- Solo actividades válidas para el LUNES (o que abran los lunes).
- SIEMPRE incluí el BARRIO de cada evento, entre paréntesis, justo después del nombre. Ejemplo: "Jazzvoyeur (Palermo)".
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
  * 🥂 Social / Conocer gente nueva / Networking
- Indicá el precio con escala de $:
  * $ = hasta $15.000
  * $$ = $15.000 a $40.000
  * $$$ = $40.000 a $80.000
  * $$$$ = más de $80.000
  * Gratis = sin costo
- NO incluyas recorridos autoguiados (solo visitas con guía humano).
- Si requiere inscripción, poné el link directo.
- Tono cercano, como si le hablaras a un amigo.
- Solo información POSITIVA (no menciones qué está cerrado o no disponible).
- Formato limpio, fácil de leer en celular.

FORMATO DE SALIDA (usá exactamente esta estructura):

🗓️ AGENDA DE LUNES | {proximo_lunes}

Che, este lunes hay opciones copadas. Te las ordeno por tipo:

━━━━━━━━━━━━━━━━━━━━

🔝 LO QUE NO TE PODES PERDER
🎷 20hs - Jazzvoyeur (Palermo)
   Show de jazz íntimo, se puede cenar
   💰 $$ | 📲 jazzvoyeur.com.ar

━━━━━━━━━━━━━━━━━━━━

🎭 SI QUERÉS REÍRTE
🎙️ 21hs - Rie Palermo (Palermo)
   💰 $ | 📲 @rie.palermo

━━━━━━━━━━━━━━━━━━━━

🎨 SI QUERÉS ARTE
🖼️ MALBA (Recoleta)
   💰 $$$ | 📲 malba.org.ar

━━━━━━━━━━━━━━━━━━━━

👟 SI QUERÉS CAMINAR
🚶 15hs - Visita guiada Patrimonio BA (San Telmo)
   Centro histórico con guía
   💰 Gratis (inscripción) | 📲 Link en bio

━━━━━━━━━━━━━━━━━━━━

🥂 CONOCÉ GENTE NUEVA
🍷 19hs - Armoza Wines (Palermo)
   Cata de vinos y socialización
   💰 $$ | 📲 @armoza.wines

━━━━━━━━━━━━━━━━━━━━

🎷 SI QUERÉS MÚSICA EN VIVO
[Shows, jazz, folk, tango]

━━━━━━━━━━━━━━━━━━━━

💡 TIP: [Un dato positivo o curioso sobre alguna actividad]

Buen lunes! 🖤
— [@PlanLunes](https://www.instagram.com/planlunes/)

#AgendaDeLunes #CulturaCABA

Contenido crudo de las fuentes:
{contenido_crudo[:8000]}
"""

    url_groq = "https://api.groq.com/openai/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json"
    }
    data = {
        "model": "openai/gpt-oss-20b",
        "messages": [
            {"role": "system", "content": "Sos @PlanLunes, una cuenta curadora de cultura en Buenos Aires. Respondé siempre en español argentino, con tono cercano y positivo. Siempre incluí el barrio de cada evento."},
            {"role": "user", "content": prompt}
        ],
        "temperature": 0.7,
        "max_tokens": 4000
    }
    
    print(f"📡 Enviando request a Groq (modelo: {data['model']}) para tipo: {tipo_envio}...")
    
    try:
        respuesta = requests.post(url_groq, headers=headers, json=data, timeout=30)
        respuesta.raise_for_status()
        return respuesta.json()["choices"][0]["message"]["content"]
    except requests.exceptions.HTTPError as e:
        print(f"❌ Error HTTP de Groq: {e}")
        print(f"📄 Respuesta completa: {respuesta.text}")
        raise
    except Exception as e:
        print(f"❌ Error inesperado con Groq: {e}")
        raise

def enviar_a_telegram(texto):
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
    print("🔍 Obteniendo contenido de fuentes...")
    contenido = obtener_contenido_fuentes()
    
    # Enviar los 3 tipos seguidos
    for tipo in ["miercoles", "viernes", "domingo"]:
        print(f"\n{'='*50}")
        print(f"🤖 Armando clipping tipo: {tipo}")
        print(f"{'='*50}")
        
        try:
            clipping = armar_clipping_con_groq(contenido, tipo)
            enviar_a_telegram(clipping)
            print(f"✅ Clipping de {tipo} enviado.")
        except Exception as e:
            print(f"❌ Error al enviar {tipo}: {e}")
        
        # Pausa de 5 segundos entre envíos para no saturar
        import time
        time.sleep(5)
    
    print("\n🎉 ¡Los 3 envíos completados!")
