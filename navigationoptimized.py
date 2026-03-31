import json
import serial
import time
import wave
import pyaudio
import os
import whisper
import subprocess
from serial.serialutil import SerialException
from math import radians, sin, cos, sqrt, atan2
from fuzzywuzzy import fuzz, process
import math
import logging

logging.getLogger('piper').setLevel(logging.CRITICAL)

# Configuration
TMP_DIR = "/home/olubiyi/venv/project/tmp"
PIPER_MODEL = "/home/olubiyi/venv/project/piper_models/kusal/en_US-kusal-medium.onnx"
AUDIO_DEVICE = "plughw:3,0"
MIC_DEVICE_INDEX = 1

os.makedirs(TMP_DIR, exist_ok=True)
# Load models and data
print("Loading Whisper model...")
whisper_model = whisper.load_model("base")
print("Whisper loaded ?")

with open('/home/olubiyi/venv/project/asguide_routes.json', 'r') as f:
    routes = json.load(f)

# GPS connection
try:
    gps_serial = serial.Serial('/dev/serial0', baudrate=9600, timeout=1)
    print("GPS connected ?")
except Exception as e:
    print(f"GPS error: {e}")
    exit(1)

def speak(text):
    """Fast speech synthesis using subprocess"""
    try:
        output_file = f"{TMP_DIR}/speech.wav"
        
        # Direct subprocess call - much faster
        result = subprocess.run([
            "piper", "--model", PIPER_MODEL, "--output_file", output_file
        ], input=text, text=True, capture_output=True)
        
        if result.returncode == 0 and os.path.getsize(output_file) > 100:
            os.system(f"aplay -D {AUDIO_DEVICE} -q {output_file} &")  # Background play
            return True
        
    except Exception as e:
        print(f"Speech error: {e}")
    
    return False

def get_voice_input():
    """Get voice input using Whisper"""
    speak("Where to?")
    time.sleep(1)
    
    audio_file = record_audio(duration=4)
    if not audio_file:
        return None
    
    try:
        result = whisper_model.transcribe(audio_file, language="en", fp16=False)
        os.remove(audio_file)  # Cleanup
        return result["text"].strip() if result["text"].strip() else None
    except Exception as e:
        print(f"Whisper error: {e}")
        return None

def record_audio(duration=4):
    """Quick audio recording"""
    temp_file = f"{TMP_DIR}/recording.wav"
    
    try:
        p = pyaudio.PyAudio()
        stream = p.open(
            format=pyaudio.paInt16, channels=1, rate=16000, input=True,
            input_device_index=MIC_DEVICE_INDEX, frames_per_buffer=1024
        )
        
        frames = []
        for _ in range(0, int(16000 / 1024 * duration)):
            frames.append(stream.read(1024))
        
        stream.stop_stream()
        stream.close()
        p.terminate()
        
        # Save to WAV
        with wave.open(temp_file, 'wb') as wf:
            wf.setnchannels(1)
            wf.setsampwidth(p.get_sample_size(pyaudio.paInt16))
            wf.setframerate(16000)
            wf.writeframes(b''.join(frames))
        
        return temp_file if os.path.getsize(temp_file) > 1000 else None
        
    except Exception as e:
        print(f"Recording error: {e}")
        return None

def map_destination(spoken):
    """Smart destination mapping with fuzzy matching"""
    destinations = list(routes.keys())
    spoken = spoken.lower().strip()
    
    # Try multiple matching strategies
    matches = [
        process.extractOne(spoken, destinations, scorer=fuzz.ratio),
        process.extractOne(spoken, destinations, scorer=fuzz.token_sort_ratio),
        process.extractOne(spoken, destinations, scorer=fuzz.partial_ratio),
        process.extractOne(spoken, destinations, scorer=fuzz.token_set_ratio)
    ]
    
    best_match = max(matches, key=lambda x: x[1] if x else 0)
    return best_match[0] if best_match and best_match[1] >= 60 else None

