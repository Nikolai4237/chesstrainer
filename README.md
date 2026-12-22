# Шахматный тренер (Kivy + python-chess)

Простое шахматное приложение для Android с подсказками и «советником».

## Возможности

- Тап по своей фигуре — подсветка всех её ходов: зелёный — обычный ход, красный — взятие.
- Советник после каждого хода пишет: возможные взятия, ваши фигуры под боем,
  вилки (в том числе с шахом), бесплатные (незащищённые) цели, советы по дебюту.
- Кнопка «Подсказка» — лучший ход по перебору на 2 хода вперёд.
- Игра против простого компьютера, отмена хода, новая партия белыми или чёрными.

## Структура репозитория

```
main.py          — всё приложение
buildozer.spec   — конфигурация сборки APK
README.md        — этот файл
```

## Проверка на компьютере (перед сборкой, 1 минута)

```
pip install kivy chess
python main.py
```

## Сборка APK

Нужен Linux, macOS или WSL2 на Windows (на чистой Windows buildozer не работает).

1. Установить зависимости (Ubuntu/Debian):

```
sudo apt update
sudo apt install -y git zip unzip openjdk-17-jdk python3-pip autoconf libtool pkg-config zlib1g-dev libncurses5-dev libncursesw5-dev libtinfo-dev cmake libffi-dev libssl-dev
pip install buildozer cython
```

2. Собрать:

```
buildozer -v android debug
```

Первый запуск скачает Android SDK/NDK и будет собирать 30–60 минут.
Следующие сборки — за пару минут.

3. Готовый файл появится в `bin/chesstrainer-<версия>-arm64-v8a-debug.apk`.
   Установить на телефон: скопировать файл и открыть его (разрешить установку
   из неизвестных источников) или через `adb install bin/chesstrainer-*.apk`.

## Если что-то пошло не так

- `Missing Cython` — выполните `pip install cython`.
- Ошибки про Java — убедитесь, что стоит `openjdk-17-jdk`.
- Фигуры-квадратики на телефоне — в `main.py` поставьте `USE_GLYPHS = False`.
- Хотите усилить компьютер — в `best_move(self.board, 2)` увеличьте `2` на `3`
  (компьютер будет думать дольше, но играть сильнее).
