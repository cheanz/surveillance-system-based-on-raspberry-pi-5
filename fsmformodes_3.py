from threading import Thread
from flask import Flask, render_template, Response
import cv2

from modes import Mode1, Mode2, Mode3, Mode4
from cameraAndSensors import Camera

app = Flask(__name__)
# Global camera instances
camera1 = None
camera3 = None

@app.route('/')
def index():
    # Render dashboard for two cameras
    return render_template('index.html', indices=[1, 3])


def gen_frames(cam):
    """Yield JPEG frames from a single-camera Camera object."""
    # Assuming each Camera has only one cap when initialized with a single index
    cap = next(iter(cam.caps.values()))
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
    # Select appropriate camera
    cam = camera1 if idx == 1 else camera3
    return Response(
        gen_frames(cam),
        mimetype='multipart/x-mixed-replace; boundary=frame'
    )


def listen_camera_events(cam, name):
    """Thread target: run FSM on a single camera."""
    handlers = {
        1: Mode1(cam),
        2: Mode2(cam),
        3: Mode3(cam),
        4: Mode4(cam),
    }
    current_event = 1
    print(f"[{name}] Starting in Mode1 (Event 1)")
    try:
        while True:
            handler = handlers[current_event]
            next_event = handler.run()
            if next_event != current_event:
                print(f"[{name}] Transition: {current_event} → {next_event}")
                current_event = next_event
    except KeyboardInterrupt:
        print(f"[{name}] Listener stopped by user")


def run_flask():
    # Disable reloader so it doesn't spawn extra threads
    app.run(host='0.0.0.0', port=5000, threaded=True, use_reloader=False)


def main():
    global camera1, camera3
    # Initialize two separate Camera objects
    camera1 = Camera(indices=[1])
    camera3 = Camera(indices=[3])

    # Start Flask dashboard
    flask_thread = Thread(target=run_flask, daemon=True)
    flask_thread.start()

    # Start FSM listeners for each camera
    t1 = Thread(target=listen_camera_events, args=(camera1, 'Cam1'), daemon=True)
    t2 = Thread(target=listen_camera_events, args=(camera3, 'Cam3'), daemon=True)
    t1.start()
    t2.start()

    print("Smart Surveillance running. Web UI -> http://<your-pi-ip>:5000/")

    try:
        t1.join()
        t2.join()
    except KeyboardInterrupt:
        print("Shutting down all services...")
        camera1.release()
        camera3.release()


if __name__ == '__main__':
    main()
