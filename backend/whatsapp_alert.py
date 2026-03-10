import os
import time
from twilio.rest import Client
from dotenv import load_dotenv

load_dotenv()

# Set up Twilio credentials from environment variables
TWILIO_ACCOUNT_SID = os.getenv('TWILIO_ACCOUNT_SID', '')
TWILIO_AUTH_TOKEN = os.getenv('TWILIO_AUTH_TOKEN', '')
TWILIO_WHATSAPP_NUMBER = os.getenv('TWILIO_WHATSAPP_NUMBER', '')
USER_WHATSAPP_NUMBER = os.getenv('USER_WHATSAPP_NUMBER', '')

client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN) if TWILIO_ACCOUNT_SID and TWILIO_AUTH_TOKEN else None

def send_whatsapp_alert(alert_type, timestamp, camera_id="Camera 1", evidence_link=None):
    if not client:
        print("Twilio client is not configured. Skipping WhatsApp alert.")
        return False

    message_body = (
        f"🚨 *Hybrid Surveillance Alert*\n"
        f"Type: {alert_type}\n"
        f"Time: {timestamp}\n"
        f"Camera: {camera_id}\n\n"
    )
    if evidence_link:
        message_body += f"Evidence link: {evidence_link}\n"
    else:
        message_body += "Evidence recording uploaded.\n"

    try:
        message = client.messages.create(
            body=message_body,
            from_=f"whatsapp:{TWILIO_WHATSAPP_NUMBER}",
            to=f"whatsapp:{USER_WHATSAPP_NUMBER}"
        )
        print(f"WhatsApp alert sent successfully! SID: {message.sid}")
        return True
    except Exception as e:
        print(f"Failed to send WhatsApp alert: {e}")
        return False
