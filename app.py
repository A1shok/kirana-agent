from flask import Flask, request
from twilio.twiml.messaging_response import MessagingResponse
from responses import TELUGU_REPLIES, UNKNOWN_REPLY
from stores import get_store_by_phone
from utils import log_message

app = Flask(__name__)

@app.route("/whatsapp", methods=["POST"])
def whatsapp_reply():
    incoming_msg = request.values.get("Body", "").strip().upper()
    sender = request.values.get("From", "").replace("whatsapp:", "")

    response = MessagingResponse()
    msg = response.message()

    store = get_store_by_phone(sender)

    if not store:
        msg.body("ఈ నంబర్ రిజిస్టర్ కాలేదు అన్నా.")
        return str(response)

    if incoming_msg in TELUGU_REPLIES:
        msg.body(TELUGU_REPLIES[incoming_msg])
        log_message(store["store_id"], incoming_msg, "ACTION_TAKEN")
    else:
        msg.body(UNKNOWN_REPLY)
        log_message(store["store_id"], incoming_msg, "UNKNOWN")

    return str(response)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=10000)
