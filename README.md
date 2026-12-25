# Mercedes-Benz G 350 d Station Wagon 4.5 · Dirt Town

[![LrgPP on Boosty](https://raw.githubusercontent.com/druidqwerty/DirtTownG350d/8c3ca38cad249433101996da44c5ddcf8cc463c0/docs/banner.png)](https://boosty.to/lrgpp)

**v1.2.0 · Dirt Town 0.2.0 · Format 2** — [Русский](#русский) · [Steam Workshop](https://steamcommunity.com/sharedfiles/filedetails/?id=3862313240) · [Release ZIP](https://github.com/druidqwerty/DirtTownG350d/releases/tag/v1.2.0)

![Five G 350 d models — Blender renders](https://raw.githubusercontent.com/druidqwerty/DirtTownG350d/v1.2.0/preview/fleet.jpg)

## English

Move the game's own mobile HQ to your next job, service stuck machinery and work from a detailed first-person W464 cabin. Every vehicle keeps the 30 m / 54 kN front winch and the rear pin at stock height (`0.595 m`) for the Forward Station, standard trailer and bale trailer — now with a working rear hydraulic outlet for tipping trailers, a working snorkel air intake, a 4-range transfer case, five independent paint zones and custom horn & handbrake audio.

**Choose one of five vehicles at the station.** All four existing vehicle IDs stay unchanged for save compatibility, plus a new fifth recovery truck (`dq_g350d_crane`):

| Model | What changes |
| --- | --- |
| Station Wagon 4.5 | Compact 4×4, sloping skid plate, shorter first gear, 900 mm tyres, 24V dash radio & 4.5 t data plaque. Same ID (`dq_station_wagon45`). |
| High Trail | Lifted 4×4 (+170 mm over base), wider stance, 1,030 mm tyres, exposed solid-axle linkages, inclinometer & aux switch bank. |
| Snowcat | Four animated 37-shoe track modules on wide low-pressure road-wheel contacts, plus low-speed mud/snow visual track slip. Steers like a car. |
| Expedition 6×6 | Three powered axles, walking rear tandem (±7°), +1.18 m frame, rear roof ladder, CTIS dash panel and extended hitch (`screener`, `wheeled_crusher`). |
| 6×6 Recovery Crane | 2-door chassis-cab with working hydraulic knuckle-boom crane (slew, boom, telescope, plumb hook + `2.8 t` load telemetry), telescopic outriggers & jacks, flatbed `[deck]`, side tool locker, winch and HQ hitch (`screener`, `wheeled_crusher`). |

### Interior, opening panels & native features

- **First-person W464 cabin** on all 5 vehicles: utilitarian dashboard, grab handle, turbine vents, 3 diff-lock switches, animated speedometer & tachometer needles (`cab.luau`), live brake/throttle pedals, 9G-Tronic shifter animated by the driver's right hand, 3 real reflective mirrors (`slot = 11`), working windshield wipers, hanging ignition key fob & B-pillar seatbelts, plus parking-brake and beacon dashboard telltales.
- **Opening hood, front doors & rear door (side tool locker on Crane):** open and close smoothly from both inside the cab (`O / H / V / G`) and on foot via walk-up external panels, even with the engine off. Under the hood sits a full 3D **OM 656** inline-6 diesel engine bay (block, common-rail lines, turbo, intercooler, snorkel duct, radiator fan, dual 24V batteries).
- **Five paint zones** (`bodywork`, `fenders`, `bumpers`, `rack`, `rims`), emissive optics (`slot = 6` headlights/fog/roof work/BA06 taillights & reversing light, `slot = 7` roof beacon & fender turn pods), swinging recovery shackles, walkable hulls (`.walk.toml`) and 2-level coarse LODs (`.coarse`).

### Install once

Subscribe in [Steam Workshop](https://steamcommunity.com/sharedfiles/filedetails/?id=3862313240) or manually extract the entire `dq_g350d_45` folder (32 files) into `%APPDATA%\Dirt Town\<your account>\mods` with the game closed. Check `mods\dq_g350d_45\mod.toml` is one level below `mods`. Enable **G 350 d | Station Wagon 4.5 Pack** in Mods and pick any of the five entries at the station. Do not keep local and Workshop copies enabled together. No extra loader, DLL or other mod required. Separate economy mods can affect the price.

| Default | Action |
| --- | --- |
| W / S · A / D · Space · P | Drive · steer · brake · parking brake |
| 1 – 4 | 4-range transfer case (Crawl / Low / Mid / High) |
| T · X / Z (PgUp/PgDn on Crane) | Couple / release hitch · trailer hydraulic outlet |
| R / F · M · B | Front winch · dual-tone horn · roof warning beacon |
| O · H · V · G | Open / close hood · left door · right door · rear door / tool locker (also on foot) |
| X / Z · ←/→ · ↑/↓ · L/J · I/K · U | Recovery Crane: outriggers · slew · boom · telescope · hook · hook load readout |

**HQ & trailers:** obtain the stock Forward Station separately. Line up the rear pin with the drawbar eye, stop and press `T`. Raise the support leg before moving. Use `X / Z` (`PageUp / PageDown` on Crane) to run hydraulic trailers such as the tipping trailer.

**Recovery & crane:** take the front winch hook on foot and attach to a recovery eye or tree; reel with `R / F` or the wing-mounted remote. On the Recovery Crane, deploy outriggers (`X / Z`, or left valve station on foot) until the jack pads ground automatically, attach a chain to the crane hook, and press `U` to check hook load (auto-warning above `2.8 t`).

**Save-Guard & verification:** adding or updating the pack preserves `dq_g350d_sw45` and all four previous vehicle IDs; `dirttown.exe` keeps saved vehicles in place when state slots expand. Back up saves before updating. Before removal, stow lines/chains, detach trailers, return all five vehicles to the station and save. Verified live on Dirt Town `0.2.0` (rev 7 loaded with all 5 station entries, audio, zero validator/binding warnings, clean exit and Save-Guard `34/34` SHA-256) plus full offline geometry/kinematics/Lupa unit tests (`7/7` suites, `32/32` SIMD-independent deterministic files). In-world driving under load, live physical crane lifting, opening an old save in-world and 2-player co-op door sync were **not** run interactively in multiplayer — door sync relies on native replicated `[[value]]` state.

### Build & credits

The [real Station Wagon 4.5](https://media.mercedes-benz.com/en/article/3e16e7bc-b8fd-4f34-8fe0-940e703b8588) is a reinforced G 350 d; 4.5 denotes the gross weight in tonnes. Vehicle settings are gameplay choices, not a manufacturer specification. Unofficial fan project; not affiliated with Mercedes-Benz AG or Skyturns. AI-assisted design and Python/Luau code by Bob (Gemini 4 Neon / GPT-6.3 Astra) under druidqwerty's direction. Original geometry from a reference photo and [Mercedes-Benz BA06 rear view](https://ggb.mercedes-benz.com/fileadmin/user_upload/content/Basisfahrzeug_BR464/01_Station-Wagen/BG_G_BA06_CGI_04.jpg). No extracted game assets or runtime dependencies. Gallery pictures are Blender 5.3 Cycles renders; the game adds its own winch housing, hook and remote.

Python 3.10 with NumPy 1.26.2 and Lupa 2.8: `python -W error tools/check_load.py`, `tools/test_cab_doors.py`, `tools/test_crane.py`, `tools/test_crawler.py`, `tools/build.py`, `tools/check.py`, `tools/check_skid.py`, `tools/package_mod.py`. Optional: Blender 5.3 runs `tools/preview.py` and `tools/cover.py`. The MIT license covers original contributions; trademark rights are not granted.

Copyright © 2026 druidqwerty. MIT.

## Русский

Перевозите мобильный штаб HQ к новому участку работ, эвакуируйте застрявшую технику и управляйте машиной из детального салона W464 от первого лица. Все пять версий сохраняют переднюю лебёдку на 54 кН с тросом 30 м и заднюю сцепку на штатной высоте (`0,595 м`) под Forward Station, обычный прицеп и прицеп для тюков — теперь с рабочим задним гидровыходом для самосвальных прицепов, рабочим шноркелем, 4-ступенчатой раздаткой, пятью зонами покраски и собственными звуками клаксона и ручника.

**На станции пять машин.** Все четыре прежних ID сохранены для совместимости сейвов, добавлена пятая спецверсия (`dq_g350d_crane`):

| Машина | Отличия |
| --- | --- |
| Station Wagon 4.5 | Компактный 4×4: наклонная защита, короткая первая передача, шины 900 мм, рация 24 В и шильдик 4.5 t в салоне. Прежний ID (`dq_station_wagon45`). |
| High Trail | Лифтованный 4×4 (+17 см над базой), широкая колея, шины 1030 мм, видимые тяги мостов, креномер и блок тумблеров. |
| Snowcat | Четыре гусеничных модуля по 37 подвижных траков на широких опорах низкого давления, плюс визуальная пробуксовка лент в грязи/снегу. Рулится как автомобиль. |
| Expedition 6×6 | Три ведущих моста, задний балансир (±7°), рама +1,18 м, задняя лестница на багажник, панель CTIS и расширенная сцепка (`screener`, `wheeled_crusher`). |
| 6×6 Recovery Crane | Двухдверное шасси-кэб с рабочим гидравлическим КМУ (поворот, стрела, телескоп, свободный крюк и телеметрия груза `2,8 т`), телескопическими аутригерами и домкратами, бортовой платформой `[deck]`, инструментальным ящиком, лебёдкой и сцепкой HQ (`screener`, `wheeled_crusher`). |

### Салон, открываемые панели и механики движка

- **Интерьер W464 от первого лица** во всех 5 машинах: утилитарная торпедо, поручень пассажира, круглые дефлекторы, 3 кнопки блокировок, живые стрелки спидометра и тахометра (`cab.luau`), живые педали газа и тормоза, рычаг 9G-Tronic с анимацией правой руки водителя, 3 настоящих отражающих зеркала (`slot = 11`), рабочие дворники, качающийся брелок зажигания и ремни на стойках, а также контрольные лампы ручника и маяка.
- **Открывающиеся капот, передние двери и задняя дверь (боковой ящик на кране):** плавно открываются и из кабины (`O / H / V / G`), и пешком снаружи через внешние панели — даже с заглушённым двигателем. Под капотом собран полный 3D моторный отсек рядного дизеля **OM 656** (блок, рампа Common Rail, турбина, интеркулер, подвод шноркеля, вентилятор радиатора, два АКБ 24 В).
- **Пять зон покраски** (`bodywork`, `fenders`, `bumpers`, `rack`, `rims`), светящаяся оптика (`slot = 6` фары, ПТФ, люстры на крыше, фонари BA06 и задний ход; `slot = 7` маяк на крыше и поворотники на крыльях), качающиеся буксирные проушины, проходимые поверхности (`.walk.toml`) и 2-уровневый LOD (`.coarse`).

### Установка

Подпишитесь в [Мастерской Steam](https://steamcommunity.com/sharedfiles/filedetails/?id=3862313240) или при закрытой игре распакуйте папку `dq_g350d_45` целиком (32 файла) в `%APPDATA%\Dirt Town\<ваш аккаунт>\mods`. Не включайте одновременно локальную и Workshop-копии. В меню «Моды» включите **G 350 d | Station Wagon 4.5 Pack** и выберите любую из пяти машин на станции. Загрузчик и сторонние моды не требуются. Если установлен Mod Economy, он может назначить цену.

| Клавиши | Действие |
| --- | --- |
| W / S · A / D · Пробел · P | Движение · поворот · тормоз · ручник |
| 1 – 4 | 4-ступенчатая раздаточная коробка (пониженные/повышенная) |
| T · X / Z (PgUp/PgDn на кране) | Сцепка прицепа / HQ · задний гидровыход прицепа |
| R / F · M · B | Передняя лебёдка · двухтональный клаксон · проблесковый маяк |
| O · H · V · G | Капот · левая дверь · правая дверь · задняя дверь / ящик (также пешком снаружи) |
| X / Z · ←/→ · ↑/↓ · L/J · I/K · U | КМУ крана: аутригеры · поворот · стрела · телескоп · крюк · датчик груза |

**Save-Guard и проверки:** обновление сохраняет ID пакета `dq_g350d_sw45` и все четыре прежних ID; загрузчик `dirttown.exe` штатно переносит машины из старых сейвов при добавлении слотов состояния. Перед обновлением сделайте резервную копию. Перед удалением уберите тросы/цепи, отцепите прицепы, верните все машины на станцию и сохранитесь. Проверено в Dirt Town `0.2.0` (загрузка ревизии 7, все 5 машин на станции, аудио, ноль предупреждений валидатора и биндов, код выхода `0`, Save-Guard `34/34`) и полным оффлайн-набором (`7/7` тестов Lupa/геометрии/клиренса, `32/32` байт-идентичных файла без SIMD). Живая езда под нагрузкой, подъём тяжёлого груза краном в мире, ручной запуск старого сейва в игре и живой 2-игровой кооператив по дверям отдельно **не** прогонялись (синхронизация дверей построена на нативном реплицируемом `[[value]]`).

Неофициальный проект. Геометрия создана с нуля по фотографии; код подготовлен с помощью ИИ (Боб, Gemini 4 Neon / GPT-6.3 Astra) под руководством druidqwerty. Иллюстрации — рендеры Blender 5.3; корпус лебёдки, крюк и пульт дополнительно отрисовывает игра. Права на товарные знаки принадлежат владельцам.

© 2026 druidqwerty. Лицензия MIT.