def calculate_distance(lat1, lon1, lat2, lon2):
    """Haversine distance formula"""
    R = 6371000
    dlat, dlon = radians(lat2 - lat1), radians(lon2 - lon1)
    a = sin(dlat/2)**2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlon/2)**2
    return R * 2 * atan2(sqrt(a), sqrt(1 - a))

def calculate_bearing(lat1, lon1, lat2, lon2):
    """Calculate bearing between two points"""
    dlon = radians(lon2 - lon1)
    y = sin(dlon) * cos(radians(lat2))
    x = cos(radians(lat1)) * sin(radians(lat2)) - sin(radians(lat1)) * cos(radians(lat2)) * cos(dlon)
    return (atan2(y, x) * 180 / math.pi + 360) % 360
def get_gps_location(max_attempts=5):
    """Simplified GPS reading"""
    for _ in range(max_attempts):
        try:
            data = gps_serial.readline().decode('utf-8', errors='ignore').strip()
            if data.startswith('$GPRMC'):
                parts = data.split(',')
                if len(parts) > 6 and parts[2] == 'A':
                    lat = float(parts[3][:2]) + float(parts[3][2:]) / 60
                    if parts[4] == 'S': lat = -lat
                    lon = float(parts[5][:3]) + float(parts[5][3:]) / 60
                    if parts[6] == 'W': lon = -lon
                    return lat, lon
        except:
            continue
        time.sleep(0.1)
    return None

def get_voice_input():
    """Get voice input using Whisper"""
    speak("Where to?")
    time.sleep(1)
    
    audio_file = record_audio(duration=4)
    if not audio_file:
        return None
    
    try:
        result = whisper_model.transcribe(audio_file, language="en", fp16=False)
        os.remove(audio_file)  # Cleanup
        return result["text"].strip() if result["text"].strip() else None
    except Exception as e:
        print(f"Whisper error: {e}")
        return None
    
    
def get_direction(bearing):
    """Convert bearing to simple direction"""
    if 45 <= bearing < 135: return "right"
    elif 135 <= bearing < 225: return "back"
    elif 225 <= bearing < 315: return "left"
    return "straight"

def navigate_to_destination(destination_key):
    """Main navigation function"""
    route = routes[destination_key]
    waypoint_index = 0
    
    speak(f"Going to {destination_key}")
    
    while waypoint_index < len(route):
        target_lat, target_lon = route[waypoint_index]
        gps_result = get_gps_location()
        
        if not gps_result:
            speak("GPS lost. Wait.")
            time.sleep(3)
            continue
            
        current_lat, current_lon = gps_result
        distance = calculate_distance(current_lat, current_lon, target_lat, target_lon)
        
        if distance < 5:  # Reached waypoint
            waypoint_index += 1
            if waypoint_index < len(route):
                speak("Next waypoint")
            continue
        
        # Give direction
        bearing = calculate_bearing(current_lat, current_lon, target_lat, target_lon)
        direction = get_direction(bearing)
        speak(f"Go {direction}, {int(distance)} meters")
        time.sleep(4)
    
    speak(f"Arrived at {destination_key}")
    
def main():
    """Main program loop"""
    print("?? Navigation System Starting...")
    
    # Quick test
    if not speak("System ready"):
        print("? Audio test failed!")
        return
    
    consecutive_failures = 0
    
    while True:
        try:
            spoken = get_voice_input()
            
            if not spoken:
                speak("Didn't hear you")
                consecutive_failures += 1
                if consecutive_failures >= 3:
                    speak("Check microphone")
                    consecutive_failures = 0
                continue
                
            print(f"?? You said: '{spoken}'")
            destination = map_destination(spoken)
            
            if destination:
                consecutive_failures = 0
                speak(f"Going to {destination}")
                navigate_to_destination(destination)
                break
            else:
                speak("Destination not found. Try again.")
                # List first 3 available destinations
                available = list(routes.keys())[:3]
                speak(f"Available: {', '.join(available)}")
                
        except KeyboardInterrupt:
            print("\n?? Navigation stopped")
            speak("Navigation stopped")
            break
        except Exception as e:
            print(f"? Error: {e}")
            speak("Error occurred")
            consecutive_failures += 1

if __name__ == "__main__":
    main()
