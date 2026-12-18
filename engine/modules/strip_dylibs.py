import os
import plistlib
import subprocess
import logging

def apply(app_bundle, params):
    """Strip unwanted third-party injected dylibs from Mach-O load commands and bundle."""
    raw = params.get("remove", "")
    targets = [x.strip() for x in raw.replace(",", " ").split() if x.strip()]
    if not targets:
        return

    executable = os.path.splitext(os.path.basename(app_bundle))[0]
    plist = os.path.join(app_bundle, "Info.plist")
    if os.path.isfile(plist):
        with open(plist, "rb") as stream:
            executable = plistlib.load(stream).get("CFBundleExecutable") or executable
    main_bin = os.path.join(app_bundle, os.path.basename(executable))
    if not os.path.isfile(main_bin):
        return

    res = subprocess.run(["otool", "-L", main_bin], capture_output=True, text=True, check=True)
    for line in res.stdout.splitlines():
        dep = line.strip().split()[0] if line.strip() else ""
        dep_base = os.path.basename(dep)
        # A profile can require an exact load command and a file beside the executable.
        exact = dep in targets and dep == "@executable_path/" + dep_base
        if exact or any(not t.startswith("@executable_path/") and dep.endswith(t) for t in targets):
            logging.info("[*] Stripping injected dylib: %s", dep)
            subprocess.run(["install_name_tool", "-change", dep, "/usr/lib/libSystem.B.dylib", main_bin], capture_output=True, check=True)

            if exact:
                linked = os.path.join(app_bundle, dep_base)
                if os.path.isfile(linked):
                    os.remove(linked)

    targets = [t for t in targets if not t.startswith("@executable_path/")]
    if not targets:
        return
    for root, _, files in os.walk(app_bundle):
        for f in files:
            if f in targets:
                try:
                    os.remove(os.path.join(root, f))
                    logging.info("[*] Removed dylib file: %s", f)
                except OSError:
                    pass
