from fastapi import FastAPI, Request, HTTPException, Form  # type: ignore
from fastapi.responses import StreamingResponse, JSONResponse, FileResponse  # type: ignore
from fastapi.staticfiles import StaticFiles  # type: ignore
from fastapi.middleware.cors import CORSMiddleware  # type: ignore
import uvicorn  # type: ignore
import cv2  # type: ignore
import time
import os
from pydantic import BaseModel  # type: ignore

from camera_manager import CameraManager  # type: ignore
from detector import DetectionEngine  # type: ignore
from anomaly_engine import AnomalyEngine  # type: ignore
from recorder import Recorder  # type: ignore
from uploader import Uploader  # type: ignore
from whatsapp_alert import send_whatsapp_alert

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Ensure folders exist
os.makedirs("../frontend", exist_ok=True)
app.mount("/static", StaticFiles(directory="../frontend"), name="static")

# System components
camera_manager = CameraManager()
detector = DetectionEngine()
anomaly_engine = AnomalyEngine()
uploader = Uploader()
recorder = Recorder(uploader)

# Global alerts list
alerts = []

@app.on_event("startup")
def startup_event():
    camera_manager.start()

@app.on_event("shutdown")
def shutdown_event():
    camera_manager.stop()

def generate_frames():
    while True:
        frame = camera_manager.get_frame()
        if frame is None:
            time.sleep(0.1)
            continue

        # Processing pipeline
        detections, mode, brightness = detector.detect(frame)
        is_anomaly, anomaly_types = anomaly_engine.check_for_anomaly(detections)

        if is_anomaly:
            # Trigger recording & snapshot
            snapshot_filename = recorder.save_snapshot(frame, anomaly_types)
            recorder.start_recording(anomaly_types)
            time_str = time.strftime("%Y-%m-%d %H:%M:%S")
            alerts.append({
                "timestamp": time.time(),
                "time_str": time_str,
                "types": anomaly_types,
                "snapshot": snapshot_filename
            })
            print(f"ALERT TRIGGERED: {anomaly_types}")
            
            # Send WhatsApp alert (Cooldown handled by AnomalyEngine)
            alert_type_str = ", ".join(anomaly_types).title()
            
            # Fetch public URL for the newly captured snapshot
            # Even if the upload is happening async, Supabase URLs are predictable
            evidence_url = uploader.get_public_url("alert_snapshots", snapshot_filename)
            
            send_whatsapp_alert(
                alert_type=alert_type_str,
                timestamp=time_str,
                camera_id="Camera 1",
                evidence_link=evidence_url
            )

        # Add frame to recorder if currently recording
        recorder.add_frame(frame)

        # Draw overlays
        cv2.putText(frame, f"Mode: {mode}", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        cv2.putText(frame, f"Brightness: {brightness:.1f}", (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        
        if recorder.is_recording:
            cv2.putText(frame, "REC", (frame.shape[1] - 80, 40), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 3)

        for det in detections:
            x1, y1, x2, y2 = det["box"]
            label = det["label"]
            conf = det["confidence"]
            anomaly_labels = anomaly_engine.weapon_classes + anomaly_engine.hazard_classes + anomaly_engine.suspicious_behaviors
            color = (0, 0, 255) if label in anomaly_labels else (255, 0, 0)
            cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
            cv2.putText(frame, f"{label} {conf:.2f}", (x1, y1 - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)

        ret, buffer = cv2.imencode('.jpg', frame)
        frame_bytes = buffer.tobytes()

        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')

@app.get("/video")
def video_endpoint():
    return StreamingResponse(generate_frames(), media_type="multipart/x-mixed-replace; boundary=frame")

@app.get("/alerts")
def get_alerts():
    return JSONResponse(content={"alerts": alerts})

@app.get("/recordings")
def get_recordings():
    recordings_dir = "recordings"
    files = []
    if os.path.exists(recordings_dir):
        files = [f for f in os.listdir(recordings_dir) if f.endswith(".mp4")]
    return JSONResponse(content={"recordings": files})

@app.post("/api/login")
def login(username: str = Form(...), password: str = Form(...)):
    if username == "root" and password == "Admin@123":
        return {"status": "success", "token": "fake-jwt-token"}
    raise HTTPException(status_code=401, detail="Invalid credentials")

@app.get("/")
def read_root():
    return FileResponse("../frontend/login.html")

@app.get("/dashboard")
def read_dashboard():
    return FileResponse("../frontend/dashboard.html")

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
