from flask import Flask, request, jsonify
import os

app = Flask(__name__)

# -----------------------
# CONFIG (EDIT THESE)
# -----------------------
# Your Twilio credentials (set as environment variables for safety)
TWILIO_ACCOUNT_SID = os.environ.get("TWILIO_ACCOUNT_SID")
TWILIO_AUTH_TOKEN = os.environ.get("TWILIO_AUTH_TOKEN")

# Twilio Sandbox WhatsApp number
TWILIO_WHATSAPP_NUMBER = "whatsapp:+14155238886"

# Staff numbers (replace with real numbers; must join sandbox)
STAFF_USERS = {
    "whatsapp:+916303484136": "maintenance"
}

# Optional: reverse map role -> number (first match)
ROLE_TO_NUMBER = {}
for num, role in STAFF_USERS.items():
    ROLE_TO_NUMBER.setdefault(role, num)

# -----------------------
# IN-MEMORY STORAGE
# -----------------------
tasks = []
user_memory = {}

# -----------------------
# UTIL: Send WhatsApp via Twilio
# -----------------------
def send_whatsapp(to_number, message):
    """
    Sends a WhatsApp message using Twilio REST API.
    If credentials are not set, it will print to console instead.
    """
    if not TWILIO_ACCOUNT_SID or not TWILIO_AUTH_TOKEN:
        print(f"[SIMULATED SEND] To {to_number}: {message}")
        return

    try:
        from twilio.rest import Client
        client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)
        client.messages.create(
            body=message,
            from_=TWILIO_WHATSAPP_NUMBER,
            to=to_number
        )
        print(f"[SENT] To {to_number}: {message}")
    except Exception as e:
        print(f"[ERROR sending message] {e}")

# -----------------------
# CLASSIFICATION (simple, can be replaced by LLM later)
# -----------------------
def classify(msg):
    msg = msg.lower()

    if any(word in msg for word in ["towel", "dirty", "clean"]):
        return "housekeeping"

    if any(word in msg for word in ["ac", "not working", "broken", "repair", "lift"]):
        return "maintenance"

    if any(word in msg for word in ["food", "water", "tea", "coffee"]):
        return "service"

    if any(word in msg for word in ["refund", "cancel", "payment"]):
        return "billing"

    if any(word in msg for word in ["room", "booking", "person", "guest", "price", "extra"]):
        return "frontdesk"

    if len(msg.split()) > 8:
        return "frontdesk"

    return "general"

def get_reply(intent):
    replies = {
        "maintenance": "Technician is assigned and will fix it shortly 🔧",
        "housekeeping": "Housekeeping is on the way 👍",
        "service": "Your request is being prepared 👍",
        "billing": "Let me check and confirm the details",
        "frontdesk": "Let me check and confirm shortly 🏨",
        "general": "We are handling your request 👍"
    }
    return replies.get(intent, "Working on it")

# -----------------------
# ROUTING
# -----------------------
@app.route("/whatsapp", methods=["POST"])
def whatsapp():
    msg = request.values.get('Body', '')
    user = request.values.get('From', '')

    # Route staff vs guest
    if user in STAFF_USERS:
        return handle_staff(msg, user)

    return handle_guest(msg, user)

# -----------------------
# GUEST HANDLER
# -----------------------
def handle_guest(msg, user):
    # Memory
    if user not in user_memory:
        user_memory[user] = []
    user_memory[user].append(msg)

    intent = classify(msg)

    # Assign staff by role
    assigned_role = intent if intent in ROLE_TO_NUMBER else "general"
    staff_number = ROLE_TO_NUMBER.get(assigned_role)

    task = {
        "id": len(tasks) + 1,
        "user": user,
        "message": msg,
        "intent": intent,
        "assigned_role": assigned_role,
        "staff_number": staff_number,
        "status": "Assigned"
    }
    tasks.append(task)

    # Notify staff (real or simulated)
    if staff_number:
        staff_message = f"Task #{task['id']}:\n{msg}\nPriority: High\nReply 'done {task['id']}' when completed."
        send_whatsapp(staff_number, staff_message)
    else:
        print(f"[NO STAFF FOUND] for role {assigned_role}")

    reply = get_reply(intent)
    return f"<Response><Message>{reply}</Message></Response>"

# -----------------------
# STAFF HANDLER
# -----------------------
def handle_staff(msg, user):
    text = msg.lower().strip()

    # Expect formats like: "done 3" or just "done"
    if text.startswith("done"):
        parts = text.split()
        task_id = None

        if len(parts) >= 2 and parts[1].isdigit():
            task_id = int(parts[1])

        # If no id provided, take latest assigned for this staff role
        if task_id is None:
            role = STAFF_USERS.get(user)
            for t in reversed(tasks):
                if t["assigned_role"] == role and t["status"] == "Assigned":
                    task_id = t["id"]
                    break

        if task_id is not None:
            for task in tasks:
                if task["id"] == task_id:
                    task["status"] = "Completed"

                    # Notify guest
                    guest_number = task["user"]
                    guest_msg = f"Your issue has been resolved. Let us know if anything else is needed 👍"
                    send_whatsapp(guest_number, guest_msg)

                    return "<Response><Message>Task marked as completed ✅</Message></Response>"

        return "<Response><Message>No matching task found</Message></Response>"

    return "<Response><Message>Update received</Message></Response>"

# -----------------------
# API: VIEW TASKS
# -----------------------
@app.route("/tasks", methods=["GET"])
def get_tasks():
    return jsonify(tasks)

# -----------------------
# RUN
# -----------------------
if __name__ == "__main__":
    app.run(port=5000)
