import cv2  # type: ignore
import threading
import time
import os
from datetime import datetime

class Recorder:
    def __init__(self, uploader, recordings_dir="recordings"):
        self.uploader = uploader
        self.recordings_dir = recordings_dir
        if not os.path.exists(self.recordings_dir):
            os.makedirs(self.recordings_dir)
        self.is_recording = False
        self.out = None
        self.frames = []
        self.recording_thread = None
        self.filepath = ""
        self.filename = ""

    def start_recording(self, anomaly_type):
        if self.is_recording:
            return
        
        self.is_recording = True
        self.frames = []
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        
        # Format the anomaly_type so it is safe for filenames
        if isinstance(anomaly_type, list):
            anomaly_str = "_".join(anomaly_type)
        else:
            anomaly_str = str(anomaly_type)
        anomaly_str = anomaly_str.replace(" ", "_").replace("(", "").replace(")", "").replace(",", "")
        
        self.filename = f"surveillance_{anomaly_str}_{timestamp}.mp4"
        self.filepath = os.path.join(self.recordings_dir, self.filename)
        
        print(f"Started recording: {self.filename} due to {anomaly_str}")
        
        self.recording_thread = threading.Thread(target=self._record_for_duration, args=(20,))
        self.recording_thread.start()
        return self.filepath

    def save_snapshot(self, frame, anomaly_type=["manual"]):
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        
        # Format the anomaly_type so it is safe for filenames
        if isinstance(anomaly_type, list):
            anomaly_str = "_".join(anomaly_type)
        else:
            anomaly_str = str(anomaly_type)
        anomaly_str = anomaly_str.replace(" ", "_").replace("(", "").replace(")", "").replace(",", "")
            
        filename = f"alert_{anomaly_str}_{timestamp}.jpg"
        filepath = os.path.join(self.recordings_dir, filename)
        cv2.imwrite(filepath, frame)
        print(f"Snapshot saved: {filename}")
        # Upload snapshot
        threading.Thread(target=self.uploader.upload_file, args=(filepath, "alert_snapshots", filename)).start()
        return filename

    def add_frame(self, frame):
        if self.is_recording:
            self.frames.append(frame.copy())

    def _record_for_duration(self, duration_seconds):
        time.sleep(duration_seconds)
        self.is_recording = False
        
        if not self.frames:
            return
            
        height, width, layers = self.frames[0].shape
        # Use avc1 (H.264) instead of mp4v for web browser playback compatibility
        fourcc = cv2.VideoWriter_fourcc(*'avc1')
        
        # Calculate actual FPS captured during the duration to prevent video speedups/compression
        actual_fps = max(1.0, len(self.frames) / duration_seconds)
        
        out = cv2.VideoWriter(self.filepath, fourcc, actual_fps, (width, height))
        
        for frame in self.frames:
            out.write(frame)
            
        out.release()
        print(f"Recording stopped and saved to {self.filepath}")
        
        # Upload video
        self.uploader.upload_file(self.filepath, "recorded_video", self.filename)
