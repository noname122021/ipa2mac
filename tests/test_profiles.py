"""Exercise automatic selection without distributing an IPA."""
import plistlib
import sys
import zipfile
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "engine"))
import patch_app
from modules import strip_dylibs

DEVICES = b"\0_OBJC_CLASS_$_GCKeyboard\0_OBJC_CLASS_$_GCMouse\0"
CONTROLLER = b"\0minecraftpeViewControllerBase\0"


class Profiles(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.app = Path(temp.name) / "Different.app"
        self.app.mkdir()
        self.main = self.app / "Player"
        self.main.write_bytes(DEVICES)

    def select(self, recipe=None):
        return patch_app.select_recipe(recipe, ROOT / "recipes", self.app, self.main)

    def test_custom_profile_and_alias(self):
        profiles = self.app / "profiles"
        profiles.mkdir()
        custom = profiles / "editor.ini"
        custom.write_text("[match]\nstrings = EditorView\n[shims]\nmod_window = true\n")
        self.main.write_bytes(b"\0EditorView\0")
        (self.app / "alias.ini").write_text("[include]\npath = manual.ini\n")
        (self.app / "manual.ini").write_text("[shims]\nmod_window = false\n")
        for bundle, version in (("org.example.one", "1"), ("net.other.two", "8.2"), ("alias", "3")):
            explicit = patch_app.resolve_recipe(self.app, bundle, version)
            selected = patch_app.select_recipe(explicit, self.app, self.app, self.main)
            self.assertEqual(patch_app.load_recipe(selected)["mod_window"], "false" if explicit else "true")
        self.assertIsNotNone(explicit)

    @patch("patch_app.insert_dylib")
    @patch("patch_app.subprocess.run")
    def test_output_names(self, run, insert):
        run.return_value.stdout = "arm64"
        ipa = self.app.parent / "input.ipa"
        for display, name, expected in (("My Game", "Short", "My Game"),
                                        ("My Game", "Short", "My Game 2"),
                                        ("", "Short", "Short"),
                                        ("../escape", "", "Internal")):
            info = dict(CFBundleDisplayName=display, CFBundleName=name, CFBundleExecutable="Player")
            with zipfile.ZipFile(ipa, "w") as archive:
                archive.writestr("Payload/Internal.app/Info.plist", plistlib.dumps(info))
                archive.writestr("Payload/Internal.app/Player", DEVICES)
            output = Path(patch_app.patch_app(str(ipa)))
            self.assertEqual(output, ipa.parent / (expected + ".app"))
            result = plistlib.loads((output / "Info.plist").read_bytes())
            for key, value in info.items():
                self.assertEqual(result[key], value)

    def test_native_input_only(self):
        self.assertEqual(patch_app.load_recipe(self.select()), {"quiet_key_repeat": "true"})
        self.main.write_bytes(DEVICES[:-1] + b"Extra\0")
        self.assertIsNone(self.select())

    def test_resources_and_controller_required(self):
        self.main.write_bytes(CONTROLLER)
        self.assertIsNone(self.select())
        for kind in ("behavior", "resource"):
            manifest = self.app / f"data/{kind}_packs/vanilla/manifest.json"
            manifest.parent.mkdir(parents=True)
            manifest.touch()
        self.main.write_bytes(DEVICES)
        self.assertEqual(Path(self.select()).stem, "native-input")
        self.main.write_bytes(DEVICES + CONTROLLER)
        cfg = patch_app.load_recipe(self.select())
        self.assertNotIn("name", cfg)
        self.assertEqual(cfg["mod_viewport.controller"], "minecraftpeViewControllerBase")
        for key in ("core_keychain", "core_keychain.public_key_refs", "core_keychain.report_missing_delete",
                    "core_keychain.session_ec_keys", "quiet_key_repeat", "mouse_scroll_axis", "strip_dylibs",
                    "mod_window_close", "mod_window_close.immediate_exit", "mod_window", "mod_window.hook_screen",
                    "mod_viewport", "mod_viewport.sorted_edges", "mod_viewport.black_background"):
            self.assertTrue(patch_app.is_on(cfg.get(key)), key)
        for key in ("virtual_gamepad", "keyboard_touch", "mod_window.aspect", "mod_window.screen"):
            self.assertNotIn(key, cfg)

    def test_explicit_settings_win_over_detection(self):
        recipe = self.app / "custom.ini"
        recipe.write_text("[metadata]\nname = Demo\n[shims]\n")
        self.assertEqual(Path(self.select(recipe)).stem, "native-input")
        recipe.write_text("[shims]\nquiet_key_repeat = false\n")
        self.assertEqual(self.select(recipe), recipe)

    def test_only_remove_exact_linked_file(self):
        target = self.app / "optional.dylib"
        target.touch()
        nested = self.app / "Frameworks" / target.name
        nested.parent.mkdir()
        nested.touch()
        (self.app / "Different").touch()
        with patch("subprocess.run") as run:
            run.return_value.stdout = "\t@executable_path/otheroptional.dylib (version)\n"
            params = {"remove": "@executable_path/optional.dylib"}
            strip_dylibs.apply(self.app, params)
            self.assertTrue(target.exists())
            run.return_value.stdout = "\t@executable_path/optional.dylib (version)\n"
            strip_dylibs.apply(self.app, params)
            self.assertFalse(target.exists())
            self.assertTrue(nested.exists())


if __name__ == "__main__":
    unittest.main()
