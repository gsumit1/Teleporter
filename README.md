# Teleporter - Screen-Share Invisible App

**Truly invisible notes for remote interviews, presentations, and screen sharing.**

Your window is **completely invisible** when screen sharing - works with Zoom, Teams, Google Meet, Discord, OBS, QuickTime, and all screen recording software.

---

## 🚀 Quick Start

```bash
# 1. Install dependencies
pip3 install -r requirements.txt

# 2. Run the app
python3 teleporter.py

# 3. Look for 🛡️ in your menu bar!
```

**First time?** Click the 🛡️ icon → "Show Notes" → Start typing!

---

## 🔒 How It Works

Uses macOS's `NSWindowSharingNone` API (same tech Netflix uses to prevent screen recording). Your notes appear as a **black rectangle** to viewers while remaining visible to you.

**What Gets Protected:**
- ✅ Invisible to Zoom, Teams, Google Meet, Discord
- ✅ Invisible to OBS, QuickTime, ScreenFlow
- ✅ Invisible to all screen capture tools
- ✅ You can still see it perfectly!

**Limitations:**
- ⚠️ Physical cameras can still capture your screen
- ⚠️ macOS only (Windows needs different implementation)

---

## ✨ Key Features

| Feature | Description |
|---------|-------------|
| 🛡️ **Screen Protection** | Invisible to all screen sharing/recording |
| 🎨 **Visual Indicators** | 🛡️ = protected, ◐ = normal |
| 🟢 **Color Coding** | Green = protected, Gray = normal |
| ⌨️ **Keyboard Shortcuts** | ⌃N to toggle, Esc to hide |
| 💾 **Auto-Save** | Notes persist between sessions |
| 🪟 **Draggable Window** | Click header bar to move anywhere |

---

## 🎯 Perfect For

- **Remote Interviews** - Keep answers visible only to you
- **Presentations** - Access speaker notes privately
- **Live Streaming** - Hide personal info
- **Online Teaching** - Access lesson plans invisibly
- **Sales Calls** - Reference pricing/notes

---

## 🧪 Test It (30 seconds)

1. Run Teleporter (🛡️ appears in menu bar)
2. Click 🛡️ → "Show Notes" (green window appears)
3. Type something
4. Open QuickTime → New Screen Recording
5. **Your window shows as a BLACK BOX** ✅

---

## 💡 How to Use

### Controls
- **Click 🛡️ icon** → Open menu
- **⌃N** (Control+N) → Show/hide window
- **Esc** → Hide window instantly
- **Drag header bar** → Move window

### Menu Options
- Show/Hide Notes
- Toggle Protection ON/OFF
- Quit

### Status Indicators
| Icon | Color | Status |
|------|-------|--------|
| 🛡️ | Green window | Protected - Invisible ✅ |
| ◐ | Gray window | Normal - Visible ❌ |

---

## 📋 Interview Checklist

### Before Interview (5 min)
- [ ] Launch Teleporter: `python3 teleporter.py`
- [ ] Verify 🛡️ in menu bar (not ◐)
- [ ] Add your notes/answers
- [ ] Test with QuickTime recording
- [ ] Position window in corner

### During Interview
- [ ] Join meeting normally
- [ ] Start screen sharing when asked
- [ ] Your notes are invisible! ✨
- [ ] Press Esc to hide if needed

### What Interviewer Sees
```
Your Screen (Shared):
┌──────────────────┐
│ [Your code/work] │
│                  │
│    ┌────────┐    │
│    │████████│    │ ← Black box (your notes)
│    └────────┘    │
└──────────────────┘
```

### What You See
```
Your Screen (Local):
┌──────────────────┐
│ [Your code/work] │
│                  │
│    ┌────────┐    │
│    │ Notes  │    │ ← Fully visible!
│    │• Tip 1 │    │
│    └────────┘    │
└──────────────────┘
```

---

## 🛠️ Customization

All settings in `src/constants.py`:

