# REV2 · пакет 1: ранний возврат stable u64 и general Wide на N0 и N1

**READY_FOR_REVIEW · Item 2 · `go=NOT_GRANTED` · `proof_credit=NONE`.**

Подготовлена одна Ubuntu job из восьми последовательных plain Proof на штатном pipe (`STOCK_PIPE`). Для каждой пары длина/тип в ней есть положительный корень на произвольных значениях и литеральный контроль: stable `u64` через actual stable trait с внешним D48 и general Wide через actual unstable trait с внутренним D48. Обе длины уходят в ранний возврат `smallsort.rs:281–284` до guard scratch, seed, fill, merge и сравнений. Положительные корни — собственные нативные доказательства своей длины без композиции, перенос N2–N15 к ним не относится. Check target и Replace пусты, relay выключен на всех стадиях. Пакет построен поверх принятой правки self-test `e084889928` (ревью R1 GO_WITH_NITS), её nit 1 закрыт в этом же коммите. **Корни на этапе `READY_FOR_REVIEW` ещё не измерены.** Исполнитель стадии — Claude Code, pane 11. [Задание](REV2-GEN-STABLE-N0-N1-TASK.md) · [Решение по заданию](REV2-GEN-STABLE-N0-N1-TASK-DECISION.md) · [Ревью self-test](REV2-GEN-STABLE-SELFTEST-COST-REVIEW.md) · [Handoff D](REV2-GEN-STABLE-N27-N28-HANDOFF.md) · [Часы C](REV2-GEN-STABLE-N23-N26-TASK.md)

## Пины пакета

| Роль | Commit | Tree | Единственный parent |
| --- | --- | --- | --- |
| [Std D](/root/verify-rust-std-rev2-gen-stable-n27-n28-w11), база | `65ba601cc3934e5bb5a8bcbf59193b1c08dd903c` | `b0a9b0b483499206a84c82689fb73cbe0aea9dab` | `49d889f8837f895b5b7e1ed2ad15578ce9ea9e5a` (Std C) |
| [Control self-test](/root/kani-rev2-gen-stable-selftest-cost-w11), база | `e084889928f052b4d707a87b3190e024f6106496` | `cb8c60ed056e01db424807a225c73e6ddc03d7e0` | `d31d024d8a74e9fcc5f548342569e4d0c8524ad8` (Control D) |
| [Std N0–N1](/root/verify-rust-std-rev2-gen-stable-n0-n1-w11) | `91f79c40f426324193b460036c209c8b896309c4` | `3c706e8a06c6c10515e312551001596a75b66ed8` | `65ba601cc3934e5bb5a8bcbf59193b1c08dd903c` (Std D) |
| [Control N0–N1](/root/kani-rev2-gen-stable-n0-n1-control-w11) | `8381f136c987521f30cb62225ae97d575eb53e08` | `ba5f993842f689b70160f62f3bd3b94036b14768` | `e084889928f052b4d707a87b3190e024f6106496` (self-test) |
| [Review-trigger, detached](/root/kani-rev2-gen-stable-n0-n1-trigger-w11/control) | `03dd53bd0a58add08fc21ea4b739b2ceb5675566` | `ba5f993842f689b70160f62f3bd3b94036b14768` | `467af9cb8dba0e3be78a8d7d07672a1943c4806b` |

| Вход | SHA-256 |
| --- | --- |
| [CI-REQUEST.json](/root/kani-rev2-gen-stable-n0-n1-control-w11/ch8-cal1/CI-REQUEST.json) | `49c8f7ba7ad885f43f55463f9f39f9cc3639c00ecfc34c6fae5478eeed9ffc11` |
| Exact roster из восьми строк, канонический JSON | `4b887fbfff4b672020d10a9cd1848b4e61a7500e005552d0c003e06b62d58206` |
| Source bindings, канонический JSON | `fe6b6a7df0a45e10c0a505bf35a0bfe0c666280e1183964f6faaf25aaefe383a` |
| [Std bundle](/root/kani-rev2-gen-stable-n0-n1-control-w11/ch8-cal1/std-overlay.bundle), 115 499 байт | `dbcaaaedea5cd5cd1059e11fd4c918dff09eb11ea66a29fbc6a8a3e9d9c0e951` |
| `ch8-cal1/cbmc_relay.py`, байты не менялись | `c8b4c070dbd12a8acafa4b23df0b74833b600333f539b66fc9d27eccee3613b7` |

