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
FOCAL_LENGTH_PIXELS = 240     # camera focal length in pixels
THRESHOLD_CONFIDENCE = 0.5     # minimum detection confidence

class Camera:
    def __init__(self, indices=[1, 3]):
        """
        Initialize VideoCapture for each camera index.
        indices: list of integer camera IDs (e.g., [0,1]).
        """
        self.indices = indices
        self.caps = {}
        if len(indices) == 1:
            self.name = f"Camera {indices[0]}"
        else:
            self.name = " & ".join(f"Camera {i}" for i in indices)

        for i in indices:
            cap = cv2.VideoCapture(i)
            cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            self.caps[i] = cap

        # Load YOLO models
        self.model_face = YOLO('yolov8n_100e.pt')
        self.model_person = YOLO('yolov8n.pt')

    def set_resolution(self, resolution):
        """Set resolution (width, height) on all cameras."""
        for cap in self.caps.values():
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, resolution[0])
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, resolution[1])

    def annotate_frame(self, frame):
        """
        Draw YOLO detection boxes and distance estimates on the frame.
        Returns annotated frame.
        """
        # Face detections
        results_face = self.model_face(frame)[0]
        for box in results_face.boxes:
            x1, y1, x2, y2 = map(int, box.xyxy[0])
            score = float(box.conf[0])
            if score < THRESHOLD_CONFIDENCE:
                continue
            height_px = y2 - y1
            dist = (REAL_FACE_HEIGHT * FOCAL_LENGTH_PIXELS) / height_px if height_px > 0 else 0
            label = f"Face: {dist:.2f}m"
            cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
            cv2.putText(frame, label, (x1, y1 - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)

        # Person detections
        results_person = self.model_person(frame)[0]
        for box in results_person.boxes:
            cls_id = int(box.cls[0])
            if self.model_person.names[cls_id] != 'person':
                continue
            x1, y1, x2, y2 = map(int, box.xyxy[0])
            score = float(box.conf[0])
            if score < THRESHOLD_CONFIDENCE:
                continue
            height_px = y2 - y1
            dist = (REAL_PERSON_HEIGHT * FOCAL_LENGTH_PIXELS) / height_px if height_px > 0 else 0
            label = f"Person: {dist:.2f}m"
            cv2.rectangle(frame, (x1, y1), (x2, y2), (255, 0, 0), 2)
            cv2.putText(frame, label, (x1, y2 + 20), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 0, 0), 2)

        return frame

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
                print(f"[{self.name}][Cam{idx}] Warning: cannot read from camera {idx}")
                continue
            frame = self.annotate_frame(frame)
            filename = f"{filename_prefix}_cam{idx}_{timestamp}.jpg"
            cv2.imwrite(filename, frame, params)
            print(f"[{self.name}][Cam{idx}] Saved image: {filename}")

    def record_video(self, filename_prefix, duration=5, fps=20):
        """
        Record a short annotated video clip from each camera in parallel.
        filename_prefix: base name; duration seconds; fps frames per second.
        """
        threads = []
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        for idx, cap in self.caps.items():
            t = threading.Thread(
                target=self._record, args=(cap, idx, filename_prefix, timestamp, duration, fps)
            )
            t.start()
            threads.append(t)
        for t in threads:
            t.join()

    def _record(self, cap, idx, filename_prefix, timestamp, duration, fps):
        """Helper to record from a single camera with annotations."""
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
            frame = self.annotate_frame(frame)
            out.write(frame)
        out.release()
        print(f"[{self.name}][Cam{idx}] Saved video: {filename}")

    def release(self):
        """Release all VideoCapture objects."""
        for cap in self.caps.values():
            cap.release()

    def read_event(self):
        """
        Perform face and person detection on the primary camera feed,
        estimate distances, and map to event IDs.
        """
        primary_idx = self.indices[0]
        ret, frame = self.caps[primary_idx].read()
        if not ret:
            return 1
        # Optionally annotate for preview
        frame = self.annotate_frame(frame)
        # Run detection logic for event mapping (unchanged)
        results_face = self.model_face(frame)[0]
        results_person = self.model_person(frame)[0]
        face_distance = None
        person_distance = None
        for box in results_face.boxes:
            x1, y1, x2, y2 = map(int, box.xyxy[0])
            score = float(box.conf[0])
            if score < THRESHOLD_CONFIDENCE:
                continue
            pixel_h = y2 - y1
            dist = (REAL_FACE_HEIGHT * FOCAL_LENGTH_PIXELS) / pixel_h if pixel_h>0 else 0
            face_distance = dist if face_distance is None or dist < face_distance else face_distance
        for box in results_person.boxes:
            cls_id = int(box.cls[0])
            if self.model_person.names[cls_id] != 'person':
                continue
            x1, y1, x2, y2 = map(int, box.xyxy[0])
            score = float(box.conf[0])
            if score < THRESHOLD_CONFIDENCE:
                continue
            pixel_h = y2 - y1
            dist = (REAL_PERSON_HEIGHT * FOCAL_LENGTH_PIXELS) / pixel_h if pixel_h>0 else 0
            person_distance = dist if person_distance is None or dist < person_distance else person_distance
        final_distance = None
        if face_distance is not None and (face_distance < 1.0 or person_distance is None):
            final_distance = face_distance
        elif person_distance is not None:
            final_distance = person_distance
        if final_distance is None:
            return 1
        if final_distance < 1.0:
            return 4
        if final_distance <= 3.0:
            return 3
        return 2
