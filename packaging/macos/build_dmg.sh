#!/usr/bin/env bash
set -euo pipefail

APP_NAME="育材堂电镜助手"
EXPECTED_ARCH="arm64"
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
APP_PATH="$ROOT_DIR/dist/$APP_NAME.app"
MAIN_EXECUTABLE="$APP_PATH/Contents/MacOS/$APP_NAME"
RELEASE_DIR="$ROOT_DIR/release"
STAGING_DIR="$ROOT_DIR/build/macos/dmg-root"
ZIP_PATH="$RELEASE_DIR/$APP_NAME-apple-silicon.zip"
DMG_PATH="$RELEASE_DIR/$APP_NAME-apple-silicon.dmg"

fail() {
    echo "error: $*" >&2
    exit 1
}

[[ -d "$APP_PATH" ]] || fail "application bundle not found: $APP_PATH"
[[ -x "$MAIN_EXECUTABLE" ]] || fail "main executable not found: $MAIN_EXECUTABLE"

main_archs="$(lipo -archs "$MAIN_EXECUTABLE")"
[[ "$main_archs" == "$EXPECTED_ARCH" ]] || \
    fail "main executable architecture is '$main_archs', expected '$EXPECTED_ARCH'"

while IFS= read -r -d '' binary; do
    file "$binary" | grep -q "Mach-O" || continue
    binary_archs="$(lipo -archs "$binary")"
    case " $binary_archs " in
        *" $EXPECTED_ARCH "*) ;;
        *) fail "native dependency lacks arm64 slice: $binary ($binary_archs)" ;;
    esac
done < <(find "$APP_PATH" -type f \( -name '*.dylib' -o -name '*.so' \) -print0)

rm -rf "$RELEASE_DIR" "$STAGING_DIR"
mkdir -p "$RELEASE_DIR" "$STAGING_DIR"

ditto -c -k --sequesterRsrc --keepParent "$APP_PATH" "$ZIP_PATH"
ditto "$APP_PATH" "$STAGING_DIR/$APP_NAME.app"
ln -s /Applications "$STAGING_DIR/Applications"

hdiutil create \
    -volname "$APP_NAME" \
    -srcfolder "$STAGING_DIR" \
    -ov \
    -format UDZO \
    "$DMG_PATH"

MOUNT_DIR="$(mktemp -d)"
ATTACHED=0
cleanup() {
    if [[ "$ATTACHED" -eq 1 ]]; then
        hdiutil detach "$MOUNT_DIR" -quiet || true
    fi
    rm -rf "$MOUNT_DIR"
}
trap cleanup EXIT

hdiutil attach -nobrowse -readonly -mountpoint "$MOUNT_DIR" "$DMG_PATH" >/dev/null
ATTACHED=1
[[ -d "$MOUNT_DIR/$APP_NAME.app" ]] || fail "mounted DMG does not contain the app"
hdiutil detach "$MOUNT_DIR" -quiet
ATTACHED=0

(
    cd "$RELEASE_DIR"
    shasum -a 256 "$(basename "$ZIP_PATH")" > "$(basename "$ZIP_PATH").sha256"
    shasum -a 256 "$(basename "$DMG_PATH")" > "$(basename "$DMG_PATH").sha256"
)

echo "Created and verified:"
printf '  %s\n' "$ZIP_PATH" "$DMG_PATH"