Tree variable — `CH8_REV2_GEN_STABLE_N0_N1_TRIGGER_TREE=ba5f993842f689b70160f62f3bd3b94036b14768`. Control — один коммит fast-forward поверх `e084889928`. Сохранены fork `Tiramisu-Cake/kani`, push и ref `refs/heads/uninit-ci/ch8-q-pilot-v1`, attempt 1 и payload guards. Bundle объявляет один `HEAD` `91f79c40f4`. Он связывает 46 последовательных overlay-коммитов без слияний поверх CI-base `dab03cf510df5c35141cde49f1368b1242f5035e`, Std D `65ba601cc3` — предпоследнее звено. Upload-gate сверяет индекс `smallsort-rev2-gen-stable-n0-n1-artifact-v1` с четырьмя хэшами, хэшем relay и инвентарём. Базовые worktree (Std D, Control self-test, прошлые пакеты) не изменялись. Author и committer всех трёх новых коммитов — `Tiramisu-Cake <igkharin@gmail.com>`. Сообщения начинаются с `[skip ci]`, знака решётки перед цифрой нет.

## Std: модуль `n0_n1`

Модуль дописан в конец `rev2_gen_stable_n16_pilot.rs` под `#[cfg(kani_smallsort_rev2_gen_stable_n0_n1)]` на `:6333` и закрывает файл. Check-cfg добавлен на `core/Cargo.toml:90`, сразу после флага D. Дельта Std от `65ba601cc3` — только эти два места (+153 строки). Файл D (blob `e5e24a24…`, 239 694 байта) — побайтный префикс нового (blob `261ddc49071fcd8a49c779ae3bd861c925f55863`, 246 310 байт). Модули D, C, B, A и все прежние корни не изменены. Runtime, контракты, `smallsort.rs` `0b77c3dbb3`, `ptr/mod.rs` `9220ac5ab6` и `rev2_u64_n13.rs` `47c129a11d` совпадают с D. `core/Cargo.toml` — blob `88eabe1b313486ba8fd73510167456aad8d7400d`. [Модуль](/root/verify-rust-std-rev2-gen-stable-n0-n1-w11/library/core/src/slice/sort/shared/smallsort/verify/rev2_gen_stable_n16_pilot.rs:6333)

**Видимость.** Модуль импортирует `super::super::super::{StableSmallSortTypeImpl, UnstableSmallSortTypeImpl}` и `super::*`, так же как D, C, B и A (скомпилированы в своих run). Оба трейта `pub(crate)` в `smallsort.rs:20` и `:87`. Из родителя приходят приватные `Wide` (`repr(C)`, Copy, `:15–21`), `wide_less` (`:34`), `any_wide` (`:39`), `same_wide` (`:43`), импорт `u64_less` (`:7`), `MaybeUninit` и `kani` (`:8–13`). Константный блок родителя `:23–32` фиксирует size 24, align 8, Copy+Freeze, `!has_efficient_in_place_swap::<Wide>()` и `24·48 ≤ 4096`. Дочерний модуль видит приватные элементы родителя. Новые имена модуля: `U64_LEFT`/`U64_RIGHT` внутри модуля, `U64_ACTIVE_N1`, `LEFT_N0`, `RIGHT_N0`, `LEFT_N1`, `ACTIVE_N1`, `RIGHT_N1` и восемь корней. Каждое объявлено в файле один раз. Гейт источника сверяет все эти строки родителя и трейтов с pinned blob по точным координатам. Видимость проверена статически по исходнику, нативной компиляции модуля на этой стадии не было.

Все selectors начинаются с `slice::sort::shared::smallsort::verify::rev2_gen_stable_n16_pilot::n0_n1::`. Roster заморожен в порядке таблицы задания.

