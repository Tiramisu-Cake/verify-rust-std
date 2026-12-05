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

## Разбор 47556717540

Run `47556717540`: trigger `17e46e62a2`, tree `f94caa5786` над `467af9cb8d`, Kani `87c87010ed`, профиль прежний. Новый CI не запускался. Артефакт читался через `python3 -I` как данные: `SUMMARY.json`, девять `receipt.json` и `projection.json`. Для сравнения — те же файлы `47549465227`. Исходники Std читались из git-объектов `791b83df97`. `proof_credit=NONE` без изменений. [SUMMARY](/root/ch8-artifacts/run-47556717540/ch8-rev2-fallback-n8-lean-Linux-X64-47556717540-1/SUMMARY.json)

Итог прогона — по ожиданию. Семь листов `VERIFIED/COMPLETE`, шаги побайтово как в `47549465227` (29 311…65 131). Gate `OPEN`, 7/7. Original-lean `VERIFIED`, контроль `FAILED/MATCHED` на `:894`. У обоих lean-слотов `contract_matches=true`, `havoc_unwind=ABSENT`, пик группы — фаза `kani-compiler` (2,23 GiB).

### 1. Пик драйвера после выхода CBMC и откуда `null`/`0`

**Что в артефакте.** Ключей `driver_peaks` и `driver_processes` в `SUMMARY.json` нет по построению. Они лежат в receipt: `memory_telemetry.driver_peaks.{while_verifier,after_verifier}.driver_processes`. В `SUMMARY` по слоту есть только три скаляра: `driver_peak_while_cbmc_kib`, `driver_peak_after_cbmc_kib`, `driver_after_cbmc_samples`. Ревью искало поля, которых в `SUMMARY` нет; это мой недосмотр в описании handoff. Сами скаляры заполнены:

| Слот | Драйвер, пока жив CBMC | «После CBMC» | Выборок после | Жизнь CBMC | Драйвер после выхода CBMC |
| --- | ---: | ---: | ---: | --- | --- |
| Original-lean | 1 351 116 KiB при 1732,567 | **0** | 2 | 1702,257 → 1732,867 (30,6 с) | вышел ≤ 0,31 с спустя (reap 1733,180) |
| Lean-контроль | 1 406 028 KiB при 1796,680 | **0** | 1 | 1766,967 → 1796,978 (30,0 с) | вышел ≤ 0,02 с спустя (reap 1796,996) |
| Лист `r = 7` | 729 256 KiB | 1 230 704 KiB | 3 | 1285,345 → 1309,653 | жил ещё 0,6 с |

**Почему `0` — это баг телеметрии.** У lean-корней первая же выборка после исчезновения PID CBMC застала драйвер уже завершающимся. Census `group_peak_after_verifier` у Original-lean — одна строка `image=UNKNOWN`, `rss_kib=0`, группа 0. У контроля census пуст. `_observe_driver` засчитывает такую выборку как «после CBMC» с драйвером 0 KiB, и пик `after_verifier` становится нулём. Правильно было бы выдать `null` с причиной: драйвер завершился в пределах одного шага выборки (0,3 с), и его пик после CBMC не наблюдался. У листов драйвер после CBMC жил 0,6–0,9 с, поэтому там значения настоящие.

**Пик драйвера после выхода CBMC по receipt.** Не наблюдался: драйвер закончил разбор и вышел быстрее шага выборки. Наблюдаемая нижняя граница — 1 351 116 KiB (1,29 GiB) за 0,3 с до исчезновения CBMC. Тогда CBMC уже освобождал память (766 880 KiB против пика 877 836), группа была 2 117 996 KiB. Остановки по RSS не было. Сравнение с compose-корнем: там драйвер был 1 488 664 KiB за 1,2 с до выхода CBMC, а затем за 1,8 с вырос до 4,24 GiB и был остановлен. У lean-корня фаза после CBMC короче 0,31 с. Значит, гипотеза подтвердилась: дорогим был разбор длинных трасс после выхода CBMC, и lean её снял. Но уровень, который драйвер набирает, пока CBMC ещё пишет вывод, почти не изменился: 1,29 против 1,42 GiB. Он — главная часть памяти lean-слота: драйвер 1,29 GiB против 0,73 GiB у CBMC в той же выборке.

**Исправление** (в control, не делалось, нового CI нет):
- `_observe_driver` пропускает выборки без живого процесса `kani` (`driver_processes == 0`). Пик `after_verifier` публикуется как `null` с `after_verifier_reason="DRIVER_EXITED_WITHIN_ONE_INTERVAL"`;
- на каждой выборке читать `VmHWM` из `/proc/<pid драйвера>/status`. Это точный пик RSS самого процесса за всю жизнь, без пропусков между выборками. Последнее чтение даёт пик до момента за ≤0,3 с до выхода. `ru_maxrss` из `wait4` не годится: в нём учтены дочерние `kani-compiler` и CBMC;
- в `SUMMARY` добавить `driver_processes` и `driver_hwm_kib`.

