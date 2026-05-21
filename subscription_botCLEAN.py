import urllib.request
import urllib.parse
import ssl
import certifi
import json
import os
import logging
from datetime import datetime, timedelta

logger = logging.getLogger("subscription")

TOKEN      = os.environ.get("TELEGRAM_TOKEN", "YOUR_TOKEN_HERE")
CHANNEL_ID = os.environ.get("TELEGRAM_CHANNEL_ID", "YOUR_CHANNEL_ID_HERE")
PRECIO     = "9.99"
CRYPTO_ADDRESS = os.environ.get("CRYPTO_WALLET", "YOUR_WALLET_ADDRESS_HERE")
CRYPTO_RED = "Ethereum (ETH) o cualquier red ERC-20"
PRECIO_ETH = "aprox 0.004 ETH"

# Base de datos simple en JSON
DB_FILE = "subscribers.json"

def load_db():
    try:
        with open(DB_FILE) as f:
            return json.load(f)
    except:
        return {}

def save_db(db):
    with open(DB_FILE, "w") as f:
        json.dump(db, f, indent=2)

def ssl_ctx():
    return ssl.create_default_context(cafile=certifi.where())

def send_message(chat_id, text):
    try:
        url  = "https://api.telegram.org/bot" + TOKEN + "/sendMessage"
        data = urllib.parse.urlencode({"chat_id": str(chat_id), "text": text}).encode("utf-8")
        req  = urllib.request.Request(url, data=data)
        urllib.request.urlopen(req, context=ssl_ctx(), timeout=5)
    except Exception as e:
        logger.error("Error enviando mensaje: " + str(e))

def add_to_channel(user_id):
    try:
        url  = "https://api.telegram.org/bot" + TOKEN + "/approveChatJoinRequest"
        data = urllib.parse.urlencode({"chat_id": CHANNEL_ID, "user_id": str(user_id)}).encode("utf-8")
        req  = urllib.request.Request(url, data=data)
        urllib.request.urlopen(req, context=ssl_ctx(), timeout=5)
    except:
        pass

def kick_from_channel(user_id):
    try:
        url  = "https://api.telegram.org/bot" + TOKEN + "/banChatMember"
        data = urllib.parse.urlencode({"chat_id": CHANNEL_ID, "user_id": str(user_id)}).encode("utf-8")
        req  = urllib.request.Request(url, data=data)
        urllib.request.urlopen(req, context=ssl_ctx(), timeout=5)
    except:
        pass

def get_invite_link():
    try:
        url  = "https://api.telegram.org/bot" + TOKEN + "/createChatInviteLink"
        data = urllib.parse.urlencode({
            "chat_id": CHANNEL_ID,
            "member_limit": 1,
            "expire_date": int((datetime.now() + timedelta(days=1)).timestamp())
        }).encode("utf-8")
        req  = urllib.request.Request(url, data=data)
        with urllib.request.urlopen(req, context=ssl_ctx(), timeout=5) as resp:
            result = json.loads(resp.read())
            return result["result"]["invite_link"]
    except Exception as e:
        logger.error("Error creando link: " + str(e))
        return None

def handle_start(user_id, username):
    msg = (
        "Bienvenido a Trading Signals Premium\n\n"
        "Recibe señales de trading en tiempo real para:\n"
        "Oro · Petróleo · Bitcoin · NASDAQ · SP500\n\n"
        "Precio: " + PRECIO + "EUR/mes\n\n"
        "Para suscribirte:\n"
        "1. Envia " + PRECIO + "EUR en ETH a:\n" + CRYPTO_ADDRESS + "\nRed: " + CRYPTO_RED + "\n"
        "2. Envia el comprobante de pago aqui\n"
        "3. Te activamos el acceso en menos de 1 hora\n\n"
        "Escribe /estado para ver tu suscripcion"
    )
    send_message(user_id, msg)

def handle_status(user_id):
    db = load_db()
    uid = str(user_id)
    if uid in db:
        expiry = db[uid]["expiry"]
        msg = "Tu suscripcion esta activa hasta: " + expiry
    else:
        msg = "No tienes suscripcion activa.\nEscribe /start para suscribirte."
    send_message(user_id, msg)

def activate_user(user_id, username):
    db = load_db()
    uid = str(user_id)
    expiry = (datetime.now() + timedelta(days=30)).strftime("%Y-%m-%d")
    db[uid] = {"username": username, "expiry": expiry, "active": True}
    save_db(db)
    link = get_invite_link()
    if link:
        msg = "Suscripcion activada hasta " + expiry + "\n\nEnlace al canal premium:\n" + link
    else:
        msg = "Suscripcion activada. El administrador te añadira al canal pronto."
    send_message(user_id, msg)
    logger.info("Usuario activado: " + str(user_id))

def check_expired():
    db = load_db()
    today = datetime.now().strftime("%Y-%m-%d")
    for uid, data in db.items():
        if not isinstance(data, dict):
            continue
        if data.get("active") and data["expiry"] < today:
            kick_from_channel(int(uid))
            db[uid]["active"] = False
            send_message(int(uid), "Tu suscripcion ha expirado. Escribe /start para renovar.")
            logger.info("Usuario expirado: " + uid)
    save_db(db)

def process_updates():
    db_offset = load_db().get("_offset", 0)
    try:
        url = "https://api.telegram.org/bot" + TOKEN + "/getUpdates?offset=" + str(db_offset)
        with urllib.request.urlopen(url, context=ssl_ctx(), timeout=10) as resp:
            data = json.loads(resp.read())
        for update in data.get("result", []):
            db_offset = update["update_id"] + 1
            msg = update.get("message", {})
            if not msg:
                continue
            user_id  = msg["from"]["id"]
            username = msg["from"].get("username", str(user_id))
            text     = msg.get("text", "")
            if text == "/start":
                handle_start(user_id, username)
            elif text == "/estado":
                handle_status(user_id)
        db = load_db()
        db["_offset"] = db_offset
        save_db(db)
    except Exception as e:
        logger.error("Error procesando updates: " + str(e))

if __name__ == "__main__":
    import time
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    print("Bot de suscripciones arrancado")
    while True:
        process_updates()
        check_expired()
        time.sleep(5)
