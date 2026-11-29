# REV2 пакет B general Wide и stable u64 на N19–N22 · ревью

## R2

Независимое ревью (Claude, `smallsort-reviewer`) 2026-11-29. Пины проверены по git: Std `6403a199aa6c6bc4e9b37d60195be86aa10f854f` / tree `e2352943f4`, sole parent `591175803b`; Control `6fa9b695776b7fa21e40d77fbe5cb450fcffd53e` / tree `c182b18630b51607c5a9f7e97af1b9c5f1b59157`, parent `ed790409f6`; review-trigger `e6af6c30a7`, тот же tree, sole parent `467af9cb8dba0e3be78a8d7d07672a1943c4806b`. Пересчитаны и совпали: request `e8b99ea7…` (sha256 файла), roster `aea1fc5a…` и bindings `a8c110b4…` (канонический JSON, как `request.roster_digest`), bundle `dbe538ba…` (110 582 байта, один HEAD `6403a199aa`, prerequisite `dab03cf510`, 43 коммита без слияний, `git bundle verify` проходит), relay `c8b4c070…` (diff пуст). Задание g0 `5092e7c85c`, handoff `6e4ce6a4c6`.

### (A) CI-пакет: GO

1. **Append-only.** Файл на `591175803b` (blob `30804713`, 173 291 байт) — побайтный префикс нового (blob `c2eff4db`); кроме него только check-cfg `Cargo.toml:87`, +740 строк. `smallsort.rs` `0b77c3dbb3` на обеих ревизиях. rustfmt `nightly-2026-11-19` `--check` = 0 для нового файла и для файла A. Фикстура `n19_n22_module.fixture` равна хвосту файла, фикстура A не изменилась.
2. **Литералы** (собственный парсер). Нулевые метки [1,3,12,14], [1,3,11,13], [1,3,11,13], [1,3,10,12] для N22/N21/N20/N19. `EXPECTED` — устойчивая сортировка по (key, позиция); `CORRUPTED` — обмен позиций 1 и 2 (метки 3 и m+1 из разных половин), порядок ключей сохраняется, единственная инверсия устойчивости в позиции 1. u64: единиц 14/13/12/11, маски `0x3fff00`/`0x1fff00`/`0xfff00`/`0x7ff00` → `…80`; после `v[8]^=1` падает только `MULTIPLICITY` (`count_ones` = N−7). Срезы `v[1..N+1]`, frame `v[N+1]`, циклы короче unwind36. Предпроверки — точные равенства, не вакуумны; назначенный отказ — последний assert корня. Все 12 координат каждой строки (колонка 9, function = selector) совпадают с исходником, отказы `:4524/:4574/:4708/:4758/:4889/:4939/:5067/:5117`; компараторы `rev2_u64_n13.rs:9:5` и `:35:5`. Нет `kani::any`, `assume`, `stub`, `unsafe`, `ptr::`.
3. **Маршрут.** u64: `StableSmallSortTypeImpl` (`:60–81`) → `small_sort_general_with_scratch` с внешним `[MaybeUninit<u64>;48]`, guard `:286` (48 ≥ N+16), S8 (`:297`). Wide: unstable → Freeze (`:213–222`) → `small_sort_general` с внутренним D48 (`:261–273`), S4 (`:308–313`). Видимость совпадает с A, скомпилированным в `46206463745`.
4. **Roster.** 8 plain, `check=None`, `replace=[]`, OB12, unwind36, все `STOCK_PIPE`; cfg = 38 флагов A + `…n19_n22`. Typed-copy `required_properties` совпадают со строкой A того же типа. Copy sites 832–835, 329, 885, 918; `:1034:13` только у N19 и N21, в handoff `:63` — как вывод по потоку управления. Discovery 212 cfg-off / 220 cfg-on; roster A исторический, digest `e90c7e44…`, проверяется на `591175803b`.
5. **Привязка переноса.** Source gate вызывает неизменённую `n17_n30_offline_transfer_map(n)` для четырёх длин. Арифметика handoff `:75–110` сверена: S8 tmp `D[N..N+8)`/`D[N+8..N+16)`, сдвиг tmp N−32, src/dst m−16; Wide S4 базы 0/m, +72/+48/+48/+24 байт; fill h = 15−R ≥ 5; Up/Down k < m; центр 30−2m = 12 (N19), 10 (N21). Ранговая композиция и инициализация `D[0..N)` — внешние шаги; собственный контроль — «ещё не измерен».
6. **Часы.** `LIMITS` и latest starts побайтно как в A; caps 4/96 MiB не тронуты (`request.py:660`). Правка `test_run.py` (`test_partial_receipt_and_cutoff_report`, cap 3→4 MiB через `patch.dict`) — только тест, копия request выросла 1,73 → 1,89 MiB, тест по-прежнему требует ровно один отброшенный optional member.
7. **Гигиена.** Author/committer `Tiramisu-Cake <igkharin@gmail.com>`, `[skip ci]`, нет `#` перед цифрой, нет Co-Authored-By.

Замечаний нет. Синтетика: 12 тестов пакета в свежем клоне trigger прошли (рендер/фикстуры B и A, карта переноса, 22 мутации источника, координаты и copy sites, layout, исторический roster A, частичный receipt, argv/env, `results` B).

Остаточные риски: нативной компиляции модуля не было; собственные контроли не измерены; ориентир VT/RSS из A не является верхней границей для N19–N22.

NOT_RUN у ревьюера: Kani, CBMC, rustc, Cargo; полный suite 221 и четыре шкалы часов; `run.py pins/sources/finish/upload-gate`; перепроверка 16 receipts опор.

### (B) Перенос

Привязка к N19–N22 принята: длины внутри принятого интервала N17–N30, функция и доводы те же, параметры ролей пересчитаны. Условия R1 сохраняются: строке допуска каждой длины нужен свой `MATCHED`.
