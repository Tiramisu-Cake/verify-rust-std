# kani#5196 — ошибки модели copy на main Kani · handoff

**READY_FOR_REVIEW** · `go=NOT_GRANTED` · `proof_credit=NONE` · ledger Item 1, как воспроизведения ARGBUF/CLOSURE. [Задание](KANI5196-COPY-ON-MAIN-TASK.md)

Пакет — один run, matrix из двух Ubuntu job: `main` (Kani main `02261a064d`) и `pr` (голова kani5196 `1c6e63b1f7`). Каждый job собирает свой Kani и запускает одни и те же 12 корней, все ON (`-Z uninit-checks`). Путь тот же, что у run `46984392312`: триггер в `uninit-ci/ch8-q-pilot-v1` форка `Tiramisu-Cake/kani`, standalone-корни. 2026-12-03 (`gh api`, только чтение): main = `02261a064d` (compare: identical), голова PR 5196 = `1c6e63b1f7`.

## Что показал исходник до прогона

- main = merge base `8c6dba5935` + одна правка `Cargo.lock` (`02261a064d`, cargo update). Значит, между main и 5196 отличаются только изменения 5196. `rust-toolchain.toml` (`nightly-2026-11-23`), `kani-dependencies`, `scripts/` и `.github/` у них одинаковые. Поэтому сборка main в этом пути правок Kani не требует. Правки нужны только в пакете (см. «Что изменено»).
- `MemoryInitializationState::copy` на main (`library/kani_core/src/mem_init.rs:100–124`) — как в задании: `bless::<LAYOUT_SIZE>(to_ptr, 1)` в ветке «источник не отслеживается»; `self.tracked_offset += to_offset - from_offset` в ветке переноса; в ветке «оставить трекинг» ничего не делается.
- **Регрессия 5196 на main не дойдёт до copy.** На main нет поддержки union внутри других типов и указателей на union:
  - `MaybeUninit::<[u8; 16]>::as_mut_ptr` содержит `&raw mut *self`. `uninit_visitor.rs` ставит на это `Set` (новый сырой указатель). `build_set` для `PointeeLayout::Union` без поля union (`check_uninit/mod.rs:513–525`) вставляет unsupported-проверку «Interaction between raw pointers and unions is not yet supported.».
  - Присваивание `[MaybeUninit<u8>; 16]` даёт `LayoutComputationError::UnionAsField` (`ty_layout.rs:409`). Отсюда `MemoryInitOp::Unsupported` «Checking memory initialization of type … is not supported» (`uninit_visitor.rs`, ветка `Assign`).
  - Unsupported-проверка — это `assert(false)` + `assume(false)`. Путь после неё обрезан, copy и чтения недостижимы.

  Поэтому четыре harness 5196 на main ничего не скажут о copy. Для main нужны варианты без union (ниже `copy_model.rs`). Регрессия 5196 остаётся как есть — это контроль на `pr` и проверка этого вывода на main.
- Память без union даёт `std::alloc::alloc`. Тест main `tests/expected/uninit/alloc-to-slice` показывает, что такая память считается неинициализированной, а запись через указатель её инициализирует. Источник `[7u8; 16]` помечается инициализированным при `as_ptr` (`&raw const *self` → `Set` по раскладке среза).
- Переполнение. Библиотека `kani` в sysroot собирается с `--profile dev` и `debug-assertions=false` (`tools/build-kani/src/sysroot.rs`). `overflow-checks` у профиля dev по умолчанию `true`, поэтому MIR модели содержит `Assert(Overflow(Sub))`. Kani кодирует его как проверку класса `panic` «attempt to subtract with overflow» с `assume` после неё (`statement.rs:544–593`, `codegen_assert_assume`). Если проверка ложна, путь обрезается.
- `tests/expected/uninit/copy/*` на main копируют только в уже инициализированную память. Поэтому ошибка 1 (bless одного элемента) там не видна.

## Фикстуры

**`fixtures/multi_element_copy.rs`** — `tests/expected/uninit/multi-element-copy/main.rs` из `1c6e63b1f7` как есть. Добавлены только маркеры `// @…` в конце строк копий и чтений (8 маркеров). Тест пакета и `check-source` на pin `pr` проверяют: файл без маркеров побайтно равен файлу tool (SHA-256 `65df81b1…`). Ни одного `cover!`/`assert!` не добавлено.

**`fixtures/copy_model.rs`** — без union. Назначение — буфер 16 байт из `alloc`. Каждая копия сделана так, чтобы проявлялся только один механизм.

