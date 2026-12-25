## G 350 d Station Wagon 4.5 Pack · 1.2.0 (rev 7)

**One subscription, five vehicles — full W464 first-person cabin, opening panels + OM 656 engine bay, and the new 6×6 Recovery Crane.** All four existing IDs (`dq_station_wagon45`, `dq_g350d_lift`, `dq_g350d_tracks`, `dq_g350d_6x6`) stay unchanged for save compatibility, plus the new fifth unit `dq_g350d_crane`.

### Highlights
- **New 5th vehicle — G 350 d 6×6 | Recovery Crane (`dq_g350d_crane`):** 2-door chassis-cab with working hydraulic knuckle-boom crane (slew, boom, telescope, plumb-hanging gimbal hook, `machine.chain_pull()` load telemetry with `2.8 t` overload toast), sequenced telescopic outriggers & ground-sensing vertical jacks, flatbed `[deck]`, side rigging locker, front 54 kN winch and rear HQ hitch (`forward_station`, `trailer`, `bale_trailer`, `screener`, `wheeled_crusher`).
- **Full first-person W464 cabin across all 5 vehicles:** utilitarian dash, grab handle, turbine vents, 3 diff-lock switches, animated speedometer/tachometer needles (`cab.luau`), live brake/throttle pedals, 9G-Tronic shifter animated by the driver's right hand, 3 real reflective mirrors (`slot = 11`), working windshield wipers, hanging ignition key fob & B-pillar seatbelts, parking-brake & beacon dashboard telltales, and per-variant cockpit gear.
- **Opening hood, front doors & rear door (side tool locker on Crane):** smooth toggle animation from both inside the cab (`O / H / V / G`) and on foot via external walk-up panels (works with engine off, driven by replicated `[[value]]` state). Reveals a full 3D **OM 656** inline-6 diesel engine bay under the hood.
- **Native Dirt Town 0.2.0 mechanics, audio & LOD:** working snorkel intake (`[[engine]] flood`), 4-range transfer case (`1–4`, `range_box = true`), rear trailer hydraulic outlet (`X / Z`, `PageUp / PageDown` on Crane), soil lugs (`keyed`), low-speed visual Snowcat track slip, swinging front/rear tow rings, 5 independent paint zones (`bodywork`, `fenders`, `bumpers`, `rack`, `rims`), emissive night optics (`slot = 6/7`), procedural 16-bit PCM mono WAVs for dual-tone Mercedes horn (`M`) & mechanical handbrake click, auto-generated `.walk.toml` hulls and 2-level `.coarse` (`DIGC v1`) LODs.
- **Geometry fixes:** rerouted exhaust tailpipe inboard of rear tyres, added exposed solid-axle tie-rods/Panhard/radius arms on lifted variants, rear roof ladder on 6×6 Expedition, and slim tubular stone-guard cages over the fender turn pods.

