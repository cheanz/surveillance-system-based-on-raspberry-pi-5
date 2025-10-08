# fsm.py
# Main orchestrator that ties together Modes 1-4 based on sensor events.


from modes import Mode1, Mode2, Mode3, Mode4
# from cameraAndSensors import Sensors      # your sensor interface module
from cameraAndSensors import Camera        # your camera interface module


def main():
    # Initialize hardware interfaces
#    sensors = Sensors()
    camera = Camera()

    # Instantiate each mode handler
    mode_handlers = {
        # 1: Mode1(sensors),
        # 2: Mode2(sensors, camera),
        # 3: Mode3(sensors, camera),
        # 4: Mode4(sensors, camera),
        # 1: Mode1(sensors, camera),
        # 2: Mode2(sensors, camera),
        # 3: Mode3(sensors, camera),
        # 4: Mode4(sensors, camera),
        1: Mode1(camera),
        2: Mode2(camera),
        3: Mode3(camera),
        4: Mode4(camera),
    }

    # Start in Mode 1 (Event 1)
    current_event = 1
    print(f"Starting FSM in Mode1 (Event 1)")

    try:
        while True:
            handler = mode_handlers[current_event]
            next_event = handler.run()
            if next_event != current_event:
                print(f"Transition: Event {current_event} -> Event {next_event}")
            current_event = next_event

    except KeyboardInterrupt:
        print("FSM stopped by user")


if __name__ == '__main__':
    main()
