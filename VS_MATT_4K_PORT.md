# VS Matt 4K — порт на vanilla Friday Night Funkin' v0.8.6 (v-slice)

Этот репозиторий содержит генератор и готовый Polymod-мод `mods/vs-matt-4k`,
который переносит 4K-контент Psych Engine мода «Wii Funkin' - VS Matt» на
ванильный FNF v0.8.6 (v-slice).

## Что входит в мод

Песни (только 4K, без `-old`, `-6k`, `-7k`, `-9k`):

| Песня | Вариации | Сложность |
|---|---|---|
| `ruckus` | hard (по умолчанию) + `legacy` | `hard`, `legacy` |
| `target-practice` | hard + `legacy` | `hard`, `legacy` |
| `sporting` | hard + `legacy` | `hard`, `legacy` |
| `boxing-match` | hard + `legacy` | `hard`, `legacy` |
| `target-practice-wg` | White Gloves | `white-gloves` |
| `boxing-match-wg` | White Gloves | `white-gloves` |

Также включены:

- 17 персонажей (Sparrow и Animate Atlas, включая `mattRuckus1/2`, `wgbf-fly`,
  `wgmatt-fly`, `wgbf-final`, `wgmatt-final` и game over-варианты);
- 4 сцены: `arenanew`, `boxingnightnew`, `arenawg`, `eclipsewg`
  (включая 104 финальных объекта, партиклы `arenawg` и анимацию финальной фазы
  `eclipsewg`: объекты летят через экран, как в `eclipsewg.lua`);
- 3 уровня/freeplay-недели: `vs-matt-wiik1`, `vs-matt-wiik2`, `vs-matt-wg`
  с title-картами;
- 13 наборов шейдеров (`GreyscaleEffect`, `BlurEffect`, `BloomEffect`,
  `MirrorRepeatWarpEffect`, `BarsEffect`, `ColorFillEffect`, `SpeedEffect`,
  `PerlinSmokeEffect`, `ChromAbEffect`, `PerlinMirrorRepeatEffect`, `VHSEffect`,
  `perspective`, `perspectiveBeam`);
- HScript-песни с модчартом (шейдер-твины из `modchart.xml`), событиями чарта
  (`Better Zoom`, `Change Character`, `Play Animation`, `subtitle`,
  `Flash Camera`), титрами и сабтитрами; скрипты сцен; кастомный ноткинд
  `no-animation`;
- видео-катсцены: `BM_midcutscene.mp4` (boxing-match, шаг 1536),
  `BMWG_intro.mp4` (boxing-match-wg, старт песни),
  `BMWG_midcutscene.mp4` (boxing-match-wg, шаг 2784),
  `TPWG_endcutscene.mp4` (target-practice-wg, конец песни);
- поведение `boxing-match-wg` из `script.lua`: скрытие/показ HUD, белый флеш
  и `endFly`/`beginFinalPhase`, impact-сплэши, счётчик промахов и экран
  результатов («Good Job!» при 0 промахах);
- поведение `boxing-match` из `script.lua`/`countfadedown.lua`: mid-катсцена и
  затухание `camHUD` на битах 385/450;
- поведение сцен: `arenanew` (танец толпы), `arenawg` (частицы и центрирование
  луны), `eclipsewg` (финальная фаза, параллакс-фоны).

## Установка (Windows / macOS / Linux)

1. Установите vanilla Friday Night Funkin' v0.8.6 (v-slice).
2. Скопируйте папку `mods/vs-matt-4k` в папку `mods/` игры
   (рядом с другими модами; на Windows это `%APPDATA%/FNF/mods` или папка
   `mods` рядом с исполняемым файлом — зависит от сборки).
3. Запустите игру. В списке модов должен появиться «VS Matt 4K (v-slice port)».
   Песни доступны в Freeplay, уровни — в Story Menu.

## Установка на iPhone (iPhone 17 Pro, через Sideloadly)

### Сборка unsigned IPA через GitHub Actions

В репозитории есть workflow `.github/workflows/build-ios.yml`
(`Build iOS (unsigned IPA)`):

1. На GitHub откройте **Actions → Build iOS (unsigned IPA) → Run workflow**
   (ветка `main`). При необходимости можно задать `build-defines`, обычно поле
   остаётся пустым.
2. После завершения сборки скачайте артефакт `FNF-VCM-iOS-unsigned` — внутри
   лежит готовый `FNF-VCM-iOS-unsigned.ipa`.
3. Установите IPA через Sideloadly; подпись для вашего Apple ID делает сам
   Sideloadly.

