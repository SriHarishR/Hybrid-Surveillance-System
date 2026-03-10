import cv2  # type: ignore
import numpy as np  # type: ignore
from ultralytics import YOLO  # type: ignore

class DetectionEngine:
    def __init__(self):
        try:
            self.yolo_model = YOLO('yolov8n.pt')  # Pretrained YOLOv8 nano
        except Exception as e:
            print(f"Error loading YOLO model: {e}")
            self.yolo_model = None
        # Model confidence threshold filter
        self.conf_threshold = 0.6
        
        # Motion detection for low light and cross-validation
        self.fgbg = cv2.createBackgroundSubtractorMOG2(history=500, varThreshold=50, detectShadows=True)
        
        # Color histogram tracking state
        self.track_window = tuple()  # Initialize as empty tuple to avoid NoneType issues
        self.roi_hist = None
        self.term_crit = (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 10, 1)

    def get_brightness(self, frame):
        """Calculates average brightness of the frame to adjust detection mode."""
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        v_channel = hsv[:,:,2]
        brightness = np.mean(v_channel)
        return brightness

    def detect(self, frame):
        """Main detection method mapping logic based on brightness."""
        brightness = self.get_brightness(frame)
        detections = []
        mode = "unknown"

        # Continuously update motion background model and calculate motion boxes
        motion_detections = self._run_motion_detection(frame)

        # Adaptive lighting switching
        if brightness > 100:
            mode = "bright (YOLO)"
            self._reset_tracker()
            detections = self._run_yolo(frame)
            detections.extend(motion_detections)
        
        elif brightness > 40:
            mode = "medium (YOLO + Histogram)"
            detections = self._run_yolo(frame)
            
            # If nothing is being tracked, initialize on a YOLO bounding box
            if not self.track_window and detections:
                self._init_tracker(frame, detections[0]["box"])
            
            # If currently tracking, calculate position with Histogram Shift
            if self.track_window:
                track_det = self._run_histogram_tracking(frame)
                if track_det:
                    detections.append(track_det)
            
            detections.extend(motion_detections)
                    
        else:
            mode = "low (Motion Detection / Night Mode)"
            self._reset_tracker()
            detections = motion_detections

        return detections, mode, brightness

    def _run_yolo(self, frame):
        """Runs the YOLOv8 object detection."""
        detections = []
        if self.yolo_model:
            results = self.yolo_model(frame, stream=True, verbose=False)
            for r in results:
                for box in r.boxes:  # type: ignore
                    x1, y1, x2, y2 = box.xyxy[0]
                    conf = float(box.conf[0])
                    cls = int(box.cls[0])
                    label = self.yolo_model.names[cls]
                    
                    if conf >= self.conf_threshold:  # Filter by configurable threshold
                        detections.append({
                            "label": label,
                            "confidence": conf,
                            "box": [int(x1), int(y1), int(x2), int(y2)]
                        })
        return detections

    def _init_tracker(self, frame, box):
        """Initializes color histogram ROI for tracking."""
        x1, y1, x2, y2 = box
        w, h = x2 - x1, y2 - y1
        if w > 0 and h > 0:
            self.track_window = (x1, y1, w, h)
            roi = frame[y1:y2, x1:x2]
            hsv_roi = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
            mask = cv2.inRange(hsv_roi, np.array((0., 60., 32.)), np.array((180., 255., 255.)))
            self.roi_hist = cv2.calcHist([hsv_roi], [0], mask, [180], [0, 180])
            cv2.normalize(self.roi_hist, self.roi_hist, 0, 255, cv2.NORM_MINMAX)

    def _run_histogram_tracking(self, frame):
        """Tracks the object continuously via back projection and CamShift."""
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        dst = cv2.calcBackProject([hsv], [0], self.roi_hist, [0, 180], 1)
        
        # Apply camshift to get the new location
        ret, new_window = cv2.CamShift(dst, self.track_window, self.term_crit)
        self.track_window = new_window
        
        if not self.track_window:
            self._reset_tracker()
            return None
            
        x, y, w, h = self.track_window
        if w > 0 and h > 0:
            return {
                "label": "tracked_object",
                "confidence": 1.0,
                "box": [x, y, x + w, y + h]
            }
        else:
            self._reset_tracker()
        return None

    def _reset_tracker(self):
        """Disables and resets tracking state."""
        self.track_window = tuple()
        self.roi_hist = None

    def _run_motion_detection(self, frame):
        """Runs background subtraction for night-time / low light motion sensing."""
        detections = []
        fgmask = self.fgbg.apply(frame)
        
        # Morphological processing to filter out noise
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
        fgmask = cv2.morphologyEx(fgmask, cv2.MORPH_OPEN, kernel)
        
        contours, _ = cv2.findContours(fgmask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        for cnt in contours:
            if cv2.contourArea(cnt) > 1000: # Threshold for substantial motion
                x, y, w, h = cv2.boundingRect(cnt)
                detections.append({
                    "label": "motion",
                    "confidence": 1.0,
                    "box": [x, y, x+w, y+h]
                })
        return detections