| Слот / суффикс selector | Корень | Ожидание, единственный отказ | Latest start |
| --- | --- | --- | --- |
| `GEN-N0-STABLE-U64-ACTUAL` / `gen_n0_stable_u64_actual` | `:6344` | `VERIFIED`, exit 0 | 71:00 |
| `GEN-N0-STABLE-U64-CORRUPT` / `gen_n0_stable_u64_corrupt` | `:6356` | `FAILED`, `GEN_N0_STABLE_U64_FRAME` на `:6366:9` | 74:25 |
| `GEN-N0-WIDE-ACTUAL` / `gen_n0_wide_actual` | `:6375` | `VERIFIED`, exit 0 | 77:50 |
| `GEN-N0-WIDE-CORRUPT` / `gen_n0_wide_corrupt` | `:6386` | `FAILED`, `GEN_N0_WIDE_FRAME` на `:6404:9` | 81:15 |
| `GEN-N1-STABLE-U64-ACTUAL` / `gen_n1_stable_u64_actual` | `:6412` | `VERIFIED`, exit 0 | 84:40 |
| `GEN-N1-STABLE-U64-CORRUPT` / `gen_n1_stable_u64_corrupt` | `:6425` | `FAILED`, `GEN_N1_STABLE_U64_MULTIPLICITY` на `:6437:9` | 88:05 |
| `GEN-N1-WIDE-ACTUAL` / `gen_n1_wide_actual` | `:6447` | `VERIFIED`, exit 0 | 91:30 |
| `GEN-N1-WIDE-CORRUPT` / `gen_n1_wide_corrupt` | `:6459` | `FAILED`, `GEN_N1_WIDE_MULTIPLICITY` на `:6481:9` | 94:55 |

### Корни и посты

Активный срез `S=&mut v[1..N+1]`: на N0 это пустой `v[1..1]` в V2, на N1 — `v[1..2]` в V3. Stable u64 вызывает `<u64 as StableSmallSortTypeImpl>::small_sort(&mut v[1..N+1], &mut scratch, &mut less)` с внешним `[MaybeUninit::<u64>::uninit(); 48]` и `less = u64_less`. Wide вызывает `<Wide as UnstableSmallSortTypeImpl>::small_sort(&mut v[1..N+1], &mut less)` с `less = wide_less`. Нет `kani::assume`, stubs, Replace, `unsafe`, `ptr::`, циклов, сравнений массивов или срезов. Все сравнения скалярные, Wide — через `same_wide` по трём полям. В каждом корне ровно один `kani::cover(true, …)` — сразу после actual вызова, со своим именем `AFTER_{STABLE,WIDE}_N{N}_{ACTUAL,CORRUPT}_RETURN`.

