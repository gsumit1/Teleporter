#!/usr/bin/env python3
"""Test Google Speech Recognition with MacBook microphone"""
import sounddevice as sd
import numpy as np
import speech_recognition as sr

print("\n=== Google Speech Recognition Test ===\n")
print("Recording 5 seconds... SPEAK NOW!")

# Record 5 seconds from MacBook mic
sample_rate = 16000
audio = sd.rec(
    int(5 * sample_rate),
    samplerate=sample_rate,
    channels=1,
    dtype='int16',
    device=0  # MacBook Pro Microphone
)
sd.wait()

level = np.abs(audio).mean() / 32768.0
print(f"\nAudio level: {level:.6f}")

if level < 0.001:
    print("❌ No audio captured!")
else:
    print("✅ Audio captured, sending to Google...")
    
    # Flatten if needed
    if audio.ndim > 1:
        audio = audio.flatten()
    
    # Create recognizer
    recognizer = sr.Recognizer()
    
    # Convert to AudioData
    audio_bytes = audio.tobytes()
    audio_data = sr.AudioData(audio_bytes, sample_rate, 2)  # 2 bytes per sample for int16
    
    try:
        transcript = recognizer.recognize_google(audio_data)
        print(f"\n✅ RECOGNIZED: {transcript}")
    except sr.UnknownValueError:
        print("\n❌ Google could not understand the audio")
        print("   Try speaking louder or more clearly")
    except sr.RequestError as e:
        print(f"\n❌ API Error: {e}")
        print("   Check your internet connection")

print("\n=== Test Complete ===\n")