| Корень | Harness | Что делает | Механизм |
| --- | --- | --- | --- |
| `MANY` | `many_bytes_into_uninit_ok` | `copy_nonoverlapping::<u8>(src, dst, 16)`, чтение `dst[i]`, `i<16` | 1 |
| `MANY-FIRST` | `many_bytes_read_first_ok` | та же копия, чтение только `dst[0]` | контроль 1 |
| `MANY-ARRAY` | `one_array_into_uninit_ok` | те же 16 байт одним элементом `[u8; 16]` (`count=1`) | контроль 1 |
| `MANY-PAST` | `some_bytes_then_read_past_ub` | копия 8 байт, чтение `dst[8]` (UB) | контроль «проверки живы» |
| `LOWER` | `lower_offset_copy_ok` | `[u8; 8]` из `src+8` в `dst+0`, чтение `dst[i]`, `i<8` | 2 |
| `LOWER-UB` | `lower_offset_copy_of_uninit_ub` | то же, у источника неинициализированы байты 12..16, чтение `dst[4]` (UB) | 2 |
| `OVERLAP` | `overlapping_copy_over_uninit_ok` | буфер: 0..8 иниц., 8..16 нет; `copy::<[u8; 12]>(buf, buf+4, 1)`; чтение `buf[8]` (там теперь байт 4) | 3, ложное срабатывание |
| `OVERLAP-UB` | `overlapping_copy_of_uninit_over_init_ub` | 0..4 не иниц., 4..16 иниц.; `copy::<[u8; 8]>(buf, buf+4, 1)`; чтение `buf[4]` (там теперь байт 0, UB) | 3, пропуск UB |

Механизмы разделены так:
- Во 2 и 3 копируется **один** элемент. Тогда `bless(to, 1)` на main покрывает всё назначение, и ошибка 1 не мешает.
- В 1 и 3 копия идёт к большему или равному смещению. Тогда `to_offset - from_offset` не переполняется, и ошибка 2 не мешает.
- В 2 источник и назначение — разные объекты, без перекрытия. Поэтому ошибка 3 не мешает.

Отличие от 5196: `overlapping_copy_ok` 5196 на main упал бы из-за ошибки 1, а не 3. При `shift < 8` байты `[8, shift+8)` назначения не входят в источник и попадают в ветку `bless(to, 1)`.

rustfmt `nightly-2026-11-19` — `FMT_OK` для обеих фикстур.

## Коммиты

| Поле | Значение |
| --- | --- |
| Worktree | `/root/kani-ch8-kani5196-copy-main-control-20261203` |
| Control branch | `ch8-kani5196-copy-main-control` |
| Control commit | `e8999df2495ad94b997f000ff0f64b23714eccd5` |
| Control parent | `d825d7e3aaf53f20eceb2e73a2ccc1c118f9472b` (ARGBUF/CLOSURE, доработка 1) |
| Control tree | `80f5da962b68d44c96efe355d1744fb0dde7d1f8` |
| Review-trigger branch | `ch8-kani5196-copy-main-review-trigger` |
| Review-trigger commit | `6a6406de31974758f4e5bc96622c5a0e9d373cba` (`[skip ci]`) |
| Review-trigger tree | `80f5da962b68d44c96efe355d1744fb0dde7d1f8` |
| Единственный родитель review-trigger | `467af9cb8dba0e3be78a8d7d07672a1943c4806b` |
| Author и committer | `Tiramisu-Cake <igkharin@gmail.com>` |
| SHA-256 `CI-REQUEST.json` | `7f9f65ffc4cedf69042ca8fb994a9ac218dd169c875a5ad90d6dab4e5c225e44` |
| SHA-256 `fixtures/copy_model.rs` | `7a6912c9a5e6787582ede8289cf8cebbbc6425f79070853a78b222cc97b85876` |
| SHA-256 `fixtures/multi_element_copy.rs` | `31b0938e8ae01b764f8f22411411b959166243017535ec48cbb19a4de1f48dfc` |
| SHA-256 `test_diagnostic.py` | `4e5956858c4ff80b704068c1cc95ffcf81bed7284213d9614641dadea9654a22` |
| Pin `main` | `model-checking/kani` `02261a064d757bbaa5dd10e51f35d26d957131c3`, tree `599ffac80148e0a8af03bf03365b5391127461b7`, `nightly-2026-11-23` |
| Pin `pr` | `feliperodri/kani` `1c6e63b1f786612b7302df6c94abe5248906de12`, tree `724e184dc3978a7c2f08059a556eb1a291ca3b7f`, `nightly-2026-11-23` (без изменений) |
| CBMC / Kissat / решатель | 6.11.0 / 4.0.1 / CaDiCaL — у обоих pin одинаковые |

