# Mercedes-Benz G 350 d Station Wagon 4.5 · Dirt Town

[![LrgPP on Boosty](https://raw.githubusercontent.com/druidqwerty/DirtTownG350d/8c3ca38cad249433101996da44c5ddcf8cc463c0/docs/banner.png)](https://boosty.to/lrgpp)

**v1.1.0 · Dirt Town 0.2.0 · Format 2** — [Русский](#русский) · [Steam Workshop](https://steamcommunity.com/sharedfiles/filedetails/?id=3862313240) · [Release ZIP](https://github.com/druidqwerty/DirtTownG350d/releases/tag/v1.1.0)

![Four G 350 d models — Blender renders](https://raw.githubusercontent.com/druidqwerty/DirtTownG350d/v1.1.0/preview/fleet.jpg)

## English

Move the game's own mobile HQ to your next job with a four-seat 4×4. The rear pin accepts the Forward Station, the standard trailer and the bale trailer. The front winch has a 30 m line and a 54 kN rating. The olive body can be repainted. A snorkel, skid plate, two spares and an expedition rack complete the build.

**Choose one of four vehicles at the station.** Each gets the same rear pin, winch, load-responsive diesel sound and W464-style horizontal tail lights. The white reversing light is on the right; the red fog lens on the left is decorative.

| Model | What changes |
| --- | --- |
| Station Wagon 4.5 | 4×4, sloping skid plate, shorter first gear, 900 mm tyres. Same vehicle ID as before. |
| High Trail | Lifted 4×4 with a 170 mm higher body than the new base model, wider stance and 1,030 mm tyres. |
| Snowcat | Four animated 37-shoe track modules on wide low-pressure road-wheel contacts. The front pair follows the direction of travel and holds its angle at rest. No pivot turns. |
| Expedition | 6×6 with three powered axles, rear tandem and two extra equipment bays. 1.18 m longer than the base. |

Roof gear and side lockers are cosmetic. The three conversions are original off-road builds, not factory specifications.

### Install once

Subscribe in [Steam Workshop](https://steamcommunity.com/sharedfiles/filedetails/?id=3862313240) or manually extract the entire `dq_g350d_45` folder (14 files) into `%APPDATA%\Dirt Town\<your account>\mods` with the game closed. Check `mods\dq_g350d_45\mod.toml` is one level below `mods`. Enable the **G 350 d | Station Wagon 4.5 Pack** in Mods and look for the four G 350 d entries at the station. Do not keep local and Workshop copies enabled together. No extra loader, DLL or other mod required. Separate economy mods can affect the price.

| Default | Action |
| --- | --- |
| W / S · A / D | Drive · steer |
| Space · P | Brake · toggle parking brake |
| T | Couple / release the rear hitch |
| R / F | Reel in / pay out from the seat |

**HQ:** obtain the stock trailer separately. Line up the pin below the spare with the drawbar eye, stop and press T. Raise the support leg before moving. Park on level ground and lower it before releasing. This mod does not add a second spawn menu.

**Recovery:** take the front hook on foot and use the prompt at a recovery eye or a standing tree. Reel from the seat or pick up the remote on the left front wing. On foot, use the trailer-jack control away from the trailer leg. The game's chain-stow action returns the line.

**Save-Guard:** adding the vehicle does not edit your existing saves. Back up first. Before removal, stow the rope, detach the trailer, return the car to the station and save without a deployed car. Removing a deployed mod vehicle from an existing world is not verified. Co-op and heavy towing have not been independently stress-tested. Check `%APPDATA%\Dirt Town\<your account>\log` for `dq_g350d_sw45` if missing.

### Build & credits

The [real Station Wagon 4.5](https://media.mercedes-benz.com/en/article/3e16e7bc-b8fd-4f34-8fe0-940e703b8588) is a reinforced G 350 d; 4.5 denotes the gross weight in tonnes. Vehicle settings are gameplay choices, not a manufacturer specification. Unofficial fan project; not affiliated with Mercedes-Benz AG or Skyturns. AI-assisted design and Python code by Bob (GPT-6.3 Astra) under druidqwerty's direction. Original geometry from a reference photo. No extracted game assets. [Mercedes-Benz rear view](https://ggb.mercedes-benz.com/fileadmin/user_upload/content/Basisfahrzeug_BR464/01_Station-Wagen/BG_G_BA06_CGI_04.jpg) consulted for lamp layout. Public Workshop examples consulted for conventions: 3855784152, 3860290773, 3857075806, 3855990594 and [RAM 1500 TRX Tracked](https://steamcommunity.com/sharedfiles/filedetails/?id=3856264517). The track meshes and animation controller were written for this mod, with no donor files or runtime dependencies. Gallery pictures are Blender renders; the game adds its own winch housing, hook and remote.

Python 3.10 with pip, NumPy 1.26.2 and Lupa 2.8: `python tools/build.py`, `python tools/check.py`, `python tools/check_load.py`, `python tools/test_crawler.py`, `python tools/check_skid.py`, then `python tools/package_mod.py`. Optional: Blender 5.3 runs `tools/preview.py` to inspect the packed mesh. The MIT license covers original contributions; trademark rights are not granted.

Copyright © 2026 druidqwerty. MIT.

## Русский

Перевезите мобильный штаб HQ к следующему участку работ. У G 350 d четыре места, полный привод, девятиступенчатый автомат и передняя лебёдка на 54 кН с тросом 30 м. Кузов можно перекрасить. На крыше — экспедиционный багажник с запаской, вторая запаска — на задней двери.

**На станции четыре машины.** У всех одинаковое управление, сцепка для HQ, передняя лебёдка, звук дизеля с плавной реакцией на нагрузку и горизонтальные фонари W464. В бампере справа — рабочий свет заднего хода, слева — декоративная красная противотуманка.

| Машина | Отличия |
| --- | --- |
| Station Wagon 4.5 | Базовый 4×4: наклонная защита снизу, короткая первая передача и шины 900 мм. Прежний идентификатор сохранён. |
| High Trail | Лифтованный 4×4, кузов на 17 см выше обновлённой базы, широкая колея, шины 1030 мм. |
| Snowcat | Четыре гусеничных модуля по 37 подвижных траков. Физика опирается на широкие колёса низкого давления. Передние тележки поворачиваются в движении и сохраняют угол при остановке. Разворота на месте нет. |
| Expedition | 6×6 с тремя ведущими мостами и задней балансирной тележкой. Кузов длиннее на 1,18 м. |

Ящики, боковые отсеки и доски на крыше декоративные. Три дополнительные версии — авторские переделки для бездорожья, а не заводские комплектации.

**Установка:** подпишитесь в [Мастерской Steam](https://steamcommunity.com/sharedfiles/filedetails/?id=3862313240) или при закрытой игре распакуйте папку `dq_g350d_45` целиком в `%APPDATA%\Dirt Town\<ваш аккаунт>\mods`. Нужны все 14 файлов. Не включайте две копии одновременно. В меню «Моды» включите **G 350 d | Station Wagon 4.5 Pack** и выберите одну из четырёх машин на станции. Загрузчик и сторонние моды не требуются. Если установлен Mod Economy, он может назначить цену.

| Клавиши | Действие |
| --- | --- |
| W / S · A / D | Движение · поворот |
| Пробел · P | Тормоз · ручник |
| T | Сцепить или отцепить прицеп |
| R / F | Смотать или выдать трос из кабины |

**HQ:** возьмите штатный штаб отдельно. Совместите палец под запаской с проушиной дышла, остановитесь и нажмите T. Поднимите опору перед движением. Для отцепления остановитесь на ровной площадке и опустите опору. Также подходят обычный прицеп и прицеп для тюков. Меню выдачи техники остаётся штатным.

**Лебёдка:** пешком возьмите крюк на бампере. Закрепите его по подсказке на проушине или стволе дерева. Управляйте из кабины или возьмите пульт на левом переднем крыле. Пешком для пульта действует управление опорой прицепа — отойдите от опоры. Для возврата троса используйте команду уборки цепи.

**Save-Guard:** добавление мода не изменяет существующие сохранения. Сначала сделайте резервную копию. Перед удалением уберите трос, отцепите прицеп, верните автомобиль на станцию и сохранитесь без машины на карте. Удаление при оставленной в мире машине не проверено. Кооператив и буксировка под предельной нагрузкой отдельно не испытывались. Если машины нет, поищите `dq_g350d_sw45` в `%APPDATA%\Dirt Town\<ваш аккаунт>\log`.

Неофициальный проект. Геометрия создана с нуля по фотографии; код подготовлен с помощью ИИ (Боб, GPT-6.3 Astra) под руководством druidqwerty. Иллюстрации — рендеры модели, а корпус лебёдки, крюк и пульт дополнительно отрисовывает игра. Параметры адаптированы для игры. Права на товарные знаки принадлежат владельцам.

© 2026 druidqwerty. Лицензия MIT.
