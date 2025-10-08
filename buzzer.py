import RPi.GPIO as GPIO
import time

# Define the GPIO pin used for the buzzer
BUZZER_PIN = 18

# Setup function: call this once at the beginning of the program
def init_buzzer():
    GPIO.setwarnings(False)
    GPIO.setmode(GPIO.BCM)

    # Step 1: Pull-up resistor to prevent buzzing on startup
    GPIO.setup(BUZZER_PIN, GPIO.IN, pull_up_down=GPIO.PUD_UP)
    
    # Step 2: Set as output with default HIGH (inactive for active-low buzzers)
    GPIO.setup(BUZZER_PIN, GPIO.OUT, initial=GPIO.HIGH)

# Turn the buzzer ON (for active-low buzzers)
def buzzer_on():
    GPIO.output(BUZZER_PIN, GPIO.LOW)

# Turn the buzzer OFF
def buzzer_off():
    GPIO.output(BUZZER_PIN, GPIO.HIGH)

# Beep the buzzer for a specific duration (in seconds)
def beep(duration=0.5):
    buzzer_on()
    time.sleep(duration)
    buzzer_off()

# Optional cleanup function (call on program exit)
def cleanup_buzzer():
    GPIO.cleanup()
