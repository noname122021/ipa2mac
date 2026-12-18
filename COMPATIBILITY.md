# Compatibility

Verified app configurations (22 bundle recipes and one automatically detected profile).

| App / Game | Bundle ID | Version | Engine | Rendering | Window | Shims | Recipe |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Zenless Zone Zero** | `com.HoYoverse.Nap` | 3.3.1 | unity | metal | 1280x800 | `core_keychain, mod_window, mod_window_close, mod_input_context, keyboard_touch, portable_home` | [com.HoYoverse.Nap.ini](recipes/com.HoYoverse.Nap.ini) |
| **CarX Street** | `com.carxtech.sr` | 1.24.0 | unity_il2cpp | metal | 1280x720 | `device_spoof, bundle_copy, statfs_spoof, odr_bypass, odr_external, dyld_fishhook_suppress, core_keychain, mod_window, mod_window_close, mod_input_context` | [com.carxtech.sr.ini](recipes/com.carxtech.sr.ini) |
| **Infinity Blade II** | `com.chairentertainment.IB2` | 1.3.5 | unreal_engine_3_mobile | gles_20 | 4:3 | `device_spoof, binary_patch, fake_mpmovieplayer, ascii_path_redirect, memory_fault_recovery, core_keychain, mod_window, mod_window_close, mod_input_context, keyboard_touch` | [com.chairentertainment.IB2.ini](recipes/com.chairentertainment.IB2.ini) |
| **Infinity Blade II (Legacy Catalog ID)** | `com.chaoringames.InfinityBlade2` | 1.3.5 | unreal_engine_3_mobile | - | Free | `` | [com.chaoringames.InfinityBlade2.ini](recipes/com.chaoringames.InfinityBlade2.ini) |
| **Real Racing 3** | `com.ea.realracing3.inc` | 14.0.1 | mint3 | metal | 16:9 | `device_spoof, mod_window, mod_window_close, mod_input_context, core_keychain, statfs_spoof, game_center_auto_auth, marketplace_kit_stub, virtual_gamepad, portable_home, strip_dylibs` | [com.ea.realracing3.inc.ini](recipes/com.ea.realracing3.inc.ini) |
| **EcoFlow** | `com.ef.EcoFlow` | 6.11.0 | native_swift_objc | uikit_metal | 390x844 | `core_keychain, mod_window, mod_window_close, mod_input_context` | [com.ef.EcoFlow.ini](recipes/com.ef.EcoFlow.ini) |
| **BADLAND (Legacy ID)** | `com.frogmind.badland` | 3.4.3 | frogmind_cocos2d | gles_metal | Free | `` | [com.frogmind.badland.ini](recipes/com.frogmind.badland.ini) |
| **BADLAND** | `com.frogmindgames.dodge` | 3.4.3 | frogmind_cocos2d | gles_metal | 960x540 | `device_spoof, dyld_fishhook_suppress, audio_session_fix, core_keychain, mod_window, mod_window_close, mod_input_context, memory_fault_recovery, assert_suppress, ubiquitous_store, everyplay_stub` | [com.frogmindgames.dodge.ini](recipes/com.frogmindgames.dodge.ini) |
| **GoodReader 4 (Legacy ID)** | `com.goodiware.goodreader4` | 5.6 | native_objc_cpp | - | Free | `` | [com.goodiware.goodreader4.ini](recipes/com.goodiware.goodreader4.ini) |
| **GoodReader Pro** | `com.goodiware.grpro` | 5.6.1119 | native_objc_cpp | uikit_pdfkit | 800x1000 | `core_keychain, mod_window, mod_window_close, mod_input_context` | [com.goodiware.grpro.ini](recipes/com.goodiware.grpro.ini) |
| **JAVser** | `com.guro.javser` | 1.0.0 | compose_multiplatform_kotlin_native | skiko_metal | 900x700 | `core_keychain, mod_window, mod_window_close, mod_input_context, background_tasks_redirect` | [com.guro.javser.ini](recipes/com.guro.javser.ini) |
| **Genshin Impact Cloud** | `com.hoyoverse.cloudgames.GenshinImpact` | 7.2.0 | hoyoverse_cloud | metal | 1280x720 | `device_spoof, genshin_cloud_fix, assert_suppress, core_keychain, mod_window, mod_window_close, mod_input_context, keyboard_touch` | [com.hoyoverse.cloudgames.GenshinImpact.ini](recipes/com.hoyoverse.cloudgames.GenshinImpact.ini) |
| **Genshin Impact** | `com.miHoYo.GenshinImpact` | 7.2.0 | unity | metal | 1280x720 | `core_keychain, mod_window, mod_window_close, mod_input_context, keyboard_touch, portable_home` | [com.miHoYo.GenshinImpact.ini](recipes/com.miHoYo.GenshinImpact.ini) |
| **Minecraft Bedrock Edition** | Detected from app contents | 26.70 | renderdragon | metal | Free | `core_keychain, mod_window, mod_window_close, mod_viewport, quiet_key_repeat, mouse_scroll_axis, strip_dylibs` | [bedrock.ini](recipes/profiles/bedrock.ini) |
| **PCalc** | `com.pcalc.mobile` | 3.7.5 | native_cocoatouch_c | uikit_coregraphics | Free | `core_keychain, mod_window, mod_window_close, mod_input_context` | [com.pcalc.mobile.ini](recipes/com.pcalc.mobile.ini) |
| **LIMBO** | `com.playdeadgames.limbo.ios` | 1.1.28 | playdead_cpp | custom_metal | 1152x648 | `device_spoof, game_center_auto_auth, core_keychain, mod_window, mod_window_close, mod_input_context, assert_suppress, dyld_fishhook_suppress, binary_patch` | [com.playdeadgames.limbo.ios.ini](recipes/com.playdeadgames.limbo.ios.ini) |
| **Red Dead Redemption** | `com.rockstargames.rdr` | 1.50.60293175 | rage | metal | 1280x720 | `device_spoof, binary_patch, core_keychain, mod_window, mod_window_close, mod_input_context, portable_home, odr_bypass, metal_lang_downgrade, odr_external, virtual_gamepad` | [com.rockstargames.rdr.ini](recipes/com.rockstargames.rdr.ini) |
| **DEVICE 6** | `com.simogo.devicesix` | 1.4 | native_objc | uikit_gles | 768x1024 | `core_keychain, mod_window, mod_window_close, mod_input_context, device_rotation_menu` | [com.simogo.devicesix.ini](recipes/com.simogo.devicesix.ini) |
| **Alto's Adventure** | `com.snowman.alto` | 1.6.2 | unity_5 | metal | 960x540 | `ubiquitous_store, core_keychain, mod_window, mod_window_close, mod_input_context, assert_suppress` | [com.snowman.alto.ini](recipes/com.snowman.alto.ini) |
| **PCalc (Classic Bundle ID)** | `com.tlao.pcalc` | 3.7.5 | native_cocoatouch_c | - | Free | `` | [com.tlao.pcalc.ini](recipes/com.tlao.pcalc.ini) |
| **Monument Valley** | `com.ustwo.monumentvalley` | 2.10.2 | unity_il2cpp | metal | Free | `ubiquitous_store, assert_suppress, core_keychain, mod_window, mod_window_close, mod_input_context` | [com.ustwo.monumentvalley.ini](recipes/com.ustwo.monumentvalley.ini) |
| **Cut the Rope** | `com.zeptolab.cuttherope` | 2.7.1 | zeptolab_cpp | gles_20 | 360x540 | `touch_remapping, core_keychain, mod_window, mod_window_close, mod_input_context, assert_suppress` | [com.zeptolab.cuttherope.ini](recipes/com.zeptolab.cuttherope.ini) |
| **VLC for Mobile** | `org.videolan.vlc-ios` | 3.0.2 | native_swift_libvlc | uikit_metal_opengl | 960x600 | `core_keychain, mod_window, mod_window_close, mod_input_context` | [org.videolan.vlc-ios.ini](recipes/org.videolan.vlc-ios.ini) |