- **Положительные корни.** Все ячейки V произвольны целиком: `kani::any::<u64>()` или `any_wide()`, ограничений нет. Значения снимаются в скаляры до вызова (`left`, `right`, на N1 `active`). После возврата `…_ACTUAL_FRAME` проверяет обе внешние ячейки. На N1 `…_ACTUAL_MULTIPLICITY` проверяет равенство единственной полной записи. Порядок и устойчивость на длинах 0 и 1 следуют из размера и отдельно не проверяются. Ожидается `VERIFIED/MATCHED`, exit 0, cover возврата достигнут.
- **Контроли N0.** Литеральные различные канарейки: `U64_LEFT=0x1111_2222_3333_4444`, `U64_RIGHT=0xaaaa_bbbb_cccc_dddd`, `LEFT_N0={2,0,0x1111…}`, `RIGHT_N0={3,1,0xaaaa…}`. После cover возврата `…_BEFORE_FRAME` проверяет обе канарейки. Порча harness после возврата: `v[0] ^= 1u64` или `v[0].payload ^= 1u64`. `…_AFTER_FLIP` подтверждает точное изменение (у Wide ключ и tag прежние) и сохранность правой `v[1]`. Последний пост — тот же frame, что в положительном корне, и он единственный отказ: `GEN_N0_{STABLE_U64,WIDE}_FRAME`.
- **Контроли N1.** Активная запись `U64_ACTIVE_N1=0x8000_0000_0000_0100` и `ACTIVE_N1={key:7, tag:0, payload:0x8000_0000_0000_0100}`, канарейки отличимы (`LEFT_N1={2,1,…}`, `RIGHT_N1={3,2,…}`). После возврата успешны `…_BEFORE_FRAME` и `…_BEFORE_MULTIPLICITY`. Порча `v[1] ^= 1u64` или `v[1].payload ^= 1u64`. `…_AFTER_FLIP` подтверждает точное изменение, у Wide ключ и tag прежние. `…_AFTER_FRAME` после порчи должен иметь `SUCCESS`. Единственный отказ — кратность полной записи `GEN_N1_{STABLE_U64,WIDE}_MULTIPLICITY`.
- **Литеральный гейт.** `n0_n1_literal_posts` заново моделирует каждый контроль на замороженных константах. Ранний возврат оставляет срез без записи. Гейт требует попарно различные ячейки и ровно одно изменённое поле одной ячейки. Все посты до порчи истинны, после порчи ложен только целевой. **Независимая сверка.** Отдельный скрипт разобрал исходник Std без рендера Control и вычислил истинность каждого поста в Python. Контроли он проверил на литералах, положительные корни — на 200 случайных наборах. Результат `INDEPENDENT_LITERALS_OK`. Пять мутаций он отклоняет: flip `v[1]` на N0, порча целевого поста, совпадающие канарейки, frame без правой канарейки, срез `v[1..3]`.

### Привязка ранней ветки

Гейт copy sites, шести typed-copy групп и достигнутого cover компаратора для этой ветки не применяется, как требует решение по заданию. Вместо него каждая строка несёт в `native_evidence`:

- `early_return_sites` — `smallsort.rs:276:1` (`fn small_sort_general_with_scratch…`), `:281:5` `let len = v.len();`, `:282:5` `if len < 2 {`, `:283:9` `return;`, `:284:5` `}`;
- `dispatch_sites` своего типа. У u64: `:60` `impl<T: FreezeMarker> StableSmallSortTypeImpl for T`, `:76` и `:81` → `small_sort_general_with_scratch`. У Wide: `:119`, `:139`, `:189` Copy-impl, `:217`, `:221`, `:222` → `small_sort_general`, `:261`, `:262` внутренний D48, `:273` → `:276`;
- `copy_sites=[]`, `required_properties=[]`, `copy_back=false`;
- `comparator` маршрута: `u64_less` (`rev2_u64_n13.rs:8`, cover `REV2_U64_N13_COMPARATOR_CALLED` на `:9:5`) или `wide_less` (`pilot:34`, cover `GEN_N16_WIDE_COMPARATOR_CALLED` на `:35:5`), `called=NOT_REQUIRED_CONTROL_FLOW_INFERENCE`.

`check_n0_n1_early_return` читает каждую координату из pinned `smallsort.rs` по точному токену. Он отклоняет строку, если она связывает любую строку после раннего возврата: guard `:286–287`, S8/S4/single seed `:297–319` (в том числе `:315/:316`), fill и merge `:321–347`, S4 copies `:832–835`, Up/Down `:885/:918`, центр `:1034`. Отклоняется и строка без всех `:281–284`. `load()` требует, чтобы компаратор каждой строки совпадал с fn item и координатой cover у контроля D того же типа. **Отсутствие вызова компаратора и копий в этой ветке — вывод по потоку управления, а не нативный замер.** Дополнительно `results` открывает слот, если cover компаратора маршрута получил `SATISFIED`: это противоречило бы привязанной ветке. Его отсутствие, `UNREACHABLE` или `UNSATISFIABLE` допустимы и не требуются.

### Нативная привязка и `results`

