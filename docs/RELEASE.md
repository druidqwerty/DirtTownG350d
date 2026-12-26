## G 350 d Station Wagon 4.5 Pack · 1.3.0 (rev 8)

**One subscription, eight units (7 vehicles + 1 hydraulic ramp trailer) — adding the 6×6 Heavy Tipper, 4×4 Utility Plow with live in-cab grade monitor, Expedition Ramp Trailer, and fleet-wide live solid axles, spinning driveshafts, walking tandem beams, hydraulic hoses & new procedural audio.** All five existing vehicle IDs (`dq_station_wagon45`, `dq_g350d_lift`, `dq_g350d_tracks`, `dq_g350d_6x6`, `dq_g350d_crane`) stay unchanged for save compatibility.

### Highlights
- **New 6th unit — G 350 d 6×6 | Heavy Tipper (`dq_g350d_tipper`):** 2-door 6×6 chassis-cab dump truck with real soil-bearing steel hopper bed (`[[container]]`, `sells = true`), gravity-swinging removable `[[tailgate]]`, front-mounted 4-stage chrome telescopic hoist (`[[telescope]]` clearing the bed floor across `0..52°`), flexible braided hydraulic hoses, dump-bed acoustic voice (`[[bed_voice]]` + `[[pump_voice]]` + `[[jolt_voice]]`), side tool locker, 54 kN front winch and HQ hitch (`screener`, `wheeled_crusher`).
- **New 7th unit — G 350 d 4×4 | Utility Plow (`dq_g350d_plow`):** lifted 4×4 with low-profile DIN front mounting plate (leaving the Mercedes grille star completely unobstructed), 2.46 m curved soil/snow cutting moldboard (`blade_lift` `-13..+16°`, gimbal `angle ±24°` and `tilt ±8°`, high-contrast corner marker wands), 3 hydraulic `[[pinned_ram]]` cylinders & 4 braided hoses, high-mount LED plow lamps, native `[[grade_hold]]` auto-leveling + cross-slope tilt lock driven from `plow_step.luau` with a live in-cab digital `[[screen]]` & dual LED `[[light_bar]]`, float valve (`N`), and square-blade auto-centering (`U`).
- **New 8th unit — G 350 d | Expedition Ramp Trailer (`dq_g350d_trailer`):** matching G-Class tandem off-road equipment trailer (`[tow_eye]` `like = "trailer"` at exact `0.595 m` hitch height), walkable steel `[deck]` with sloped beavertail, genuine BA06 taillights, live tandem `[[rigid_axle]]` + walking `[[beam]]`, 6 swinging steel tie-down shackles (`[rings]`), auto-retracting landing jack (`trailer_step.luau`), and hydraulic fold-down loading ramps powered directly by the towing vehicle's rear hydraulic outlet (`pump = "outlets"`).
- **Fleet-wide drivetrain, hydraulics & audio upgrade (all existing 5 + new units):** live articulating `[[rigid_axle]]` housings, spinning `[[driveshaft]]` propeller shafts, walking 6×6/trailer `[[beam]]` linkages, 4 braided `[[hose]]` lines on `6x6 Recovery Crane`, and 5 new deterministic 16-bit PCM mono WAVs (`g350d_hyd_raise.wav`, `g350d_hyd_lower.wav`, `g350d_hyd_relief.wav`, `g350d_jolt_1.wav`, `g350d_jolt_2.wav`) wired across the fleet.