Push не было. Изменённых путей относительно `467af9cb8d` — 20: прежние 18 плюс две фикстуры. В payload 39 SHA-256: прежние 37 плюс две фикстуры. Инвентарь tool теперь свой у каждого pin:
- `pr` — 44 файла: прежний 41 плюс `library/kani_core/src/mem_init.rs` и оба файла `multi-element-copy`. Хэши прежних 41 не изменились.
- `main` — 40 файлов: те же, но без двух файлов канарейки `nested-unions` и без `multi-element-copy` (у main их нет). От `pr` отличаются хэши четырёх файлов: `Cargo.lock`, `check_uninit/mod.rs`, `uninit_visitor.rs`, `mem_init.rs`.

## Что изменено относительно `d825d7e3aa`

- **Roster** (`diag_request.py`): 12 корней `<PAIR>-ON`, OFF нет. Пара — это ID корня без режима. `expected_verdict`:
  - `SUCCESS` — у `MANY-FIRST` и `MANY-ARRAY`, контролей, которые должны пройти на обоих Kani. Иначе в `checks` будет `EXPECTED_CONTROL_NOT_EXERCISED`.
  - `MEASURE` — у остальных.
  - argv прежний плюс `-Z uninit-checks`.
- **Два pin.** В `pins` теперь `main` и `pr`, `tool_files` — по pin. `pin_view` даёт job запрос, в котором его pin называется `tool`, а инвентарь — свой. Так `tool_attestation`, `observations` (`kani_commit` в export) и принятый `build_and_attest` работают без изменений. Все подкоманды `diagnostic.py`, кроме `validate`, получают `--pin {main,pr}`. `_root` получает его от супервизора.
- **`validate_tool`.** Для `pr` проверка канареек прежняя, плюс сверка `multi_element_copy.rs` без маркеров с файлом tool. Для `main` проверяется, что регрессий 5196 в checkout нет. Принятый `campaign.build_and_attest` получил необязательный `validate_tool=`. Для `pr` передаётся `None`, и прежняя проверка `validate_input` (с чтением канарейки) остаётся. Для `main` подставляется `validate_tool` пакета: у main нет канарейки.
- **`TOOL_SOURCES`.** Квитанции `copy`, `copy_from_location`, `bless` из `mem_init.rs`. Attestation каждого job сохраняет текст модели copy, которую он запускал. `copy_from_location` на main будет `MISSING`, и это ожидаемо.
- **`finish`.** Пары только с ON дают `pairs/<PAIR>.json` с `"off": null`, `state` = `COMPLETE`/`INCOMPLETE`. Индекс содержит `selected_pin` и `all_pins`.
- **`native_binding.py`.** 12 новых пар — anchor-only, `typed_binding=MANUAL`, как ARGBUF/CLOSURE.
- **Workflow.** `strategy: {fail-fast: false, max-parallel: 2, matrix: {tool: [main, pr]}}`. Checkout tool — по `steps.pins.outputs[matrix.tool]`. `--pin` передаётся в check-source, build, run и finish. Артефакт — `ch8-kani5196-diag-<run_id>-<attempt>-<pin>`. Остальные шаги, лимиты, concurrency-группа и условие job прежние.
- **Тесты.** Обновлены roster, receipt сборки для обоих pin (у main своя проверка вместо принятой), observer на `MANY-ON`, синтетический прогон 12 корней (exit 1 на `MANY-ON`, timeout на `OVERLAP-UB-ON`), отказ setup на pin `main`, cap. Новые тесты: view по pin и инвентари; копия регрессии равна файлу tool с точностью до маркеров; `validate_tool` по pin (подмена identity, регрессия в checkout main, чужой хэш копии).

## argv

Одинаковый на обоих pin. Отличается только `--harness`:

```
{launcher} {fixture} -Z unstable-options -Z export-json --export-json {export}
  --harness <harness> --exact --jobs=1 --output-format=regular --verbose --keep-temps
  --default-unwind 16 --harness-timeout 60s -Z uninit-checks --cbmc-args --object-bits 12
```