- В roster заморожены все посты корня: для положительных — identity и frame, для контролей — предпроверки, `AFTER_FLIP`, `AFTER_FRAME` и целевой отказ. Отказ задан меткой, файлом, строкой, колонкой и функцией, функция всех постов — сам корень. Cover компаратора в посты модуля не входит, координатный гейт его отклоняет.
- Положительный корень требует `VERIFIED`, exit 0, `SUCCESS` всех постов и достигнутый cover возврата. Контроль требует exit 1 и ровно один `assertion` failure в regular и stock по ID и Location с привязкой к его координате. Остальные посты должны иметь `SUCCESS`, ни одного `failure_kind=ERROR`. Слот открывают второй отказ, отказ safety или unwind, `UNDETERMINED`, `ERROR` и неверный исход в любую сторону.
- **Unwind.** По решению по заданию наличие unwind-свойств не требуется: у бесцикловых корней CBMC их может не создать. Если они есть, все должны иметь `SUCCESS`. Тест подтверждает `MATCHED` без unwind и `MISMATCHED` при `UNREACHABLE` или `UNDETERMINED` unwind.
- **Safety.** Замороженной группы safety у ранней ветки нет: typed copies после возврата не исполняются. Общее правило `results` действует на все эмитированные проверки: `SUCCESS` или `UNREACHABLE`, единственный `FAILURE` — целевой пост контроля. Тест подтверждает `MATCHED` при шести недостигнутых `copy_nonoverlapping` своего типа и `MISMATCHED` при отказе safety.

## Профиль, argv и часы

Одна Ubuntu 24.04 X64 job до 120 мин. Stock Kani `9834c96ce90ff57d8495416530b080dc3d52ce25` / tree `938e9932cb2127239afb4f093f6302652c053398`, CBMC 6.11.0/CaDiCaL 3.0.0, OB12, unwind36, `--exact --jobs=1 --no-assert-contracts`, прежние `-Z`, regular и stock export. Uninit и validity выключены. На корень **120 с VT, 180 с cold wall, 4 GiB group RSS**, резерв ОС 2 GiB. Все восемь строк используют 42 флага cfg, cfg-off опускает последний.

```bash
"$tool/scripts/kani" verify-std -Z unstable-options -Z function-contracts \
  -Z mem-predicates -Z float-lib -Z c-ffi -Z loop-contracts -Z quantifiers -Z stubbing \
  --no-assert-contracts --harness "$selector" --exact --jobs=1 --output-format=regular \
  -Z export-json --export-json "$slot/export.json" --verbose \
  --target-dir "$slot/kani-target" "$std/library" --cbmc-args --object-bits 12
```

Тест сверяет argv всех восьми строк с argv exact Check `GEN-N32-WIDE-MERGE-DOWN` пилота N32 `46146034746/1` с точностью до selector и каталога слота. `RUSTFLAGS` — 34 флага пилота N32 плюс гейты N32 closure, N31 pilot, N31 closure, `…n17_n30_first`, `…n19_n22`, `…n23_n26`, `…n27_n28` и `kani_smallsort_rev2_gen_stable_n0_n1`. PATH всех стадий штатный. Каждая строка несёт `stdout_delivery=STOCK_PIPE`, `STDOUT_RELAY.slot=None`, блок relay и байты `cbmc_relay.py` заморожены. Машинерия relay по-прежнему тестируется на исторической строке Wide closure N32.

| Стадия | Дедлайн от начала job | Лимит |
| --- | --- | --- |
| Prepare: ранний cfg-on compile preflight, первые rustc diagnostics, два последовательных discovery list (cap 10 GiB) | 70:00 | Внешний timeout 72 мин |
| Identity gate и latest start `GEN-N0-STABLE-U64-ACTUAL` | 71:00 | До 60 с с начала measure |
| Latest starts остальных семи | 74:25, 77:50, 81:15, 84:40, 88:05, 91:30, 94:55 | Окна по 205 с |
| Конец окон | 98:20 | `slots_seconds=1640` |
| Финальная аттестация | 100:20 | Measure 30:25 с журналом, внешний 33 мин |
| Finish и upload-gate | 105:15 | 5 с запаса на запуск upload |
| Upload | 112:20 | Внешние 7 мин |
| План с резервом | 118:20 | Job 120 мин |

