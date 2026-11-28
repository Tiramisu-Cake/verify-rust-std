# REV2 закрытие general Wide и stable u64 на N32 · ревью

## R1

Независимое ревью (Claude, `smallsort-reviewer`) 2026-11-28. **GO_WITH_NITS**, блокеров нет; один should-fix — текст риска в handoff. Пины: Std `650d8aa728c9d508acad6ecaecd3a4f10fa74f0b` / tree `0b64ec3541`, parent `88d05a138c`; Control `33a2aa9bfe67aaa16b64ed905774efe646d02c3b` / tree `b5f8cea6e633b9b439488637b12ad9d542397e94`, parent `79a5ec2fb8`; review-trigger `c6b66f319232d9ecde2aa27d0a9e8ec2979eadc7`, тот же tree, sole parent `467af9cb8d`. CI-REQUEST `f756bcbf…`, roster `e09400ca…`, bindings `14499e80…`, bundle `52874345…` (100 400 байт, один HEAD `650d8aa728`, prerequisite `dab03cf510`, 38 коммитов, `git bundle verify` проходит), relay `c8b4c070…` (байты как в `79a5ec2fb8`) — пересчитаны. Задание g0 `dfb51e90a8` + решение координатора `83d9fbff5f`, handoff `a366fa9f0b`.

1. Should-fix (`HANDOFF.md:174–176`). Экстраполяция риска Wide занижена. Рост пика CBMC N14→N16 — 228 244 KiB (≈111 MiB на запись, не 114); линейно к N32 — 5 312 480 KiB ≈ 5,07 GiB. Не указан cold wall, самый жёсткий предел: 62,5 → 85,6 с (≈11,6 с на запись), линейно ≈ 270 с при пределе 180 с. Оценка 127 с VT уже выше 120 с, а текст называет риском только RSS. «Верхняя оценка» не обоснована: в N16 литеральная CNF почти равна символьной (ledger 324), вызовы `insert_tail` растут с i ≤ 7 до i ≤ 15, рост может быть сверхлинейным (оценка ревьюера ≈ 6 GiB и VT > 180 с). Итог: слот Wide почти наверняка закончится OPEN по cold, VT или RSS независимо от передачи; relay этого не меняет. Исправить текст, добавить cold, убрать «верхнюю оценку».
2. Nit (`HANDOFF.md:60`). «24 ранних возврата на тип» верно для Wide (12 на половину), для u64 — 16 (8 на половину); строка геометрии roster верна.
3. Nit. Основание relay — stock-pipe RSS_LIMIT N16 (46081825138: группа 4 363 080 KiB, CBMC 3 487 572) — в таблице риска не процитировано. Пик CBMC там почти равен N16 на relay (3 486 528): relay снимает только буферизацию Kani, что подкрепляет п. 1.
4. Nit (`rev2_gen_stable_n16_pilot.rs:2718`). У `v[8] ^= 1u64;` нет комментария `// S[7]`; соглашение об индексах описано только в handoff и `request.py`.

Проверено и в порядке: Std append-only (старый файл — побайтный префикс, другая правка — check-cfg `Cargo.toml:83`, blob `smallsort.rs` `0b77c3dbb3`, фикстура равна срезу модуля от `:2594`, вероятных ошибок rustc нет). Relay: roster STOCK_PIPE, STOCK_PIPE, STDOUT_RELAY, `STDOUT_RELAY.slot` — слот Wide; `load()` (`request.py:675`), `measure_slot` (`run.py:698–712`) и `report.profile` (`report.py:170`, relay COMPLETE, receipt COMPLETE, frozen STDOUT_RELAY) это обеспечивают; «plain singleton» означает plain Proof. Левый S8: `sort8_stable(s, d, d.add(32))` = `:299` при len=32, вход v[1..9], выход D[0..8], tmp D[32..40], frame D[8..32)/D[40..48) и весь V34. Контроль u64: D48, проверка `:286` проходит; литерал 0xff55ff55 → 0xffffff00 → после порчи 0xffffff80, 24 единицы, порядок сохранён, единственный отказ — MULTIPLICITY. Контроль Wide — точная копия шаблона N14 (`:1888–1941`), Python-модель маршрута воспроизводит EXPECTED, обмен v[2]/v[3] (метки 3 и 17 из разных половин) ломает только stability. Все циклы ≤ 32 итераций при unwind 36. Таблица офлайн-связей: смещения и карты адресов верны, разбор `:725`/`:730` верен, у rel15 ровно один `assume` (`:2108`/`:2186`), всё помечено как довод. Часы: job 100 мин, measure 16 мин, pins 10 мин, последние старты 3300/3505/3710; cap фикстуры relay 24 MiB сохранён. Слот Wide идёт последним, reap подтверждается, типы оцениваются по своим слотам — для u64 безвреден. Гигиена трёх коммитов в порядке. Suite 188/188 за 84,8 с.