Workflow собирает release-сборку v-slice под iOS (`lime build ios -release
-nosign`) на `macos-26` с Xcode, Haxe 4.3.7 и зависимостями из `hmm.json`.
Каталоги `assets` и `art` не хранятся в этом форке как submodule-gitlink,
поэтому workflow клонирует публичные репозитории FunkinCrew на закреплённых
коммитах (`Funkin.assets` — `724eba9d`, `Funkin.art` — `429ab72`). Нативные
библиотеки Lime (`MacArm64/lime.ndll` и `iPhone/liblime.iphoneos-64.a`) собираются
из исходников закреплённого форка Lime и кэшируются между запусками. В конце
сборка проверяет `CFBundleIdentifier` (`dev.hokyless.vcm`), чтобы не получить
IPA с чужим bundle id.

В IPA попадает **сама игра FNF VCM без мода**: папка `mods/` исключена из git.
После установки:

1. Запустите FNF VCM один раз, чтобы игра создала каталог `mods`.
2. Через Finder / Apple Devices (File Sharing) или «Файлы» скопируйте папку
   `vs-matt-4k` из `dist/vs-matt-4k.zip` в `FNF VCM/Documents/mods/`.
   На iOS v-slice рабочая папка — это `Documents` приложения (`Main.hx`), поэтому
   мод должен лежать в `Documents/mods/vs-matt-4k`, а не в `Funkin.app/mods/`.
3. Перезапустите игру — мод появится в списке модов.

Альтернатива для локальной сборки: на Mac с Xcode можно собрать v-slice под
iOS из этих же исходников и установить IPA через Sideloadly; для unsigned IPA
достаточно `haxelib run lime build ios -release -nosign`.

Чтобы модовая сборка **не перезаписала официальный FNF** из App Store, в
`project.hxp` уже изменены метаданные iOS-приложения:

- `PACKAGE_NAME = "dev.hokyless.vcm"` (у официального FNF —
  `me.funkin.fnf`; именно `CFBundleIdentifier` определяет, считается ли это
  той же самой установкой);
- `TITLE_MOBILE = "FNF VCM"` (подпись иконки на домашнем экране; необязательно,
  но так две версии не перепутать).

Если собираете с подписью в Xcode, замените `IOS_TEAM_ID` на Team ID своей
учётной записи Apple Developer. При установке unsigned IPA через Sideloadly
подпись делает сам Sideloadly. У обновлённой модовой сборки должен оставаться
тот же `dev.hokyless.vcm`, чтобы новые версии заменяли только её.

В `mods/vs-matt-4k/videos/videos/` лежат только 4 видео из мода (`Paths.videos()`
в v-slice ищет их именно в `videos/videos/`); всё остальное — данные, скрипты,
шейдеры, спрайты и аудио — внутри мода.

## Пересборка мода

Генератор: `tools/vs_matt_port/build_mod.py` (Python 3, читает исходники
Psych-мода из `C:\Games\FNF\Wii Funkin' - VS Matt\mods`).

```powershell
python tools\vs_matt_port\build_mod.py
```

Он полностью пересоздаёт `mods/vs-matt-4k`.

## Локальная проверка (Windows, debug-сборка)

Для автотестов в `source/funkin/InitState.hx` добавлялся временный хук
`FNF_AUTOSONG="songId:variation:difficulty:bot:seconds"`, который запускает
песню и через `seconds` секунд завершает процесс. Патч сохранён в
`tools/vs_matt_port/InitState_autoplay.patch` (в текущем дереве исходников хук
откатан, чтобы не менять движок; для повторных прогонов примените патч и
пересоберите Windows debug-билд):

```powershell
git apply tools\vs_matt_port\InitState_autoplay.patch
$env:HAXELIB_PATH="C:\Users\Admin\Documents\srcs\games\funkin-together\.haxelib"
haxelib run lime build windows -debug
```

Скрипты проверки:

- `tools/vs_matt_port/screenshot_test.ps1` — запуск и снятие скриншотов
  только окна Funkin (PrintWindow), без захвата других окон;
- `tools/vs_matt_port/run_matrix.ps1` — серия прогонов из `MATRIX_TESTS`.

Формат `MATRIX_TESTS`:
`"spec|WaitSec|Out|RunSec|ExtraShots|Interval@@..."`, где `spec` —
`песня:вариация:сложность:bot:секунды_до_выхода`.

Пример:

```powershell
$env:MATRIX_TESTS = "ruckus:default:hard:1:42|29|m_ruckus.png|52|2|3"
powershell -NoProfile -ExecutionPolicy Bypass -File tools\vs_matt_port\run_matrix.ps1
```

Для запуска без пересборки движка в наличии уже собранный
`export/debug/windows/bin/Funkin.exe` (он содержит хук автотеста).

## Результаты локальной проверки

