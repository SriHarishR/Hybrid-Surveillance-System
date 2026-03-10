import time
import sys
import os

# Append backend directory into sys.path to allow imports from within root scripts
sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))
from whatsapp_alert import send_whatsapp_alert  # type: ignore

def check_whatsapp_alert():
    print("Testing WhatsApp Alert System...")
    
    # Example test data
    test_alert_type = "Test Anomaly (System Check)"
    current_time = time.strftime("%Y-%m-%d %H:%M:%S")
    
    print(f"Sending test alert at {current_time}...")
    
    # Simulating a Supabase public URL
    test_link = "https://uqggalwpudglcfykwlwr.supabase.co/storage/v1/object/public/alert_snapshots/test_alert_image.jpg"
    
    success = send_whatsapp_alert(
        alert_type=test_alert_type,
        timestamp=current_time,
        camera_id="System Test",
        evidence_link=test_link
    )
    
    if success:
        print("\n✅ Success! The WhatsApp message was sent.")
        print("Please check your WhatsApp app to see if you received it.")
    else:
        print("\n❌ Failed! The WhatsApp message was not sent.")
        print("Please make sure you have filled out your .env file with the correct Twilio credentials.")

if __name__ == "__main__":
    check_whatsapp_alert()