Часы — часы C: восемь окон вместо четырёх у D, остальные слагаемые не менялись. `LIMITS`: `planned_job_seconds=7100` (у D 6280), `slots_seconds=1640` (у D 820), остальные ключи побайтно равны D. Latest starts `4260/4465/4670/4875/5080/5285/5490/5695`, `run.MEASURE_SECONDS=1825`. Timeouts workflow: job 120, pins 10, prepare 72, measure 33 мин (у D 20). `run.clocks` сам выводит границы из `LIMITS` и проверяет `slots_seconds == 8·205`. Тесты сверяют абсолютные границы от эпохи 60 с: latest starts 4320…5755, окна до 5960, аттестация 6080, публикация receipts 6375, finish/upload 6800, резерв 7160, job 7260. Сохранены caps публикации 4/96 MiB, раздельные cold targets, запись исхода до проекции, дедлайн receipt, checkpoint, подтверждённый reap и финальная сверка индекса. `slot_diagnoses` оценивает каждый слот. `type_diagnoses` оценивает `STABLE_U64` и `GENERAL_WIDE` по четырём слотам, `length_diagnoses` — N0 и N1 по четырём. Итог `GEN_STABLE_N0_N1_WITHIN_PROFILE` требует восемь ожидаемых `MATCHED`, полные своевременные receipts и аттестацию `COMPLETE`, иначе `GEN_STABLE_N0_N1_OPEN`.

## Discovery

Cfg-off содержит 232 исторические записи, в том числе четыре контроля D и восемь контролей C. Cfg-on добавляет ровно восемь plain Proof с пустыми targets, всего 240. Активны только восемь строк в порядке таблицы. Discovery отклоняет на месте строки N0/N1 контроли D, C, B, A, N31 и N32, Check N31 closure и Check на месте plain. Отклоняются также selector другой длины, роли, типа или модуля, перестановки длин, типов и ролей, неполный или удвоенный roster, весь roster D и потеря любого исторического корня. Roster D закреплён digest `5494e61d…` и сверяется на своей ревизии `65ba601cc3` вместе с рендером, литералами, transfer map и copy sites. Roster C, B, A и прежние сохраняют свои digest.

## Численный риск

Корни бесцикловые, на N0 срез пуст, на N1 одна запись. Символьные входы — до трёх `u64` или трёх Wide. Ожидается, что VT и RSS будут заметно ниже литеральных контролей D (максимум A 25,6 с VT, 59,7 с cold), а cold-время определит компиляция. Измерений этих корней нет, и оценка не задаёт верхней границы. Раздельные слоты локализуют превышение. Повтор и изменение состава — только по новому решению координатора.

## Валидация