NOT_RUN: rustc/Kani/CBMC; `smallsort-session review check`; три прогона со сдвигом часов; `pins`/`sources` `run.py`; сквозной прогон relay.

Решение координатора: GO, [REV2-GEN-STABLE-N32-CLOSURE-GO.md](REV2-GEN-STABLE-N32-CLOSURE-GO.md). Слот Wide запускается как замер: ожидаем OPEN, его разбивка по пределам нужна для выбора следующего контроля Wide N32. П. 1–3 — правка текста handoff после прогона, на tree не влияют; п. 4 — в следующей правке модуля.

## R2 · FIX1 (handoff d6546888ea)

Прогон R1 `46157866926/1` остановился до первого корня: SETUP_ERROR на OVERLAY_DISCOVERY. Cfg-off `kani list` шёл 1 484 с, cfg-on убит дедлайном prepare после 1 319 с. Прогон засчитан как 0.

Тот же `smallsort-reviewer`, 2026-11-28. **GO**, блокеров и should-fix нет. Пины пересчитаны:
- Std FIX1 `87cc0db517d545dc4ee101b01bdb1ee13a7381a8` / tree `63891a4fbe`, parent `650d8aa728`.
- Control FIX1 `b0dee57b9659994c1f95886038c9df5a9b233895` / tree `32f74afacf4458adfa0fe143fe6d5204d0bddcbc`, parent `33a2aa9bfe`.
- Review-trigger `bee68e6fabb47ea8149caa97b869d6802a5cdb6b`, тот же tree, sole parent `467af9cb8d`.
- CI-REQUEST `98d519eb…`, roster `e09400ca…` (без изменений), bindings `80de5fff…`, relay `c8b4c070…` (без изменений).
- Bundle `fd943eec…`: 101 199 байт, один HEAD `87cc0db517`, prerequisite `dab03cf510`, 39 коммитов, `650d8aa728` предпоследний; `git bundle verify` проходит.

Гигиена трёх коммитов в порядке.

- **Часы.** В request: setup 4 200, job 7 200, план 6 075, последние старты 4 260/4 465/4 670. `run.clocks()` выводит из них все границы и проверяет их при запуске. Шкала: prepare 70:00, identity 71:00, окна до 81:15, аттестация 83:15, finish/upload-gate 88:10, upload 95:15, резерв 101:15, job 120 мин. В workflow job `timeout-minutes` 120 и prepare 72 мин; measure 16 мин (`MEASURE_SECONDS` 800), finish 6 и upload 7 мин без изменений. Худший случай по внешним timeout около 102 мин. Первый list в R1 стартовал примерно на 427 с. Два list по 1 600 с заканчиваются около 3 627 с, запас 573 с. До дедлайна каждый list может идти около 1 880 с, это на 27 % больше самого медленного замера (1 484 с).
- **Неизменность.** Лимиты на корень прежние: 120 с VT, 180 с cold, 4 GiB, резерв 2 GiB. В `LIMITS` изменились только job, план и setup. Relay только на `GEN-N32-WIDE-WITNESS-CORRUPT`. `report.py` и `results.py` вне diff; в `run.py` изменилась только цепочка bundle.
- **Отказ от параллельных list обоснован.** Пик одного list 5,51–5,81 GiB; на раннере около 14,3 GiB доступно. Два list с резервом 2 GiB заняли бы 13,0–13,6 GiB. Общий target dir не помогает из-за разных RUSTFLAGS. Без cfg-off list пропала бы проверка 193 исторических записей.
- **Правки R1 п. 1–4 внесены.**
- **Std diff — одна строка `:2718`.** Номера строк не сдвинулись, blob `smallsort.rs` `0b77c3dbb3`, фикстура равна модулю от `:2594`.
- **Новый gate `check_n32_closure_fix1_layout` (`request.py:944`) корректен.** Он отвергает пустой diff, правку `Cargo.toml`, правку обоих файлов, новый файл и смену типа. Отвергается и мутация без комментария.
- **Diff Control.** Изменены workflow (два timeout), CI-REQUEST, фикстура, `request.py`, `run.py` (цепочка), bundle и `test_run.py`.
- **Suite.** 189/189 за 85,2 с.

Nit, необязательный: довод против параллельных list не упоминает cap `setup_kib` 10 GiB на list. Два list в одной группе (около 11 GiB) упёрлись бы в него сами по себе.

NOT_RUN: rustc, Kani, CBMC; `review check`; прогоны со сдвигом часов; `pins` и `sources`; сырые логи CI.

Решение координатора: GO на FIX1 — см. [REV2-GEN-STABLE-N32-CLOSURE-GO.md](REV2-GEN-STABLE-N32-CLOSURE-GO.md), раздел FIX1.
