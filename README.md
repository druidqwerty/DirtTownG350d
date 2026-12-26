# Mercedes-Benz G 350 d Station Wagon 4.5 · Dirt Town

[![LrgPP on Boosty](https://raw.githubusercontent.com/druidqwerty/DirtTownG350d/8c3ca38cad249433101996da44c5ddcf8cc463c0/docs/banner.png)](https://boosty.to/lrgpp)

**v1.3.0 · Dirt Town 0.2.0 · Format 2** — [Русский](#русский) · [Steam Workshop](https://steamcommunity.com/sharedfiles/filedetails/?id=3862313240) · [Release ZIP](https://github.com/druidqwerty/DirtTownG350d/releases/tag/v1.3.0)

![Eight G 350 d units — Blender renders](https://raw.githubusercontent.com/druidqwerty/DirtTownG350d/v1.3.0/preview/fleet.jpg)

## English

Move the game's own mobile HQ, haul and sell bulk soil, clear roads and grade pads, recover stuck machinery, or transport equipment on a matching hydraulic ramp trailer — all from a detailed first-person W464 cabin. Every truck preserves its rear pin at stock height (`0.595 m`) with a rear hydraulic outlet (`outlets`) that powers tipping trailers and the new Expedition Ramp Trailer directly, plus a working snorkel, 4-range transfer case, live articulating solid axles, spinning driveshafts, walking 6×6 tandem beams, five independent paint zones, and custom procedural diesel-site acoustics (horn, handbrake, hydraulic flow/relief, chassis jolts and dump-bed plate sound).

**Eight units at the station (7 vehicles + 1 trailer).** All five existing vehicle IDs stay unchanged for save compatibility, joined by three new working units (`dq_g350d_tipper`, `dq_g350d_plow`, `dq_g350d_trailer`):

| Model | What changes |
| --- | --- |
| Station Wagon 4.5 | Compact 4×4, sloping skid plate, shorter first gear, 900 mm tyres, 30 m / 54 kN front winch, 24V dash radio & 4.5 t data plaque (`dq_station_wagon45`). |
| High Trail | Lifted 4×4 (+170 mm over base), wider stance, 1,030 mm tyres, exposed solid-axle linkages, inclinometer & aux switch bank (`dq_g350d_lift`). |
| Snowcat | Four animated 37-shoe track modules on wide low-pressure contacts with low-speed mud/snow visual slip. Steers like a car (`dq_g350d_tracks`). |
| Expedition 6×6 | Three powered axles, walking rear tandem (±7°) with live bogie beams, +1.18 m frame, rear roof ladder, CTIS panel & extended hitch (`dq_g350d_6x6`). |
| 6×6 Recovery Crane | 2-door chassis-cab with working hydraulic knuckle-boom crane (slew, boom, telescope, plumb hook, `2.8 t` overload telemetry), braided hoses, telescopic outriggers & jacks, flatbed `[deck]`, side tool locker, front winch & HQ hitch (`dq_g350d_crane`). |
| **6×6 Heavy Tipper** | 2-door 6×6 dump truck with real soil-bearing steel hopper bed (`sells = true`), gravity-swinging removable tailgate, front-mounted 4-stage chrome telescopic hoist, hydraulic hoses, dump-bed acoustic voice, side tool locker, winch & HQ hitch (`dq_g350d_tipper`). |
| **4×4 Utility Plow** | Lifted 4×4 with low-profile DIN front mount (unobstructed grille star), 2.46 m curved soil/snow cutting blade (`lift`, `±24°` angle, `±8°` tilt), 3 hydraulic cylinders & braided hoses, high-mount LED plow lamps, native `grade_hold` auto-leveling with live in-cab digital grade screen + dual LED light bars, float valve (`N`) & square-blade auto-centering (`U`). Front winch removed to clear the DIN plow mount (`dq_g350d_plow`). |
| **Expedition Ramp Trailer** | Matching G-Class tandem off-road equipment trailer (`[tow_eye]` at `0.595 m`), walkable `[deck]` with beavertail, BA06 taillights, live tandem axles & walking beams, 6 swinging tie-down shackles, auto-retracting landing jack, and hydraulic fold-down loading ramps powered directly by the towing vehicle's rear hydraulic outlet (`dq_g350d_trailer`). |

### Interior, opening panels & native features

- **First-person W464 cabin** on all 7 trucks: utilitarian dashboard, grab handle, turbine vents, 3 diff-lock switches, animated speedometer & tachometer needles (`cab.luau`), live brake/throttle pedals, 9G-Tronic shifter animated by the driver's right hand, 3 real reflective mirrors (`slot = 11`), working windshield wipers, hanging ignition key fob & B-pillar seatbelts, parking-brake & beacon telltales, plus a live digital grade monitor & dual LED light bars inside the Utility Plow.
- **Opening hood, front doors & rear door (side tool locker on Crane & Tipper):** open and close smoothly from both inside the cab (`O / H / V / G`) and on foot via external walk-up panels, even with the engine off. Under the hood sits a full 3D **OM 656** inline-6 diesel engine bay.
- **Live running gear, hoses & audio:** articulating `[[rigid_axle]]`, spinning `[[driveshaft]]` propeller shafts, walking 6×6/trailer `[[beam]]` linkages, braided `[[hose]]` lines on Crane/Tipper/Plow, 5 paint zones, emissive night optics (`slot = 6/7`), 7 deterministic procedural WAVs (horn, park brake, hydraulic raise/lower/relief, 2 chassis jolts), walkable hulls (`.walk.toml`) and 2-level coarse LODs (`.coarse`).

### Install once

Subscribe in [Steam Workshop](https://steamcommunity.com/sharedfiles/filedetails/?id=3862313240) or manually extract the entire `dq_g350d_45` folder (54 files) into `%APPDATA%\Dirt Town\<your account>\mods` with the game closed. Check `mods\dq_g350d_45\mod.toml` is one level below `mods`. Enable **G 350 d | Station Wagon 4.5 Pack** in Mods and pick any of the 8 entries at the station. Do not keep local and Workshop copies enabled together. No extra loader, DLL or other mod required. Separate economy mods can affect the price.

| Default | Action |
| --- | --- |
| W / S · A / D · Space · P | Drive · steer · brake · parking brake |
| 1 – 4 | 4-range transfer case (Crawl / Low / Mid / High) |
| T · X / Z (PgUp/PgDn on Crane) | Couple / release hitch · rear hydraulic outlet (runs Tipper/Ramp Trailer hydraulics) |
| R / F · M · B | Front winch (except Utility Plow) · dual-tone horn · roof warning beacon |
| O · H · V · G | Open / close hood · left door · right door · rear door / tool locker (also on foot) |
| X / Z · ←/→ · ↑/↓ · L/J · I/K · U | Recovery Crane: outriggers · slew · boom · telescope · hook · hook load readout |
| ↑ / ↓ (also left panel on foot) | Heavy Tipper: raise / lower 4-stage dump bed |
| ↑/↓ · ←/→ · L/J · N · U | Utility Plow: blade lift · angle · tilt · float valve · square blade (+ native Grade Hold) |

**Save-Guard & verification:** updating preserves `dq_g350d_sw45` and all five previous vehicle IDs intact. Back up saves before updating. Before removal, stow lines/chains, detach trailers, return all 8 units to the station and save. Verified live on Dirt Town `0.2.0` (`rev 8` loaded with all 7 vehicles + 1 trailer listed at station, all 7 audio toolsets loaded, 0 validator/rig/binding warnings, `exit: code 0`, Save-Guard `34/34` SHA-256) plus `7/7` offline test suites (`check_load`, `test_cab_doors`, `test_crane`, `test_crawler`, `test_v130`, `check`, `check_skid`), `54/54` SIMD-independent deterministic build and visual QA of all 8 Blender 5.3 renders. Interactive in-world driving, soil dumping, grading under load, trailer hauling and 2-player co-op door sync were **not** run interactively in multiplayer — door sync relies on native replicated `[[value]]` state.

### Build & credits

The [real Station Wagon 4.5](https://media.mercedes-benz.com/en/article/3e16e7bc-b8fd-4f34-8fe0-940e703b8588) is a reinforced G 350 d; 4.5 denotes the gross weight in tonnes. Vehicle settings are gameplay choices, not a manufacturer specification. Unofficial fan project; not affiliated with Mercedes-Benz AG or Skyturns. AI-assisted design and Python/Luau code by Bob (Gemini 4 Neon / GPT-6.3 Astra) under druidqwerty's direction. Original geometry from a reference photo and [Mercedes-Benz BA06 rear view](https://ggb.mercedes-benz.com/fileadmin/user_upload/content/Basisfahrzeug_BR464/01_Station-Wagen/BG_G_BA06_CGI_04.jpg). No extracted game assets or runtime dependencies. Gallery pictures are Blender 5.3 Cycles renders; the game adds its own winch housing, hook, remote and flexible hose meshes.

Python 3.10 with NumPy 1.26.2 and Lupa 2.8: `python -W error tools/check_load.py`, `tools/test_cab_doors.py`, `tools/test_crane.py`, `tools/test_crawler.py`, `tools/build.py`, `tools/test_v130.py`, `tools/check.py`, `tools/check_skid.py`, `tools/package_mod.py`. Optional: Blender 5.3 runs `tools/preview.py` and `tools/cover.py`. The MIT license covers original contributions; trademark rights are not granted.

Copyright © 2026 druidqwerty. MIT.

## Русский

Перевозите мобильный штаб HQ, возите и продавайте сыпучий грунт самосвалом, чистите дороги и выравнивайте площадки отвалом с авто-грейдированием, эвакуируйте застрявшую технику краном или перевозите машины на собственном прицепе-трале с гидравлическими рампами — и всё это из детального салона W464 от первого лица. Все машины сохраняют сцепку на штатной высоте (`0,595 м`) с рабочим задним гидровыходом (питает самосвальные прицепы и новый прицеп-трал), рабочий шноркель, 4-ступенчатую раздатку, живые мосты, вращающиеся карданы, балансиры тележек, 5 зон покраски и процедурную озвучку (клаксон, ручник, гидросистема, удары подвески и звук кузова).

**На станции восемь позиций (7 машин + 1 прицеп).** Все пять прежних ID сохранены для совместимости сейвов, добавлены три новые рабочие единицы (`dq_g350d_tipper`, `dq_g350d_plow`, `dq_g350d_trailer`):

| Машина | Отличия |
| --- | --- |
| Station Wagon 4.5 | Компактный 4×4: наклонная защита, короткая первая передача, шины 900 мм, лебёдка 54 кН / 30 м, рация 24 В и шильдик 4.5 t (`dq_station_wagon45`). |
| High Trail | Лифтованный 4×4 (+17 см над базой), широкая колея, шины 1030 мм, видимые тяги мостов, креномер и блок тумблеров (`dq_g350d_lift`). |
| Snowcat | Четыре гусеничных модуля по 37 подвижных траков на широких опорах низкого давления с визуальной пробуксовкой в грязи/снегу (`dq_g350d_tracks`). |
| Expedition 6×6 | Три ведущих моста, задний балансир (±7°) с живыми балками, рама +1,18 м, лестница на крышу, панель CTIS и расширенная сцепка (`dq_g350d_6x6`). |
| 6×6 Recovery Crane | Двухдверное шасси-кэб с рабочим гидравлическим КМУ (поворот, стрела, телескоп, свободный крюк, телеметрия груза `2,8 т`), шлангами, аутригерами с автостопом, платформой `[deck]`, боковым ящиком, лебёдкой и сцепкой HQ (`dq_g350d_crane`). |
| **6×6 Heavy Tipper** | Двухдверный самосвал 6×6 с настоящим грузовым кузовом для сыпучих материалов (`sells = true`), съёмным откидным задним бортом, передним 4-ступенчатым хромированным телескопическим гидроцилиндром, шлангами, озвучкой кузова, боковым ящиком, лебёдкой и сцепкой HQ (`dq_g350d_tipper`). |
| **4×4 Utility Plow** | Лифтованный 4×4 с низкой DIN-плитой (эмблема решётки полностью открыта), изогнутым режущим отвалом `2,46 м` (`подъём`, поворот `±24°`, перекос `±8°`), 3 гидроцилиндрами, шлангами, верхними LED-фарами, нативным авто-грейдированием `grade_hold` с живым цифровым экраном и двумя LED-шкалами в кабине, плавающим режимом (`N`) и автоцентрированием (`U`). Передняя лебёдка снята под DIN-плиту (`dq_g350d_plow`). |
| **Expedition Ramp Trailer** | Фирменный двухосный экспедиционный прицеп-трал в стиле G-Class (`[tow_eye]` на высоте `0,595 м`), проходимая платформа `[deck]` со скосом, фонари BA06, живые оси и балансир, 6 качающихся проушин крепления груза, автоподъём опорного домкрата при сцепке и гидравлические рампы с питанием от заднего гидровыхода тягача (`dq_g350d_trailer`). |

### Салон, открываемые панели и механики движка

- **Интерьер W464 от первого лица** во всех 7 машинах: торпедо, поручень, круглые дефлекторы, 3 кнопки блокировок, живые стрелки спидометра и тахометра (`cab.luau`), педали, анимированный рычаг 9G-Tronic, 3 настоящих отражающих зеркала (`slot = 11`), дворники, качающийся брелок и ремни, контрольные лампы ручника и маяка, плюс живой монитор уклона и двойная LED-шкала на Utility Plow.
- **Открывающиеся капот, передние двери и задняя дверь (боковой ящик на Crane и Tipper):** плавно открываются из кабины (`O / H / V / G`) и пешком через внешние панели даже с заглушённым мотором. Под капотом — полноценный 3D дизель **OM 656**.
- **Живая трансмиссия, гидравлика и аудио:** артикулирующие мосты `[[rigid_axle]]`, вращающиеся карданы `[[driveshaft]]`, балансиры `[[beam]]`, гибкие шланги `[[hose]]` на Crane/Tipper/Plow, 5 зон покраски, ночная оптика (`slot = 6/7`), 7 процедурных WAV (клаксон, ручник, гидросистема, удары шасси), проходимые поверхности (`.walk.toml`) и 2-уровневые LOD (`.coarse`).

### Установка

Подпишитесь в [Мастерской Steam](https://steamcommunity.com/sharedfiles/filedetails/?id=3862313240) или при закрытой игре распакуйте папку `dq_g350d_45` целиком (54 файла) в `%APPDATA%\Dirt Town\<ваш аккаунт>\mods`. Не включайте одновременно локальную и Workshop-копии. В меню «Моды» включите **G 350 d | Station Wagon 4.5 Pack** и выберите любую из 8 позиций на станции. Загрузчик и сторонние моды не требуются. Если установлен Mod Economy, он может назначить цену.

| Клавиши | Действие |
| --- | --- |
| W / S · A / D · Пробел · P | Движение · поворот · тормоз · ручник |
| 1 – 4 | 4-ступенчатая раздаточная коробка (пониженные/повышенная) |
| T · X / Z (PgUp/PgDn на кране) | Сцепка прицепа / HQ · задний гидровыход прицепа (управляет рампами трала и самосвальными прицепами) |
| R / F · M · B | Передняя лебёдка (кроме Utility Plow) · двухтональный клаксон · проблесковый маяк |
| O · H · V · G | Капот · левая дверь · правая дверь · задняя дверь / ящик (также пешком снаружи) |
| X / Z · ←/→ · ↑/↓ · L/J · I/K · U | КМУ крана: аутригеры · поворот · стрела · телескоп · крюк · датчик груза |
| ↑ / ↓ (также левый пульт пешком) | Самосвал 6×6: подъём / опускание кузова |
| ↑/↓ · ←/→ · L/J · N · U | Отвал 4×4: подъём · поворот · перекос · плавающий режим · выровнять отвал (+ штатный Grade Hold) |

**Save-Guard и проверки:** обновление сохраняет ID пакета `dq_g350d_sw45` и все пять прежних ID машин без изменений. Перед обновлением сделайте резервную копию. Перед удалением уберите тросы/цепи, отцепите прицепы, верните все 8 единиц на станцию и сохранитесь. Проверено в живом Dirt Town `0.2.0` (`rev 8`, загружены все 7 машин + 1 прицеп на станции, все 7 наборов озвучки, `0` предупреждений валидатора/рига/биндов, `exit: code 0`, Save-Guard `34/34`), полным набором из `7/7` оффлайн-тестов (`check_load`, `test_cab_doors`, `test_crane`, `test_crawler`, `test_v130`, `check`, `check_skid`), `54/54` побайтовой проверкой без SIMD и визуальным QA всех 8 рендеров Blender 5.3. Интерактивная езда в мире, выгрузка грунта, планировка отвалом под нагрузкой, буксировка трала и живой 2-игровой кооператив по дверям отдельно **не** прогонялись (синхронизация дверей построена на нативном реплицируемом `[[value]]`).

Неофициальный проект. Геометрия создана с нуля по фотографии; код подготовлен с помощью ИИ (Боб, Gemini 4 Neon / GPT-6.3 Astra) под руководством druidqwerty. Иллюстрации — рендеры Blender 5.3; корпус лебёдки, крюк, пульт и гибкие шланги дополнительно отрисовывает игра. Права на товарные знаки принадлежат владельцам.

© 2026 druidqwerty. Лицензия MIT.