## Minecraft Bedrock Edition — local single-player

Tested a modified build of Minecraft Bedrock Edition 26.70 on macOS 27.2.1
(26B131), ARM64 Catalyst, Metal, SIP enabled. The [profile](recipes/profiles/bedrock.ini)
uses internal features. The version here records the test build only.
See [shared settings](README.md#automatic-compatibility-profiles).

- Verified native WASD movement, mouse look, mining, audio and Survival world save/reload. Holding W sounded one alert per press. No virtual controller was added.
- Verified Settings scrolling with a Xiaoxin M1 5.0 wheel and built-in trackpad.
- Resized to 680×882, 840×840 and 1480×672 points with black fallback. The Social button stayed visible after resizing and full-screen transitions. A 1407×734 window had a 1407×706 Metal view below the title bar.
- With graphics mode 1 and a custom menu pack, tested automatic viewport refresh after cold launch, rapid resizing and full-screen transitions. Verified 990×592, 720×878, 800×800 and 2056×1290 points at 2× in the main menu. During live resizing the previous frame may remain until layout settles. In-world resizing with this revision remains unverified.
- Use **Save & Quit** first. Closing a titled window, ⌘W and ⌘Q exit immediately to avoid a teardown hang and can discard unsaved progress. Relaunch and minimize worked.
- Microsoft sign-in succeeded in an isolated test after removing a conflicting third-party loader and using session EC keys. Restarting may require sign-in again.

Hotbar scrolling, physical controller switching, Realms, multiplayer and other builds remain unverified.