- **Std.** Rustfmt `nightly-2026-11-19` (`1.12.0-nightly 65ce8611fe`, `style_edition=2024`, `use_small_heuristics=Max`, `skip_children`) оставил целевой файл без изменений (`--check`, rc 0). Файл D тем же вызовом тоже rc 0, контрольная порча форматирования отклоняется (rc 1). `Cargo.toml` разобран как TOML, `git diff --check` пройден. Фикстура `n0_n1_module.fixture` равна хвосту файла с `:6333`.
- **Рендер.** Модуль полностью выводится из геометрии `early_return_geometry((0, 1))` функцией `n0_n1_module_text`, включая раскладку rustfmt для длинных `kani::assert`. `check_n0_n1_source` требует побайтного равенства хвоста файла рендеру. Затем он отдельно проверяет структуру: восемь `#[kani::proof]`/`unwind(36)`, нет циклов, `assume`, stubs, контрактов, `ptr::`, `unsafe`. Для каждого корня — точный вызов, срез, scratch 48 и компаратор своего типа, отсутствие элементов другого типа, `V(N+2)`. Cover стоит сразу после вызова. Положительные корни только с `kani::any::<u64>()`/`any_wide()` и без порчи. У контролей ровно одна строка порчи после cover и предпроверок, порядок меток равен литеральной модели, целевой отказ последний. Рендеры и фикстуры A–D не менялись, их гейты проходят на своих ревизиях.
- **Source gate на реальном Std.** `request.load(verify_bundle=True)` прошёл. `check_overlay_layout` проверил цепочку append-only слоёв до D → N0–N1. Новый слой меняет только `Cargo.toml` и модуль, ровно одно объявление, файл заканчивается модулем. `check_source_bindings` прошёл на 2 382 координатах, из них 106 новых: строки модуля, check-cfg, ранний возврат и маршруты, элементы родителя. `run.check_native_source` прошёл для всех исторических пакетов на их ревизиях, для D на `65ba601cc3`, для N0–N1 на `91f79c40f4`. `results._validate_rows` принял roster N0–N1, D и C. Генератор roster/bindings запускался повторно и ничего не изменил.
- **Синтетика, источник.** 28 мутаций модуля, каждую отклоняет побайтный рендер. 22 из них при рендере, подменённом на ту же мутацию, ловит и структурный гейт с ожидаемым сообщением. Мутации:
  - длина и тип: `v[1..2]` в корне N0, `v[0..2]`, V4 вместо V3, `UnstableSmallSortTypeImpl` у u64, `StableSmallSortTypeImpl` у Wide, замыкание вместо `wide_less`, scratch 16;
  - порча: другая ячейка, бит 2, ключ вместо payload, вторая порча;
  - пост и frame: frame без правой канарейки, identity по одному ключу, сдвинутый целевой пост, совпадающие канарейки, другой активный литерал, лишняя строка перед отказом (Location);
  - лишний отказ после целевого, целевой не последним, потерянная предпроверка;
  - cover: потерян, стоит до вызова, чужое имя;
  - корни: литерал в положительном корне, `kani::assume`, `any_wide()` в контроле, `unwind(16)`, `proof_for_contract`.
  Отклоняются также хвост после модуля, удвоенный модуль, файл D без модуля и обмен секций N0/N1. Литеральный гейт отклоняет совпадающие ячейки во всех четырёх контролях. Независимая сверка описана выше.
