# REV2 пакет C general Wide и stable u64 на N23–N26 · ревью

## R2

Независимое ревью (Claude, `smallsort-reviewer`) 2026-11-29. Пины проверены по git: Std `49d889f8837f895b5b7e1ed2ad15578ce9ea9e5a` / tree `d6505775228695196f710f4b0bdd51250e1b3a65`, sole parent `6403a199aa` (Std B); Control `32d86a3491cd5b75b3b0c3c0a0bae315b58dadb0` / tree `c78adc1f2b31ad999694b2663e216530255b6763`, sole parent `6fa9b69577` (Control B), один коммит поверх B; review-trigger `3beab6d6f8b7806896a6347e8e9560e0688b67c1`, тот же tree, sole parent `467af9cb8dba0e3be78a8d7d07672a1943c4806b`. Пересчитаны и совпали: request `ea6cad98…` (sha256 файла), roster `297c03d7…` (канонический JSON, `roster == source_bindings.n23_n26_roster`), bindings `8d3d610f…`, bundle `6fcbc0a0…` (114 461 байт, `git bundle verify` проходит, один HEAD `49d889f883`, prerequisite `dab03cf510`, 44 коммита без слияний), relay `c8b4c070…` (байты как в B). Задание g0 `5d0caa8dc1`, handoff `bc4966c12f`.

### (A) CI-пакет: GO

1. **Append-only.** Файл B (blob `c2eff4db`, 198 781 байт) — побайтный префикс нового (blob `901222fd`, 225 631 байт); кроме него только check-cfg `Cargo.toml:88`, +793 строки. `smallsort.rs` `0b77c3dbb3`, `ptr/mod.rs` `9220ac5ab6` не изменились. rustfmt `nightly-2026-11-19` `--check` rc 0 для C и B. Фикстура `n23_n26_module.fixture` равна хвосту с `:5121`, фикстуры A и B не изменились.
2. **Литералы** (собственный парсер). Нулевые метки [1,3,14,16], [1,3,13,15], [1,3,13,15], [1,3,12,14] для N26/N25/N24/N23. `EXPECTED` — устойчивая сортировка по (key, метка); `CORRUPTED` — обмен позиций 1 и 2 (метки 3 и m+1 из разных половин), одна инверсия устойчивости на позиции 1. u64: единиц 18/17/16/15, маски `0x3ffff00`/`0x1ffff00`/`0xffff00`/`0x7fff00` → `…80`; после `v[8]^=1` падает только `MULTIPLICITY`. Канарейки, срезы `v[1..N+1]`, frame `v[N+1]`, scratch 48, порог cover `tag<m` верны; секции после нормализации чисел совпадают с принятыми секциями B. Восемь `unwind(36)`, самый длинный цикл 26 итераций. Нет `kani::any`, `assume`, `stub`, `unsafe`, `ptr::`, `memcmp`. Все 100 координат сверены с исходником; отказы `:5275/:5327/:5473/:5525/:5668/:5719/:5859/:5909`, колонка 9.
3. **Маршрут.** u64 — `StableSmallSortTypeImpl` с внешним `[MaybeUninit<u64>;48]`, guard `smallsort.rs:286` (максимум N+16 = 42). Wide — unstable trait → general с внутренним D48. Импорты как в B.
4. **Roster.** 8 plain, `check=None`, `replace=[]`, OB12, unwind36, все `STOCK_PIPE`; 40 cfg (39 флагов B + `…n23_n26`); шесть typed-copy `ptr/mod.rs:587:14` своего типа; `:1034:13` только у N23/N25, помечен как вывод по потоку управления. Discovery 228 cfg-on / 220 cfg-off. Roster B `aea1fc5a…` проверяется на `6403a199aa` (`run.py:240`), координаты B не потеряны, новых 151.
5. **Привязка переноса.** S8 tmp `D[N..N+8)`/`D[N+8..N+16)`, сдвиг tmp N−32, src/dst m−16; Wide S4 базы 0/m, +120/+96/+96/+72 байт; fill h = 15−R ≥ 3; Up/Down k < m ≤ 13; центр 30−2m = 8 (N23), 6 (N25). Неизменённая `n17_n30_offline_transfer_map(n)`. Ранговая композиция, инициализация `D[0..N)` и нормальный возврат — внешние шаги; контроли «ещё не измерены».
6. **Часы.** `LIMITS`, latest starts 4260…5695, таймауты workflow (job 120, pins 10, prepare 72, measure 33 мин) и caps 4/96 MiB как в B.
7. **`test_relay.py`** (amend `0abb95276f` → `32d86a3491`). Различающая сила сохранена: `load()` сверяет frozen-ключи по порядку, `stdout_relay` раньше roster и bindings; мутации ловятся точным regex `frozen request mismatch for stdout_relay`; новая проверка без мутации показывает, что лёгкая копия доходит до `frozen source bindings mismatch`; проверка delivery строк roster — на полной копии.
8. **Гигиена.** Author/committer `Tiramisu-Cake <igkharin@gmail.com>`, `[skip ci]`, нет `#` перед цифрой, нет Co-Authored-By.

Замечаний нет. Синтетика: 15 тестов в свежем клоне trigger прошли.

Остаточные риски: запас suite локально 19 с (130,8 из 150 с на запуск; в B было 32 с), тренд учесть в D — **координатор:** в run `46214349904` шаг «Validate control and frozen request» (221 тест × 4 шкалы) занял 136 с, около 34 с на запуск, риск для C низкий. Нативной компиляции не было; ориентиры VT/RSS из A не являются верхней границей для N23–N26.

NOT_RUN у ревьюера: Kani, CBMC, rustc, Cargo, Miri; полный suite 229 и четыре шкалы; `run.py pins/sources/finish/upload-gate` на реальном Std; перепроверка 16 receipts опор; CI-логи.

### (B) Перенос

Привязка к N23–N26 принята; условия R1 сохраняются: строке допуска каждой длины нужен свой `MATCHED`.
