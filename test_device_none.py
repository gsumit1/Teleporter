#!/usr/bin/env python3
"""Test what happens with device=None"""
import sounddevice as sd
import numpy as np

print("\n=== Testing device=None (should use default) ===\n")
print("Recording 3 seconds with device=None... SPEAK NOW!")

sample_rate = 16000
audio = sd.rec(
    int(3 * sample_rate),
    samplerate=sample_rate,
    channels=1,
    dtype='int16',
    device=None  # This is what the app uses when no device is saved
)
sd.wait()

level = np.abs(audio).mean() / 32768.0
print(f"\nAudio level with device=None: {level:.6f}")

if level > 0.001:
    print("✅ Audio captured correctly with device=None")
else:
    print("❌ No audio with device=None!")
    print("\nTrying with explicit device=0...")
    
    audio = sd.rec(
        int(3 * sample_rate),
        samplerate=sample_rate,
        channels=1,
        dtype='int16',
        device=0
    )
    sd.wait()
    
    level = np.abs(audio).mean() / 32768.0
    print(f"Audio level with device=0: {level:.6f}")
    
    if level > 0.001:
        print("✅ Audio works with device=0, but NOT with device=None")
        print("   -> Need to explicitly set device=0 in the app")

print("\n=== Done ===\n")
