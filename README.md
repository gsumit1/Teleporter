# PrepPro - Screen-Share Invisible Notes

**Sell screen-share invisible notes for interviews and presentations.**

Complete commercial-ready macOS app with Gumroad licensing and auto-updates.

---

## 📋 Table of Contents

1. [Quick Start](#-quick-start)
2. [Features](#-features)
3. [Setup for Selling](#-setup-for-selling)
4. [Configuration Required](#-configuration-required)
5. [Building the App](#-building-the-app)
6. [Gumroad Setup](#-gumroad-setup)
7. [GitHub Releases Setup](#-github-releases-setup)
8. [Testing](#-testing)
9. [Publishing Updates](#-publishing-updates)
10. [Launch Checklist](#-launch-checklist)
11. [Project Structure](#-project-structure)
12. [Troubleshooting](#-troubleshooting)

---

## 🚀 Quick Start

### For Development
```bash
# 1. Install dependencies
pip3 install -r requirements.txt

# 2. Run the app
python3 teleporter.py

# 3. Look for 🛡️ in your menu bar
```

### For Production
```bash
# 1. Update configuration (see below)
# 2. Build the app
./build.sh

# 3. Upload to Gumroad and GitHub
```

---

## ✨ Features

### Core Features
- 🛡️ **Screen-share invisible** - Works with Zoom, Teams, Google Meet, Discord, OBS
- 📝 **Teleprompter mode** - Auto-scroll with timer and focus bar
- 💾 **Content library** - Save unlimited notes to SQLite database
- ⌨️ **Keyboard shortcuts** - Control+N to toggle, Esc to hide
- 🎨 **Customizable** - Colors, fonts, transparency, window size

### Commercial Features
- 🔑 **Gumroad licensing** - Complete license validation system
- 🔄 **Auto-updates** - GitHub Releases integration
- ⏱️ **No trial period** - Requires license activation immediately
- 💰 **Ready to sell** - All payment/licensing handled by Gumroad

---

## 💼 Setup for Selling

### What You Need
1. **Gumroad account** (free) - For payments and license keys
2. **GitHub account** (free) - For hosting releases and auto-updates
3. **Apple Developer account** (optional, $99/year) - For code signing

### Revenue Model
- **One-time payment**: $39 (recommended)
- **Gumroad fee**: 10% per sale
- **Your profit**: $35.10 per sale

---

## 🔧 Configuration Required

Before building, update these 7 values:

### 1. License Manager
**File:** `src/license_manager.py` (Line 16)
```python
PRODUCT_PERMALINK = "YOUR_GUMROAD_PERMALINK"  # e.g., "preppro"
```

### 2. License Controller
**File:** `src/controllers/license_controller.py` (Line 309)
```python
url = "https://YOURNAME.gumroad.com/l/preppro"
```

### 3. Update Manager
**File:** `src/update_manager.py` (Line 13)
```python
GITHUB_REPO = "yourusername/PrepPro"  # e.g., "sghosh/PrepPro"
```

### 4. Setup.py - Bundle ID
**File:** `setup.py` (Line 25)
```python
'CFBundleIdentifier': 'com.yourname.preppro',
```

### 5. Setup.py - Copyright
**File:** `setup.py` (Line 27)
```python
'NSHumanReadableCopyright': '© 2026 Your Name. All rights reserved.',
```

### 6. Build Script - Bundle ID
**File:** `build.sh` (Line 12)
```bash
BUNDLE_ID="com.yourname.preppro"
```

### 7. Build Script - Developer ID (Optional)
**File:** `build.sh` (Line 13)
```bash
DEVELOPER_ID="Developer ID Application: Your Name (TEAM_ID)"  # Only if code signing
```

---

## 🔨 Building the App

### Prerequisites
```bash
# Install build tools
pip3 install py2app

# Create app icon (if needed)
iconutil -c icns app_icon.iconset
```

### Build Process
```bash
# Make build script executable
chmod +x build.sh

# Build the app
./build.sh
```

**Output:**
- `dist/PrepPro.app` - Application bundle
- `PrepPro-1.0.0.dmg` - Installer DMG (ready to distribute)

### Test Build
```bash
# Test the app
open dist/PrepPro.app

# Test the DMG installer
open PrepPro-1.0.0.dmg
```

---

## 🛍️ Gumroad Setup

### Step 1: Create Gumroad Account
1. Go to [gumroad.com](https://gumroad.com)
2. Sign up for free
3. Complete your profile

### Step 2: Connect Payment Method
1. Settings → Payments
2. Connect **Stripe** (default) or **PayPal**
3. Add bank account for payouts

### Step 3: Create Product
1. Click "New Product"
2. Fill in:
   - **Name**: PrepPro
   - **Price**: $39 USD
   - **Type**: Digital Product
3. Upload your DMG file
4. **Enable License Keys**:
   - Product Settings → License Keys → ON
   - Format: "Short"
5. **Get Permalink**:
   - From URL: `gumroad.com/l/PERMALINK`
   - Update `src/license_manager.py` with this value

### Step 4: Product Description
Use this template:

```markdown
# PrepPro - Screen-Share Invisible Notes

Screen-share invisible notes for interviews and presentations.

## Features
✅ 100% invisible on Zoom, Teams, Google Meet, Discord
✅ Teleprompter mode with timer
✅ Save unlimited content
✅ Lifetime license - no subscription

## What You Get
• Instant download (DMG file)
• License key for activation
• Lifetime updates
• Email support

Price: $39 (one-time payment)
```

---

## 🐙 GitHub Releases Setup

### Step 1: Create Repository
```bash
cd /Users/sghosh/Teleporter
git init
git add .
git commit -m "Initial commit"

# Create repo on GitHub, then:
git remote add origin https://github.com/yourusername/PrepPro.git
git branch -M main
git push -u origin main
```

### Step 2: Update Code
Edit `src/update_manager.py`:
```python
GITHUB_REPO = "yourusername/PrepPro"
CURRENT_VERSION = "1.0.0"
```

### Step 3: Create First Release
```bash
# Tag the version
git tag -a v1.0.0 -m "Release v1.0.0"
git push origin v1.0.0
```

On GitHub:
1. Go to Releases → Create new release
2. Choose tag: v1.0.0
3. Title: "PrepPro v1.0.0"
4. Upload `PrepPro-1.0.0.dmg`
5. Add release notes
6. Publish

---

## 🧪 Testing

### Test License Integration
```bash
# Run test script
python3 test_integration.py
```

### Test License Activation
1. Create test Gumroad purchase ($0 price or 100% discount)
2. Get license key from email
3. Open PrepPro
4. License window appears automatically
5. Enter license key
6. Should show "License activated successfully!"

### Reset for Testing
```bash
# Clear all app data
defaults delete com.preppro.app
```

### Test Auto-Updates
1. Build version 1.0.0
2. Create GitHub release v1.0.1
3. Click 🛡️ → "Check for Updates..."
4. Should show update dialog

---

## 📦 Publishing Updates

### Step 1: Increment Version
Update these 3 files:

**`setup.py`** (Lines 34-35):
```python
'CFBundleVersion': '1.0.1',
'CFBundleShortVersionString': '1.0.1',
```

**`src/update_manager.py`** (Line 18):
```python
CURRENT_VERSION = "1.0.1"
```

**`build.sh`** (Line 7):
```bash
VERSION="1.0.1"
```

### Step 2: Build New Version
```bash
./build.sh
```

### Step 3: Create GitHub Release
```bash
git tag -a v1.0.1 -m "Release v1.0.1"
git push origin v1.0.1
```

Upload DMG to GitHub Releases with notes:
```markdown
## What's New
- Fixed bug in teleprompter mode
- Improved license validation
- Updated UI colors

## Installation
Download PrepPro-1.0.1.dmg below.
Existing users: App will auto-update within 24 hours.
```

### Step 4: Update Gumroad
1. Upload new DMG to Gumroad product
2. Update version in description

---

## ✅ Launch Checklist

### Phase 1: Initial Setup
- [ ] Create Gumroad account
- [ ] Connect payment method (Stripe/PayPal)
- [ ] Add payout method
- [ ] Verify account

### Phase 2: Create Product
- [ ] Create Gumroad product "PrepPro"
- [ ] Set price: $39
- [ ] Enable license keys
- [ ] Get product permalink
- [ ] Update `src/license_manager.py` with permalink
- [ ] Update `src/controllers/license_controller.py` with URL

### Phase 3: GitHub Setup
- [ ] Create GitHub repo
- [ ] Make repo public
- [ ] Update `src/update_manager.py` with repo name

### Phase 4: Build & Test
- [ ] Update bundle ID in `setup.py`
- [ ] Update copyright in `setup.py`
- [ ] Create app icon: `app_icon.icns`
- [ ] Run: `./build.sh`
- [ ] Test `dist/PrepPro.app`
- [ ] Test license activation
- [ ] Verify DMG created

### Phase 5: Upload
- [ ] Upload DMG to Gumroad
- [ ] Create GitHub release v1.0.0
- [ ] Upload DMG to GitHub release
- [ ] Test download from both sources

### Phase 6: Marketing
- [ ] Create landing page (or use Gumroad page)
- [ ] Record demo video
- [ ] Take screenshots
- [ ] Write product description
- [ ] Prepare social media posts

### Phase 7: Launch
- [ ] Submit to Product Hunt
- [ ] Post on Twitter/X
- [ ] Post on Reddit (r/macapps, r/productivity)
- [ ] Share on LinkedIn
- [ ] Email personal network

---

## 🏗️ Project Structure

```
PrepPro/
├── src/
│   ├── controllers/
│   │   ├── main_window_controller.py    # Main window & menu bar
│   │   ├── content_list_controller.py   # Content management UI
│   │   ├── settings_controller.py       # Settings panel
│   │   └── license_controller.py        # License activation UI
│   ├── views/
│   │   └── resize_handle.py             # Resize widget
│   ├── constants.py                     # Configuration
│   ├── content_manager.py               # SQLite database manager
│   ├── license_manager.py               # Gumroad API integration
│   ├── update_manager.py                # Auto-update (GitHub)
│   └── app.py                           # Application entry
│
├── teleporter.py                        # Main entry point
├── setup.py                             # py2app build config
├── build.sh                             # Build script
├── test_integration.py                  # Test script
├── requirements.txt                     # Dependencies
└── app_icon.icns                        # App icon
```

### Key Components

**License System:**
- `license_manager.py` - Validates with Gumroad API
- `license_controller.py` - UI for activation
- No trial period - requires immediate activation

**Auto-Update:**
- `update_manager.py` - Checks GitHub Releases
- Runs once per day in background
- Manual check available in menu

**Content Management:**
- `content_manager.py` - SQLite database
- Saves to `~/Library/Application Support/PrepPro/PrepPro_Content.db`
- Unlimited content storage

---

## 🆘 Troubleshooting

### License Issues

**"License key not found"**
- Verify `PRODUCT_PERMALINK` matches Gumroad exactly
- Check internet connection
- View logs: `log stream --predicate 'process == "Python"'`

**License validation fails**
- Check Gumroad product is published
- Verify API is accessible
- Test with a real purchase (use 100% discount code)

### Build Issues

**Build fails**
```bash
# Install/update dependencies
pip3 install --upgrade py2app pyobjc
pip3 install -r requirements.txt

# Clear build cache
rm -rf build dist

# Try again
./build.sh
```

**Missing icon**
```bash
# Create icon from iconset
iconutil -c icns app_icon.iconset
```

### Update Issues

**Auto-update not working**
- Verify GitHub repo is public
- Check release has DMG file attached
- Verify tag format: `v1.0.0` (with 'v' prefix)
- Check `GITHUB_REPO` variable is correct

### App Issues

**License window doesn't appear**
```bash
# Reset app data
defaults delete com.preppro.app

# Relaunch
open dist/PrepPro.app
```

**Window not invisible**
- Check 🛡️ icon in menu bar (not ◐)
- Restart the app
- Test with QuickTime screen recording

---

## 💰 Pricing Recommendations

| Strategy | Price | Use Case |
|----------|-------|----------|
| **Standard** | $39 | Best for most markets |
| **Launch Special** | $29 | First 100 customers |
| **Premium** | $49 | With priority support |
| **Lifetime Deal** | $79 | One-time special offer |

### Discount Codes (Create in Gumroad)
- **LAUNCH20** - 20% off for early adopters
- **REVIEW100** - 100% off for reviewers/influencers
- **STUDENT50** - 50% off for students

---

## 📊 Sales Flow

1. Customer visits your site/Gumroad page
2. Clicks "Buy Now" → Pays $39
3. Gumroad sends email with:
   - License key
   - Download link (DMG)
4. Customer downloads and installs
5. Opens app → License window appears
6. Enters license key
7. App validates with Gumroad API
8. License stored locally
9. Works forever (lifetime access)

**Revenue per sale:** $35.10 (after 10% Gumroad fee)

---

## 🎯 Marketing Tips

### Launch Channels
- **Product Hunt** (best day: Tuesday-Thursday)
- **Reddit**: r/macapps, r/productivity, r/interviews
- **Twitter/X** with demo video
- **LinkedIn** for professional audience
- **Indie Hackers** community

### Demo Video Script (60 seconds)
1. **Problem** (0-15s): Nervously glancing at notes during Zoom call
2. **Solution** (15-30s): PrepPro window invisible on screen share
3. **Proof** (30-45s): Side-by-side: you vs. what viewers see
4. **Features** (45-55s): Teleprompter, timer, content library
5. **CTA** (55-60s): "Get PrepPro for $39 - Lifetime access"

### Success Metrics
- Refund rate: Aim <5%
- Support tickets: Aim <1 per 10 sales
- Conversion rate: Track landing page → purchase

---

## 🧪 Testing Commands

```bash
# Test license integration
python3 test_integration.py

# Reset license (for testing)
defaults delete com.preppro.app

# View app logs
log stream --predicate 'process == "Python"' --level debug

# Build in alias mode (faster, for testing)
python3 setup.py py2app -A

# Clean build cache
rm -rf build dist
```

---

## 📝 What's Implemented

### Gumroad License Management
✅ License key validation via Gumroad API  
✅ Local license storage (persists across restarts)  
✅ Hardware ID generation for device tracking  
✅ Offline license checking (after first validation)  
✅ License required on first launch (no trial)  

### License UI
✅ Beautiful license activation window  
✅ License key input field  
✅ Purchase button (opens Gumroad)  
✅ License validation with loading states  
✅ Success/error messaging  
✅ Activated license info display  

### Auto-Update System
✅ Checks GitHub Releases for new versions  
✅ Automatic version comparison  
✅ Update notification dialog  
✅ "Skip this version" functionality  
✅ Manual update check from menu  
✅ Background update checking (once per day)  

### Main App Integration
✅ License menu item  
✅ Check for Updates menu item  
✅ License required prompt on startup  
✅ Background update checker  
✅ Integration with existing menu system  

---

## 🚀 Quick Commands Reference

```bash
# Development
python3 teleporter.py              # Run from source

# Building
./build.sh                         # Build app + DMG
open dist/PrepPro.app             # Test built app

# Testing
python3 test_integration.py        # Test integrations
defaults delete com.preppro.app    # Reset app data

# Git/Releases
git tag -a v1.0.0 -m "Release"    # Tag version
git push origin v1.0.0             # Push tag

# Logs
log stream --predicate 'process == "Python"'  # View logs
```

---

## 📧 Support & Contact

**For buyers:**
- Set up: support@preppro.com
- Response time: <24 hours
- Create FAQ page on website

**For development issues:**
- Check logs in Console.app
- Filter: "PrepPro"
- Enable debug mode in code

---

## 📄 License

Proprietary - Commercial distribution ready.

---

## 🎉 You're Ready!

**Next steps:**
1. ✅ Update all 7 configuration values (see above)
2. ✅ Build the app: `./build.sh`
3. ✅ Set up Gumroad product
4. ✅ Create GitHub release
5. ✅ Test end-to-end purchase flow
6. ✅ Launch! 🚀

**Revenue potential:**
- 10 sales/month = $351
- 50 sales/month = $1,755
- 100 sales/month = $3,510

Built for commercial success. Start selling today! 💰