Порядок корней: `ME-MANY`, `ME-PAST`, `ME-OVERLAP`, `ME-OVERLAP-UB`, `MANY`, `MANY-FIRST`, `MANY-ARRAY`, `MANY-PAST`, `LOWER`, `LOWER-UB`, `OVERLAP`, `OVERLAP-UB` (все `-ON`). OFF не запускается. Почему достаточно ON:
- Корректность фикстур показывает `pr`: там те же фикстуры должны дать SUCCESS в «ok»-корнях.
- Ожидаемые отказы на main лежат внутри модели (`kani::mem_init::…`) или в проверках uninit на чтении. Без `-Z uninit-checks` ни тех, ни других нет.

## Ожидания до прогона

Обозначения:
- «чтение» — две проверки `std::ptr::read::<u8>.safety_check.*`, «Reading from an uninitialized pointer of type `*const u8`» и «… `u8`». Это пара, которую `expected` 5196 даёт для `multi-element-copy`; порядковые номера не фиксирую.
- «переполнение» — одна проверка класса `panic` «attempt to subtract with overflow» в `kani::mem_init::MemoryInitializationState::copy::<8>`. Место — макрос модели (`library/kani/src/lib.rs` или `library/kani_core/src/mem_init.rs`).

### pr (`1c6e63b1f7`) — контроль

| Корень | Вердикт | Отказы |
| --- | --- | --- |
| `ME-MANY` | SUCCESS | — |
| `ME-PAST` | FAILED | чтение (`dst[8]`) |
| `ME-OVERLAP` | SUCCESS | — |
| `ME-OVERLAP-UB` | FAILED | чтение (`p[10]`) |
| `MANY`, `MANY-FIRST`, `MANY-ARRAY` | SUCCESS | — (`assert!` SUCCESS, cover SATISFIED) |
| `MANY-PAST` | FAILED | чтение |
| `LOWER` | SUCCESS | — |
| `LOWER-UB` | FAILED | чтение (`dst[4]`), переполнения нет |
| `OVERLAP` | SUCCESS | — |
| `OVERLAP-UB` | FAILED | чтение (`buf[4]`) |

Четыре строки `ME-*` — это `expected` из 5196. Если хоть одна не совпала, контроль сломан, и вердикты main по этому механизму не толкуются. Union-free корни на `pr` выведены из исходника `copy_from_location`. Если какой-то из них не совпал, фикстура неверна, и толковать его на main нельзя.

### main (`02261a064d`)

| Корень | Вердикт | Отказы | Что значит |
| --- | --- | --- | --- |
| `ME-MANY`, `ME-PAST` | FAILED | `unsupported_construct` «Interaction between raw pointers and unions is not yet supported.» в `std::mem::MaybeUninit::<[u8; 16]>::as_mut_ptr`; чтения недостижимы | регрессия 5196 на main до copy не доходит |
| `ME-OVERLAP`, `ME-OVERLAP-UB` | FAILED | `unsupported_construct` «Checking memory initialization of type `[std::mem::MaybeUninit<u8>; 16]` is not supported…» в harness (строка 33 / 48); дальше недостижимо | то же |
| `MANY` | FAILED | чтение (`dst[i]`, `i ≥ 1`); `assert!` SUCCESS | **ошибка 1 воспроизведена** |
| `MANY-FIRST` | SUCCESS | — | первый элемент `bless` покрывает |
| `MANY-ARRAY` | SUCCESS | — | один элемент `[u8; 16]` покрыт целиком |
| `MANY-PAST` | FAILED | чтение | проверка чтения на main жива |
| `LOWER` | FAILED | только переполнение; чтения и `assert!` SUCCESS | **ошибка 2 воспроизведена** (ложный отказ модели) |
| `LOWER-UB` | FAILED | только переполнение; чтение `dst[4]` SUCCESS | ошибка 2 вдобавок скрывает настоящий UB: путь, где отслеживаемый байт переносится, обрезан |
| `OVERLAP` | FAILED | чтение (`buf[8]`); `assert!` SUCCESS | **ошибка 3 воспроизведена** (ложное срабатывание) |
| `OVERLAP-UB` | FAILED | чтение (`buf[4]`) | **пропуск UB из-за ошибки 3 не воспроизводится**: UB находит путь, где отслеживается неинициализированный байт 0 и переносится в `buf[4]` |

Почему `OVERLAP-UB` на main ловит UB. На пути, где отслеживается байт 4 и трекинг оставлен на месте, его значение `true` устарело, и этот путь UB пропускает. Но есть и путь с отслеживаемым байтом 0, где `should_reset` выбрал перенос, — он UB находит. Пропуск UB одной ошибкой 3 при таком устройстве невозможен. Он возможен только вместе с ошибкой 2: перенос к меньшему смещению обрезает путь (`LOWER-UB`). Но тогда отказ всё равно есть — переполнение.

