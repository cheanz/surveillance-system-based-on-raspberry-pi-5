# run_system.py
# Entry point to run the FSM and Flask monitor concurrently, using fsmformodes

import threading
import signal
import sys

from monitor import app
from fsmformodes import main as fsm_main, Camera as FSMCamera
from cameraAndSensors import Camera as SharedCamera

# Create a shared Camera instance for both FSM and monitor
shared_camera = SharedCamera(indices=[1, 3])

# Monkey-patch monitor to use shared camera
import monitor
monitor.camera = shared_camera
monitor.CAPTURE_DICT = shared_camera.caps
monitor.CAMERA_INDICES = list(shared_camera.caps.keys())

# Monkey-patch fsmformodes to use shared camera and disable Sensors
import fsmformodes
fsmformodes.Camera = lambda *args, **kwargs: shared_camera
fsmformodes.Sensors = lambda *args, **kwargs: None

# Graceful shutdown for shared resources
def shutdown(sig, frame):
    print("Shutting down...")
    shared_camera.stop()
    sys.exit(0)

signal.signal(signal.SIGINT, shutdown)
signal.signal(signal.SIGTERM, shutdown)

# Run the FSM in a background thread
def fsm_thread():
    try:
        fsm_main()
    finally:
        shared_camera.stop()

if __name__ == '__main__':
    # Start FSM thread
    t = threading.Thread(target=fsm_thread, daemon=True)
    t.start()
    # Run Flask monitor (blocks)
    app.run(host='0.0.0.0', port=5000, debug=True, threaded=True)
