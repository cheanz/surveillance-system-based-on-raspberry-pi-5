# monitor.py
# Web interface to monitor multiple USB cameras using Flask and OpenCV,
# now leveraging shared Camera.get_frame() for frame access.

from flask import Flask, render_template, Response
from cameraAndSensors import Camera

app = Flask(__name__)

# The shared Camera instance will be injected (in run_system.py).
# If running standalone, fall back to local initialization:
try:
    camera
except NameError:
    camera = Camera(indices=[1, 3])

# List available camera indices
CAMERA_INDICES = list(camera.caps.keys())


def gen_frames(cam_idx):
    """Generator that yields JPEG frames from camera.get_frame."""
    while True:
        frame = camera.get_frame(cam_idx)
        if frame is None:
            continue
        # Encode to JPEG
        ret, buffer = cv2.imencode('.jpg', frame)
        if not ret:
            continue
        frame_bytes = buffer.tobytes()
        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')


@app.route('/')
def index():
    """Home page listing all camera feeds."""
    return render_template('index.html', camera_indices=CAMERA_INDICES)


@app.route('/video_feed/<int:cam_idx>')
def video_feed(cam_idx):
    """Video streaming route for a given camera index."""
    if cam_idx not in CAMERA_INDICES:
        return "Camera not found", 404
    return Response(
        gen_frames(cam_idx),
        mimetype='multipart/x-mixed-replace; boundary=frame'
    )


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True, threaded=True)
