# camera.py
# Module to manage multiple USB cameras and provide capture/recording functions.
import cv2
import threading
import time
from datetime import datetime
from ultralytics import YOLO

# Constants for distance estimation
REAL_FACE_HEIGHT = 0.20        # meters
REAL_PERSON_HEIGHT = 1.7       # meters
FOCAL_LENGTH_PIXELS = 300      # camera focal length in pixels
THRESHOLD_CONFIDENCE = 0.5     # minimum detection confidence

class Camera:
    def __init__(self, indices=[1, 3]):
        """
        Initialize VideoCapture for each camera index.
        indices: list of integer camera IDs (e.g., [0,1]).
        """
        self.indices = indices
        self.caps = {}
        for i in indices:
            cap = cv2.VideoCapture(i)
            cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            self.caps[i] = cap
        self.model_face = YOLO('yolov8n_100e.pt')
        self.model_person = YOLO('yolov8n.pt')

    def set_resolution(self, resolution):
        """Set resolution (width, height) on all cameras."""
        for cap in self.caps.values():
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, resolution[0])
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, resolution[1])

    def capture_compressed(self, filename_prefix, quality=80):
        """
        Capture a single JPEG image from each camera.
        filename_prefix: base name for file, timestamp and camera ID appended.
        quality: JPEG quality (1-100).
        """
        params = [int(cv2.IMWRITE_JPEG_QUALITY), quality]
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        for idx, cap in self.caps.items():
            ret, frame = cap.read()
            if not ret:
                print(f"[Camera] Warning: cannot read from camera {idx}")
                continue
            filename = f"{filename_prefix}_cam{idx}_{timestamp}.jpg"
            cv2.imwrite(filename, frame, params)
            print(f"[Camera] Saved image: {filename}")

    def record_video(self, filename_prefix, duration=5, fps=20):
        """
        Record a short video clip from each camera in parallel.
        filename_prefix: base name; duration seconds; fps frames per second.
        """
        threads = []
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        for idx, cap in self.caps.items():
            t = threading.Thread(
                target=self._record,
                args=(cap, idx, filename_prefix, timestamp, duration, fps)
            )
            t.start()
            threads.append(t)
        for t in threads:
            t.join()

    def _record(self, cap, idx, filename_prefix, timestamp, duration, fps):
        """Helper to record from a single camera."""
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        filename = f"{filename_prefix}_cam{idx}_{timestamp}.mp4"
        out = cv2.VideoWriter(filename, fourcc, fps, (width, height))
        start = time.time()
        while time.time() - start < duration:
            ret, frame = cap.read()
            if not ret:
                break
            out.write(frame)
        out.release()
        print(f"[Camera] Saved video: {filename}")

    def release(self):
        """Release all VideoCapture objects."""
        for cap in self.caps.values():
            cap.release()

    def read_event(self):
        """
        Perform face and person detection on the primary camera feed,
        estimate distances, and map to event IDs:
          1: no target
          2: passing by (distance > 3m)
          3: approaching (1m <= distance <= 3m)
          4: suspicious (distance < 1m)
        """
        primary_idx = self.indices[0]
        ret, frame = self.caps[primary_idx].read()
        if not ret:
            # fallback to no detection
            return 1

        # Run detections
        results_face = self.model_face(frame)[0]
        results_person = self.model_person(frame)[0]

        face_distance = None
        person_distance = None

        # Face distance estimation
        for box in results_face.boxes:
            x1, y1, x2, y2 = map(int, box.xyxy[0])
            score = float(box.conf[0])
            if score < THRESHOLD_CONFIDENCE:
                continue
            pixel_height = y2 - y1
            if pixel_height > 0:
                dist = (REAL_FACE_HEIGHT * FOCAL_LENGTH_PIXELS) / pixel_height
                face_distance = dist if face_distance is None or dist < face_distance else face_distance

        # Person distance estimation
        for box in results_person.boxes:
            cls_id = int(box.cls[0])
            if self.model_person.names[cls_id] != 'person':
                continue
            x1, y1, x2, y2 = map(int, box.xyxy[0])
            score = float(box.conf[0])
            if score < THRESHOLD_CONFIDENCE:
                continue
            pixel_height = y2 - y1
            if pixel_height > 0:
                dist = (REAL_PERSON_HEIGHT * FOCAL_LENGTH_PIXELS) / pixel_height
                person_distance = dist if person_distance is None or dist < person_distance else person_distance

        # Choose final distance
        final_distance = None
        if face_distance is not None and (face_distance < 1.0 or person_distance is None):
            final_distance = face_distance
        elif person_distance is not None:
            final_distance = person_distance

        # Map to event ID
        if final_distance is None:
            return 1
        if final_distance < 1.0:
            return 4
        if final_distance <= 3.0:
            return 3
        return 2



# sensors.py (stubbed)
# Sensor functionality temporarily disabled. Returns no motion event.
# class Sensors:
#     """
#     Dummy Sensors module: always returns Event 1 (no motion).
#     """
#     def __init__(self, *args, **kwargs):
#         print("[Sensors] Sensor module disabled. Using dummy events.")

#     def read_event(self):
#         """
#         Always return Event 1 (no motion).
#         """
#         return 1

#     def cleanup(self):
#         """Cleanup placeholder."""
#         pass