Проверено на Windows debug-сборке (скриншоты в `%TEMP%\port`):

- все 10 вариантов песен загружаются и стартуют без исключений скриптов:
  `ruckus` (hard/legacy), `target-practice` (hard/legacy), `sporting`
  (hard/legacy), `boxing-match` (hard/legacy), `target-practice-wg`,
  `boxing-match-wg`;
- `ruckus`: сцена `arenanew` (11 пропов, толпа), события `Change Character`
  и `Play Animation` (`mattRuckus1/2`), титры/сабтитры, HUD;
- `sporting` / `boxing-match`: сцена `boxingnightnew`, корректные позиции
  персонажей, HUD; `boxing-match` (hard) — mid-катсцена `BM_midcutscene`
  проигрывается на шаге 1536 и корректно закрывается, `camHUD` скрывается на
  бите 385 и возвращается на бите 450;
- `target-practice-wg`: сцена `arenawg`, луна по центру, шейдеры (партиклы
  реализованы скриптом сцены);
- `boxing-match-wg`: полётная фаза `eclipsewg` (BF слева, Matt справа, GF
  сверху), `endFly` (смена персонажей и фона), середина (mid-катсцена
  `BMWG_midcutscene` на шаге 2784, корректное закрытие без зависания),
  финальная фаза (объекты летят через экран, `wgmatt-final`/`wgbf-final` на
  местах, шейдеры камеры из модчарта);
- исправлена ориентация персонажей-игроков (BF): `flipX` в JSON персонажа
  теперь совпадает с Psych `flip_x` (как в стоковом `bf.json`).

## Известные ограничения

- Перспективные шейдеры (`perspective`/`perspectiveBeam`) для сцены
  `eclipsewg` подготовлены в `shaders/vs-matt`, но не навешаны на персонажей
  и не создаются спрайты-лучи `trailMatt`/`trailBF`: в v-slice
  `FlxRuntimeShader` не поддерживает per-vertex атрибуты (`vertexXOffset` и
  т.п.), на которых построен эффект в Psych.
- Цветовые твины нот в `boxing-match-wg` (перекраска стрелок по шагам
  92–280) не реализованы: в v-slice нет `rgbShader` у струм-нот.
- Глобальные Psych-скрипты мода (`CamMovement.lua`, `NTP.lua`,
  `PlayerChars.lua`, `header.lua`) не портированы; вместо `header.lua` в
  песнях сделаны собственные титры/сабтитры.
- Для `sportsgf` в исходном `sportsgf.xml` отсутствуют группы анимаций
  (`GF Cheer`, `GF left note`, `GF FEAR` и др.), поэтому загружаются только
  3 из 11 анимаций — как и в исходных данных мода.
- `mattRuckus1`/`mattRuckus2` в исходном атласе не имеют отдельных символов
  для `idle`, поэтому для них добавлен алиас `idle` на первую анимацию.
- `arenanew`: `onCountdownTick` (танец толпы на первых тиках отсчёта) не
  перенесён — только танец на каждом чётном бите.
- `boxing-match-wg`: результаты в конце песни показываются по шагу 6144;
  полный прогон до конца песни (~6 минут) в автотестах не выполнялся.
- `target-practice-wg`: конец песни запускает `VideoCutscene.play` с
  `TPWG_endcutscene.mp4`; полный прогон до конца песни (~4.5 минуты) в
  автотестах не выполнялся.
- Видео-катсцены (`boxing-match`, `boxing-match-wg`, `target-practice-wg`) требуют
  раскладки `videos/videos/<name>.mp4`: `Paths.videos()` формирует ассет
  `videos:assets/videos/videos/<name>.mp4`, а Polymod для мода ищет файл в
  `mods/vs-matt-4k/videos/videos/<name>.mp4`. Внутрипесенные видео, как и в
  исходнике, звучат без звука и не останавливают песню; `BMWG_intro` и
  `BMWG_midcutscene` рисуются на `camHUD` под ноты/HUD (zIndex -900/-899),
  `BM_midcutscene` — на `camCutscene` поверх HUD (zIndex 400/500). Чёрная
  подложка на том же слое скрывает сцену в полях, если соотношение сторон
  видео не совпадает с экраном.
- Для установки на iOS используется GitHub Actions workflow
  `.github/workflows/build-ios.yml` (unsigned IPA, `dev.hokyless.vcm`); локально
  проверялась только Windows debug-сборка, iOS-сборка в этом окружении не
  запускалась.
- Готовый архив мода для переноса на другое устройство:
  `dist/vs-matt-4k.zip` (создаётся из `mods/vs-matt-4k`; папка `mods/` и
  `dist/` исключены из git).