### Правила решения

- **Ошибка 1.** REPRODUCED, если на main `MANY` падает на чтении, `MANY-FIRST` и `MANY-ARRAY` проходят, `MANY-PAST` падает, а на `pr` `MANY` проходит.
  - Падает и `MANY-FIRST` — copy на main не помечает ничего, механизм другой.
  - Падает `MANY-ARRAY` — дело не в `num_elts`.
  - Не падает `MANY-PAST` — проверки на этой памяти мертвы, и SUCCESS на main ничего не значат.
  - `MANY` на main проходит при живом `MANY-PAST` — NOT_REPRODUCED.
- **Ошибка 2.** REPRODUCED, если на main `LOWER` падает на переполнении в модели copy, а на `pr` проходит. Если переполнения нет и `LOWER` на main проходит, вычитание переносится без проверки, а `+=` компенсирует. Тогда результат верный, и ошибка 2 NOT_REPRODUCED (`LOWER-UB` на main тогда упадёт на чтении). Любой другой отказ `LOWER` на main записывается отдельно.
- **Ошибка 3.** REPRODUCED (ложное срабатывание), если на main `OVERLAP` падает на чтении, а на `pr` проходит. Пропуск UB REPRODUCED, только если `OVERLAP-UB` на main пройдёт. Ожидаю, что нет.
- **`ME-*` на main.** Ожидание — unsupported до copy. Если main их всё же исполнит, запасное ожидание по исходнику такое:
  - `ME-MANY` упадёт на чтении (ошибка 1);
  - `ME-OVERLAP` упадёт на чтении (тоже ошибка 1 — при `shift < 8` байты `[8, shift+8)` попадают в `bless(to, 1)`), а не на ошибке 3;
  - `ME-PAST` и `ME-OVERLAP-UB` упадут.

  Такое расхождение с ожиданием записывается отдельно.
- Отдельно разбираются: живой unsupported guard в union-free корнях, cutoff по 60/90 с, недостижимый anchor. Привязка — вручную по `regular.json`/`stock-export.json` и `binding.json` (`typed_binding=MANUAL`). Квитанция `TOOL_SOURCES` `mem_init.rs` в attestation показывает, какая модель copy была в job.

Уверенность:
- Выше всего — `MANY`/`MANY-FIRST`/`MANY-ARRAY` и `OVERLAP`: прямое следствие кода `copy` и `bless`.
- Ниже — `LOWER`: вывод, что проверка переполнения есть, сделан из профиля сборки sysroot. Сборкой он не подтверждён, хотя комментарий 5196 «subtract first so that a copy to a lower offset does not underflow» на это указывает.
- Ниже всего — точное место первого unsupported в `ME-*` на main. Вердикт FAILED без отказов чтения от этого не зависит.

## Время и стоимость

Run `46984392312` (тот же runner, тот же nightly, 12 корней) занял около 6 мин. Здесь два job идут параллельно (`max-parallel: 2`):
- в каждом: зависимости ~1 мин, сборка ~4,5 мин, 12 корней — ~1 мин;
- ожидание: ~7 мин по часам, ~14 runner-минут.

Лимиты каждого job прежние:
- job 75 мин (4 500 с), setup и сборка до 1 800 с;
- слот корня 122 с, 12 слотов — 1 464 с;
- финализация 540 с, резерв 30 с, запас 666 с;
- память 8 GiB child / 12 GiB outer;
- артефакт не больше 72 MiB.

Худший случай — 2 × 75 мин.

## Локальные проверки

| Проверка | Результат |
| --- | --- |
| Чистый shallow-клон review-trigger, глубина 3 | `diagnostic.py validate` прошёл: event, ref, attempt, SHA, единственный родитель, ровно 20 изменённых путей, 39 хэшей payload, 9 фикстур, selector, атрибуты, anchors, covers, assertions. Отклонены attempt 2, чужой SHA, чужой ref и `workflow_dispatch`. |
| Чистые shared-клоны `02261a064d` и `1c6e63b1f7` | `check-source --pin main` и `--pin pr` прошли: commit, tree, nightly, 40 и 44 SHA-256, у `pr` — канарейки и копия регрессии. Перекрёстно (`pr`-checkout с `--pin main` и наоборот) — `tool identity mismatch`. |
| Синтетические тесты | `ch8-kani5196-diag-control` — 30 OK (из клона trigger тоже). `ch8-kani5196-control` — 28 OK, `ch8-q-pilot-control` — 14 OK. |
| rustfmt `nightly-2026-11-19` | `kani-fmt-check.sh` по control-коммиту: `copy_model.rs`, `multi_element_copy.rs` — `FMT_OK`. |
| Статика | YAML: один job, `ubuntu-24.04`, 75 мин, matrix `[main, pr]`, `fail-fast: false`. `bash -n` для 7 run-блоков, AST всех `*.py`. `git diff --check` для control (от `d825d7e3aa`) и trigger (от `467af9cb8d`). |

