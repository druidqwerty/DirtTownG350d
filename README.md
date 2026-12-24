# Mercedes-Benz G 350 d Station Wagon 4.5 · Dirt Town

[![LrgPP on Boosty](https://raw.githubusercontent.com/druidqwerty/DirtTownG350d/8c3ca38cad249433101996da44c5ddcf8cc463c0/docs/banner.png)](https://boosty.to/lrgpp)

**v1.0.3 · Dirt Town 0.2.0 · Format 2** — [Русский](#русский) · [Steam Workshop](https://steamcommunity.com/sharedfiles/filedetails/?id=3862313240) · [Release ZIP](https://github.com/druidqwerty/DirtTownG350d/releases/tag/v1.0.3)

![G 350 d — model render](https://raw.githubusercontent.com/druidqwerty/DirtTownG350d/v1.0.3/preview/front.png)

## English

Move the game's own mobile HQ to your next job with a four-seat 4×4. The rear pin accepts the Forward Station, the standard trailer and the bale trailer. The front winch has a 30 m line and a 54 kN rating. The olive body can be repainted. A snorkel, skid plate, two spares and an expedition rack complete the build.

**Changes in 1.0.3:** the grille badge sits 80 mm lower than in 1.0.2. The diesel voice is trimmed by 1.94 dB, with a softer mechanical top end, a damped exhaust and a quiet driveline layer. The included `engine_load.luau` script smooths the audible load only. Camera positioning stays with Dirt Town. No separate surround channels, external audio files or game-wide changes. To compare, try idle, light throttle, a loaded climb and coasting from inside and outside the cab.

### Install once

Subscribe in [Steam Workshop](https://steamcommunity.com/sharedfiles/filedetails/?id=3862313240) or manually extract the complete five-file `dq_g350d_45` folder (including `engine_load.luau`) into `%APPDATA%\Dirt Town\<your account>\mods` with the game closed. Check `mods\dq_g350d_45\mod.toml` is one level below `mods`. Enable **G 350 d Station Wagon 4.5** in Mods, then look for **Mercedes-Benz G 350 d Station Wagon 4.5** at the station. Do not keep local and Workshop copies enabled together. No extra loader, DLL or other mod required. Separate economy mods can affect the price.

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

The [real Station Wagon 4.5](https://media.mercedes-benz.com/en/article/3e16e7bc-b8fd-4f34-8fe0-940e703b8588) is a reinforced G 350 d; 4.5 denotes the gross weight in tonnes. Vehicle settings are gameplay choices, not a manufacturer specification. Unofficial fan project; not affiliated with Mercedes-Benz AG or Skyturns. AI-assisted design and Python code by Bob (GPT-6.3 Astra) under druidqwerty's direction. Original geometry from a reference photo. No extracted game assets. Public workshop examples consulted for file conventions: 3855784152, 3860290773 and 3857075806. Gallery pictures are Blender renders; the game adds its own winch housing, hook and remote.

Python 3.10 with pip, NumPy 1.26.2 and Lupa 2.8: `python tools/build.py`, `python tools/check.py`, `python tools/check_load.py`, then `python tools/package_mod.py`. Optional: Blender 5.3 runs `tools/preview.py` to inspect the packed mesh. The MIT license covers original contributions; trademark rights are not granted.

Copyright © 2026 druidqwerty. MIT.

## Русский

Перевезите мобильный штаб HQ к следующему участку работ. У G 350 d четыре места, полный привод, девятиступенчатый автомат и передняя лебёдка на 54 кН с тросом 30 м. Кузов можно перекрасить. На крыше — экспедиционный багажник с запаской, вторая запаска — на задней двери.

**В этой сборке** передняя эмблема на 8 см ниже, чем в 1.0.2. Усиление звука дизеля снижено на 1,94 дБ. Приглушены стук, клапаны и свист турбины, перенастроены впуск и выхлоп. Шум трансмиссии зависит от скорости. Скрипт `engine_load.luau` плавно меняет только звучание под нагрузкой, не тягу. Позиционирование остаётся штатным, настройки всей игры не меняются. Для сравнения послушайте холостой ход, разгон, подъём с HQ и сброс газа из кабины и снаружи.

**Установка:** подпишитесь в [Мастерской Steam](https://steamcommunity.com/sharedfiles/filedetails/?id=3862313240) или при закрытой игре распакуйте папку `dq_g350d_45` целиком в `%APPDATA%\Dirt Town\<ваш аккаунт>\mods`. Нужны все пять файлов, включая `engine_load.luau`. Не включайте две копии одновременно. В меню «Моды» включите **G 350 d Station Wagon 4.5** и выберите Mercedes-Benz на станции. Загрузчик и сторонние моды не требуются. Если установлен Mod Economy, он может назначить цену.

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
