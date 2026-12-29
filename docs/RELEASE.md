## G 350 d · Field Assist 1.4.0 · Revision 11

- All seven trucks get a digital km/h readout, reverse-motion and hitch indicators, and an outline showing which panels are open. **Home** or **Close all panels** at the driver's door closes the hood, front doors and rear door or locker. It does not fold equipment.
- Hold **Y** for 30% manual demand on the crane's slew, boom, telescope and hook, or on the plow's lift, angle and tilt. Hold **I / K** on the plow for 20° left / right, release to stop or use **U** to square the blade. Manual angle input takes priority.
- A missing jack position no longer counts as a stowed outrigger. The hook display will not substitute bumper pull for an unavailable hook reading. A failed precision switch cannot accelerate a tool. The trailer jack slows over its last 40 mm and respects manual input even during a hitch sensor dropout.

**Install from GitHub:** Use `DirtTownG350d-v1.4.0.zip`, not the source archives. Close Dirt Town, back up your save and move any old local pack outside `mods`. Extract `dq_g350d_45` (53 files) to `%APPDATA%\Dirt Town\<account>\mods`, then enable it in Mods. Keep only one copy active. This release is not available as a Workshop update. No DLL or external loader required.

**Compatibility:** Dirt Town 0.2.0, Steam `staging5`, build 27700264, format 2. Same package, all eight item IDs, existing control order, physics and replicated state. The new geometry is appended after all 742 existing model nodes across the fleet.

**Verification:** 62 automated tests, Lua and native Luau simulations, exported geometry and reproducibility checks. The isolated game launch registered seven vehicles and one trailer; Save-Guard confirmed unchanged player files. Not verified: driving, equipment under load, migration within a live save or multiplayer. The 2.8 t hook warning is advisory.

Copyright © 2026 druidqwerty. MIT.

---

## G 350 d · Field Assist 1.4.0 · Ревизия 11

- На всех семи машинах появилось цифровое табло: скорость в км/ч, движение назад, сцепка и схема открытых панелей. **Home** в кабине или **Close all panels** у двери водителя закрывает капот, передние двери и заднюю дверь или ящик. Навесное оборудование не складывается.
- Удерживайте **Y** для точной работы с ручными командами до 30%: на кране — поворот, стрела, телескоп и крюк, на отвале — подъём, поворот и перекос. На отвале удерживайте **I / K** для поворота на 20° влево или вправо, отпустите для остановки доводки. **U** выравнивает отвал. Ручной поворот имеет приоритет.
- При сбое датчика домкрата кран больше не считает опору убранной. Если нагрузка на крюке недоступна, вместо неё не показывается тяга за бампер. Сбой переключателя точности не разгоняет механизм. Домкрат трала замедляется на последних 40 мм и учитывает ручную команду даже при сбое датчика сцепки.

**Установка с GitHub:** Скачайте `DirtTownG350d-v1.4.0.zip`, не архив исходников. Закройте Dirt Town, сделайте резервную копию сохранения и перенесите старый набор за пределы `mods`. Распакуйте папку `dq_g350d_45` (53 файла) в `%APPDATA%\Dirt Town\<аккаунт>\mods` и включите набор в меню «Моды». Оставьте только одну активную копию. В Workshop этого обновления нет. DLL и загрузчик не нужны.

**Совместимость:** Dirt Town 0.2.0, ветка Steam `staging5`, сборка 27700264, формат 2. ID пакета и восьми позиций, порядок прежних команд, физика и передаваемое по сети состояние сохранены. Новая геометрия добавлена после всех 742 прежних узлов моделей.

**Проверки:** 62 автотеста, симуляции в Lua и Luau, проверка экспортированной геометрии и повторяемости сборки. В отдельном профиле игра зарегистрировала семь машин и прицеп. Save-Guard подтвердил неизменность файлов игрока. Езда, нагрузка, загрузка старого мира и кооператив в игре не проверены. Предупреждение о 2,8 т на крюке не блокирует подъём.

© 2026 druidqwerty. Лицензия MIT.