Cargo, rustc, Kani и CBMC локально не запускались. Push, Actions variables и сообщений в трекерах не было.

## Запуск (координатор, после ревью)

1. Создать trigger без `[skip ci]` с tree `80f5da962b…` и единственным родителем `467af9cb8d…`. Сверить tree и parent.
2. Убедиться, что в concurrency-группе `ch8-s2-fork` нет идущего run. Последний — `46984392312`, completed.
3. Push этого SHA в `Tiramisu-Cake/kani` `refs/heads/uninit-ci/ch8-q-pilot-v1`. Это force: сейчас там `31f0ea0db2`, у него тот же родитель.
4. Проверить, что run содержит два job (`uninit (main)`, `uninit (pr)`). В обоих опубликованных `index.json` сверить trigger SHA, tree, parent, request SHA-256 `7f9f65ff…` и `selected_pin`.

Артефакты: `ch8-kani5196-diag-<run_id>-1-main` и `…-1-pr`, хранение 7 дней.

Строка ledger (Item 1): «kani5196 copy model on Kani main: 02261a064d (main) and 1c6e63b1f7 (kani5196), nightly-2026-11-23, Ubuntu matrix of two jobs, twelve ON-only standalone roots each (multi-element-copy regression of 5196 × 4, union-free MANY/MANY-FIRST/MANY-ARRAY/MANY-PAST/LOWER/LOWER-UB/OVERLAP/OVERLAP-UB); for the proposal to split the copy fixes from kani PR 5196; control e8999df249 (tree 80f5da962b, parent d825d7e3aa); review-trigger 6a6406de31, sole parent 467af9cb8d; request SHA-256 7f9f65ffc4».

## Известные пробелы

- Typed-привязки новых отчётов нет (`typed_binding=MANUAL`). Привязка — ручная, по месту проверки, функции и anchors.
- Ожидания выведены из исходника, сборкой и трассой не подтверждены. Об уверенности — см. конец раздела «Ожидания до прогона».
- Union-free фикстуры — мои, а не из 5196. Регрессия 5196 на main из-за union ничего не проверяет. Поэтому для предложения отдельного PR против main регрессии придётся писать без `MaybeUninit` — по образцу `copy_model.rs`. Это вывод для следующей стадии, не для этого прогона.
- Ошибка 3 проверена только в виде ложного срабатывания. Пропуск UB по разбору выше ею одной не вызывается.

## Результат

**Run `47079345018`**, attempt 1, оба job `success`, все шаги workflow `success`, `stop_reason` нет. Артефакты `/root/ch8-artifacts/run-47079345018/ch8-kani5196-diag-47079345018-1-{main,pr}/` ([задание разбора](KANI5196-COPY-ON-MAIN-ANALYSIS-TASK.md)). Все 24 вердикта совпали с ожиданиями из раздела «Ожидания до прогона». Отличие одно — место первого unsupported в `ME-MANY`/`ME-PAST` на main (см. ниже).

### Идентичности

| Поле | main | pr |
| --- | --- | --- |
| Trigger | `19f24fe0f143fc2392f46f55671526382e56e691` | тот же |
| Control tree / единственный родитель | `80f5da962b…` / `467af9cb8d…` | те же |
| Request SHA-256 | `7f9f65ffc4ce…` | тот же |
| `selected_pin` | `main` | `pr` |
| Kani commit / tree (index и attestation) | `02261a064d…` / `599ffac801…`, `model-checking/kani` | `1c6e63b1f7…` / `724e184dc3…`, `feliperodri/kani` |
| Toolchain, CBMC, Kissat | `nightly-2026-11-23`, 6.11.0, 4.0.1 | те же |
| `mem_init.rs` SHA-256 (attestation = инвентарь) | `88f260dd…` | `5a8aec68…` |
| Квитанции `TOOL_SOURCES` | `copy` 100–125: `+= to_offset - from_offset`, в ветке «источник не отслеживается» `bless::<LAYOUT_SIZE>(to_ptr, 1)`, ветки «оставить на месте» нет; `copy_from_location` `MISSING` | `copy` 106–115 вызывает `copy_from_location` 119–151: `tracked_offset - from_offset + to_offset`, `bless(to_ptr, num_elts)` в обеих ветках |

