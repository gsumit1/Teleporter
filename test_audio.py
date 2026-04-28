#!/usr/bin/env python3
"""Test audio capture from different devices"""
import sounddevice as sd
import numpy as np

print("\n=== Audio Capture Test ===\n")

# Test each input device
devices = sd.query_devices()
input_devices = [(i, d['name']) for i, d in enumerate(devices) if d['max_input_channels'] > 0]

for device_idx, device_name in input_devices:
    print(f"\nTesting [{device_idx}] {device_name}...")
    try:
        # Record 2 seconds
        audio = sd.rec(
            int(2 * 16000),
            samplerate=16000,
            channels=1,
            dtype='int16',
            device=device_idx
        )
        sd.wait()
        
        level = np.abs(audio).mean() / 32768.0
        max_level = np.abs(audio).max() / 32768.0
        
        if level > 0.001:
            print(f"  ✅ Audio captured! avg={level:.6f}, max={max_level:.6f}")
        elif level > 0:
            print(f"  ⚠️  Very low audio: avg={level:.6f}, max={max_level:.6f}")
        else:
            print(f"  ❌ No audio (level=0)")
            
    except Exception as e:
        print(f"  ❌ Error: {e}")

print("\n=== Test Complete ===\n")
print("Speak into your microphone during the test to see audio levels.")
print("For Teams audio, you need an active Teams call playing sound.")
