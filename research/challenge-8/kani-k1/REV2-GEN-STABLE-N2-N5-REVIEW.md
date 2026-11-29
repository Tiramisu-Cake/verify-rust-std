# REV2 пакет 2 (N2–N5) stable u64 и general Wide · ревью

## R2

Независимое ревью (Claude, `smallsort-reviewer`) 2026-11-29. Пины по git: Std `a8e7677d44e74c3e4d273c9050d45431ce227591` / tree `3b68a3913d76f4653fe7244e40534bc600c453b7`, sole parent `91f79c40f4`; Control `3c0a770eb7cf444ed0e9ee941363f1bae95fd5f9` / tree `d25d80f4678b6a66e6d20de904ffe51a1480572d`, sole parent `8381f136c9`; review-trigger `11ba80e55fcd4d6950bf9714659ba61bf4d9fe64`, тот же tree, sole parent `467af9cb8d`, detached. Пересчитаны и совпали: request `31a27dc0…` (2 425 709 байт), roster `aff6d63d…` (`roster == source_bindings.n2_n5_roster`), bindings `08f12cf1…`, bundle `501be807…` (119 938 байт, `git bundle verify` rc 0, один HEAD `a8e7677d44`, prerequisite `dab03cf510`, 47 коммитов без слияний), relay `c8b4c070…`. Задание g0 `21358c39be`, handoff `ec9b6fc1eb`.

### (A) CI-пакет: GO_WITH_NITS

Блокеров и should-fix нет.

1. **Append-only.** Файл N0/N1 (blob `261ddc49`) — побайтный префикс нового (blob `8df581c6`, 265 535 байт); кроме модуля только check-cfg `Cargo.toml:91`, +488 строк; `smallsort.rs` `0b77c3dbb3`, `ptr/mod.rs` `9220ac5ab6`, `rev2_u64_n13.rs` `47c129a11d` не изменились. rustfmt `nightly-2026-11-19` rc 0. Фикстура `n2_n5_module.fixture` равна хвосту с `:6485`.
2. **Маршрут** (по исходнику). u64: `:60` → `:76` → `:81` → `:276`; Wide: `:119/:139/:189` → `:217` → `:221` → `:222` → `:261–273`. Guard `:286` проходит; при N<8 `:297` и `:308` ложны, `:314` ведёт к seed `:315/:316` (presorted 1). Fill `:328` по `1..m` и `1..r`: N2 пуст, N3 одна справа, N4 по одной, N5 одна слева и две справа. Merge — m итераций `:885/:918`; центр `:1034` только N3/N5; S4/S8 не исполняются.
3. **Литералы** (собственная модель seed/insert_tail/merge без рендера Control). u64: маски `0x0→0x2`, `0x4→0x6`, `0xc→0xe`, `0x1c→0x1e`; после `v[2]^=1` падает только `MULTIPLICITY`. Wide: `[0,1]→[1,0]`, `[0,1,2]→[1,0,2]`, `[0,2,1,3]→[2,0,1,3]`, `[0,2,1,3,4]→[2,0,1,3,4]` (метки 0 и m из разных половин); падает только `STABLE_EQUAL_KEYS`, cross-half tie достижим. Цепочки сайтов модели совпали с roster. Отказы `:6539/:6605/:6654/:6721/:6770/:6843/:6892/:6968`, колонка 9. Нет `kani::any`, `assume`, stub, `unsafe`, `ptr::`; восемь `unwind(36)`.
4. **Гейт.** `check_n2_n5_source` — побайтное равенство рендеру, затем `check_n2_n5_wide_section`/`_u64_section` заново выводят вход, устойчивый порядок, одну инверсию, маски, вызов, срез, scratch, компаратор и порядок меток против замороженной таблицы (таблица пересчитана независимо); три раскладки rustfmt разбирает `n2_n5_const_items` строгим regex с проверкой пустого остатка и длины. `check_n2_n5_copy_sites` (`request.py:4121`) требует точного равенства сайтам из pinned blob (строка, колонка, токен) — условие 2 ревью переноса выполнено. Компаратор и шесть typed-copy сверяются в `load()` с опорами N27–N28. Синтетика `test_run.py:3807` (нет seed-копии, ветка S4, неверная чётность/fill, чужой компаратор и его cover) и `test_results.py:1285` (второй отказ, отказ safety/unwind, `ERROR`, `VERIFIED`).
5. **Roster.** 8 plain, `check=None`, `replace=[]`, OB12, unwind36, `STOCK_PIPE`, 195 с; 43 cfg (42 + `n2_n5`); discovery 240 → 248.
6. **Часы.** `LIMITS` и `verify_z` побайтно как в N0/N1; latest starts 4260…5695, `planned_job_seconds` 7100; timeouts YAML 120/72/33.
7. **Production-diff к `8381f136c9`** — данные и гейты пакета (YAML — имена; `request.py` — пины, digest, геометрия, рендер, гейты, layout, `historical_close` += N0/N1, сверка с опорами; `run.py` — цепочка, N0/N1 на своей ревизии, префикс, discovery; `results.py` — `_validate_seed_literal_properties`; `report.py` — тексты). Supervisor, telemetry, relay не тронуты.
8. **Nit 1 N0/N1 закрыт без изменения поведения:** множество строго шире (285, 288–296, 320, 348–349), исторический roster N0/N1 побайтно равен активному `8381f136c9`, его строки с новым множеством не пересекаются.
9. **Гигиена.** Tiramisu-Cake, `[skip ci]`, нет `#` перед цифрой, нет Co-Authored-By.

### Замечания (nit)

1. `results.py:467`: `row.get("covers", [None])[0]` при `covers: []` даёт `IndexError` вместо `ValueError` (воспроизведено); отказ безопасный, roster заморожен digest. Поправка: `(row.get("covers") or [None])[0]`.
2. **Запас suite.** В свежем клоне trigger 254/254 за **144,0 с** при load 1,7–2,8 (автор: 129,2 с): локальный запас ≈ 6 с. **Координатор:** в CI run `46235267786` шаг «Validate control and frozen request» занял 117 с на четыре шкалы (≈ 29 с на запуск), риск для CI низкий; до пакета 3 — облегчить или разнести тесты внутри pins, лимит не поднимать.

Остаточные риски: нативной компиляции не было; исполнение call sites выведено из потока управления и литеральной геометрии, fill выходит на первом сравнении (сдвиг — за переносом rel15); u64-контроли не различают устойчивость (её различает Wide).

NOT_RUN у ревьюера: Kani, CBMC, rustc, Cargo, Miri; `run.py pins/sources/finish/upload-gate`, `check_source_bindings`/`check_overlay_layout` на реальном Std; шкалы 1/5/60 с; `independent_literals.py`, `transfer_enumeration.py`; CI.

### (B) Привязка переноса к N2–N5

Условия R1 ревью переноса выполнены (гейт сайтов; по контролю на длину и тип; внешние шаги помечены; скрипт перебора приложен). Строке допуска каждой длины нужен свой `MATCHED`.
