[app]
title = Шахматный тренер

package.name = chesstrainer
package.domain = org.example.chesstrainer

source.dir = .
source.include_exts = py,png,jpg,kv,atlas

version = 1.0

# Все зависимости в одном файле requirements
requirements = python3,kivy==2.3.0,chess

orientation = portrait
fullscreen = 0

android.minapi = 21
android.archs = arm64-v8a

presplash.color = #22262B

[buildozer]
log_level = 2
warn_on_root = 1
