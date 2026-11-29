# REV2 пакет D general Wide и stable u64 на N27–N28 · ревью

## R2

Независимое ревью (Claude, `smallsort-reviewer`) 2026-11-29. Пины проверены по git: Std `65ba601cc3934e5bb5a8bcbf59193b1c08dd903c` / tree `b0a9b0b483499206a84c82689fb73cbe0aea9dab`, sole parent `49d889f883` (Std C); Control `d31d024d8a74e9fcc5f548342569e4d0c8524ad8` / tree `976c7f5270c5fa49a5f87a98c13290be4e617b75`, sole parent `32d86a3491` (Control C), один коммит; review-trigger `1b4b1dca26717bab0b175c86c0377c2bbebb9c53`, тот же tree, sole parent `467af9cb8dba0e3be78a8d7d07672a1943c4806b`, detached. Пересчитаны и совпали: request `1acd8bd9…` (sha256 файла), roster `5494e61d…` (канонический JSON, `roster == source_bindings.n27_n28_roster`), bindings `f3efc9fd…`, bundle `42da4254…` (116 601 байт, `git bundle verify` rc 0, один HEAD `65ba601cc3`, prerequisite `dab03cf510`, 45 коммитов без слияний), relay `c8b4c070…` (blob как в C). Задание g0 `99e2cb6ffc`, handoff `238849dac0`.

### (A) CI-пакет: GO

1. **Append-only.** Файл C (blob `901222fd`, 225 631 байт) — побайтный префикс нового (blob `e5e24a24`, 239 694 байта); кроме него только check-cfg `Cargo.toml:89`, +421 строка. `smallsort.rs` `0b77c3dbb3`, `ptr/mod.rs` `9220ac5ab6` прежние. rustfmt `nightly-2026-11-19` rc 0 для D и C, испорченная копия rc 1. Фикстура `n27_n28_module.fixture` равна хвосту с `:5913` и рендеру; фикстуры A, B, C не менялись. `git diff --check`, TOML, YAML проходят.
2. **Литералы** (собственный парсер). Нулевые метки N28 [1,3,15,17], N27 [1,3,14,16]; `EXPECTED` — устойчивая сортировка по (key, метка), `CORRUPTED` — обмен позиций 1 и 2 (метки 3 и m+1), одна инверсия. u64: единиц 20 и 19, маски `0xfffff00` и `0x7ffff00` → `…80`, падает только `MULTIPLICITY`. Канарейки, срезы, frame, порог cover верны; секции после нормализации чисел совпадают с N26/N25 пакета C. Четыре `unwind(36)`, самый длинный цикл 28. Нет `kani::any`, `assume`, stub, `unsafe`, `ptr::`.
3. **Маршрут.** u64 — `StableSmallSortTypeImpl` с внешним `[MaybeUninit<u64>;48]`, guard `smallsort.rs:286` (44 и 43); Wide — unstable trait → general. Импорты как в C.
4. **Roster.** 4 plain, `check=None`, `replace=[]`, OB12, unwind36, `STOCK_PIPE`; 41 cfg (флаги C + `…n27_n28`); шесть typed-copy `ptr/mod.rs:587:14` побайтно как у строки C того же типа; `:1034:13` только у N27 как вывод по потоку управления. Все 48 координат сверены; отказы `:6073/:6125/:6277/:6329`, колонка 9. Discovery 228 cfg-off / 232 cfg-on без дублей. Исторический roster C `297c03d7…` проверяется на `49d889f883` (`run.py:243`).
5. **Общая машинерия.** Рендеры A, B, C, N31, N32 кодом C и кодом D дают одинаковые sha256. `check_literal_package_source` (`request.py:3174–3183`) даёт в коде C и D одинаковую матрицу OK/REJ для A, B, C на четырёх ревизиях: сначала побайтное равенство рендеру из замороженных `lengths`, затем `roots == 2·len(lengths)` — ослабления нет. Синтетика: пакет без одного корня отклонён («must hold 3 plain controls»), длины (28,) и (28,28) отклонены.
6. **Привязка переноса.** Неизменённая `n17_n30_offline_transfer_map`: Wide S4 и правые rel4–7 +144 (N28) / +120 (N27) байт = 24(m−8), левые rel4–7 −192; S8 tmp N−32 = −4/−5, src/dst m−16 = −2/−3; fill h = 15−R ≥ 2; Up/Down 105/91 состояний, k < m ≤ 14; центр N27: факт `right=26` против эталона 30, сдвиг 4; у N28 центра нет; окна записи u64 `D[0..44)`/`D[0..43)`. Ранги, инициализация и возврат — внешние шаги.
7. **Часы** (`run.clocks` как в C, `LIMITS`). Latest starts 4260/4465/4670/4875 (71:00…81:15), шаг 205; конец окон 5080 (84:40), аттестация 5200 (86:40), finish/upload-gate 5495 (91:35), upload 5920 (98:40), план 6280 (104:40). `MEASURE_SECONDS` = 1005 с, внешний timeout 20 мин, запас 195 с (в C 155 с). Job 120, pins 10, prepare 72, setup 70:00, caps 4/96 MiB; остальные ключи `LIMITS` как в C.
8. **Тесты.** `test_relay` и `test_results` адаптированы без потери различающей силы: мутации delivery покрывают 4 строки и `COMPLETE`; добавлены проверки непересечения четырёх пакетов и единственного отказа в N27–N28.
9. **Гигиена.** Author/committer `Tiramisu-Cake <igkharin@gmail.com>`, `[skip ci]`, нет `#` перед цифрой, нет Co-Authored-By.

Замечаний нет. Синтетика в свежем depth-2 клоне trigger: 237/237 OK.

**Запас suite.** Локально около 144 с на шкалу при load ~2,2 (лимит 150 с; у автора при load 3,7 был timeout). На CI в `46214349904` четыре шкалы по 221 тесту — 136 с (≈34 с на запуск); для 237 тестов ≈37 с, запас >100 с на запуск, шаг pins ≈3 из 10 мин. Риск для CI низкий, для локальной итерации высокий: в следующем пакете облегчить тесты или разнести шкалы, а не поднимать лимит без ревью.

Остаточные риски: нативной компиляции не было; ориентиры VT/RSS из A/B не являются верхней границей для N27/N28.

NOT_RUN у ревьюера: Kani, CBMC, rustc, Cargo, Miri; `run.py pins/sources/finish/upload-gate`, `check_source_bindings`/`check_overlay_layout` на реальном Std (append-only и цепочка проверены git отдельно); три шкалы со стартом 1/5/60 с; перепроверка 16 receipts опор; CI-логи.

### (B) Перенос

Привязка к N27/N28 принята; условия R1 сохраняются: строке допуска каждой длины нужен свой `MATCHED`.