Входные идентичности на старте и при закрытии совпадают в обоих job. SHA-256 всех файлов корней и всех 12 `pairs/*.json` совпадают с `index.json`. Все 24 корня `EXITED`, `COMPLETED`, `checks.json` `COMPLETE`, observer gaps нет. Корень шёл от 0,06 до 1,5 с. `binding.json` у всех 24 `INCOMPLETE`. Это прежний предел binder: guard `core::panicking::panic_nounwind_fmt::runtime.unsupported_construct.1` «lacks a source-attested originating operation», как в run `46984392312`. У `ME-*` на main к нему добавлены сами unsupported guards. Привязка ручная (`typed_binding=MANUAL`). В каждом union-free harness ровно одно чтение `u8` через `ptr::read`, поэтому отказ `std::ptr::read::<u8>` однозначно относится к строке чтения с anchor.

### Корень × pin

«чтение» — `std::ptr::read::<u8>.safety_check.1` «Reading from an uninitialized pointer of type `*const u8`» и `.safety_check.4` «… `u8`», `core/src/ptr/mod.rs:1763:9`. Covers и `assert!` — во всех корнях, где они есть, SATISFIED/SUCCESS.

| Корень | main | pr |
| --- | --- | --- |
| `ME-MANY` | FAILED: `copy_many_from_initialized_ok.unsupported_construct.1` «Interaction between raw pointers and unions is not yet supported.», `multi_element_copy.rs:14:19`. Проверки модели copy UNREACHABLE | SUCCESS |
| `ME-PAST` | FAILED: то же, `multi_element_copy.rs:24:19`. Copy UNREACHABLE | FAILED: чтение |
| `ME-OVERLAP` | FAILED: `overlapping_copy_ok.unsupported_construct.1` «Checking memory initialization of type `[std::mem::MaybeUninit<u8>; 16]` is not supported…», `:33:19`. Copy UNREACHABLE | SUCCESS |
| `ME-OVERLAP-UB` | FAILED: то же, `:48:19`. Copy UNREACHABLE | FAILED: чтение |
| `MANY` | FAILED: чтение | SUCCESS |
| `MANY-FIRST` | SUCCESS | SUCCESS |
| `MANY-ARRAY` | SUCCESS | SUCCESS |
| `MANY-PAST` | FAILED: чтение | FAILED: чтение |
| `LOWER` | FAILED: только `kani::mem_init::MemoryInitializationState::copy::<8>.panic.3` «attempt to subtract with overflow». Чтения SUCCESS | SUCCESS |
| `LOWER-UB` | FAILED: только то же `copy::<8>.panic.3`. Чтения SUCCESS | FAILED: чтение |
| `OVERLAP` | FAILED: чтение | SUCCESS |
| `OVERLAP-UB` | FAILED: чтение | FAILED: чтение |

Контроль на `pr` в порядке. Четыре `ME-*` совпали с `expected` 5196, все union-free корни дали предсказанные вердикты. Unsupported guards в union-free корнях на обоих pin не сработали (все SUCCESS).

**Место переполнения** (п. 3 задания). Обрезанное `…19:48` — это `library/kani_core/src/mem_init.rs:119:48` в функции `kani::mem_init::MemoryInitializationState::copy::<8>`, так в `regular.json` и `stock-export.json` (`failed_properties[0]`: file `library/kani_core/src/mem_init.rs`, line 119). Строка 119 на main: `self.tracked_offset += to_offset - from_offset;`. Колонка 48 — начало выражения `to_offset - from_offset`, то есть вычитание. Проверка `+=` той же строки (`copy::<8>.panic.4` «attempt to add with overflow», `:119:25`) UNREACHABLE: после ложного assert путь обрезан `assume`. Остальные проверки `copy::<8>` (`panic.1` умножение и `panic.2` сложение, `:114`) — SUCCESS. Класс `panic`, как и ожидалось: модель собрана с `overflow-checks`. На 5196 вычитание стоит в строках 138 и 183 (`tracked_offset - from_offset + to_offset`), отказов нет.