### 2. Original-lean против прежнего Original

| | `n8_fallback_original_lenform` (`47549465227`) | `…_lean` (`47556717540`) | Compose-контроль | Lean-контроль |
| --- | ---: | ---: | ---: | ---: |
| Шаги symex | 237 843 | 236 931 | 226 223 | 231 251 |
| VCC (после упр.) | 14 209 (2 500) | 14 105 (2 479) | 10 638 (1 999) | 10 582 (1 950) |
| Symex / SSA, с | 7,17 / 0,58 | 5,87 / 0,75 | 6,40 / 0,50 | 6,64 / 0,74 |
| Первая CNF, перем. / дизъюнкты | 748 934 / 1 012 818 | 744 020 / 1 000 491 | 709 201 / 917 883 | 735 898 / 1 000 428 |
| Решений SAT (инкрементальных) | 18 | 13 | 12 | 10 |
| Время SAT суммарно, с | 2,39 | 2,22 | 1,62 | 2,64 |
| Жизнь CBMC, с | 49,2 | 30,6 | 40,8 | 30,0 |
| Пик CBMC | 1 059 720 KiB | 877 836 KiB | 958 776 KiB | 753 824 KiB |
| Итог | `RSS_LIMIT` в драйвере | `VERIFIED`, VT 30,6 с | `RSS_LIMIT` в драйвере | `FAILED/MATCHED`, VT 30,1 с |

- **Программа почти та же.** Шаги −0,4 %, VCC −0,7 %, CNF −1 %. Пост через указатели и covers до вызова не удешевили формулу, как и ожидалось: дорогое — семь подстановок.
- **Трассы.** Решений SAT 13 против 18, то есть моделей с трассами ≥12 против ≥17. Инвентарь lean: 8 `assertion` и 59 `panic` с `SUCCESS` (у каждого есть reach, а значит трасса), 4 `panic` `UNREACHABLE`, 5 cover. Итого ≈77 трасс, из них 3 длинные (reach поста, reach cover и сам cover). У compose-корня `RESULTS` не было. По исходникам там было ≈30–40 длинных: 7 утверждений, 5 covers с reach, MIR-проверки `assert_frame` и `cover_fallback_inputs` после вызова.
- **Время.** Symex+SSA+SAT — ≈8,8 с из 30,6 с жизни CBMC. Остальные ≈22 с — загрузка GOTO и построение и выдача трасс; у compose-корня было ≈40 с. CBMC стал дешевле на 0,17 GiB (тоже за счёт трасс).
- **Контроль.** Шаги +2,2 % против compose-контроля: `find!` из восьми сравнений с выбором указателя плюс дважды `n8_sorted` в комбинированных утверждениях дороже прежнего цикла.

### 3. Оценка N9–N16 той же схемой

**Схема.** Листы `proof_for_contract(insert_tail)` при `r = 1…N−1`, gate, lean Original на N элементах, lean-контроль. Порог фактического использования: `SMALL_SORT_FALLBACK_THRESHOLD = 16`, quicksort зовёт `small_sort` при `len ≤ 16`, поэтому верхняя граница — N16.

**Модель стоимости** (по двум точкам — B′ и N8 — и по листам, это не измерение):
- **Лист.** Шаги ≈ 23,4 тыс. + 5,97 тыс. · r — линейно, подтверждено семью точками. CBMC ≈ 10,4 KiB/шаг. Драйвер после CBMC ≈ 20,3 KiB/шаг − 0,14 GiB по МНК на семи листах. VT листов 12–25 с почти без роста по r.
- **Подстановка.** При константном `r` (цикл раскручен) стоит ≈ 2,7 тыс. + 6,9 тыс. · r шагов. Это выводится из B′ (одна подстановка при r=7 плюс вход ≈ 76 тыс.) и N8 (семь подстановок ≈ 212 тыс. плюс вход ≈ 25 тыс.). Отсюда шаги Original(N) ≈ вход(N) + 2,7 тыс.·(N−1) + 3,45 тыс.·N·(N−1). Вход растёт ≈ N² (`cover_fallback_inputs` и `distinct_words_equal_keys` до вызова).
- **Пропорции lean-корня N8.** CBMC — 3,7 KiB/шаг. Драйвер, пока жив CBMC, — ≥5,7 KiB/шаг: он растёт с объёмом всех трасс, а у коротких трасс префикс до первой подстановки тоже растёт с N. VT ≈ 0,13 мс/шаг: доля SAT мала, поэтому оценка VT — нижняя граница. Группа в фазе `cbmc` ≈ CBMC + драйвер: у N8 расчёт 2,13 GiB, наблюдалось 2,12 GiB.

