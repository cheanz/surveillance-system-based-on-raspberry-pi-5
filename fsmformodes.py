from threading import Thread
from flask import Flask, render_template, Response
import cv2

from modes import Mode1, Mode2, Mode3, Mode4
from cameraAndSensors import Camera

app = Flask(__name__)
# Separate camera instances for indices 0 and 2
global camera0, camera2
camera0 = None
camera2 = None

@app.route('/')
def index():
    # Build list of cameras for template: idx and human name
    cams = []
    for cam in (camera0, camera2):
        for idx in cam.indices:
            cams.append({
                'idx': idx,
                'name': cam.name
            })
    return render_template('index.html', cams=cams)


def gen_frames(idx):
    """Stream JPEG frames for a given camera index."""
    # choose correct Camera instance
    cam = camera0 if idx in camera0.indices else camera2
    cap = cam.caps[idx]
    while True:
        ret, frame = cap.read()
        if not ret:
            continue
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


def listen_camera(cam):
    """Run FSM loop for a single Camera instance."""
    handlers = {
        1: Mode1(cam),
        2: Mode2(cam),
        3: Mode3(cam),
        4: Mode4(cam),
    }
    current_event = 1
    print(f"[{cam.name}] FSM starting in Mode1 (Event 1)")
    try:
        while True:
            next_event = handlers[current_event].run()
            if next_event != current_event:
                print(f"[{cam.name}] Transition: {current_event} --> {next_event}")
                current_event = next_event
    except KeyboardInterrupt:
        print(f"[{cam.name}] FSM stopped")


def run_flask():
    app.run(host='0.0.0.0', port=5000, threaded=True, use_reloader=False)


def main():
    global camera0, camera2
    # Initialize two separate cameras
    camera0 = Camera(indices=[0])
    camera2 = Camera(indices=[2])

    # Start Flask in background thread
    flask_thread = Thread(target=run_flask, daemon=True)
    flask_thread.start()

    # Launch FSM listeners for each camera
    t0 = Thread(target=listen_camera, args=(camera0,), daemon=True)
    t2 = Thread(target=listen_camera, args=(camera2,), daemon=True)
    t0.start()
    t2.start()

    print("Dashboard running at http://<your-pi-ip>:5000/")

    try:
        t0.join()
        t2.join()
    except KeyboardInterrupt:
        print("Shutting down...")
        camera0.release()
        camera2.release()


if __name__ == '__main__':
    main()
