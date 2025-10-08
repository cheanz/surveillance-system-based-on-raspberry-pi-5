"""
modes.py
Defines Mode2, Mode3, and Mode4 classes for the surveillance FSM.
Sensor functionality disabled; modes operate purely on camera.
"""
from buzzer import beep
import time 

class Mode1:
    def __init__(self, camera):
        self.camera = camera

    def run(self):
        """
        Poll sensors for event. Stay in Mode1 until an event change.
        Returns:
            event_id (int): 1,2,3,4 corresponding to detected event
        """
        # Example: read from motion, infrared, acoustic
        event_id = self.camera.read_event()
        # No action required in Mode1 beyond logging
        print(f"{self.camera.name}[Mode1] Event {event_id} detected. No action.")
        return event_id
    
class Mode2:
    """
    Mode 2: "Passing by" target stub.
    Captures a low-resolution still image once.
    """
    def __init__(self, camera):
        self.camera = camera

    def run(self):
        # Capture one low-res image
        
        self.camera.set_resolution((640, 480))
        self.camera.capture_compressed('lowres', quality=50)
        event_id = self.camera.read_event()
        # Mode2 
        print(f"{self.camera.name}[Mode2] Event {event_id} passing by detected. lowres picture captured.")
        return event_id

class Mode3:
    """
    Mode 3: Target approaching stub.
    Captures a high-resolution still image once.
    """
    def __init__(self, camera):
        self.camera = camera

    def run(self):
        # Capture one high-res image
        self.camera.set_resolution((1920, 1080))
        self.camera.capture_compressed('highres', quality=80)
        event_id = self.camera.read_event()
        # Mode3 
        print(f"{self.camera.name}[Mode3] Event {event_id} detected. highres picture captured.")
        return event_id

class Mode4:
    """
    Mode 4: Suspicious target stub.
    Records a single short video clip.
    """
    def __init__(self, camera):
        self.camera = camera
    def run(self):
        # buzz for 0.5 seconds before recording
        beep(0.5)
        # Record one 5-second video clip
        self.camera.record_video('clip', duration=5, fps=20)
        event_id = self.camera.read_event()
        # mode 4
        print(f"{self.camera.name}[Mode4] Event {event_id} detected. video saved.")
        return event_id