| N | Лист r = N−1: шаги / CBMC / драйвер после | Lean Original: шаги | CBMC | Драйвер (≥) | Группа в `cbmc` | VT (≥) | В 4 GiB / 120 с |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | --- |
| 8 (факт) | 65 тыс. / 0,64 / 1,17 GiB | 236 931 | 0,84 GiB | 1,29 GiB | 2,02 GiB | 30,6 с | да |
| 9 | 71 тыс. / 0,70 / 1,24 GiB | ≈300 тыс. | ≈1,1 GiB | ≈1,6 GiB | ≈2,7 GiB | ≈40 с | да |
| 10 | 77 тыс. / 0,76 / 1,35 GiB | ≈370 тыс. | ≈1,3 GiB | ≈2,0 GiB | ≈3,4 GiB | ≈50 с | да, с запасом ≈0,6 GiB |
| 11 | 83 тыс. / 0,82 / 1,46 GiB | ≈450 тыс. | ≈1,6 GiB | ≈2,5 GiB | ≈4,1 GiB | ≈60 с | на границе |
| 12 | 89 тыс. / 0,88 / 1,58 GiB | ≈540 тыс. | ≈1,9 GiB | ≈2,9 GiB | ≈4,9 GiB | ≈70 с | нет |
| 13–15 | до 107 тыс. / 1,06 / 1,93 GiB | 640–850 тыс. | 2,3–3,0 GiB | 3,5–4,6 GiB | 5,7–7,6 GiB | 80–110 с | нет |
| **16** | **113 тыс. / 1,12 / 2,05 GiB** | **≈970 тыс.** | **≈3,4 GiB** | **≈5,3 GiB** | **≈8,7 GiB** | **≥125 с** | **нет** |

**N16 отдельно.**
- **Листы.** r = 1…15 укладываются: группа в фазе `cbmc` ≤ ≈3,2 GiB, после CBMC драйвер ≈2,1 GiB при r = 15. Это 15 слотов по ≈60–80 с.
- **Lean Original в одном корне не укладывается в профиль ни по памяти, ни по VT.** Один CBMC ≈3,4 GiB — уже у 4 GiB-предела. Драйвер добавляет ≥5 GiB, пока CBMC пишет вывод. VT ≥125 с — это нижняя граница.
- **Варианты:**
  - (а) `--no-assertion-reach-checks`. Снимает почти все трассы и большую часть драйвера, но CBMC ≈3,4 GiB остаётся у предела. Это смена профиля, и `UNREACHABLE` больше не различается;
  - (б) больший лимит группы. Обычный раннер `ubuntu-24.04` имеет 16 GB, лимит 4 GiB — наш выбор профиля. При ≈9 GiB и VT ≥125 с нужно менять и порог 120 с;
  - (в) инвариант цикла `while tail != v_end` в `insertion_sort_shift_left` через `-Z loop-contracts`. Инвариант: префикс `v[..tail]` упорядочен по ключу, кратность probe сохранена. Тогда шаг цикла с подставленным `insert_tail` проверяется один раз, и цена не растёт с N. Но это аннотация в теле std и новый вид доказательства; его допустимость для pr752 — решение координатора.

  Без одного из этих вариантов реалистичный потолок схемы в текущем профиле — N10, N11 на границе.

**Что нужно в коде для N9–N16** (при любом варианте):
- **Модель.** `ACTIVE_LEN`/`MAX_REL`/`BACKING_LEN` — от N, а не константы 8/7/10. Макросы `n8_sorted`/`n8_count` раскрутить до 16 с прежней охраной `$i < len`. При константном `r` она сворачивается, и цена остаётся ∝ r. `tail_geometry`: `d ≤ 15`. `fallback_geometry`: `len` — зарегистрированная длина сессии (статик рядом с `N8_BEGIN`), а не `== 8`. Счётчик `u8` хватает.
- **Один контракт на все N ≤ 16.** Тогда N-независимы и контракты `insert_tail` и `small_sort_fallback`. Пятнадцать листов r = 1…15 на фоне 17+ слов покрывают все N сразу: лист проверяет вызов при `tail = begin + r`, и N в нём не участвует. Новая identity контракта потребует перепрогона листов N8.
- **Корни.** Lean Original/контроль — `const N` generic или по корню на N. Литерал контроля — на каждый N. `cover_fallback_inputs` растёт как N² до вызова: для N ≥ 12 стоит заменить парные циклы на одну проверку по соседям.
- **Unwind.** Нужны: внешний цикл N−1 ≤ 15, внутренний `insert_tail` ≤ 15, циклы write set DFCC ≤ r+1 ≤ 16, `lenform_regions_match` ≤ 15, `cover_fallback_inputs` ≤ 16. Атрибута `unwind(36)` хватает, менять не нужно. Модели длины: lenform-форма уже общая для любого `tail = begin + k` внутри одного объекта.

