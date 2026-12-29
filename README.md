# Mercedes-Benz G 350 d Station Wagon 4.5 · Dirt Town

[![LrgPP on Boosty](https://raw.githubusercontent.com/druidqwerty/DirtTownG350d/4b8a7b21c1f1be4b7eaf4ac0970ea84e00b9e529/docs/banner.png)](https://boosty.to/lrgpp)

**v1.4.0 · Field Assist · Dirt Town 0.2.0 · staging5 · Format 2** — [Русский](#русский) · [Download ZIP / Скачать ZIP](https://github.com/druidqwerty/DirtTownG350d/releases/download/v1.4.0/DirtTownG350d-v1.4.0.zip) · [Releases / Все версии](https://github.com/druidqwerty/DirtTownG350d/releases)

![Seven trucks and a ramp trailer — Blender renders](https://raw.githubusercontent.com/druidqwerty/DirtTownG350d/v1.4.0/preview/fleet.jpg)

## English

Tow the mobile HQ, carry equipment, recover a stuck vehicle, grade a work site or sell a load of soil. One native pack adds **seven trucks and one trailer** to the station. No DLL, external loader or other mod is required.

### Field Assist: read the truck from the driver's seat

![Cab display at 36 km/h with a trailer attached — posed Blender render](https://raw.githubusercontent.com/druidqwerty/DirtTownG350d/v1.4.0/workshop/gallery/11-cabin.jpg)

- **Above the wheel:** the digital readout shows longitudinal speed in km/h (0–140). Amber **R** means backwards motion, including a rollback; it is not a gear indicator. A green trailer means the hitch is in use.
- **Which panel is open?** Amber marks around the vehicle outline show the hood, left door, right door and rear door. On the crane and tipper the rear mark means the tool locker. Press **Home** or use **Close all panels** at the driver's door. This closes those four panels only, not the dump bed, outriggers, blade or ramps.
- **Place a load gently:** hold **Y** while operating the crane or plow. Manual demand drops to 30% for slew, boom, telescope and hook, or for blade lift, angle and tilt. Outriggers, Grade Hold, float and automatic blade angles remain independent.
- **Sweep a road:** hold **I** or **K** to aim the blade 20° left or right. Release to stop the assist, use the arrows to take over, or hold **U** to square the blade. Grade Hold retains tilt when locked. I/K together do not select a side.
- **Trailer:** after coupling, the landing jack slows down over its last 40 mm. Using the hand lever cancels automatic retraction until the next detach and reattach. A missed hitch reading no longer loses a manual override.

### Install or update

1. Use Steam branch **staging5** (tested on Dirt Town 0.2.0 `d92831bb5c11`, build 27700264). Close the game and back up your save.
2. Download **DirtTownG350d-v1.4.0.zip** from [GitHub Releases](https://github.com/druidqwerty/DirtTownG350d/releases/tag/v1.4.0), not the source archive. This release is distributed via GitHub. Do not rely on a previous Workshop subscription to update it.
3. Move any old local `dq_g350d_45` directory outside `mods` first. Extract the entire new folder (53 files) to `%APPDATA%\Dirt Town\<account>\mods`. The path should end in `mods\dq_g350d_45\mod.toml`, with no extra level. Keep only one copy active: local files take precedence over Workshop.
4. Enable **G 350 d | Station Wagon 4.5 Pack** in Mods. Check for the display in first-person view. Economy mods may change the prices.

### Choose a machine

| Station entry | Equipment | Item ID |
| --- | --- | --- |
| Station Wagon 4.5 | Compact 4×4, sloped skid plate, short first gear, 900 mm tyres, 30 m / 54 kN winch | `dq_station_wagon45` |
| High Trail | Extra 170 mm lift, wide stance, 1,030 mm tyres, recovery boards | `dq_g350d_lift` |
| Snowcat | Four animated 37-shoe modules on low-pressure contacts; car-style steering, not skid steering | `dq_g350d_tracks` |
| Expedition 6×6 | Three driven axles, walking tandem, frame extended by 1.18 m, screener and crusher hitch | `dq_g350d_6x6` |
| 6×6 Recovery Crane | Hydraulic boom, telescope, free hook, ground-sensing outriggers, flatbed and locker. The 2.8 t warning is advisory, not a shutoff | `dq_g350d_crane` |
| 6×6 Heavy Tipper | Soil hopper with sale support, removable swinging tailgate, four-stage hoist and side locker | `dq_g350d_tipper` |
| 4×4 Utility Plow | 2.46 m blade, ±24° angle, ±8° tilt, Grade Hold monitor, LED bars, float and upper lamps. No front winch | `dq_g350d_plow` |
| Expedition Ramp Trailer | Walkable beavertail deck, six tie-down rings, tandem suspension and hydraulic ramps powered by the tow vehicle | `dq_g350d_trailer` |

All trucks have an HQ hitch at 0.595 m, rear hydraulic outlet, snorkel, four drive ranges, articulating axles, five paint zones, night lighting and custom horn, hydraulic and chassis sounds. The W464 interior has three mirrors, animated needles, pedals, a 9G-Tronic shifter and wipers. Open the hood to see the OM 656 engine.

### Default controls

| Keys | Action |
| --- | --- |
| W / S · A / D · Space · P | Drive · steer · brake · parking brake |
| 1–4 · T · X / Z | Drive range · hitch · trailer hydraulics (PgUp / PgDn on Crane) |
| R / F · M · B | Front winch where fitted · horn · beacon |
| O · H · V · G · Home | Hood · left · right · rear / locker · close all. Also accessible on foot |
| Hold Y | Crane / plow: fine manual control |
| X / Z · ← / → · ↑ / ↓ · L / J · I / K · U | Crane: outriggers · slew · boom · telescope · hook · estimated hook load |
| ↑ / ↓ | Tipper: raise / lower bed. Also on the left walk-up panel |
| ↑ / ↓ · ← / → · J / L · N · U · I / K | Plow: lift · angle · tilt · float · square · 20° left / right |

**Save-Guard:** package `dq_g350d_sw45`, all eight IDs, existing controls, state slots and vehicle physics are unchanged. Back up before updating. Before removal, stow lines and chains, detach trailers, return all units to the station and save.

**Verification:** The game loaded revision 11 and listed all eight items in an isolated staging5 profile. Automated tests exercise the scripts with simulated controls and sensor failures, not actual driving, loaded equipment or multiplayer. Gallery images are Blender renders of the exported models. The game supplies the winch housing, hook, remote and flexible hoses.

### Rebuild and check

Use Python 3.10.6, NumPy 1.26.2 and Lupa 2.8. Run from the repository root:

```text
python -W error tools/check_load.py
python -W error tools/build.py
python -W error -m unittest discover -s tools -p "test_*.py" -v
python -W error tools/check.py
python -W error tools/check_skid.py
python -W error tools/package_mod.py
```

The shared panel section in `doors_step.luau` is embedded into the crane and plow scripts by the build. Optional images: Blender 5.3 `tools/preview.py` and Pillow `tools/cover.py`.

The [real Station Wagon 4.5](https://media.mercedes-benz.com/en/article/3e16e7bc-b8fd-4f34-8fe0-940e703b8588) is a reinforced G 350 d. The 4.5 denotes gross weight in tonnes. Game settings are not manufacturer specifications. Unofficial fan project, not affiliated with Mercedes-Benz AG or Skyturns. AI-assisted design and Python/Luau code by Bob (Gemini 4 Neon / GPT-6.3 Astra) under druidqwerty's direction. Original geometry based on a reference photo and [Mercedes-Benz BA06 rear view](https://ggb.mercedes-benz.com/fileadmin/user_upload/content/Basisfahrzeug_BR464/01_Station-Wagen/BG_G_BA06_CGI_04.jpg). No extracted game assets. The MIT license covers original contributions, not trademark rights.

Copyright © 2026 druidqwerty. MIT.

## Русский

[![LrgPP на Boosty](https://raw.githubusercontent.com/druidqwerty/DirtTownG350d/4b8a7b21c1f1be4b7eaf4ac0970ea84e00b9e529/docs/banner-ru.png)](https://boosty.to/lrgpp)

Перевезите мобильный штаб, погрузите технику на трал, вытащите застрявшую машину, выровняйте площадку или отвезите грунт на продажу. Набор добавляет на станцию **семь машин и один прицеп**. DLL, загрузчик и другие моды не нужны.

### Field Assist: что видно из кабины

![На табло 36 км/ч и подключённый прицеп — демонстрационный рендер Blender](https://raw.githubusercontent.com/druidqwerty/DirtTownG350d/v1.4.0/workshop/gallery/11-cabin.jpg)

- **Цифровой спидометр** над рулём показывает продольную скорость от 0 до 140 км/ч. Янтарная **R** означает движение назад, в том числе откат на склоне, а не выбранную передачу. Зелёный прицеп означает, что сцепка занята.
- **Открытые панели.** Янтарные метки на схеме машины показывают капот, левую, правую и заднюю двери. На кране и самосвале задняя метка отвечает за ящик. Нажмите **Home** в кабине или выберите **Close all panels** у двери водителя. Закроются только эти четыре панели. Кузов, опоры, отвал и рампы останутся под вашим управлением.
- **Точная работа.** Удерживайте **Y**, чтобы уменьшить ручные команды до 30%. На кране это поворот, подъём стрелы, телескоп и крюк. На отвале — подъём, поворот и перекос. Опоры, Grade Hold, плавающий режим и автоматическая доводка угла работают независимо.
- **Расчистка дороги.** Удерживайте **I** или **K** для поворота отвала на 20° влево или вправо. Отпустите клавишу, чтобы остановить доводку, или задайте угол стрелками. **U** выравнивает отвал. При заблокированном поперечном уклоне им управляет Grade Hold. Одновременное нажатие I и K не задаёт направление.
- **Прицеп.** При сцепке домкрат замедляется на последних 40 мм хода. Ручная команда отменяет автоподъём до следующей отцепки и сцепки, даже если в этот момент пропало показание датчика.

### Установка и обновление

1. Выберите в Steam ветку **staging5** (проверено на Dirt Town 0.2.0 `d92831bb5c11`, сборка 27700264). Закройте игру и сделайте резервную копию сохранения.
2. Скачайте **DirtTownG350d-v1.4.0.zip** со [страницы релиза на GitHub](https://github.com/druidqwerty/DirtTownG350d/releases/tag/v1.4.0), а не архив исходников. Выпуск распространяется через GitHub. Прежняя подписка Workshop не обновит мод до этой версии.
3. Сначала перенесите старую локальную папку `dq_g350d_45` за пределы `mods`. Из ZIP извлеките одноимённую папку целиком (53 файла) в `%APPDATA%\Dirt Town\<аккаунт>\mods`. Проверьте путь: `mods\dq_g350d_45\mod.toml`. Оставьте активным только один экземпляр: локальная копия имеет приоритет перед Workshop.
4. В меню «Моды» включите **G 350 d | Station Wagon 4.5 Pack**. Новое табло видно от первого лица. Если установлен мод экономики, он может изменить цены.

### Техника на станции

| Модель | Оснащение |
| --- | --- |
| Station Wagon 4.5 | Компактный 4×4 с наклонной защитой, короткой первой передачей, шинами 900 мм и лебёдкой 54 кН / 30 м |
| High Trail | Лифт на 17 см относительно базы, широкая колея, шины 1,03 м и сэнд-траки на крыше |
| Snowcat | Четыре гусеничных модуля по 37 подвижных траков на опорах низкого давления. Рулится как автомобиль, без разворота на месте |
| Expedition 6×6 | Три ведущих моста, задний балансир, удлинённая на 1,18 м рама и сцепка для грохота или дробилки |
| 6×6 Recovery Crane | Телескопическая стрела, свободный крюк, выдвижные опоры с домкратами, платформа и ящик. При нагрузке свыше 2,8 т выдаётся предупреждение, не блокировка |
| 6×6 Heavy Tipper | Стальной кузов для перевозки и продажи грунта, съёмный откидной борт, четырёхступенчатый гидроцилиндр и ящик |
| 4×4 Utility Plow | Отвал 2,46 м с поворотом ±24° и перекосом ±8°, экран Grade Hold, световые шкалы, плавающий режим и верхние фары. Без передней лебёдки |
| Expedition Ramp Trailer | Двухосный трал со скосом, шестью проушинами, автоподъёмом домкрата и складными рампами от гидровыхода тягача |

У всех машин есть сцепка HQ на высоте 0,595 м, задний гидровыход, шноркель, четыре диапазона раздатки, подвижные мосты, пять зон покраски, ночная оптика и звуки клаксона, гидравлики и подвески. В салоне W464 — три зеркала, стрелочные приборы, педали, рычаг 9G-Tronic и дворники. Под капотом — дизель OM 656.

### Управление по умолчанию

| Клавиши | Действие |
| --- | --- |
| W / S · A / D · Пробел · P | Движение · поворот · тормоз · стояночный тормоз |
| 1–4 · T · X / Z | Раздатка · сцепка · гидровыход прицепа (PgUp / PgDn на кране) |
| R / F · M · B | Передняя лебёдка, если установлена · клаксон · маяк |
| O · H · V · G · Home | Капот · левая дверь · правая дверь · задняя дверь или ящик · закрыть всё. Работает и снаружи |
| Удерживать Y | Точный режим крана или отвала |
| X / Z · ← / → · ↑ / ↓ · L / J · I / K · U | Кран: опоры · поворот · стрела · телескоп · крюк · оценка нагрузки на крюке |
| ↑ / ↓ | Самосвал: поднять или опустить кузов. Доступно и на левом пульте снаружи |
| ↑ / ↓ · ← / → · J / L · N · U · I / K | Отвал: подъём · поворот · перекос · плавающий режим · выровнять · 20° влево или вправо |

**Save-Guard:** сохранены ID пакета `dq_g350d_sw45` и всех восьми позиций, прежние команды, слоты состояния и физика машин. Перед обновлением сделайте резервную копию. Перед удалением уберите тросы и цепи, отцепите прицепы, верните технику на станцию и сохранитесь.

**Проверки:** в отдельном профиле staging5 игра загрузила ревизию 11 и зарегистрировала восемь позиций на станции. Автотесты имитируют команды и отказы датчиков. Езда, работа под нагрузкой и кооператив в игре не проверены. В галерее — рендеры экспортированных моделей из Blender. Корпус лебёдки, крюк, пульт и гибкие шланги рисует игра.

Неофициальный проект. Геометрия создана с нуля, код подготовлен с помощью ИИ (Боб, Gemini 4 Neon / GPT-6.3 Astra) под руководством druidqwerty. Права на товарные знаки принадлежат владельцам.

© 2026 druidqwerty. Лицензия MIT.