**Место unsupported в `ME-MANY`/`ME-PAST` на main** — отличие от ожидания. Ожидался `MaybeUninit::<[u8; 16]>::as_mut_ptr`. Сработала проверка раньше — в самом harness, на строке `let mut dst = MaybeUninit::<[u8; 16]>::uninit();` (колонка 19 — вызов `uninit()`). Guard `std::mem::MaybeUninit::<[u8; 16]>::as_mut_ptr.unsupported_construct.1` есть, но он SUCCESS: путь до него не доходит.

По исходнику main (вывод, трассой не подтверждён): `dst` — цель delayed UB, потому что через `as_mut_ptr` он связан с назначением `copy_nonoverlapping`. `instrumentation_visitor` ставит `SetRef` на изменяемое место `dst` — приёмник вызова. `build_set` для union без поля вставляет это сообщение (`check_uninit/mod.rs`, ветка `PointeeLayout::Union`). Вывод «регрессия 5196 на main до copy не доходит» от этого не меняется: проверки `MemoryInitializationState::copy::<1>` во всех четырёх `ME-*` на main UNREACHABLE.

### Вердикты по ошибкам

1. **Помечается только первый элемент — REPRODUCED.** Все условия правила выполнены:
   - на main `MANY` падает на чтении;
   - `MANY-FIRST` и `MANY-ARRAY` проходят;
   - `MANY-PAST` падает, то есть проверки чтения на этой памяти живы;
   - на `pr` `MANY` проходит.

   Отказ зависит именно от `num_elts > 1`. При чтении первого элемента его нет. Нет его и при тех же 16 байтах, скопированных одним элементом `[u8; 16]`.
2. **Перенос к меньшему смещению — REPRODUCED.** На main `LOWER` падает только на «attempt to subtract with overflow» в `copy::<8>` (`mem_init.rs:119:48`), чтение и `assert!` проходят. На `pr` `LOWER` проходит. Это ложный отказ модели на корректной программе.

   Вдобавок `LOWER-UB` показывает, что на main ошибка скрывает настоящий UB. Неинициализированный `dst[4]` не отмечен: обе проверки чтения SUCCESS, отказ только на переполнении. На `pr` тот же корень даёт отказ чтения. Вердикт FAILED, поэтому UB не пропущен молча. Но отчёт указывает не на чтение, а на модель.
3. **Перекрытие — ложное срабатывание REPRODUCED.** На main `OVERLAP` падает на чтении `buf[8]`, хотя там теперь инициализированный байт 4: `assert!(value == 7)` и cover проходят. На `pr` `OVERLAP` проходит.

   Ошибки 1 и 2 здесь исключены построением: копируется один элемент `[u8; 12]`, к большему смещению. Значит, отказ вызван ветвью «трекинг остался на месте», которая не обновляет перезаписанный байт.

   `OVERLAP-UB` (FAILED на обоих pin) — по замечанию ревью это контроль живости пути перекрытия. Проверкой пропуска UB он не является. Он показывает, что на обоих Kani UB после перекрывающей копии ловится. Пропуск UB ошибкой 3 этим прогоном не проверялся и не утверждается. Разбор в разделе «Ожидания до прогона» — вывод по исходнику, не результат прогона.

Итого все три ошибки модели copy из 5196 есть на main `02261a064d`. Регрессия `multi-element-copy` из 5196 на main их не показывает: harness упираются в отсутствие поддержки `MaybeUninit` раньше, чем доходят до copy. Воспроизводят ошибки только union-free варианты (`copy_model.rs`).

### Ограничения

- Причины отказов привязаны по месту проверки, имени функции и единственному чтению в harness. Трасс нет (`trace_available` недоступен), binding `INCOMPLETE` из-за известного предела guards. Цепочка «какая ветвь `copy` дала отказ» — вывод из квитанций `TOOL_SOURCES` и дифференциальных контролей, а не из трассы.
- Отслеживаемый байт выбирается недетерминированно, а все харнессы минимальные. Прогон показывает, что ошибочные пути есть. Сколько программ они затрагивают, прогон не показывает.
- Один runner (Ubuntu), один nightly, `--default-unwind 16`, `--object-bits 12`. OFF не запускался. Корректность фикстур подтверждена только вердиктами `pr`.
- Механизм unsupported в `ME-MANY`/`ME-PAST` на main (delayed UB `SetRef` на приёмнике `uninit()`) выведен из исходника, а не из goto-инструкций.
- Тексты для трекеров не писались.