### 4. Что нужно, чтобы результат пошёл в pr752

**Перенос lenform в опубликованный контракт.** В `smallsort.rs`:
- убрать `cfg_attr(all(kani, not(lenform)))` у опубликованного modifies и сделать `insert_tail_modifies_len` безусловной под `cfg(kani)`;
- убрать `'cfg(kani_smallsort_insert_tail_lenform)'` из `Cargo.toml`;
- `requires` оставить на `insert_tail_contract_len`.

Формально write set не меняется: при выполненных `requires` (`contract_len > 1`, значит, один объект и `begin < tail`) обе длины равны. Меняется только форма, которую видит symex. Функция использует `kani::mem::pointer_object/pointer_offset`, нужен `-Z mem-predicates` — он есть в argv матрицы. Для upstream-ревью понадобятся комментарий о равенстве длин в модели объектов Kani и ответ на вопрос «зачем две функции длины». Объединить их в одну — значит менять и `requires`, а это затрагивает все места подстановки.

**Что это задевает в матрице 247.** Modifies `insert_tail` участвует, только когда `insert_tail` проверяется или подставляется:
- **проверяется** — три `proof_for_contract(insert_tail)`:
  - `insert_tail_safety_u64_backing17_tail1_to7` и `…_tail8_to15` (`insert_tail_contracts.rs`, символический `tail`, unwind 32);
  - `insert_tail_safety_u64_tail1_to4_backing5` (`helper_contracts.rs`);

  write set у них тот же, но форма длины другая. Для символического `tail` выигрыша, как у листов (VT втрое ниже), может не быть: нужен замер времени и памяти, вердикт ожидается прежний;
- **подставляется** — только контроль `rejects_insert_tail_equal_begin_u64` под `kani_smallsort_controls` (вне 247). При `tail == begin` он обязан по-прежнему падать на `begin < tail`: lenform-длина там 0, но `requires` проверяются раньше;
- `insert_tail_profile` (`merge/profiles.rs`) и все сортировки зовут фактическое тело `insert_tail`. Его modifies там не действует, вердикты меняться не должны.

Тем не менее меняется `smallsort.rs` (сдвиг ≈30 строк ниже `:620`), поэтому гейт — полный прогон 247 на обеих платформах. Ожидание: те же вердикты, у трёх harness изменится время. Сдвиг строк ломает якоря и номера строк, на которые ссылаются описание #752, ledger и таблица классов UB для #733. Для #733 три harness надо перепрогнать в конфигурациях uninit и validity: `pointer_object/pointer_offset` под этими проверками ещё не мерились.

**Сам результат N8** сейчас opt-in: контракты `tail_pre/tail_post` и `fallback_pre/post` и все корни — под `kani_smallsort_fallback_n8`. Матрица 247 и upstream CI их не собирают. Есть два пути:
- (а) оставить opt-in и описать в #752 как отдельный прогон с `RUSTFLAGS` и ссылкой на run;
- (б) включить по умолчанию. Тогда активны и N8-клаузы `insert_tail` и `small_sort_fallback`. Вне точной u64-сессии они вырождаются в `true`, но добавляют свойства во все три `proof_for_contract(insert_tail)`. В матрицу добавляются 7 листов и lean Original (контроль — под `kani_smallsort_controls`): 247 → 255 harness, ≈+9 мин на платформу.

В обоих случаях после переноса identity контракта меняется (строки и cfg). Поэтому листы и lean Original надо перепрогнать на опубликованной форме — это тот же пакет, job ≈35 мин. Результат в Original-форме — это не `proof_for_contract(small_sort_fallback)`, и Replace выше по стеку он не даёт.

**Рекомендуемый порядок.**
1. Исправить телеметрию драйвера (раздел 1).
2. Пакет «lenform в опубликованном контракте»: Std-коммит переноса, затем матрица 247 плюс листы и lean N8 на этой форме, один GO.
3. Решить (а)/(б) по упаковке N8.
4. N9–N10 — той же схемой с обобщённой моделью. N11–N16 — только после решения по профилю или инварианту цикла (раздел 3).