### Install & Verification
[Steam Workshop](https://steamcommunity.com/sharedfiles/filedetails/?id=3862313240) updates automatically. Manual install: back up your saves, close the game and extract `dq_g350d_45` (54 files) from `DirtTownG350d-v1.3.0.zip` into `%APPDATA%\Dirt Town\<account>\mods`. Do not enable both local and Workshop copies.

- **Verified:** Dirt Town `0.2.0` live launch (`rev 8` loaded, all 7 vehicles + 1 trailer listed at station, all 7 audio toolsets loaded, 0 validator/rig/binding warnings, `exit: code 0`, Save-Guard `34/34` SHA-256), `7/7` offline test suites (`check_load`, `test_cab_doors`, `test_crane`, `test_crawler`, `test_v130`, `check`, `check_skid`), `54/54` byte-identical rebuild without SIMD (`NPY_DISABLE_CPU_FEATURES=AVX2,AVX512F,FMA3`), and visual QA across all 8 units & cover in Blender 5.3.
- **Not verified interactively:** in-world driving, soil dumping, grading under load, trailer hauling and live 2-player co-op door synchronization (built on native replicated `[[value]]`).

Copyright © 2026 druidqwerty. MIT.

---

## G 350 d Station Wagon 4.5 Pack · 1.3.0 (ревизия 8) — русский

**Одна подписка, восемь позиций (7 машин + 1 прицеп-трал) — добавлены самосвал 6×6 Heavy Tipper, снегоотвал-грейдер 4×4 Utility Plow с живым монитором уклона в кабине, экспедиционный прицеп-трал с гидравлическими рампами, а также живые мосты, вращающиеся карданы, балансиры, шланги и озвучка гидравлики и ударов на всём автопарке.** Все пять прежних ID машин сохранены без изменений для совместимости сейвов.

### Главное в обновлении
- **Новая 6-я единица — G 350 d 6×6 | Heavy Tipper (`dq_g350d_tipper`):** двухдверный самосвал 6×6 с настоящим стальным грузовым кузовом для сыпучих грунтов (`[[container]]`, `sells = true`), съёмным гравитационным задним бортом `[[tailgate]]`, передним 4-ступенчатым хромированным телескопическим гидроцилиндром (`[[telescope]]`, чистый зазор перед кузовом на всём ходе `0..52°`), гибкими шлангами, нативной озвучкой кузова и гидравлики (`[[bed_voice]]` + `[[pump_voice]]` + `[[jolt_voice]]`), боковым ящиком оснастки, передней лебёдкой 54 кН и сцепкой HQ (`screener`, `wheeled_crusher`).
- **Новая 7-я единица — G 350 d 4×4 | Utility Plow (`dq_g350d_plow`):** лифтованный 4×4 с низкой DIN-плитой (эмблема решётки полностью открыта), изогнутым режущим отвалом `2,46 м` (`blade_lift` `-13..+16°`, кардан `angle ±24°` и `tilt ±8°`, контрастные маркерные флажки), 3 гидроцилиндрами `[[pinned_ram]]` и 4 шлангами, верхними LED-фарами, нативным авто-грейдированием `[[grade_hold]]` (высота и поперечный уклон через `plow_step.luau`) с живым цифровым экраном `[[screen]]` и двумя LED-шкалами `[[light_bar]]` в кабине, плавающим режимом (`N`) и автоцентрированием отвала (`U`).
- **Новая 8-я единица — G 350 d | Expedition Ramp Trailer (`dq_g350d_trailer`):** фирменный двухосный экспедиционный прицеп-трал (`[tow_eye]` `like = "trailer"` на штатной высоте `0,595 м`), проходимая платформа `[deck]` со скосом, задние фонари BA06, живые оси `[[rigid_axle]]` и балансир `[[beam]]`, 6 качающихся проушин крепления груза (`[rings]`), автоподъём опорного домкрата при сцепке (`trailer_step.luau`) и гидравлические складные рампы с питанием от заднего гидровыхода тягача (`pump = "outlets"`).
- **Апгрейд трансмиссии, гидравлики и озвучки всего парка (все 5 прежних + 3 новые единицы):** живые артикулирующие мосты `[[rigid_axle]]`, вращающиеся карданы `[[driveshaft]]`, балансиры `[[beam]]` на 6×6 и прицепе, 4 гибких шланга `[[hose]]` на кране `6x6 Recovery Crane`, и 5 новых детерминированных WAV-звуков (`g350d_hyd_raise/lower/relief.wav`, `g350d_jolt_1/2.wav`) для гидравлики и ударов шасси.

### Установка и проверки
[Мастерская Steam](https://steamcommunity.com/sharedfiles/filedetails/?id=3862313240) обновится автоматически. Для ручной установки сделайте копию сохранений, закройте игру и распакуйте `dq_g350d_45` (54 файла) из `DirtTownG350d-v1.3.0.zip` в `%APPDATA%\Dirt Town\<аккаунт>\mods`. Не включайте две копии одновременно.

- **Проверено:** живой запуск Dirt Town `0.2.0` (`rev 8`, все 7 машин и 1 прицеп на станции, все 7 наборов озвучки, 0 предупреждений валидатора/рига/биндов, `exit: code 0`, Save-Guard `34/34`), `7/7` оффлайн-тестов (`check_load`, `test_cab_doors`, `test_crane`, `test_crawler`, `test_v130`, `check`, `check_skid`), `54/54` байт-идентичных файла без SIMD (`NPY_DISABLE_CPU_FEATURES=AVX2,AVX512F,FMA3`) и визуальный QA всех 8 машин и обложки в Blender 5.3.
- **Не проверено в живой игровой сессии:** езда, выгрузка грунта, планировка отвалом под нагрузкой, буксировка трала и живой 2-игровой кооператив по дверям (синхронизация построена на штатном реплицируемом `[[value]]`).

© 2026 druidqwerty. Лицензия MIT.
