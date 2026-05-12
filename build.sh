#!/bin/bash
# build.sh - Complete build and package script for CodePro

set -e  # Exit on error

echo "======================================"
echo "Building CodePro for Distribution"
echo "======================================"

# Configuration
APP_NAME="CodePro"
VERSION="1.0.0"
BUNDLE_ID="com.qaworld.codepro"

# Optional: Code signing (requires Apple Developer account)
# DEVELOPER_ID="Developer ID Application: Your Name (TEAM_ID)"

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Clean previous builds
echo -e "${YELLOW}→ Cleaning previous builds...${NC}"
rm -rf build dist

# Create app icon from iconset (if not already exists)
if [ -d "app_icon.iconset" ] && [ ! -f "app_icon.icns" ]; then
    echo -e "${YELLOW}→ Creating app icon...${NC}"
    iconutil -c icns app_icon.iconset
    echo -e "${GREEN}✓ App icon created${NC}"
fi

# Install/update dependencies
echo -e "${YELLOW}→ Installing dependencies...${NC}"
pip3 install -r requirements.txt
pip3 install py2app

# Build app bundle
echo -e "${YELLOW}→ Building app bundle with py2app...${NC}"
python3 setup.py py2app

# Check if build succeeded
if [ ! -d "dist/${APP_NAME}.app" ]; then
    echo "Error: Build failed - app bundle not found"
    exit 1
fi

echo -e "${GREEN}✓ App bundle created: dist/${APP_NAME}.app${NC}"

# Optional: Sign the app (requires Apple Developer account)
if [ ! -z "${DEVELOPER_ID}" ]; then
    echo -e "${YELLOW}→ Code signing app...${NC}"
    
    # Sign all frameworks and libraries first
    find "dist/${APP_NAME}.app/Contents/Frameworks" -type f \( -name "*.dylib" -o -name "*.so" \) | while read lib; do
        codesign --force --sign "$DEVELOPER_ID" "$lib" 2>/dev/null || true
    done
    
    # Sign the main app bundle
    codesign --deep --force --verify --verbose \
        --sign "$DEVELOPER_ID" \
        --options runtime \
        "dist/${APP_NAME}.app"
    
    # Verify signature
    codesign --verify --deep --strict --verbose=2 "dist/${APP_NAME}.app"
    echo -e "${GREEN}✓ App signed successfully${NC}"
else
    echo -e "${YELLOW}⚠ Skipping code signing (set DEVELOPER_ID to enable)${NC}"
fi

# Create DMG installer
echo -e "${YELLOW}→ Creating DMG installer...${NC}"

DMG_NAME="${APP_NAME}-${VERSION}.dmg"
DMG_TEMP="temp_dmg"

# Create temporary DMG directory
mkdir -p "$DMG_TEMP"
cp -R "dist/${APP_NAME}.app" "$DMG_TEMP/"

# Create symbolic link to Applications folder
ln -s /Applications "$DMG_TEMP/Applications"

# Add README
cat > "$DMG_TEMP/README.txt" << EOF
CodePro v${VERSION}
====================

Installation:
1. Drag CodePro.app to Applications folder
2. Open CodePro from Applications
3. Click the shield icon 🛡️ in menu bar
4. Enter your license key from Gumroad

Features:
• Screen-share invisible notes
• Teleprompter mode with timer
• Save unlimited content
• Customizable appearance

Support: support@codepro.com
Website: https://yoursite.com

Thank you for using CodePro!
EOF

# Create DMG
hdiutil create -volname "$APP_NAME" \
    -srcfolder "$DMG_TEMP" \
    -ov -format UDZO \
    "$DMG_NAME"

# Clean up temp directory
rm -rf "$DMG_TEMP"

echo -e "${GREEN}✓ DMG created: $DMG_NAME${NC}"

# Optional: Sign DMG
if [ ! -z "${DEVELOPER_ID}" ]; then
    echo -e "${YELLOW}→ Signing DMG...${NC}"
    codesign --sign "$DEVELOPER_ID" "$DMG_NAME"
    echo -e "${GREEN}✓ DMG signed${NC}"
fi

# Calculate file size
DMG_SIZE=$(du -h "$DMG_NAME" | cut -f1)

echo ""
echo "======================================"
echo -e "${GREEN}Build Complete!${NC}"
echo "======================================"
echo "App Bundle: dist/${APP_NAME}.app"
echo "Installer:  $DMG_NAME ($DMG_SIZE)"
echo ""
echo "Next steps:"
echo "1. Test the app: open dist/${APP_NAME}.app"
echo "2. Test the DMG: open $DMG_NAME"
echo "3. Create GitHub release with tag v${VERSION}"
echo "4. Upload DMG to GitHub release"
echo "5. Update Gumroad with download link"
echo ""
echo "For GitHub Release:"
echo "  git tag -a v${VERSION} -m 'Release v${VERSION}'"
echo "  git push origin v${VERSION}"
echo "  Then upload ${DMG_NAME} to GitHub Releases"
echo ""
