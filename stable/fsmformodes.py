# fsmformodes.py
from threading import Thread
from flask import Flask, render_template, Response
import cv2

from modes import Mode1, Mode2, Mode3, Mode4
from cameraAndSensors import Camera

app = Flask(__name__)

# We'll inject the Camera instance here
camera = None

@app.route('/')
def index():
    # Pass the list of camera indices to the template
    return render_template('index.html', indices=list(camera.caps.keys()))

def gen_frames(idx):
    """Video streaming generator for camera index `idx`."""
    cap = camera.caps.get(idx)
    while True:
        ret, frame = cap.read()
        if not ret:
            continue
        # (Optional) annotate here: e.g., draw text, boxes, etc.
        ret, jpeg = cv2.imencode('.jpg', frame)
        if not ret:
            continue
        frame_bytes = jpeg.tobytes()
        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')

@app.route('/video_feed/<int:idx>')
def video_feed(idx):
    return Response(
        gen_frames(idx),
        mimetype='multipart/x-mixed-replace; boundary=frame'
    )

def run_flask():
    # Disable reloader and use threaded so it doesn't block
    app.run(host='0.0.0.0', port=5000, threaded=True, use_reloader=False)

def main():
    global camera
    # 1) Init camera (two USB cams by default)
    camera = Camera(indices=[0, 2])
    # 2) Start Flask server in background
    flask_thread = Thread(target=run_flask, daemon=True)
    flask_thread.start()

    # 3) Now run your FSM loop
    mode_handlers = {
        1: Mode1(camera),
        2: Mode2(camera),
        3: Mode3(camera),
        4: Mode4(camera),
    }

    current_event = 1
    print("FSM starting.  Web UI at http://<your-pi-ip>:5000/")

    try:
        while True:
            handler = mode_handlers[current_event]
            next_event = handler.run()
            if next_event != current_event:
                print(f"Transition: {current_event} → {next_event}")
            current_event = next_event

    except KeyboardInterrupt:
        print("Shutting down FSM…")
        camera.release()
if __name__ == '__main__':
    main()
