# REV2 fallback N8 под lenform · тощие корни композиции

**READY_FOR_REVIEW** · `go=NOT_GRANTED` · `proof_credit=NONE` · ledger Item 2. Подготовлен один Ubuntu-пакет из девяти последовательных слотов на одном overlay. Сначала семь листов `N8-LEAF-R{r}-CHECK-LENFORM`, как в compose. Затем gate в раннере, без изменений. За gate идут два новых тощих корня: Original-композиция `N8-FALLBACK-ORIGINAL-LENFORM-LEAN` и её контроль `N8-FALLBACK-LEAN-CORRUPT-LOW-BIT`. Check целого fallback снят. Профиль и argv прежние. Новое в receipt — пик памяти драйвера `kani` отдельно «пока жив CBMC» и «после выхода CBMC». Следующий этап — независимое ревью Std-коммита и control, затем отдельный GO. [Задание](REV2-FALLBACK-N8-LEAN-TASK.md) · [Разбор 47549465227](REV2-FALLBACK-N8-LENFORM-COMPOSE-HANDOFF.md#разбор-47549465227)

## Коммиты и замороженные входы

| Объект | Commit | Tree | Единственный parent |
| --- | --- | --- | --- |
| Std база (голова pr752) | `791b83df97499363218aac418cc6055f3856a812` | `ee5ae2e4d5d2166943cb3b50957faad7e2b4a7b6` | merge: `7c81693d8c…`, `f94155ef29…` |
| Std overlay N8, rel7, lenform, compose (без изменений) | `c66fd4f3cb…`, `1bf4ab1e43…`, `7268a1a0ed…`, `1c20bfe6b0…` | `59041df53b…`, `c70116fffe…`, `1664bd88ea…`, `874d72877e…` | цепочка от `791b83df97` |
| **Std overlay lean** | `9171f0ebd4ca2dab034a90557f4a25a9c40184fd` | `5458ea4372169b2533471db8c0715011fb18c198` | `1c20bfe6b012b554f347e8eaacc6971e3de0def8` |
| **Control** | `f48a3323d10baf6f10b3e7caf59416f9898cea38` | `f94caa578601f600a5e377b2149b90187a90cae8` | `574ec7d2df5e610ff60734227b6af36a6d19d629` |
| Будущий trigger | Формируется после GO | `f94caa578601f600a5e377b2149b90187a90cae8` | `467af9cb8dba0e3be78a8d7d07672a1943c4806b` |
| Stock Kani | `87c87010eda7797d7fa14033ca68bcbe17184a63` | `dc193aee93e8b6f2764ae49705337d62e5611540` | — |

Std — worktree `/root/verify-rust-std-rev2-fallback-n8-lean-w11`, ветка `work/rev2-fallback-n8-lean-w11`. Control — worktree `/root/kani-rev2-fallback-n8-lean-control-w11`, ветка `work/rev2-fallback-n8-lean-control-w11`. Прежние worktree compose, lenform, rel7 и N8 не тронуты. [Lean-корни](/root/verify-rust-std-rev2-fallback-n8-lean-w11/library/core/src/slice/sort/shared/smallsort/verify/fallback_n8.rs:793) · [Roster](/root/kani-rev2-fallback-n8-lean-control-w11/ch8-cal1/fallback_request.py:278) · [Валидатор lean](/root/kani-rev2-fallback-n8-lean-control-w11/ch8-cal1/fallback_request.py:711) · [Пики драйвера](/root/kani-rev2-fallback-n8-lean-control-w11/ch8-cal1/telemetry.py:205)

```bash
git -C /root/verify-rust-std-rev2-fallback-n8-lean-w11 diff 1c20bfe6b0 9171f0ebd4
git -C /root/kani-rev2-fallback-n8-lean-control-w11 diff 574ec7d2df f48a3323d1
git -C /root/kani-rev2-fallback-n8-lean-control-w11 diff 467af9cb8d f94caa5786
```

| Вход | SHA-256 |
| --- | --- |
| `ch8-cal1/FALLBACK-REQUEST.json` | `e0d0d843c2c6a203f3febcb2c9a9727d35980c7f27955721148f7006a80c9cce` |
| `ch8-cal1/fallback-overlay.bundle` | `f5f957cedd2845d585dd83e85ec5fd330759331277e885661fe4dad400d89d3c` |
| Roster, канонический JSON `roster` | `297d668b3238f60f94e65679282be4abd56f9dfc070948e7dfdd3c955a645ddd` |
| Bindings: `id`, `check`, `replace`, `anchors`, `call_site` по слотам | `b274ba5b2e81dedfc2be2440106305d4c3c87759ea542004e7d40a55c28f8421` |
| `leaf_gate`, канонический JSON | `32e3d2086775d9fa6d395c1e31a4e793bca080a587ee87756981c9093080b10f` |
| Identity контракта `insert_tail` под обоими cfg (без изменений) | `ab46b0609867fdcfe224a0ac5ac28c4f6d99ccbb8584604221f32f12ebac174c` |

Канонический JSON — как раньше: `sort_keys`, разделители `,`/`:`. Методика сверена: на старом request она даёт прежние `59f4ab0d…`, `f105fc3c…`, `8c4296ca…`. `leaf_gate` изменился только полем `overlay` (теперь lean). Bundle рекламирует только `9171f0ebd4` как `HEAD` с предпосылкой `791b83df97` и несёт все пять коммитов overlay. Gate trigger прежний: push attempt 1 в `refs/heads/uninit-ci/ch8-q-pilot-v1` форка `Tiramisu-Cake/kani`, единственный parent `467af9cb8d`. Tree берётся из **новой Actions variable `CH8_REV2_FALLBACK_N8_LEAN_TRIGGER_TREE`**.

## Std: два тощих корня

Один коммит поверх `1c20bfe6b0`: +104 строки в конец `verify/fallback_n8.rs`. Строки 1–791 модуля побайтово прежние, `smallsort.rs` и другие файлы не менялись. Значит, якоря листов (`:629`, `:630`, `:634`), контракт `insert_tail` и его identity — прежние. Оба корня стоят под `#[cfg(kani_smallsort_insert_tail_lenform)]`, оба `proof` + `stub_verified(insert_tail)` + `unwind(36)`. Регистраций под обоими cfg — 10 contract + 9 standard.

**Почему так.** Reach-check в Kani `87c87010ed` ставят только хуки `kani::assert`/`kani::cover`/`kani::check` и MIR-`Assert` (overflow, bounds, сдвиг): `codegen_reachability_check` вызывается только из `hooks.rs` (`Cover`, `codegen_assert_hook`, `Check`) и из `statement.rs` для `TerminatorKind::Assert`. Проверки разыменования (`safety_check` из `codegen_raw_ptr_deref_validity_check`, `pointer_dereference` CBMC), `SafetyCheck`-хук моделей `offset` и `Panic`-хук reach-check не получают. `ub_checks()` под Kani — `false`. В инвентаре B′ (`47541859728`) MIR-проверок выравнивания нет. Отсюда правило для поста: после вызова — только `kani::assert`/`kani::cover`, чтение через сырые указатели с константными смещениями и вызовы функций, которые подстановка `insert_tail` уже выполнила раньше (`n8_sorted`, `n8_count`, `LtU64::probe`, `LtU64::model_less`, `registered_begin`, `<*const u64>::add`, `<*mut u64>::add`). Их MIR-проверки впервые достигаются в первой подстановке, трассы у них короткие. Арифметика с константами тоже даёт MIR-проверку (в инвентаре B′ есть `attempt to subtract with overflow` на `v[BACKING_LEN - 1]`), поэтому смещение `9` — локальный `const LAST`, он вычисляется при компиляции.

- **`n8_fallback_original_lenform_lean`** `:803–830`. До вызова, как в `n8_fallback_original_lenform`: произвольные probe и `[u64; 10]`, `pre`, `pre_count = n8_count(pre[1..])`, канарейки `pre[0]`, `pre[LAST]`, `arm`, активация `:815`, region-утверждение `lenform_regions_match` `:816`. Затем `cover_fallback_inputs(&pre[1..9])` — четыре cover входных классов, тоже до вызова. Вызов `small_sort_fallback` `:818`. После — один `kani::assert` `REV2_N8_FALLBACK_ORIGINAL_LEAN_POST` `:820–828`: `n8_sorted(begin, 8)`, `n8_count(begin, 8) == pre_count`, `*words == pre_first`, `*words.add(LAST) == pre_last`, `LtU64::probe() == probe`, `registered_begin() == begin`. Здесь `words = addr_of!(v) as *const u64`, `begin` — зарегистрированный `&v[1]`. Это ровно `fallback_post` плюс frame: при `last = 8` остаток после хвоста — это `v[9]`, то есть канарейка. Затем один cover возврата `:829`.
- **`n8_fallback_lean_corrupt_low_bit`** `:841–896`. Литерал `[_, 14, 2, 3, 4, 7, 6, 11, 16, _]` и `probe = 16` прежние. До вызова — предпосылка кратности `:849–852` и активация `:857`. После вызова — cover возврата `:859`. Затем один комбинированный assert «до порчи» `:861–869`: порядок, кратность 1, канарейки, probe, начало. Поиск слова — макрос `find!(0 1 2 3 4 5 6 7)`, восемь константных сравнений `*begin.add(i) == PROBE` без цикла. Указатель `at` стартует с `null`: если слова нет, порча даст отказ разыменования, то есть второй отказ и несовпадение контроля. Порча `*at = word ^ 1`. Один assert сохранения `:886–893`: ключ через `!model_less` в обе стороны (без `key()`, у неё свой сдвиг), порядок, канарейки. Последний — итоговый `REV2_N8_FALLBACK_LEAN_FULL_MULTIPLICITY` `:894`. Отказать обязан только он: после переворота младшего бита слов 16 нет.

**Длинные трассы.** У Original-lean их три: reach комбинированного assert, reach cover и сам cover. У контроля шесть: cover и его reach, три reach утверждений после вызова, трасса отказа итогового. В compose-корнях было ≈30–40 (разбор, раздел 2).

**Цена.** Отказ комбинированного assert не скажет, какое условие нарушено. Covers входных классов теперь показывают достижимость класса на входе, а не возврат на этом классе. Вакуумности это не добавляет: requires подстановки утверждаются в точке вызова, а ensures выполнимо для любого допустимого входа — его выполняет фактический `insert_tail`, что и проверяют семь листов. Возврат вообще подтверждают cover `:829` и reach поста. Метки covers из `cover_fallback_inputs` содержат слово `returns` — это исторический текст общей функции, менять её задание не разрешало.

## Control

База — control compose `574ec7d2df`. Дифф: 12 файлов, +492/−592 (большая часть — `FALLBACK-REQUEST.json`).

- **Request** (`fallback_request.py`, `FALLBACK-REQUEST.json`). Схема `smallsort-rev2-fallback-n8-lenform-lean-v1`. Overlay `9171f0ebd4`, `overlay_chain` из четырёх прежних. Roster: семь листов без изменений (кроме `overlay`), затем `N8-FALLBACK-ORIGINAL-LENFORM-LEAN` и `N8-FALLBACK-LEAN-CORRUPT-LOW-BIT`. Профиль переименован в `lean`. Регистрации — 19. `CONTROL_LABELS` — одно ожидание FAILED, метка `REV2_N8_FALLBACK_LEAN_FULL_MULTIPLICITY`. В `LEAF_GATE` новый overlay. Остаток job-бюджета — 14:45 (было 11:10).
- **Якоря lean-строк** — по комбинированным меткам:
  - Original-lean: `replaced_safety_requires` `:686–697`, `replaced_n8_requires` `:714–719`, `activation` `:815`, `regions` `:816`, `post` `:820–828`, все `SUCCESS`. 5/5 covers: возврат и четыре класса входа;
  - контроль: `multiplicity_failure` `:894` `FAILURE`, оба replaced requires, `input_premise` `:849–852`, `activation` `:857`, `before_corruption` `:861–869`, `corruption_keeps_frame` `:886–893`, остальные `SUCCESS`. 1/1 cover.
- **Валидатор lean** (`check_lean_layout`, `check_lean_roots`). Проверяются:
  - единственный parent `1c20bfe6b0` и дерево;
  - только `M fallback_n8.rs`, append-only, `smallsort.rs` побайтово равен compose;
  - ровно два новых item, оба под cfg, в замороженном порядке, без `any_where`, `assume` и `stub`;
  - каждый корень вызывает фактический `small_sort_fallback` один раз, без `insert_tail`, `insertion_sort_shift_left` и `assert_frame`;
  - после вызова (комментарии отброшены) нет `[`, `+`, `-`, `while`/`for`/`loop`, а вызовы — только из белого списка;
  - раскладка утверждений: Original 2 assert до вызова и 1 assert + 1 cover после; контроль 2 до вызова и 3 assert + 1 cover после;
  - у Original `cover_fallback_inputs` и `lenform_regions_match` стоят до вызова, у контроля прежний литерал, `find!` и `word ^ 1`, итоговая метка — последний оператор;
  - якоря, пины `:788`/`:791`, 19 регистраций, identity контракта.

  Цепочка `9171f0ebd4 → 1c20bfe6b0 → 7268a1a0ed → 1bf4ab1e43 → c66fd4f3cb → 791b83df97` проверяется прежними валидаторами. У compose снята только сверка якорей — они теперь относятся к lean-слотам.
- **Телеметрия** (`telemetry.py`, общая с CAL2, изменение аддитивное). `MemoryTelemetry` считает в каждой выборке суммарный RSS процессов с образом `kani` вне PID CBMC. Публикует `driver_peaks`: `while_verifier` (пик, пока жив CBMC), `after_verifier` (пик после выхода последнего CBMC), `after_verifier_samples`, `verifier_seen`, а также census `group_peak_after_verifier`. Шаг выборки 0,3 с: фаза драйвера короче шага может не попасть в выборку, тогда `after_verifier_samples=0`. В `SUMMARY.json` по слоту — `driver_peak_while_cbmc_kib`, `driver_peak_after_cbmc_kib`, `driver_after_cbmc_samples`.
- **Раннер и отчёт.** Каталог состояния `ch8-rev2-fallback-n8-lean`, env `REV2_FALLBACK_N8_LEAN_TRIGGER_TREE`, пост-аттестация требует HEAD = lean. Схема артефакта `smallsort-rev2-fallback-n8-lenform-lean-artifact-v1`. Gate и `measure` без изменений.
- **Workflow.** Новые имя, `concurrency`, каталог состояния и артефакт `ch8-rev2-fallback-n8-lean-…`, env из новой переменной. Prepare — 50 мин, measure — 40 мин (9 × 215 + 120 = 2 055 с). Остальные шаги и argv прежние.
- **Тесты.** Переведены на девять строк: Replace-фикстура — Original-lean, контроль — lean-контроль. Check целого fallback остался синтетической фикстурой binding и projection. Новые тесты: 17 мутаций lean-коммита (корень без cfg, корень как Check, covers после вызова, срез и арифметика в посте, лишний assert, `assert_frame`, новая функция `key`, поиск циклом, второй вызов, другой литерал, cover после итоговой метки, премиса, сдвинутый якорь, правка опубликованной строки, правка `smallsort.rs`), чужой tree, compose вместо lean, compose-инвентарь в discovery, gate при подмене overlay, пики драйвера в телеметрии и поля в `SUMMARY`. Всего 190 тестов.

## Ожидания до прогона

Профиль у всех слотов прежний: stock Kani `87c87010ed`, `--exact --jobs=1 --no-assert-contracts`, `--cbmc-args --object-bits 12`, unwind 36 (атрибут корней), CaDiCaL. Uninit и validity выключены, `-Z` прежние. Лимиты: 120 с VT, 180 с cold wall, окно слота 205 с, группа 4 GiB с резервом 2 GiB. Засчитывается только `projection_state=COMPLETE` с `contract_matches=true`, VT ≤ 120 с. У всех девяти `binding.state=UNKNOWN` из-за ребра `call_edge :791`, как раньше.

Argv слота (пример Original-lean; у остальных меняется только `--harness`):

```text
<tool>/scripts/kani verify-std -Z unstable-options -Z function-contracts -Z mem-predicates -Z float-lib
  -Z c-ffi -Z loop-contracts -Z quantifiers -Z stubbing --no-assert-contracts
  --harness slice::sort::shared::smallsort::verify::fallback_n8::n8_fallback_original_lenform_lean --exact --jobs=1
  --output-format=regular -Z export-json --export-json <work>/export.json --verbose
  --target-dir <work>/kani-target <std>/library --cbmc-args --object-bits 12
```

`KANI_JOBS=1`, `RUSTFLAGS=--cfg=kani_smallsort_fallback_n8 --cfg=kani_smallsort_insert_tail_lenform` у всех слотов, checkout `9171f0ebd4`.

Опоры — run `47549465227`: листы измерены, Original и контроль compose — 237 843 и 226 223 шагов, CBMC 1,01 и 0,91 GiB, отказ в драйвере после выхода CBMC.

| # | Слот | Вердикт | Symex шаги | Пик CBMC | Драйвер `kani` | VT | Прочее |
| --- | --- | --- | ---: | ---: | ---: | ---: | --- |
| 1–7 | `N8-LEAF-R{7,1…6}-CHECK-LENFORM` | `VERIFIED/MATCHED` | как в `47549465227`: 65 131 при `r = 7`, 29 311…58 405 | ≤0,65 GiB | малый | 10–40 с | 4/4 covers, все `assigns` `SUCCESS`, region `SUCCESS` |
| — | gate | `OPEN`, 7/7 | — | — | — | — | `contract_sha256=ab46b060…` |
| 8 | `N8-FALLBACK-ORIGINAL-LENFORM-LEAN` | `VERIFIED/MATCHED` | ≈225–240 тыс. | ≈0,9–1,1 GiB | после CBMC ≤0,5 GB (гипотеза) | ≤60 с | `havoc_unwind=ABSENT`, regions и post `SUCCESS`, 5/5 covers |
| 9 | `N8-FALLBACK-LEAN-CORRUPT-LOW-BIT` | `FAILED/MATCHED`, exit 1, единственный отказ `:894` | ≈215–226 тыс. | ≈0,9 GiB | после CBMC ≤0,5–1 GB (гипотеза) | ≤60 с | 1/1 cover, `havoc_unwind=ABSENT` |

Пик группы у всех слотов по-прежнему ожидается на `kani-compiler` (≈2,1–2,2 GiB). Если драйвер уложится, это значение и будет `peak_rss_kib`. Поэтому пик драйвера читать из `driver_peak_after_cbmc_kib` и `driver_peak_while_cbmc_kib`, а не из `peak_rss_kib`. Оценка драйвера — гипотеза разбора: длинных трасс в 10+ раз меньше, при ≥0,1 GiB на длинную трассу у compose (≥4,24 GiB на ≈30–40 трасс). У контроля длинных трасс вдвое больше, чем у Original, поэтому его оценка шире. Коротких трасс (до первой подстановки) примерно столько же, сколько было, их вклад не измерен.

**Что означает каждый исход для 16.12:**

- **Все 9 по ожиданию.** N8 закрыт под cfg lenform в Original-форме: пост fallback утверждён в корне поверх семи листов, проверенных в той же job, контроль matched. Это не `proof_for_contract(small_sort_fallback)` и как Replace выше по стеку не годится. Receipt покажет, сколько памяти драйвер взял после CBMC.
- **Original-lean или контроль `RSS_LIMIT`, census на пике — один `kani`, CBMC уже вышел.** Гипотеза о длинных трассах неверна или неполна. Следующий вариант — `--no-assertion-reach-checks` с covers на значимых точках. Это смена профиля и отдельное решение координатора, в этом пакете он не готовился. `driver_peak_while_cbmc_kib` и `driver_after_cbmc_samples` покажут, где рос драйвер.
- **`RSS_LIMIT` с живым CBMC.** Неожиданно: CBMC compose-корней брал ≈1 GiB. Нужен разбор стадии по receipt.
- **Original-lean `FAILED`.** Пост нарушен при подстановке проверенного контракта. Это не ожидается: тот же пост compose-корень формулировал по меткам. Нужен разбор трассы. Отказ комбинированной метки не скажет, какое условие нарушено. Повторить с поэлементным постом можно только ценой длинных трасс.
- **Контроль `VERIFIED` или отказ не на `:894`.** Композиция ненадёжна, N8 к 16.12 не засчитывается, нужен разбор.
- **Лист не `VERIFIED/COMPLETE`.** Gate закрыт, оба lean-слота `NOT_STARTED`. Неожиданно: листы — тот же код, что в `47549465227`.
- **Lean-слот `VERIFIED`, но `projection_state=UNKNOWN`.** Ошибка привязки (строка якоря многострочного assert, формат экспорта). Исправление — в control, Std не меняется, нужен повтор.
- **Компиляция не прошла** (setup фатален, все слоты `NOT_STARTED`). Новое в Std: `const` внутри функций, `macro_rules!` в теле, `ptr::addr_of!(v) as *const u64`, `unsafe`-блоки внутри цепочки `&&`. Компиляция локально не проверялась.

## Часы

Одна job `ubuntu-24.04`, cap 120 мин.

| Этап | Граница |
| --- | --- |
| Setup (pins + self-test, checkout, deps, build, preflight, discovery) | до 50:00 |
| Девять слотов: 9 × 205 с + 9 × 10 с | до 82:15 |
| Пост-аттестация | до 84:15 |
| Финализация (finish ≤ 5 мин + upload ≤ 7 мин) | до 96:15 |
| Резерв | до 105:15 |
| Остаток | 14:45 |

В `47549465227` setup закончился на 1 130 с от epoch (prepare 907 с). Листы шли по 49–66 с wall. Ожидаю для lean-слотов ≈80–110 с каждый: ≈40 с компиляции и ≈50 с CBMC. Итого слоты ≈10 мин, финализация ≈3 мин. **Ожидаемое фактическое время — около 33–37 минут.** При закрытом gate job короче на ≈3–4 мин.

## Локальная проверка

- **Std:**
  - `rustfmt --edition 2024 --config use_small_heuristics=Max,skip_children=true --check` на `fallback_n8.rs`, тулчейн `nightly-2026-11-19` — без замечаний. Что rustfmt реально ловит ошибки, проверено на заведомо плохом файле (exit 1);
  - `git diff --check 1c20bfe6b0 9171f0ebd4` — без замечаний;
  - новых строк длиннее 100 символов нет.
- `check_overlay_layout`, `check_lenform_layout`, `check_compose_layout` и `check_lean_layout` на реальном Std прошли. `check_bundle` на shallow-клоне базы прошёл: refs и HEAD не меняются. Все 17 мутаций lean-коммита отклоняются с ожидаемыми причинами. Белый список фактических вызовов после вызова fallback: у Original — `LtU64::probe`, `add`, `kani::assert`, `kani::cover`, `n8_count`, `n8_sorted`, `ptr::addr_of!`, `registered_begin`; у контроля плюс `LtU64::model_less`, `find!`, `ptr::null_mut`.
- `python3 -B -m unittest discover -s ch8-cal1` от root — 190 тестов прошли за ≈99 с.
- **Pins-шаг от `nobody`.** Блоки `run` шагов 0 и 2 закоммиченного workflow выполнены под `bash -eo pipefail` на свежем клоне control, принадлежащем `nobody`. Trigger — синтетический `commit-tree f94caa5786 -p 467af9cb8d` (`63ee70f9b2`). Результат:
  - `trigger_admitted=true`, `std=791b83df97…`, `tool=87c87010ed…`, в `trigger.json` parent `467af9cb8d` и `approved_tree=f94caa5786`;
  - на шкалах `native/1/5/60` группы дали 108 + 82 = 190 = discovery;
  - четыре Std-теста пропущены: worktree недоступен `nobody`, как и на раннере;
  - шаг занял 357 с (лимит шага 12 мин), exit 0.
- PyYAML разбирает workflow, `bash -n` проходит для всех `run`-шагов, `py_compile` проходит, `git diff --check 467af9cb8d f94caa5786` чистый.
- Cargo, rustc, Kani, CBMC, push, CI и Actions variables не запускались и не менялись.

## Узкие места для ревью

1. **Компиляция не проверена локально.** Конструкции перечислены в исходах. `macro_rules!` внутри функции уже есть в `n8_sorted`/`n8_count`. Остальное — обычный Rust.
2. **Правило «после вызова нет reach-check» опирается на чтение исходников Kani и инвентарь B′, а не на прогон.** Отдельные места: `ptr::null_mut::<u64>` — новый экземпляр после вызова, свойств в инвентарях прошлых прогонов у него нет; `<*mut u64>::add` впервые достигается в `insertion_sort_shift_left` до первой подстановки. Если в экспорте после вызова окажется MIR-свойство, это видно по `native_checks` с местом в lean-корне, и оно добавит одну длинную трассу.
3. **Covers входных классов до вызова** — см. «Цена» выше. Невакуумность композиции по классам держится на листах (ensures выполнимо), а не на covers.
4. **Привязка многострочного assert.** Якорь `post` — `:820–828`, `before_corruption` — `:861–869`, `corruption_keeps_frame` — `:886–893`, как у многострочных якорей compose. Kani сообщает строку начала вызова.
5. **Подстрока имени функции в binding.** `function=n8_fallback_original_lenform_lean` не совпадает со свойствами старого `n8_fallback_original_lenform` (тест есть). Обратное совпадение возможно, но старый корень в этом roster не измеряется.
6. **Телеметрия драйвера — выборочная** (0,3 с) и опознаёт драйвер по образу `kani` из `/proc/<pid>/stat`. В census `47549465227` образ драйвера именно `kani`.
7. **Gate читает receipt той же job**, как в compose.

## Следующий шаг

Ревью: `1c20bfe6b0..9171f0ebd4` и `574ec7d2df..f48a3323d1`. После GO координатор:

1. ставит `CH8_REV2_FALLBACK_N8_LEAN_TRIGGER_TREE=f94caa578601f600a5e377b2149b90187a90cae8`;
2. создаёт trigger `git commit-tree f94caa578601f600a5e377b2149b90187a90cae8 -p 467af9cb8dba0e3be78a8d7d07672a1943c4806b`;
3. пушит его в `uninit-ci/ch8-q-pilot-v1` форка `Tiramisu-Cake/kani`.

Workflow этого tree читает только новую переменную. Bundle содержит все коммиты overlay, отдельный push Std не нужен.
