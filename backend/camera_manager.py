import cv2  # type: ignore
import time
import threading
import os

class CameraManager:
    def __init__(self):
        # Prioritize DroidCam over system webcam (0)
        # Note: DROIDCAM_URL should be set in .env. Example: http://192.168.1.100:4747/video
        droidcam_url = os.environ.get("DROIDCAM_URL")
        self.sources = []
        if droidcam_url:
            self.sources.append(droidcam_url)
        self.sources.append(0) # type: ignore  # Fallback to standard webcam

        self.cap = None
        self.current_source_index = 0
        self.running = False
        self.lock = threading.Lock()
        self.current_frame = None

    def start(self):
        self.running = True
        self._connect()
        threading.Thread(target=self._update, daemon=True).start()

    def _connect(self):
        for index, source in enumerate(self.sources):
            print(f"Attempting to connect to camera source: {source}...")
            self.cap = cv2.VideoCapture(source)
            if self.cap.isOpened():  # type: ignore
                self.current_source_index = index
                print(f"Successfully connected to camera source: {source}")
                return
            else:
                print(f"Failed to connect to {source}")
        
        self.current_source_index = 0
        print("CRITICAL: Failed to connect to any camera sources.")

    def _update(self):
        while self.running:
            if self.cap is None or not self.cap.isOpened():  # type: ignore
                print("Camera disconnected. Attempting to reconnect...")
                time.sleep(2)
                self._connect()
                continue
                
            ret, frame = self.cap.read()  # type: ignore
            if ret:
                with self.lock:
                    self.current_frame = frame
            else:
                self.cap.release()  # type: ignore

    def get_frame(self):
        with self.lock:
            if self.current_frame is not None:
                return self.current_frame.copy()
            return None

    def stop(self):
        self.running = False
        if self.cap:
            self.cap.release()  # type: ignore