- **Синтетика, координаты и ранняя ветка.** У каждой из восьми строк отклоняются: потеря `:283` или `:276`, dispatch другого типа или неполный, copy site fill `:329` или seed `:315`, typed-copy группа D, `copy_back`, компаратор другого типа. Строка, называющая `:315` при изменённой таблице раннего возврата, тоже отклоняется. В stand-in `smallsort.rs` отклоняются изменённые `:282` `if len < 3`, `:283`, `:222` `small_sort_network`, `:81` и трейт `:20`. Изменённые `any_wide`, `same_wide`, assert про swap и импорт `u64_less` отклоняются как сдвиг элемента родителя. Отклоняются изменённое определение `u64_less` и сдвинутый cover компаратора. Отклоняются сдвиг каждого поста, строка, колонка и функция отказа, отказ у положительного корня, чужой selector (другая роль, тип или длина), посты чужого типа, cover компаратора как пост. Отклоняются неполный roster и roster D или C на месте N0–N1. `load()` с пересчитанными digest отклоняет компаратор другого типа и сдвинутый cover как расхождение с опорами D.
- **Синтетика, проекция.** Для всех восьми строк `MATCHED` получается и без unwind-свойств, и с шестью недостигнутыми `copy_nonoverlapping`, и с cover компаратора `UNREACHABLE`/`UNSATISFIABLE`. `MISMATCHED` дают cover компаратора `SATISFIED`, потеря каждого поста, отказа и cover возврата, unwind `UNREACHABLE`/`UNDETERMINED`, лишний отказ, отказ safety или unwind, `failure_kind=ERROR`. Не принимаются `FAILED` у положительного корня и `VERIFIED` у контроля. У контролей отклоняются расхождение regular/stock по описанию, строке и ID, сдвиг native Location на строку и метка отказа другого контроля. Валидатор отклоняет чужой selector, Check, Replace, `STDOUT_RELAY`, пустые, лишние или чужие covers, все искажения ранних и dispatch-сайтов, копии, typed-copy группу, `copy_back`, чужой компаратор или `called`, неверный исход и якорь отказа. Чужие selector и отказы N0–N1, D и N31 не принимаются.
- **Профиль.** Relay, названный для любого слота N0–N1, D, C, B, A, N31 closure или пилота, даёт отказ load или `STDOUT_DELIVERY_CONFLICT`. Смена delivery в строках 0–3, 6 и 7 отклоняется и по digest, и с пересчитанными digest. Изменённый исторический roster D (selector, delivery, cfg или строка отказа) отклоняется: и как `frozen source bindings mismatch`, и с пересчитанным digest bindings как `historical N27-N28 roster mismatch`. Отдельный `OPEN` слот не снимает `WITHIN_PROFILE` семи других, другого типа и другой длины. Подмена записей контролями D, C, B, A, N31/N32, корнем другой длины или роли или всем roster D даёт `GEN_STABLE_N0_N1_OPEN`.
- **Nit 1 ревью self-test.** Guard теперь не перепривязывает общий request, а восстанавливает его на месте (`restore_in_place`). Словари и списки той же длины остаются теми же объектами, поэтому `_FROZEN_ROWS`, `self.frozen`, `N16_ROW` и `RELAY_SLOT` после срабатывания снова видят исходное содержимое. `ROOTS` хранит только строки, снятые при импорте. Список другой длины заполняется на месте копиями: алиас самого списка остаётся верным, алиасы его прежних элементов — нет, и это описано в docstring. Два новых теста вызывают guard после изменения записи, ключа, длины списка и скаляра. Они проверяют возврат к pristine, идентичность алиасов и что следующий вызов guard проходит.
- **Trigger.** На точном detached trigger `03dd53bd0a` прошли `pins`, `sources`, `finish`, `upload-gate` и `upload-check`. Workspace свежий: depth-2 control из trigger (boundary `467af9cb8d`), depth-2 Std из `dab03cf510` (boundary `1d2706e31f`, refs нет), depth-2 Kani `9834c96ce9` (boundary `70d7da0ae1`). `sources` выполнил bundle verify, один `HEAD`, unbundle, цепочку из 46 звеньев, layout, bindings и coordinates. `finish` дал восемь `NOT_STARTED` и `GEN_STABLE_N0_N1_OPEN` по обоим типам и обеим длинам. Индекс несёт те же digest roster, bindings, bundle, relay и `frozen_request_sha256=49c8f7ba…`. Pins отклонил tree D `976c7f5270`, tree self-test `cb8c60ed05`, tree C `c78adc1f2b` и нулевой pin (`trigger tree mismatch`), а также некорректный и пустой pin (`missing or malformed`). Как и в прошлых пакетах, локально submodules не инициализированы, поэтому в `sources` identity Std и Kani вызывалась без списка submodules. YAML разобран с проверкой уникальных ключей: job 120, pins 10, prepare 72, measure 33 мин. Блоки `run` прошли `bash -n`, `git diff --check` пройден.
- **Suite и запас времени.** Шаг pins эмулирован дословно на свежем depth-2 clone trigger: `run.py pins` и 247 тестов на четырёх шкалах с лимитом 150 с на запуск. Обычная шкала 247/247 за 121,9 с, старт с 1 с — 121,5 с, с 5 с — 116,1 с, с 60 с — 111,4 с. Весь шаг — 478 с при лимите 10 мин, 2 CPU, load average 1,7–3,9 от других процессов. Запас до 150 с на самом медленном запуске — 28 с, у D он был 19 с. Тестов стало на 10 больше (237 → 247). Самый тяжёлый новый тест сначала занимал 13,5 с. Мутации полей переведены на кэшированные сайты, полный координатный проход оставлен на представительных строках, тест стал 2,7 с. Все новые тесты вместе — около 8 с. Боевые caps 4/96 MiB не менялись. Тесты дедлайнов используют подставные часы.
- **Evidence.** [Каталог](rev2-n0-n1-20261129/): генератор roster/bindings, независимая сверка литералов и её вывод, harness workspace/CLI/pins-шага и журналы замера suite (conditions, xtrace, load, stderr).

NOT_RUN на стадии: Cargo, rustc, Kani, CBMC, Miri; CI, push, изменения Actions variables. Независимое ревью пакета не запускалось — это следующий шаг.

Стоп после handoff. Далее — независимое ревью пакета и отдельный GO.