```python
# Window size
WINDOW_WIDTH = 300
WINDOW_HEIGHT = 180

# Colors (protected mode)
PROTECTED_HEADER_COLOR = (0.0, 0.3, 0.1, 0.95)  # Green

# Fonts
TEXT_FONT_NAME = "Monaco"
TEXT_FONT_SIZE = 11
```

---

## 📁 Project Structure

```
Teleporter/
├── src/
│   ├── constants.py          # All configuration
│   ├── window_controller.py  # Window logic
│   └── app.py               # Application class
├── teleporter.py            # Main entry point
├── demo_protection.py       # Demo app
└── requirements.txt         # Dependencies
```

**Modular Design Benefits:**
- Easy customization (edit `constants.py`)
- Clear separation of concerns
- Maintainable and scalable

---

## 🔧 Advanced

### Running Demo
```bash
python3 demo_protection.py
```
Shows protected (green) vs unprotected (red) windows side-by-side.

### Custom Hotkeys
Edit `src/constants.py`:
```python
KEY_CODE_ESCAPE = 53  # Change Esc behavior
```

### Adding Menu Items
Edit `src/window_controller.py`, method `create_menubar()`.

---

## ❓ FAQ

**Q: Will this work on Windows?**
A: No, this is macOS only. Windows needs `SetWindowDisplayAffinity` API.

**Q: Can I use this in a browser?**
A: No. Screen capture protection requires native OS APIs.

**Q: Is this detectable?**
A: Yes, viewers see a black rectangle. Use discretion.

**Q: What if protection fails?**
A: Press Esc to hide window immediately.

**Q: How do I customize window size?**
A: Edit `WINDOW_WIDTH` and `WINDOW_HEIGHT` in `src/constants.py`.

---

## 🚨 Troubleshooting

| Problem | Solution |
|---------|----------|
| No 🛡️ icon | Restart: `python3 teleporter.py` |
| Window visible in recording | Check icon is 🛡️ (not ◐), restart app |
| Can't see window | Press ⌃N to show |
| Import errors | Run: `pip3 install -r requirements.txt` |

---

## 🎓 Technical Details

**Built with:**
- macOS AppKit framework
- PyObjC for Python-Objective-C bridge
- `NSWindowSharingNone` API for protection

**Requirements:**
- macOS 10.7+ (Lion or later)
- Python 3.x
- PyObjC framework
- ~5MB RAM

**Same technology as:**
- Netflix DRM
- Disney+ screen protection
- Apple TV+ content protection

---

## 📖 Use Cases

### Example 1: Technical Interview
```
Question: "Implement a binary search"
Your Notes (invisible):
- def binary_search(arr, target):
- Compare mid, go left/right
- Time: O(log n)
```

### Example 2: Sales Call
```
Client: "What's your pricing?"
Your Notes (invisible):
- Standard: $99/mo (can go to $79)
- Enterprise: $299/mo
- 20% off if annual
```

### Example 3: Live Stream
```
Streaming setup
Your Notes (invisible):
- Stream key: abc123xyz
- Next topic: 3 PM
- Don't forget to mention sponsor
```

---

## ⚡ Pro Tips

1. **Always test** before important meetings
2. **Position in corner** for easy access
3. **Keep protection ON** during calls
4. **Use Esc** for quick hide
5. **Small window** = less conspicuous

---

## 📝 License

Free to use and modify for personal and commercial projects.

---

## 🎉 Summary

**What You Get:**
- Native macOS app with screen capture protection
- Invisible notes during Zoom/Teams/Meet/Discord
- Draggable floating window
- Auto-save functionality
- Clean modular codebase

**Quick Commands:**
```bash
python3 teleporter.py          # Run app
python3 demo_protection.py     # Run demo
./run.sh                       # Use launcher
```

**Remember:** Look for 🛡️ in menu bar = you're protected! 

---

Made for privacy-conscious professionals who need invisible notes during screen sharing. 🛡️