### Install & Verification
[Steam Workshop](https://steamcommunity.com/sharedfiles/filedetails/?id=3862313240) updates automatically. Manual install: back up your saves, close the game and extract `dq_g350d_45` (32 files) from `DirtTownG350d-v1.2.0.zip` into `%APPDATA%\Dirt Town\<account>\mods`. Do not enable both local and Workshop copies.

- **Verified:** Dirt Town `0.2.0` live launch (rev 7 loaded, all 5 vehicles listed at station, audio loaded, 0 validator/binding warnings, `exit: code 0`, Save-Guard `34/34` SHA-256), `7/7` offline test suites (Lupa `cab`/`doors`/`crane`/`engine_load`/`crawler`, DIGM v4/DIGC v1/walk/WAV validation, 5-vehicle tyre & track clearance checks, `32/32` byte-identical rebuild without SIMD), and `dirttown.exe` graceful state-slot handling on existing saves (`flower_hill.4.save` preserves deployed IDs).
- **Not verified interactively:** in-world driving under load, live physical crane lifting in-world, manual in-world loading of an old save, and live 2-player co-op door synchronization (built on native replicated `[[value]]`).

Copyright © 2026 druidqwerty. MIT.

---

## G 350 d Station Wagon 4.5 Pack · 1.2.0 (ревизия 7) — русский

**Одна подписка, пять машин — полноценный салон W464 от первого лица, открывающиеся капот и двери с мотором OM 656 и новая спецверсия 6×6 Recovery Crane.** Все четыре прежних ID сохранены для совместимости сейвов, добавлена пятая машина `dq_g350d_crane`.

### Главное в обновлении
- **Новая 5-я машина — G 350 d 6×6 | Recovery Crane (`dq_g350d_crane`):** двухдверное шасси-кэб с рабочим гидравлическим КМУ (поворот, подъём, телескоп, свободный крюк на кардане, телеметрия груза `machine.chain_pull()` с предупреждением о перегрузе `> 2,8 т`), последовательными телескопическими аутригерами и домкратами с автостопом по грунту, бортовой платформой `[deck]`, боковым ящиком оснастки, передней лебёдкой 54 кН и задней сцепкой HQ (`forward_station`, `trailer`, `bale_trailer`, `screener`, `wheeled_crusher`).
- **Детальный салон W464 от первого лица во всех 5 версиях:** торпедо, поручень, круглые дефлекторы, 3 кнопки блокировок, живые спидометр и тахометр (`cab.luau`), живые педали, анимированный рычаг КПП, 3 настоящих отражающих зеркала (`slot = 11`), рабочие дворники, брелок зажигания и ремни, контрольные лампы ручника/маяка и уникальное оснащение кабины для каждой версии.
- **Открывающиеся капот, передние двери и задняя дверь (боковой ящик на кране):** работают плавно из кабины (`O / H / V / G`) и пешком через внешние панели даже с заглушённым мотором (репликация через `[[value]]`). Под капотом — полноценный 3D дизель **OM 656** (блок, рампа, турбина, интеркулер, подвод шноркеля, вентилятор, 2× АКБ 24 В).
- **Нативные механики, озвучка и LOD:** рабочий шноркель (`[[engine]] flood`), 4-ступенчатая раздатка (`1–4`), задний гидровыход прицепа (`X / Z`, `PageUp / PageDown` на кране), грунтозацепы `keyed`, визуальная пробуксовка лент Snowcat, качающиеся буксирные проушины, 5 зон покраски (`bodywork`, `fenders`, `bumpers`, `rack`, `rims`), светящаяся ночная оптика (`slot = 6/7`), процедурные WAV-звуки двухтонального клаксона (`M`) и трещотки ручника, автогенерируемые `.walk.toml` и 2-уровневый LOD `.coarse` (`DIGC v1`).
- **Геометрия:** выхлопная труба уведена внутрь от задней шины, на лифтованных версиях добавлены тяги Панара/клюшки/рулевые тяги мостов, задняя лестница на 6×6 Expedition и аккуратные трубчатые решётки поворотников на крыльях.

### Установка и проверки
[Мастерская Steam](https://steamcommunity.com/sharedfiles/filedetails/?id=3862313240) обновится автоматически. Для ручной установки сделайте копию сохранений, закройте игру и распакуйте `dq_g350d_45` (32 файла) из `DirtTownG350d-v1.2.0.zip` в `%APPDATA%\Dirt Town\<аккаунт>\mods`. Не включайте две копии одновременно.

- **Проверено:** живой запуск Dirt Town `0.2.0` (загружена ревизия 7, все 5 машин на станции, аудио, 0 предупреждений валидатора/биндов, код выхода `0`, Save-Guard `34/34`), `7/7` оффлайн-тестов (Lupa `cab`/`doors`/`crane`/`engine_load`/`crawler`, валидатор DIGM v4/DIGC v1/walk/WAV, зазоры колёс и гусениц на всех 5 машинах, `32/32` байт-идентичных файла без SIMD) и штатная обработка изменённых слотов состояния загрузчиком сейвов `dirttown.exe`.
- **Не проверено в живой игровой сессии:** езда под нагрузкой, физический подъём груза краном в мире, интерактивная загрузка старого сейва и живой 2-игровой кооператив по дверям (синхронизация построена на штатном реплицируемом `[[value]]`).

© 2026 druidqwerty. Лицензия MIT.
