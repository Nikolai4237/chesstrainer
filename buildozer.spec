[app]
title = Шахматный тренер
package.name = ChessTrainer
package.domain = org.chesstrainer
source.dir = .
source.include_exts = py,png,jpg,kv,txt
version = 1.0
requirements = python3,kivy==2.3.0,chess
orientation = portrait
fullscreen = 0
android.api = 34
android.minapi = 24
android.ndk = 26b
android.archs = arm64-v8a
android.accept_sdk_license = True
android.skip_update = True
[buildozer]
log_level = 2
warn_on_root = 1
