import time

class AnomalyEngine:
    def __init__(self):
        # Define what we consider an anomaly
        self.weapon_classes = ["knife", "gun"]
        self.hazard_classes = ["fire"]
        self.valuable_classes = ["backpack", "handbag", "suitcase", "laptop", "cell phone"]
        
        self.suspicious_behaviors = ["loitering", "crowd", "theft_behavior"]
        self.last_trigger_time = 0.0
        self.cooldown_seconds = 20 # record for 20s, no duplicate triggers
        
        # State to track for loitering behavior
        self.person_last_seen = 0.0
        self.person_continuous_time = 0.0
        self.loitering_threshold = 30.0 # 30 seconds of continuous presence triggers loitering
        
        # Multi-Frame Verification setup
        self.required_frames = 5
        self.anomaly_history = {}  # type: ignore

    def _boxes_intersect(self, box1, box2):
        """Check if two bounding boxes intersect. box format: [x1, y1, x2, y2]"""
        x1_1, y1_1, x2_1, y2_1 = box1
        x1_2, y1_2, x2_2, y2_2 = box2
        
        # Check for non-overlapping conditions
        if x2_1 < x1_2 or x2_2 < x1_1 or y2_1 < y1_2 or y2_2 < y1_1:
            return False
        return True

    def check_for_anomaly(self, detections):
        current_time = time.time()
        
        # Check if we are currently in recording cooldown
        if current_time - self.last_trigger_time < self.cooldown_seconds:
            self.anomaly_history.clear()
            return False, None 

        person_boxes = []
        valuable_boxes = []
        weapon_boxes = []
        hazard_boxes = []
        motion_boxes = []
        
        # Current frame potential anomalies
        current_anomalies = []

        # Parse detections and categorize
        for det in detections:
            label = det["label"]
            box = det["box"]
            
            if label == "motion":
                motion_boxes.append(box)
                continue
            elif label == "person":
                person_boxes.append(box)
            elif label in self.valuable_classes:
                valuable_boxes.append((label, box))
            elif label in self.weapon_classes:
                weapon_boxes.append((label, box))
            elif label in self.hazard_classes:
                hazard_boxes.append((label, box))

        # Helper method for Motion Cross-Validation
        def has_motion(target_box):
            if not motion_boxes:
                # If no motion generated (e.g. YOLO tracks an entirely still object), 
                # we assume false context. For a surveillance system, static hazards are rare
                # unless they are moving (fire flickering, person walking).
                # Wait, if lighting is bright, motion is technically separated. 
                # But our updated detector.py always computes motion boxes, so if it's 
                # actually present it must overlap with motion.
                return False
            return any(self._boxes_intersect(target_box, m_box) for m_box in motion_boxes)

        # 1. Weapon Context Check
        # Rule: Weapon alert only if weapon and person appear together.
        if len(person_boxes) > 0:
            for w_label, w_box in weapon_boxes:
                # Motion cross-validation: the weapon must be moving or carried
                if has_motion(w_box):
                    current_anomalies.append(f"weapon ({w_label})")

        # 2. Hazard Context Check
        for h_label, h_box in hazard_boxes:
            # Fire flickering intrinsically causes motion
            if has_motion(h_box):
                current_anomalies.append(f"hazard ({h_label})")

        # 3. Crowd Formation Check
        # Rule: Crowd alert only if person count exceeds threshold.
        # Check motion on people to confirm it's not mannequins/false positives
        moving_people = sum(1 for p_box in person_boxes if has_motion(p_box))
        if moving_people > 3:
            current_anomalies.append("crowd formation")

        # 4. Theft Behavior Check
        # Rule: Theft alert only if person interacts with valuable objects.
        for p_box in person_boxes:
            for val_label, val_box in valuable_boxes:
                # Person must touch valuable object AND motion must exist around the interaction
                if self._boxes_intersect(p_box, val_box) and has_motion(p_box):
                    current_anomalies.append(f"suspicious interaction ({val_label})")

        # 5. Night Mode Intrusion Fallback (Motion with no YOLO object logic)
        # If it's pure low light and motion is huge, trigger basic motion alert
        if len(detections) == len(motion_boxes) and len(motion_boxes) > 0:
            current_anomalies.append("motion intrusion")

        # 6. Loitering Behavior Check
        if len(person_boxes) > 0:
            if current_time - self.person_last_seen < 2.0:
                self.person_continuous_time += (current_time - self.person_last_seen)
            else:
                self.person_continuous_time = 0.0
                
            self.person_last_seen = current_time
            
            if self.person_continuous_time > self.loitering_threshold:
                current_anomalies.append("loitering")
                self.person_continuous_time = 0.0
        else:
            self.person_continuous_time = 0.0

        # Multi-Frame Verification Logic
        confirmed_anomalies = []
        
        # Retain only current anomalies in the history state to reset anomalies that disappear quickly
        new_history = {}
        for anomaly in set(current_anomalies):
            count = self.anomaly_history.get(anomaly, 0) + 1
            new_history[anomaly] = count
            
            if count >= self.required_frames:
                confirmed_anomalies.append(anomaly)
        
        self.anomaly_history = new_history

        # Output resolution
        if confirmed_anomalies:
            self.last_trigger_time = current_time
            self.anomaly_history.clear() # Reset tracking history after triggering
            return True, confirmed_anomalies
        
        return False, None
