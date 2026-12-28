## G 350 d Expedition Pack · 1.3.2 (revision 10)

- Fixed script calls that left the crane, blade and trailer jack without working hydraulic controls. Plow tilt uses **J / L**. The trailer jack stops within 2 mm of the top; a failed coupling read no longer restarts it after a manual override.
- Corrected the tipper’s cab-to-bed collision clearance and reshaped the trailer’s rear beam to clear both ramps through their full sweep. Removed the custom parking brake sound from all seven trucks; the brake and dashboard lamp remain.

**Manual update:** Close the game, back up your save and move the old local `dq_g350d_45` folder outside `mods`. Extract that folder from `DirtTownG350d-v1.3.2.zip` into `%APPDATA%\Dirt Town\<account>\mods` (53 files). Do not combine local and Workshop copies. The package and all eight item IDs are unchanged.

**Verification:** Data, geometry and Lua tests passed. The rebuilt files matched all 53 packaged files. Both ramps cleared the beam at 481 angles. Static compatibility and isolated menu loading (`mod: loaded 'dq_g350d_sw45' 10`) are confirmed on Steam `staging5` (Dirt Town 0.2.0 `d92831bb5c11`, build 27700264, format 2: 53 files, 26/26 Luau APIs present). Driving, equipment under load, and co-op on `staging5` still need in-game checks.

Copyright © 2026 druidqwerty. MIT.

---

## G 350 d Expedition Pack · 1.3.2 (ревизия 10)

- Исправлены вызовы скриптов, из-за которых не работала гидравлика крана, отвала и домкрата трала. Перекос отвала — **J / L**. Домкрат останавливается в 2 мм от верхней точки. После ручной отмены сбой чтения сцепки больше не запускает его повторно.
- Исправлен зазор между коллизиями кабины и кузова самосвала. На задней балке трала сделан скос: обе рампы проходят весь ход без пересечения с балкой. На семи машинах убран дополнительный звук ручника. Сам тормоз и лампа на панели остались.

**Ручное обновление:** Закройте игру, сохраните резервную копию мира и перенесите старую локальную папку `dq_g350d_45` за пределы `mods`. Из `DirtTownG350d-v1.3.2.zip` распакуйте одноимённую папку в `%APPDATA%\Dirt Town\<аккаунт>\mods` (53 файла). Не совмещайте локальную копию с подпиской. ID пакета и всех восьми позиций сохранены.

**Проверки:** Прошли проверки данных, геометрии и Lua. После пересборки совпали все 53 файла. Обе рампы прошли проверку в 481 положении. Статическая совместимость и загрузка пака на старте (`mod: loaded 'dq_g350d_sw45' 10`) подтверждены на ветке Steam `staging5` (Dirt Town 0.2.0 `d92831bb5c11`, build 27700264, format 2: 53 файла, 26/26 Luau API на месте). Заезд, работу под нагрузкой и кооператив на `staging5` ещё нужно проверить в игре.

© 2026 druidqwerty. Лицензия MIT.
