import RPi.GPIO as GPIO
import time
from datetime import datetime

# Hardware pins
TRIG, ECHO, BUZZER = 23, 24, 6

# Distance thresholds (cm)
THRESHOLDS = {'critical': 15, 'close': 30, 'medium': 60, 'early': 100}
BUZZER_CONFIG = {
    'critical': (2000, 70, 0, 0),      # freq, duty, on_time, off_time (continuous)
    'close': (1500, 60, 0.05, 0.05),   # very fast beeps
    'medium': (1000, 50, 0.15, 0.25),  # medium beeps  
    'early': (800, 40, 0.2, 0.8)       # slow beeps
}

GPIO.setmode(GPIO.BCM)
GPIO.setup(TRIG, GPIO.OUT, initial=GPIO.LOW)
GPIO.setup(ECHO, GPIO.IN)
GPIO.setup(BUZZER, GPIO.OUT)
buzzer_pwm = GPIO.PWM(BUZZER, 1000)

def get_distance():
    """Get distance with timeout protection"""
    try:
        GPIO.output(TRIG, True)
        time.sleep(0.00001)
        GPIO.output(TRIG, False)
        
        # Wait for echo with timeout
        start = time.time()
        while GPIO.input(ECHO) == 0 and time.time() - start < 0.1:
            pulse_start = time.time()
        
        while GPIO.input(ECHO) == 1 and time.time() - start < 0.1:
            pulse_end = time.time()
        
        distance = (pulse_end - pulse_start) * 17150  # cm
        return distance if 2 <= distance <= 400 else None
    except:
        return None
    
def get_alert_level(distance):
    """Determine alert level based on distance"""
    if not distance or distance > THRESHOLDS['early']:
        return None
    for level, threshold in THRESHOLDS.items():
        if distance <= threshold:
            return level
    return None

def control_buzzer(alert_level):
    """Control buzzer based on alert level"""
    if not alert_level:
        buzzer_pwm.stop()
        return
    
    freq, duty, on_time, off_time = BUZZER_CONFIG[alert_level]
    buzzer_pwm.ChangeFrequency(freq)
    buzzer_pwm.start(duty)
    
    if on_time > 0:  # Pulsed pattern
        time.sleep(on_time)
        buzzer_pwm.stop()
        time.sleep(off_time)

        
def main():
    print("Obstacle Detection System Starting...")
    time.sleep(2)
    
    try:
        while True:
            distance = get_distance()
            alert_level = get_alert_level(distance)
            
            # Control buzzer
            control_buzzer(alert_level)
            
            # Status display
            status = f"Distance: {distance:6.2f}cm" if distance else "No reading"
            print(f"\r{status}", end="", flush=True)
            
            time.sleep(0.1)
            
    except KeyboardInterrupt:
        print("\nStopping...")
        time.sleep(0.5)
    finally:
        buzzer_pwm.stop()
        GPIO.cleanup()

if __name__ == "__main__":
    main()