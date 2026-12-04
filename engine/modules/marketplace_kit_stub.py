import os
import plistlib
import subprocess
import tempfile

PLIST_XML = """<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>CFBundleExecutable</key>
    <string>MarketplaceKit</string>
    <key>CFBundleIdentifier</key>
    <string>com.apple.MarketplaceKit</string>
    <key>CFBundlePackageType</key>
    <string>FMWK</string>
    <key>CFBundleShortVersionString</key>
    <string>1.0</string>
    <key>CFBundleVersion</key>
    <string>1</string>
</dict>
</plist>
"""

# Matches iOS 17.5+ MarketplaceKit.swiftinterface; `throws` ensures swifttailcc zeros x20 (swifterror) on macOS 15+.
SWIFT_SRC = """public enum AppDistributor: Hashable, Sendable {
    case appStore
    case testFlight
    case marketplace(String)
    case web
    case other

    public static var current: AppDistributor {
        get async throws {
            return .appStore
        }
    }
}
"""

SYS_PATH = "/System/Library/Frameworks/MarketplaceKit.framework/MarketplaceKit"
EMBED_PATH = "@rpath/MarketplaceKit.framework/MarketplaceKit"


def _bundle_executable(bundle_dir):
    plist_path = os.path.join(bundle_dir, "Info.plist")
    if os.path.isfile(plist_path):
        try:
            with open(plist_path, "rb") as f:
                exe = plistlib.load(f).get("CFBundleExecutable")
            if exe:
                return os.path.join(bundle_dir, exe)
        except Exception:
            pass
    return os.path.join(bundle_dir, os.path.splitext(os.path.basename(bundle_dir))[0])


def _compile_stub(out_path):
    sdk = subprocess.check_output(
        ["xcrun", "--sdk", "macosx", "--show-sdk-path"],
        text=True,
    ).strip()
    with tempfile.NamedTemporaryFile("w", suffix=".swift", delete=False) as f:
        f.write(SWIFT_SRC)
        src_path = f.name
    try:
        res = subprocess.run([
            "xcrun", "--sdk", "macosx", "swiftc",
            "-O", "-parse-as-library", "-enable-library-evolution",
            "-emit-library", "-module-name", "MarketplaceKit",
            "-target", "arm64-apple-ios15.0-macabi", "-sdk", sdk,
            "-Xlinker", "-install_name", "-Xlinker", EMBED_PATH,
            "-o", out_path, src_path,
        ], capture_output=True, text=True, timeout=60)
        if res.returncode != 0:
            raise RuntimeError(f"swiftc failed building MarketplaceKit stub:\n{res.stderr.strip()}")
    finally:
        if os.path.exists(src_path):
            os.unlink(src_path)


def apply(app_bundle, params):
    """Builds and embeds MarketplaceKit.framework from SWIFT_SRC, then redirects load commands."""
    fw_dir = os.path.join(app_bundle, "Frameworks", "MarketplaceKit.framework")
    os.makedirs(fw_dir, exist_ok=True)

    bin_path = os.path.join(fw_dir, "MarketplaceKit")
    _compile_stub(bin_path)
    os.chmod(bin_path, 0o755)

    with open(os.path.join(fw_dir, "Info.plist"), "w", encoding="utf-8") as f:
        f.write(PLIST_XML)

    targets = [_bundle_executable(app_bundle)]
    fws_dir = os.path.join(app_bundle, "Frameworks")
    if os.path.isdir(fws_dir):
        for name in os.listdir(fws_dir):
            full = os.path.join(fws_dir, name)
            if name.endswith(".framework") and name != "MarketplaceKit.framework":
                targets.append(_bundle_executable(full))
            elif name.endswith(".dylib"):
                targets.append(full)

    for t in targets:
        if os.path.isfile(t):
            subprocess.run(["install_name_tool", "-change", SYS_PATH, EMBED_PATH, t], capture_output=True)
