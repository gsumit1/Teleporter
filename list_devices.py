#!/usr/bin/env python3
import sounddevice as sd

print("\n=== Available Audio INPUT Devices ===")
devices = sd.query_devices()
for i, d in enumerate(devices):
    if d['max_input_channels'] > 0:
        marker = " <-- DEFAULT" if i == sd.default.device[0] else ""
        print(f"  [{i}] {d['name']}{marker}")
print()
