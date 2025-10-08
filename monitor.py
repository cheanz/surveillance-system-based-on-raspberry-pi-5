# monitor.py
# Web interface to monitor multiple USB cameras with YOLO detection overlays
from flask import Flask, render_template, Response
import cv2
from cameraAndSensors import Camera
from ultralytics import YOLO

app = Flask(__name__)

# Shared camera instance (injected by run_system or standalone)
try:
    camera
except NameError:
    camera = Camera(indices=[1, 3])

CAMERA_INDICES = list(camera.caps.keys())

# Load YOLO models once
model_face = YOLO('yolov8n_100e.pt')
model_person = YOLO('yolov8n.pt')
THRESHOLD_CONFIDENCE = 0.5


def annotate_frame(frame):
    # Face detection overlay
    results_face = model_face(frame)[0]
    for box in results_face.boxes:
        x1, y1, x2, y2 = map(int, box.xyxy[0])
        conf = float(box.conf[0])
        if conf < THRESHOLD_CONFIDENCE:
            continue
        cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
        cv2.putText(frame, f"Face {conf:.2f}", (x1, y1 - 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0,255,0), 2)
    # Person detection overlay
    results_person = model_person(frame)[0]
    for box in results_person.boxes:
        cls_id = int(box.cls[0])
        if model_person.names[cls_id] != 'person':
            continue
        x1, y1, x2, y2 = map(int, box.xyxy[0])
        conf = float(box.conf[0])
        if conf < THRESHOLD_CONFIDENCE:
            continue
        cv2.rectangle(frame, (x1, y1), (x2, y2), (255, 0, 0), 2)
        cv2.putText(frame, f"Person {conf:.2f}", (x1, y1 - 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255,0,0), 2)
    return frame


def gen_frames(cam_idx):
    """Generator yielding MJPEG frames with detection overlays"""
    while True:
        frame = camera.get_frame(cam_idx)
        if frame is None:
            continue
        # Annotate with YOLO detections
        annotated = annotate_frame(frame.copy())
        ret, buffer = cv2.imencode('.jpg', annotated)
        if not ret:
            continue
        frame_bytes = buffer.tobytes()
        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')

@app.route('/')
def index():
    return render_template('index.html', camera_indices=CAMERA_INDICES)

@app.route('/video_feed/<int:cam_idx>')
def video_feed(cam_idx):
    if cam_idx not in CAMERA_INDICES:
        return "Camera not found", 404
    return Response(gen_frames(cam_idx),
                    mimetype='multipart/x-mixed-replace; boundary=frame')

if __name__ == '__main__':
    # Start FSM thread
    t = threading.Thread(target=fsm_thread, daemon=True)
    t.start()

    # Display loop for real-time camera view
    import cv2
    def display_loop():
        while True:
            for idx in shared_camera.caps:
                frame = shared_camera.get_frame(idx)
                if frame is not None:
                    cv2.imshow(f"Camera {idx}", frame)
            if cv2.waitKey(1) & 0xFF == ord('q'):
                shutdown(None, None)
                break
        cv2.destroyAllWindows()

    disp_thread = threading.Thread(target=display_loop, daemon=True)
    disp_thread.start()

    # Run Flask monitor (blocks)
    app.run(host='0.0.0.0', port=5000, debug=True, threaded=True)
