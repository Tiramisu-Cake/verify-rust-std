# pr752 · кандидат N8: lenform в опубликованном контракте

**READY_FOR_REVIEW (раунд 2)** · `go=NOT_GRANTED` · `proof_credit=NONE` · ledger Item 2. Готовы чистый Std-кандидат поверх головы pr752 и один целевой Ubuntu-job из тринадцати слотов. Кандидат — один коммит на `791b83df97`. В опубликованный `modifies` у `insert_tail` перенесена lenform-длина. Функциональные N8-клаузы, семь листов и lean Original стали штатными под `cfg(kani)`. Lean-контроль стоит под `kani_smallsort_controls`. Cfg `kani_smallsort_fallback_n8` и `kani_smallsort_insert_tail_lenform` из кода и `Cargo.toml` убраны. Профиль и argv прежние. Новое в control — проверка «N8-модель достигнута / не достигнута» по месту свойств и исправленная телеметрия драйвера. [Задание](PR752-N8-CANDIDATE-TASK.md) · [План](PLAN-16-12-AFTER-N8.md) · [Разбор lean, разделы 1 и 4](REV2-FALLBACK-N8-LEAN-HANDOFF.md#разбор-47556717540)

## Коммиты и деревья

| Объект | Commit | Tree | Единственный parent |
| --- | --- | --- | --- |
| Std база (голова pr752) | `791b83df97499363218aac418cc6055f3856a812` | `ee5ae2e4d5d2166943cb3b50957faad7e2b4a7b6` | merge: `7c81693d8c…`, `f94155ef29…` |
| **Std кандидат** | `2cb2d20c0644b608eedc224ebc12fb9f826e7a05` | `8e43d8972c6d05b4184a84e5224f712acb618588` | `791b83df97` |
| **Control** | `78a8cfac66ebd7d47d6aec7f6e77c06d740c0f0a` | `b11123e81f199f8f010081678b9294c2b29bd7f1` | `f48a3323d10baf6f10b3e7caf59416f9898cea38` (control lean) |
| Будущий trigger | Формируется после GO | `b11123e81f199f8f010081678b9294c2b29bd7f1` | `467af9cb8dba0e3be78a8d7d07672a1943c4806b` |
| Stock Kani | `87c87010eda7797d7fa14033ca68bcbe17184a63` | `dc193aee93e8b6f2764ae49705337d62e5611540` | — |

Std — worktree `/root/verify-rust-std-pr752-n8-candidate-w11`, ветка `work/pr752-n8-candidate-w11`. Control — worktree `/root/kani-pr752-n8-candidate-control-w11`, ветка `work/pr752-n8-candidate-control-w11`. Прежние worktree lean, compose, lenform, rel7 и N8 не тронуты. Автор и коммиттер обоих коммитов — `Tiramisu-Cake <igkharin@gmail.com>`. Std-коммит идёт в PR: английское сообщение, без `[skip ci]`, без `Co-Authored-By`. [Модуль](/root/verify-rust-std-pr752-n8-candidate-w11/library/core/src/slice/sort/shared/smallsort/verify/fallback_n8.rs) · [Контракт](/root/verify-rust-std-pr752-n8-candidate-w11/library/core/src/slice/sort/shared/smallsort.rs:637) · [Roster](/root/kani-pr752-n8-candidate-control-w11/ch8-cal1/fallback_request.py:289) · [Валидатор кандидата](/root/kani-pr752-n8-candidate-control-w11/ch8-cal1/fallback_request.py:692) · [N8-модель в binding](/root/kani-pr752-n8-candidate-control-w11/ch8-cal1/fallback_binding.py:303) · [Телеметрия](/root/kani-pr752-n8-candidate-control-w11/ch8-cal1/telemetry.py:246)

```bash
git -C /root/verify-rust-std-pr752-n8-candidate-w11 diff 791b83df97 2cb2d20c06
git -C /root/kani-pr752-n8-candidate-control-w11 diff f48a3323d1 78a8cfac66
git -C /root/kani-pr752-n8-candidate-control-w11 diff 467af9cb8d b11123e81f
```

| Вход | SHA-256 |
| --- | --- |
| `ch8-cal1/FALLBACK-REQUEST.json` | `3d78730cedded7097b970485309b3bc1bc3d945c1e054af4fb4225cfae250b9d` |
| `ch8-cal1/fallback-overlay.bundle` | `ea0fdf978774ff8bbdcbc7c674463d742f09d9df8c38d85e81edaf650724b94d` |
| Roster, канонический JSON `roster` | `f686a854be48bded55bf4067ee1a5c4ad15b71e72b5044d39bd83afc0a097067` |
| Bindings: `id`, `check`, `replace`, `anchors`, `call_site`, `n8_model` по слотам | `eb1703f3142e1b30158be9579bcec59e03e3e9a811f05250ec08ef008351c326` |
| `leaf_gate`, канонический JSON | `fbae3646402f6b4bc7884c6a7b0e2243eec238415cb69707ab8b59dae3c55ff6` |
| Identity контракта `insert_tail` на кандидате (без cfg и под `kani_smallsort_controls`) | `5b18d14c40724fadb090f91d9bba78cd50ce3efb83eba62c8a017e622e635446` |

Канонический JSON — как раньше: `sort_keys`, разделители `,`/`:`. Bundle рекламирует только `2cb2d20c06` как `HEAD` с предпосылкой `791b83df97`. Gate trigger прежний: push attempt 1 в `refs/heads/uninit-ci/ch8-q-pilot-v1` форка `Tiramisu-Cake/kani`, единственный parent `467af9cb8d`. Tree берётся из **новой Actions variable `CH8_PR752_N8_CANDIDATE_TRIGGER_TREE`**.

## Std: дифф кандидата против `791b83df97`

Три файла, +454/−2. `Cargo.toml` не меняется: в нём остаётся только прежний `kani_smallsort_controls`.

- **`smallsort.rs`, +45/−2.**
  - После `insert_tail_contract_len` добавлена `insert_tail_modifies_len` под `#[cfg(kani)]` (`:637–661`). Тело — lenform-функция без изменений. Комментарий для upstream-ревью объясняет две вещи. Почему длины равны: при выполненных `requires` `insert_tail_contract_len > 1`, значит, `begin` и `tail` в одной аллокации, `begin < tail` и расстояние кратно размеру элемента. Смещения в объекте отличаются на то же расстояние. Почему функций две: `requires` оставлены на адресной функции, которую уже утверждает каждая точка подстановки. Write set читает объект и смещения, и symex сводит их к константе при `tail = begin + const`. Поэтому havoc подставленного вызова — константной длины.
  - Опубликованный `modifies` (`:680–686`) считает длину через `insert_tail_modifies_len`. Прежняя пара «узкий published `modifies` + lenform-`modifies`» больше не нужна: атрибут один, `cfg_attr(kani, …)`.
  - N8 `requires`/`ensures` (`:690–703`) — те же выражения, что в overlay, но под `cfg_attr(kani, …)`. Перед ними три строки комментария о том, где клаузы равны `true`.
  - В комментарии к `insert_tail_contract_len` слово «modifies» заменено на «requires»: modifies её больше не вызывает.
  - `requires` и runtime-тело `insert_tail` байт в байт прежние. Это проверяет валидатор: после отмены трёх правок файл равен blob базы `73e2898580`.
  - Контракт `small_sort_fallback` не перенесён: lean-корень зовёт fallback как обычную функцию.
- **`verify.rs`, +9.** `pub(super) mod fallback_n8;` без cfg, строка в карте модулей и абзац о домене `fallback_n8` рядом с правилом пар Check/Replace.
- **`verify/fallback_n8.rs`, +400 (новый).** Модель только для `insert_tail`: `N8Model` без `fallback_*`, `tail_geometry`, `n8_sorted`, `n8_count`, `assert_frame`, `cover_fallback_inputs`, `region_lens`, `regions_match`. Корни:
  - семь листов `n8_leaf_r{1…7}_check`, `proof_for_contract(insert_tail)`, через общий `n8_leaf::<R>`;
  - `n8_fallback_original` — бывший `n8_fallback_original_lenform_lean`;
  - `n8_fallback_corrupt_low_bit` под `#[cfg(kani_smallsort_controls)]` — бывший `n8_fallback_lean_corrupt_low_bit`.

  Тела совпадают с lean-overlay `9171f0ebd4`. Изменились имена функций и метки: убраны `REV2_` и `LENFORM`/`LEAN`. У covers входных классов снято слово `returns`: covers стоят до вызова. Rel7, прежний Original, `n8_fallback_check`, `n8_insert_tail_check`, compose-корни и прежние контроли не перенесены. Импорт `insert_tail` вынесен отдельно с `#[allow(unused_imports)]` и комментарием. В Kani `87c87010ed` макрос `proof_for_contract` превращает путь в строковый атрибут (`kani_macros/src/sysroot/contracts/mod.rs:580–595`), поэтому rustc не видит использования. Раньше импорт был занят прямым вызовом в `n8_insert_tail_check`.

| Было (lean-overlay) | Стало |
| --- | --- |
| `n8_leaf_r{r}_check_lenform`, `n8_leaf_lenform` | `n8_leaf_r{r}_check`, `n8_leaf` |
| `n8_fallback_original_lenform_lean` | `n8_fallback_original` |
| `n8_fallback_lean_corrupt_low_bit` | `n8_fallback_corrupt_low_bit` (под controls) |
| `REV2_N8_LEAF_LENFORM_*`, `REV2_N8_*` фрейма | `N8_LEAF_*`, `N8_*` |
| `REV2_N8_FALLBACK_ORIGINAL_LEAN_POST` | `N8_FALLBACK_ORIGINAL_POST` |
| `REV2_N8_FALLBACK_LEAN_FULL_MULTIPLICITY` | `N8_FALLBACK_FULL_MULTIPLICITY` |
| `lenform_region_lens`, `lenform_regions_match` | `region_lens`, `regions_match` |

Ожидаемый штатный набор — 255: 61 + 7 = 68 contract и 186 + 1 = 187 standard. Discovery записывает фактическое число (ниже).

## Границы новых клауз (пункт 3)

**В коде.**
- По типу: `N8Model<T, F>` для всех `T`, `F` — blanket impl с `default fn`, которые возвращают `true` и `INACTIVE`. Специализация одна: `N8Model<u64, U64Cmp>`, где `U64Cmp = fn(&u64, &u64) -> bool`.
- По значению: каждый метод специализации начинается с `!active(cmp) ||` или `if !active(cmp) { return INACTIVE }`. `active` требует ненулевой `N8_BEGIN` и ровно `LtU64::CMP`. `N8_BEGIN` пишет только `arm`, а `arm` зовут только лист, Original и контроль.
- Три прежних `proof_for_contract(insert_tail)` и `rejects_insert_tail_equal_begin_u64` передают function item `arbitrary_less::<u64>`. Его тип не `U64Cmp`, поэтому выбирается blanket impl, и специализированный код в этих harness не мономорфизируется. Те же строки `insert_tail_contracts.rs`/`helper_contracts.rs` кандидат не трогает.

**Тестом.** `check_n8_model` в валидаторе фиксирует blanket impl дословно, единственную специализацию, охранные префиксы всех трёх методов, `active`, `U64Cmp`, запись `N8_BEGIN` только в `arm`, ровно три вызова `arm` и вызовы с function item в двух файлах прежних harness. Отклоняются мутации: blanket `tail_post` → `false`; `tail_pre` без `!active`; `active` без проверки сессии; лишний `impl<F> N8Model<u64, F>`; лишний `arm`.

**Якорем в прогоне.** В binding новая проверка `n8_model`:
- у листов (`active`) должно быть хотя бы одно свойство в `fallback_n8::n8_count`. Его зовут только `tail_snapshot`/`tail_post` специализации;
- у трёх прежних Check и у `rejects` (`inactive`) — ни одного свойства в функциях специализации (`active`, `registered_begin`, `tail_geometry`, `tail_len`, `n8_sorted`, `n8_count`) и хотя бы одно свойство в `smallsort.rs`, чтобы пустое совпадение не прошло при смене формата места. Свойства blanket impl и derive `N8Snapshot` допустимы.

`n8_model` входит в `projection_state` и в gate листов. Плюс у прежних Check якорь `n8_ensures` (`:696–703`, `SUCCESS`), у `rejects` — `replaced_n8_requires` (`SUCCESS`).

**Влияние на три прежних Check.** Клаузы для них — константы: `requires` — `assume(true)`, `ensures` — одно новое свойство `|_| true`, `old` хранит `INACTIVE`. Память они не читают. Существенное изменение для этих harness — форма длины в `modifies` при символическом `tail` (1…7, 8…15, 1…4). Write set тот же. Будет ли выигрыш, как у листов, неизвестно; вердикт ожидается прежний. Замер — слоты 10–12.

## Control

База — control lean `f48a3323d1`. Дифф: 14 файлов, +2228/−1700 (из них ≈1500 — `FALLBACK-REQUEST.json`, ≈1300 — тесты).

- **Request** (`fallback_request.py`, `FALLBACK-REQUEST.json`). Схема `smallsort-pr752-n8-candidate-v1`. `overlay` — кандидат, `overlay_chain` пуст. Профили `default` (cfg пуст) и `controls` (`kani_smallsort_controls`). `contract` каждой строки — identity под её cfg. Ядро identity без поля `cfg` (`contract_core`) у всех строк одно: `5b18d14c…`. Новые поля строки: `n8_model`, `unsatisfied_covers`, `require_reached_safety`. Setup 40 мин (было 50), остаток job-бюджета 10:25.
- **Roster, 13 слотов:**

  | # | Слот | Harness | Роль | cfg | Gate | Ожидание |
  | --- | --- | --- | --- | --- | --- | --- |
  | 1–7 | `N8-LEAF-R{7,1…6}-CHECK` | `fallback_n8::n8_leaf_r{r}_check` | Check `insert_tail` | — | leaf | VERIFIED, `n8_model=active` |
  | 8 | `N8-FALLBACK-ORIGINAL` | `fallback_n8::n8_fallback_original` | Original, Replace `insert_tail` | — | after_leaves | VERIFIED |
  | 9 | `N8-FALLBACK-CORRUPT-LOW-BIT` | `fallback_n8::n8_fallback_corrupt_low_bit` | Original, Replace | controls | after_leaves | FAILED на `:399` |
  | 10 | `INSERT-TAIL-BACKING17-TAIL1-TO7` | `insert_tail_contracts::insert_tail_safety_u64_backing17_tail1_to7` | Check | — | independent | VERIFIED, `inactive` |
  | 11 | `INSERT-TAIL-BACKING17-TAIL8-TO15` | `insert_tail_contracts::…_tail8_to15` | Check | — | independent | VERIFIED, `inactive` |
  | 12 | `INSERT-TAIL-TAIL1-TO4-BACKING5` | `helper_contracts::insert_tail_safety_u64_tail1_to4_backing5` | Check | — | independent | VERIFIED, `inactive` |
  | 13 | `REJECTS-INSERT-TAIL-EQUAL-BEGIN` | `helper_contracts::rejects_insert_tail_equal_begin_u64` | Original, Replace | controls | independent | FAILED на `begin < tail`, `inactive` |

  Независимые слоты идут при закрытом gate. Порядок ролей leaf → after_leaves → independent проверяет `load`.
- **Якоря.** Листы: `n8_ensures` `:696–703`, `activation` `:243`, `region` `:244`, фрейм `:185/190/191/192`, `registered_begin` `:248`. Original: `replaced_safety_requires` `:668–679`, `replaced_n8_requires` `:690–695`, `activation` `:324`, `regions` `:325`, `post` `:329–336`. Контроль: `expected_failure` `:399` (`FAILURE`), оба replaced requires, `input_premise` `:357`, `activation` `:362`, `before_corruption` `:366–373`, `corruption_keeps_frame` `:391–397`. Прежние Check: `n8_ensures`, у helper-варианта ещё `frame` `helper_contracts.rs:169`. `rejects`: `expected_failure` — маркер `begin<tail&&insert_tail_contract_len(begin,tail)>1` в `:668–679` (`FAILURE`), `replaced_n8_requires` `SUCCESS`. Call site `smallsort.rs:767` (цикл `:764–770`) — у слотов 1–9.
- **Приёмка** (`fallback_projection.py`).
  - Якорь отказа ищется по статусу `FAILURE`. Метка сравнивается по описанию или по маркеру.
  - Covers, которые обходит подставленный вызов (`helper contract comparator true/false` у `rejects`), должны быть `UNSATISFIABLE`/`UNREACHABLE`. Строка `** S of N cover properties satisfied` сверяется с `S` = числу обязательных covers.
  - Требование «достигнуты safety-свойства» осталось у lean-контроля и снято у `rejects`: он падает на `requires` в точке вызова.
- **Gate** (`leaf_problems`). Листы как раньше и плюс `n8_model=OBSERVED`. Gated-строки сравниваются по ядру контракта, overlay, Replace и call site. Их cfg — `[]` или `[kani_smallsort_controls]`: controls не включает ни одной клаузы, identity под ним отличается только полем `cfg`.
- **Setup** (`fallback_run.py`). Compile preflight под обоими cfg. Discovery одна, под пустым cfg: `kani list` в `47556717540` шёл 884 с, второй такой прогон не влез бы в бюджет. Проверки discovery:
  - в модуле ровно 7 Check и 1 Original, и контроль не утёк в default;
  - есть все 11 default-селекторов;
  - пишется `smallsort_registrations`/`smallsort_total` и флаг `smallsort_matches_expectation` против 68/187. Несовпадение — не fatal, число берётся по discovery.

  Controls-профиль получает `COMPILE_ONLY`. Существование двух controls-селекторов проверено по исходнику, а `--exact` в слоте упадёт при отсутствии.
- **Телеметрия** (`telemetry.py`, раздел 1 разбора).
  - Выборка после выхода CBMC без живого `kani` больше не считается. `after_verifier` тогда `null`, `after_verifier_reason=DRIVER_EXITED_WITHIN_ONE_INTERVAL`, счётчик `after_verifier_samples_without_driver`.
  - На каждой выборке читается `VmHWM` каждого PID драйвера из `/proc/<pid>/status` с проверкой identity до и после чтения. Сбой чтения оставляет последнее хорошее значение и считается в `read_failures`.
  - В `SUMMARY` по слоту: `driver_after_cbmc_reason`, `driver_hwm_kib`, `driver_processes`, `n8_model`. По job — `smallsort_discovery`.
  - Тест «драйвер вышел раньше выборки» воспроизводит `47556717540`: CBMC жил, следующая выборка без `kani`. Пик `null` с причиной, HWM = 1 351 116 KiB.
- **Workflow.**
  - Имя, `concurrency` и каталог состояния `ch8-pr752-n8-candidate`, артефакт `ch8-pr752-n8-candidate-…`.
  - env `PR752_N8_CANDIDATE_TRIGGER_TREE` из `vars.CH8_PR752_N8_CANDIDATE_TRIGGER_TREE`.
  - Prepare — 40 мин (= setup-бюджет), measure — 50 мин (13 × 215 + 120 = 2 915 с). Остальные шаги и argv прежние.
- **Тесты — 194.**
  - Запросы и roster.
  - 25 мутаций кандидата на реальном коммите и чужой parent:
    - тело `insert_tail`, возврат опубликованной длины, `requires` на новой длине, правка функции длины;
    - N8-клауза под старым cfg, контракт `small_sort_fallback`;
    - `Cargo.toml`, cfg у `mod fallback_n8`, fn-pointer в `helper_contracts.rs`;
    - диагностический корень, контроль без cfg, Original как Check, пять мутаций границы N8;
    - лист с чужим `r`, прямой вызов `insert_tail`, covers после вызова, срез в посте, лишняя премиса, литерал контроля, сдвинутый якорь, слово `lenform`.
  - Identity контракта.
  - `n8_model` active/inactive и его отказы.
  - `rejects` в приёмке: отказ N8 requires вместо safety, выполненный обходной cover, пустой список обходных covers.
  - Gate с controls-строкой, независимые слоты при закрытом gate, две cfg-подготовки, discovery-счёт, телеметрия HWM и чтение `/proc`.

## Argv

Профиль у всех слотов прежний:
- stock Kani `87c87010ed`, `--exact --jobs=1 --no-assert-contracts`, `--cbmc-args --object-bits 12`, CaDiCaL;
- unwind — атрибут harness: 36 у слотов 1–9, 32 у 10–11, 16 у 12–13;
- uninit и validity выключены, `-Z` прежние;
- лимиты: 120 с VT, 180 с cold wall, окно слота 205 с, группа 4 GiB с резервом 2 GiB;
- засчитывается только `projection_state=COMPLETE` с `contract_matches=true` и VT ≤ 120 с.

```text
<tool>/scripts/kani verify-std -Z unstable-options -Z function-contracts -Z mem-predicates -Z float-lib
  -Z c-ffi -Z loop-contracts -Z quantifiers -Z stubbing --no-assert-contracts
  --harness slice::sort::shared::smallsort::verify::fallback_n8::n8_fallback_original --exact --jobs=1
  --output-format=regular -Z export-json --export-json <work>/export.json --verbose
  --target-dir <work>/kani-target <std>/library --cbmc-args --object-bits 12
```

`KANI_JOBS=1`, checkout `2cb2d20c06`. У слотов 1–8 и 10–12 `RUSTFLAGS` не задан, как в матрице. У слотов 9 и 13 — `RUSTFLAGS=--cfg=kani_smallsort_controls`. У остальных слотов меняется только `--harness`.

## Ожидания до прогона

Опоры: `47556717540` (lean-overlay, те же тела листов и корней) и VT матрицы на `791b83df97` по Ubuntu.

| # | Слот | Вердикт | Symex шаги | Пик CBMC | Драйвер | VT | Прочее |
| --- | --- | --- | ---: | ---: | --- | ---: | --- |
| 1–7 | листы `r = 7, 1…6` | `VERIFIED/MATCHED`, `n8_model` active | как в `47556717540`, ±2 %: 65 131 при `r = 7`, 29 311…58 405 | ≤0,65 GiB | после CBMC до ≈1,2 GiB, HWM ≈1,2–1,3 GiB | 12–25 с | 4/4 covers, `assigns` и `n8_ensures` `SUCCESS` |
| — | gate | `OPEN`, 7/7 | — | — | — | — | `contract_sha256=5b18d14c…` |
| 8 | `N8-FALLBACK-ORIGINAL` | `VERIFIED/MATCHED` | ≈225–240 тыс. (было 236 931) | ≈0,8–0,9 GiB | пока жив CBMC ≈1,3 GiB; после — вероятно `null` с `DRIVER_EXITED…`; HWM ≈1,3–1,5 GiB | ≈30 с, ≤60 с | 5/5 covers, `havoc_unwind=ABSENT` |
| 9 | `N8-FALLBACK-CORRUPT-LOW-BIT` | `FAILED/MATCHED`, exit 1, единственный отказ `:399` | ≈231 тыс. | ≈0,75 GiB | как у 8 | ≈30 с | 1/1 cover |
| 10 | `…tail1_to7` | `VERIFIED/MATCHED`, `n8_model` inactive | базы нет | ≤2,2 GiB (см. ниже) | нет базы | 13–24 с | 5/5 covers |
| 11 | `…tail8_to15` | `VERIFIED/MATCHED`, `n8_model` inactive | базы нет | ≤2,4 GiB (см. ниже) | нет базы | 25–46 с | 5/5 covers |
| 12 | `…tail1_to4_backing5` | `VERIFIED/MATCHED`, `n8_model` inactive | базы нет | малый | нет базы | 13–24 с | 7/7 covers, `frame` `SUCCESS` |
| 13 | `rejects_insert_tail_equal_begin_u64` | `FAILED/MATCHED`, exit 1, единственный отказ — safety `requires` | малый | малый | малый | <2 с | 1 из 3 covers, comparator covers `UNSATISFIABLE`/`UNREACHABLE` |

Пик группы у слотов 1–9 по-прежнему ожидается на `kani-compiler` (≈2,2 GiB), поэтому пик драйвера читать из `driver_*` и `driver_hwm_kib`, а не из `peak_rss_kib`. Листы, Original и контроль — те же тела, что в `47556717540`. Отличия кандидата: нет cfg; у `small_sort_fallback` больше нет обёртки контракта; в трейте нет `fallback_*`; переименованы метки. Шаги могут немного уйти, вердикты — нет.

**База для слотов 10–13.**
- **VT** — матрица на `791b83df97`, Ubuntu, партиция p4: run `46888811073` (job `143487019185`) и run `46937696754` (job `143917553465`), таблицы `/root/ch8-artifacts/ci752-20261203/ub-new.tsv` и `ub-run3.tsv`.
  - `tail1_to7`: 17,90 и 18,19 с;
  - `tail8_to15`: 34,90 и 34,64 с;
  - `tail1_to4_backing5`: 17,79 и 18,25 с.

  macOS (`mac-new.tsv`): 27,24 / 40,95 / 24,60 с. Оговорка: матрица гоняет партицию целиком, а здесь одиночный слот с `--jobs=1`.
- **Память** этих harness на `791b83df97` не мерилась: логи матрицы RSS не пишут. Значит, этот job даст первый замер. Ближайший старый ориентир — VEIGHTROWS на старой голове и старом Kani (`veightrows/evidence/summary.md`): CBMC 2,41 GiB у `tail8_to15` и 2,19 GiB у `tail1_to7`, VT тогда 61 с. По нему видна риск-точка: если драйвер на `tail8_to15` возьмёт больше ≈1,6 GiB, группа превысит 4 GiB.
- **`rejects`** в матрицу не входит, на `791b83df97` его не гоняли. Последний замер — insertpfc g1 (`insertpfc/g1-evidence/summary.md`, старая голова): `FAILED`, VT 0,19 с, 1/205 отказ на `begin < tail && …`, 9 unreachable, covers 1/3.

**Что означает исход:**

- **Всё по ожиданию.** Перенос и штатный N8 готовы к полной матрице: листы и lean Original на опубликованной форме, контроль matched, прежние Check с `n8_model` inactive, `rejects` падает на `begin < tail`.
- **Лист не `VERIFIED/COMPLETE` или `n8_model` не OBSERVED.** Gate закрыт, слоты 8–9 `NOT_STARTED`, 10–13 идут. `n8_model=UNKNOWN` при `VERIFIED` — ошибка формы места свойств (control), Std не меняется.
- **Прежний Check `RSS_LIMIT`.** Это предел группы 4 GiB нашего профиля, в матрице его нет. Время и память до остановки сохранятся в receipt. Нужно решение координатора, мерить ли его отдельно с большим пределом. Если тот же harness `FAILED` — регрессия переноса формы длины, нужен разбор трассы.
- **Прежний Check `n8_model=UNKNOWN` при `VERIFIED`.** Специализированный код достигнут вне сессии — это противоречит разбору типов. Нужен разбор, вывод о границе клауз не подтверждён.
- **`rejects` `FAILED`, но не на safety `requires`**, или `UNSATISFIABLE`-covers устроены иначе (например, comparator covers отсутствуют). Расхождение приёмки в control, Std не меняется, повтор после правки.
- **Compile preflight под одним из cfg не прошёл.** Setup фатален, все слоты `NOT_STARTED`. Новое в Std: функциональные клаузы и модуль теперь компилируются без cfg, а импорт стоит с `#[allow(unused_imports)]`.
- **`smallsort_matches_expectation=false`.** Не останавливает job, число берётся по discovery. Причину разобрать до матрицы.

## Часы

Одна job `ubuntu-24.04`, cap 120 мин.

| Этап | Граница |
| --- | --- |
| Setup (pins + self-test, checkout, deps, build, два preflight, discovery) | до 40:00 |
| Тринадцать слотов: 13 × 205 с + 13 × 10 с | до 86:35 |
| Пост-аттестация | до 88:35 |
| Финализация (finish ≤ 5 мин + upload ≤ 7 мин) | до 100:35 |
| Резерв | до 109:35 |
| Остаток | 10:25 |

В `47556717540` setup закончился на 1 235 с от epoch, из них discovery — 884 с, compile preflight — 28 с. Второй preflight добавит ≈30 с, итого setup ≈21–22 мин. Слоты:
- листы — 51–68 с wall, как раньше;
- Original и контроль — ≈63 с;
- прежние Check — ≈30 с компиляции и 18–35 с VT, итого ≈55–80 с;
- `rejects` — ≈35 с.

Итого слоты ≈13–14 мин, финализация ≈3 мин. **Ожидаемое фактическое время — около 38–41 минуты.** При закрытом gate job короче на ≈2 мин.

## Перепривязка после сдвига строк `smallsort.rs`

Сдвиг: базовые строки до `:636` на месте. Строки `:637–660` уходят на +26, всё с `:661` — на +43. В `verify.rs` +3 строки после `:28`, +5 после `:42`, +1 в списке модулей. Файлы `verify/*.rs`, кроме нового модуля, не менялись. Внешние тексты и исторические строки ledger не правились.

**Описание #752** (голова `791b83df97`, обновлено 2026-12-03). Номеров строк и якорей `#L…` нет, ломаться нечему. Устаревают факты, их правка — этап 4 плана:
- «proved by 16 `proof_for_contract` harnesses» — станет 23;
- строка таблицы «Contract proofs on profiles | 36 | … `insert_tail` 5»;
- домен `insert_tail` (tail 1…4 из 5 и 1…15 из 17) — добавить u64 N8, `r = 1…7` после второго из 10 элементов;
- «`smallsort.rs` gains only the contract attributes, a comment on their write sets, three `cfg(kani)` geometry predicates…» — предикатов четыре, плюс N8-клаузы;
- «adds 4,523 lines across 19 files» — станет ≈4 975 строк в 20 файлах;
- 247 → 255 harness;
- абзац «Fallback up to 16».

**Таблица классов UB для #733** (`UB-CENSUS-733-CLASSIFY.md`, координаты на `791b83df97`):

| Место в таблице | Было | На `2cb2d20c06` | Текст строки |
| --- | --- | --- | --- |
| ITER (строки 24, 34, 40, 367) | `smallsort.rs:321` | `:321` без изменений | `for offset in [0, len_div_2] {` |
| SELECT, `swap_if_less` (25, 46) | `smallsort.rs:493–494` | `:493–494` без изменений | `hint::select_unpredictable(should_swap, …)` |
| SELECT, `sort4_stable` (25, 46) | `:782–790` | **`:825–833`** | `let min = …select_unpredictable(c3, c, a);` … `let hi = …` |
| 5181, `bidirectional_merge` `modifies` (28) | `smallsort.rs:914` | **`:957`** | `#[cfg_attr(kani, crate::kani::modifies(ptr::slice_from_raw_parts_mut(d…` |
| CLOSURE, network, `ub_census` (`verify/types.rs:72, 84, 144, 155`, `tag_permutation.rs:66`, `network.rs:18`) | — | без изменений | файлы не менялись |

Опубликованный комментарий в #733 (`issuecomment-7358965252`) номеров строк не содержит. Устареет только «all 247 SmallSort harnesses»: после обновления их 255. Повтор трёх прежних Check под uninit и validity для #733 — следующий пакет, здесь не готовился. Ссылки на коммиты в #752 и ledger указывают на SHA и не ломаются.

## Локальная проверка

- **Std:**
  - `rustfmt --edition 2024 --config use_small_heuristics=Max,skip_children=true --check` на трёх файлах коммита, тулчейн `nightly-2026-11-19` (`rustfmt 1.12.0-nightly 65ce8611fe`), — без замечаний. Что rustfmt реально ловит ошибки, проверено на заведомо плохом файле (exit 1);
  - `git diff --check 791b83df97 2cb2d20c06` — без замечаний;
  - новых строк длиннее 100 символов нет.
- Валидатор кандидата (`check_bundle` → `check_candidate_layout`) на shallow-клоне базы прошёл: refs и HEAD не меняются, все 25 мутаций и чужой parent отклоняются с ожидаемыми причинами.
- `python3 -B -m unittest discover -s ch8-cal1` от root — 194 теста прошли за ≈117 с. `py_compile` всех модулей проходит. PyYAML разбирает workflow, `bash -n` проходит для всех `run`-шагов (тест workflow). `git diff --check f48a3323d1 78a8cfac66` чистый.
- **Pins-шаг от `nobody`.** Блоки `run` шагов 0 и 2 закоммиченного workflow выполнены под `bash -eo pipefail` на свежем клоне control, принадлежащем `nobody`. Trigger — синтетический `commit-tree b11123e81f -p 467af9cb8d` (`f39f3fe83b`, только локально). Результат:
  - `trigger_admitted=true`, `std=791b83df97…`, `tool=87c87010ed…`, в `trigger.json` parent `467af9cb8d` и `approved_tree=b11123e81f`;
  - на шкалах `native/1/5/60` группы дали 110 + 84 = 194 = discovery;
  - три Std-теста пропущены: worktree кандидата недоступен `nobody`, как и на раннере;
  - шаг занял 451 с (лимит шага 12 мин), exit 0.
- Cargo, rustc, Kani, CBMC, push, CI и Actions variables не запускались и не менялись.

## Узкие места для ревью

1. **Компиляция без cfg не проверена локально.** Код модуля и клауз тот же, что компилировался в `47556717540` под двумя cfg. Новое — только безусловность и `#[allow(unused_imports)]` на отдельном `use`. Specialization (`default fn`) в `core` уже работала в overlay.
2. **Comparator covers у `rejects`.** Приёмка ждёт ровно три covers, два из них не выполнены. Опора — insertpfc g1 на старой голове (1/3). Если на `87c87010ed` они исчезнут из GOTO, слот уйдёт в `INCOMPLETE` с причиной «cover inventory». Std это не затрагивает.
3. **Память прежних Check под пределом 4 GiB** — см. базу выше. Единственный старый замер CBMC у `tail8_to15` — 2,41 GiB.
4. **`n8_model` inactive опирается на имена функций в месте свойства** (`fallback_n8::active`, …). Если Kani выдаст специализированную функцию под другим путём, проверка не найдёт свойств и даст ложный OBSERVED. Страховка: у листов тот же разбор обязан найти `fallback_n8::n8_count`, иначе gate закрыт. Значит, формат проверен в том же job.
5. **`#[allow(unused_imports)]` в коде для upstream.** Альтернатива — путь `super::super::insert_tail` в атрибутах. Она меняет строку `target_fn` в экспорте относительно `47556717540`, поэтому выбран `allow` с комментарием.
6. **Слова в комментарии к `insert_tail_modifies_len`** — для upstream-ревью, их стоит вычитать. Утверждение «symex сводит к константе» опирается на листы lenform (VT втрое ниже), а не на отдельный замер.

## Следующий шаг

Ревью: `791b83df97..2cb2d20c06` и `f48a3323d1..78a8cfac66`. После GO координатор:

1. ставит `CH8_PR752_N8_CANDIDATE_TRIGGER_TREE=b11123e81f199f8f010081678b9294c2b29bd7f1`;
2. создаёт trigger `git commit-tree b11123e81f199f8f010081678b9294c2b29bd7f1 -p 467af9cb8dba0e3be78a8d7d07672a1943c4806b`;
3. пушит его в `uninit-ci/ch8-q-pilot-v1` форка `Tiramisu-Cake/kani`.

Workflow этого tree читает только новую переменную. Bundle несёт коммит кандидата, отдельный push Std для job не нужен. Push кандидата в ветку pr752 и полная матрица на обеих ОС (workflow `375854656`) — после целевого job, решение координатора. Матрица `kani.yml` берёт из ветки уже коммит кандидата. Для неё: 7 листов попадут в p4, где все contract-harness, а это самая долгая партиция Ubuntu (80 мин в `46937696754`), — ≈+2–3 мин VT. Lean Original попадёт в p2, ≈+0,5 мин.

## Раунд 1

Ревью кандидата — GO_WITH_NITS, три замечания к комментариям Std. Правки только в комментариях. Std-коммит amend, parent прежний `791b83df97`. Control — новый коммит поверх `78a8cfac66`. **Актуальны SHA этого раздела**, таблицы выше относятся к раунду 0.

| Объект | Commit | Tree | Parent |
| --- | --- | --- | --- |
| **Std кандидат** | `af13332fbdaa80ebfea65b5d9cb1ed8f5975a34d` | `3ea0f5ca09eeb635806c53bf9aa68674b23d5e54` | `791b83df97` |
| **Control** | `3eec5526475506954cbf405eccdc8557c07e34da` | `7d3279158d47d726f58080940b52b7f4a1747198` | `78a8cfac66` |
| Будущий trigger | Формируется после GO | `7d3279158d47d726f58080940b52b7f4a1747198` | `467af9cb8d` |

| Вход | SHA-256 |
| --- | --- |
| `ch8-cal1/FALLBACK-REQUEST.json` | `031c558bcb601a8d9376e56436464a7aa9dde545cc11f33499a1b2f372cea350` |
| `ch8-cal1/fallback-overlay.bundle` | `7d9536176bc2fb25492b579ea8d75170e6b42e05b0d79f68b6ff3869972b0dd0` |
| Roster, канонический JSON `roster` | `b243ec3c81b70eae7ac9e50e6d93c098492728ee0bccc245311e62993b2d6e0e` |
| Bindings: `id`, `check`, `replace`, `anchors`, `call_site`, `n8_model` | `d44673edee57a7874e78cc5e969dd473b6cb420b02b93aefe95d3ccd073039ee` |
| `leaf_gate`, канонический JSON | `b913921454a9c21cf1185f4c6f07c99cbbcf8711a1bf745c4d9a2c899c8f857a` |
| Identity контракта `insert_tail` (без изменений) | `5b18d14c40724fadb090f91d9bba78cd50ce3efb83eba62c8a017e622e635446` |

```bash
git -C /root/verify-rust-std-pr752-n8-candidate-w11 diff 2cb2d20c06 af13332fbd
git -C /root/kani-pr752-n8-candidate-control-w11 diff 78a8cfac66 3eec552647
```

**Std** (`2cb2d20c06..af13332fbd`: 3 файла, +13/−15, только комментарии):
1. **Когда N8-клаузы активны.** Новый текст в трёх местах: `smallsort.rs:687–689`, модульный doc `fallback_n8.rs:7–10` и абзац в `verify.rs`. Клаузы активны только для `u64` с компаратором ровно `LtU64::CMP` и ненулевым `N8_BEGIN`, иначе `true`. Check-гарнессы стартуют с произвольными статиками, поэтому каждый гарнесс на этом домене обязан выставить `N8_BEGIN` через `arm`. Doc у `active` тоже говорит «non-null `N8_BEGIN`» вместо «registered session». Формулировки «unless a `fallback_n8` harness registered `begin`» и «unregistered session» убраны.
2. **Комментарий у `n8_fallback_original`.** Часть про reachability-проверки сокращена до одного предложения: «The post uses no index or arithmetic, so it adds no reachability check.» Три строки стали одной.
3. **`verify.rs`.** «at positions 1 through 7 after the second of ten elements, one Check per position» заменено на «at tail offsets 1 to 7 from `&v[1]` in ten elements, one Check per offset».

`#[allow(unused_imports)]` оставлен как есть. rustfmt `nightly-2026-11-19` на трёх файлах и `git diff --check 791b83df97 af13332fbd` чистые, строк длиннее 100 символов нет.

**Сдвиги строк.**
- `smallsort.rs`: комментарий сохранил три строки, поэтому координаты контракта (`:668–703`, заголовок `:704`), call site `:767` и вся таблица перепривязки для #733 (`:321`, `:493–494`, `:825–833`, `:957`) прежние. Сверено по тексту `af13332fbd`.
- `fallback_n8.rs`: строки до `:305` на месте, поэтому якоря листов и фрейма не меняются. Начиная с комментария Original всё уходит на −2:
  - Original: `activation` `:322`, `regions` `:323`, `post` `:327–334`;
  - контроль: `input_premise` `:355`, `activation` `:360`, `before_corruption` `:364–371`, `corruption_keeps_frame` `:389–395`, `expected_failure` `:397`.

  В разделах «Control» и «Узкие места» выше читать эти номера.

**Control** (`78a8cfac66..3eec552647`: 4 файла, +79/−78).
- Новые пины кандидата и bundle, перенесённые якоря Original и контроля.
- Замороженные тексты `N8_CLAUSES` и `VERIFY_INSERTS` с новыми комментариями. Число вхождений `fallback_n8` в `smallsort.rs` теперь 4 (было 5).
- Счёт `N8_BEGIN` и `arm(` в `check_n8_model` идёт по коду без комментариев: новые комментарии сами называют `N8_BEGIN`.
- Регенерированный `FALLBACK-REQUEST.json`.
- Логика слотов, приёмки, телеметрии и workflow не менялась.

**Проверки.** `python3 -B -m unittest discover -s ch8-cal1` от root — 194 теста прошли (≈119 с), в том числе 25 мутаций и чужой parent на реальном `af13332fbd`. `py_compile` и `git diff --check` чистые. Pins-шаг от `nobody` на tree `7d3279158d` (синтетический trigger `f235adbb70`, только локально) прошёл: `trigger_admitted=true`, `approved_tree=7d3279158d`, parent `467af9cb8d`, на всех четырёх шкалах 110 + 84 = 194 = discovery, три Std-теста пропущены (worktree недоступен `nobody`), 446 с, exit 0.

**Следующий шаг** — как выше, но с новым tree: `CH8_PR752_N8_CANDIDATE_TRIGGER_TREE=7d3279158d47d726f58080940b52b7f4a1747198`, trigger `git commit-tree 7d3279158d47d726f58080940b52b7f4a1747198 -p 467af9cb8dba0e3be78a8d7d07672a1943c4806b`, push в `uninit-ci/ch8-q-pilot-v1`. Ожидания, расписание и argv прежние, меняются только номера строк якорей Original и контроля.

## Раунд 2

Ревью раунда 1 — GO_WITH_NITS: неточный однострочный комментарий у `n8_fallback_original` и поштучная проверка `arm` в control. Std-коммит снова amend, parent прежний `791b83df97`. Control — новый коммит поверх `3eec552647`. **Актуальны SHA этого раздела.**

| Объект | Commit | Tree | Parent |
| --- | --- | --- | --- |
| **Std кандидат** | `ba127f03ae0e850257ffa8f280a82c53b784b289` | `d86ab26b91860be1619448d8189dd031469f7d06` | `791b83df97` |
| **Control** | `aa26d1f5a9ae50cdf04662912fa87c853a3fb446` | `aa19de62517ec948dd83b7b49514b19f75890c91` | `3eec552647` |
| Будущий trigger | Формируется после GO | `aa19de62517ec948dd83b7b49514b19f75890c91` | `467af9cb8d` |

| Вход | SHA-256 |
| --- | --- |
| `ch8-cal1/FALLBACK-REQUEST.json` | `ea170595d88937dc380236a76204c257a2d1fcba48354a971f5e326afced52bb` |
| `ch8-cal1/fallback-overlay.bundle` | `bfd32158e4bc273d93dd33a62508f924cd431bda35e88644f1f64b2e342f75e4` |
| Roster, канонический JSON `roster` | `609979361c3664b7b273e56fc9818bb9f7c3bf6d77a39dd34f3d95f1e8bdc9a1` |
| Bindings: `id`, `check`, `replace`, `anchors`, `call_site`, `n8_model` (без изменений с раунда 1) | `d44673edee57a7874e78cc5e969dd473b6cb420b02b93aefe95d3ccd073039ee` |
| `leaf_gate`, канонический JSON | `46feddd93f05497ea4758ecfa6b50cb82a70895924947e278e727499968adf45` |
| Identity контракта `insert_tail` (без изменений) | `5b18d14c40724fadb090f91d9bba78cd50ce3efb83eba62c8a017e622e635446` |

```bash
git -C /root/verify-rust-std-pr752-n8-candidate-w11 diff af13332fbd ba127f03ae
git -C /root/kani-pr752-n8-candidate-control-w11 diff 3eec552647 aa26d1f5a9
```

**Std** (`af13332fbd..ba127f03ae`: 1 файл, +2/−2, только комментарий). Предложенная фраза вместе с «and one cover its return.» в одну строку не помещается в 100 символов. Поэтому переверстаны две последние строки комментария, число строк прежнее (`fallback_n8.rs:302–306`):

```text
// states the fallback post (order, multiplicity, frame) and one cover its return. It reads pointers
// at constant offsets without indexing; apart from its assertion and cover, no reachability check.
```

Перечень поста сокращён до «order, multiplicity, frame»; полностью он записан в самой метке и в модульном doc. Слово «арифметика» убрано: `words.add(LAST)` — арифметика указателей. Сказано точно: кроме assert и cover поста, reachability-проверок нет. rustfmt `nightly-2026-11-19`, `git diff --check 791b83df97 ba127f03ae` чистые, строк длиннее 100 символов нет. **Строки не сдвинулись**: все якоря, контракт, call site `:767` и таблица перепривязки — как в раунде 1.

**Control** (`3eec552647..aa26d1f5a9`: 4 файла).
- Новые пины кандидата, bundle и request.
- В `check_n8_model` после общих счётчиков (3 вызова `arm(begin)`, 4 вхождения `arm(`) добавлена поштучная проверка: в `n8_leaf`, `n8_fallback_original` и `n8_fallback_corrupt_low_bit` — ровно один `arm(begin);` в коде без комментариев. Иначе ошибка `<root> must call arm(begin) exactly once`.
- Четыре новые мутации на реальном коммите:
  - Original без `arm` и контроль без `arm` — ловит общий счётчик;
  - `arm` перенесён из Original во второй вызов в `n8_leaf`, общий счёт остаётся 3 — ловит поштучная проверка на `n8_leaf`;
  - `arm` перенесён из контроля во второй вызов в Original — ловит поштучная проверка на `n8_fallback_original`.

  Итого 29 мутаций кандидата и чужой parent.

**Проверки.** `python3 -B -m unittest discover -s ch8-cal1` от root — 194 теста прошли (≈116 с); число тестов прежнее, мутации — subtests. `py_compile` и `git diff --check` чистые. Pins-шаг от `nobody` на tree `aa19de6251` (синтетический trigger `afb787c106`, только локально) прошёл: `trigger_admitted=true`, `approved_tree=aa19de6251`, parent `467af9cb8d`, на всех четырёх шкалах 110 + 84 = 194 = discovery, три Std-теста пропущены (worktree недоступен `nobody`), 444 с, exit 0.

**Следующий шаг** — с новым tree: `CH8_PR752_N8_CANDIDATE_TRIGGER_TREE=aa19de62517ec948dd83b7b49514b19f75890c91`, trigger `git commit-tree aa19de62517ec948dd83b7b49514b19f75890c91 -p 467af9cb8dba0e3be78a8d7d07672a1943c4806b`, push в `uninit-ci/ch8-q-pilot-v1`. Ожидания, расписание, argv и якоря — как в раунде 1.
