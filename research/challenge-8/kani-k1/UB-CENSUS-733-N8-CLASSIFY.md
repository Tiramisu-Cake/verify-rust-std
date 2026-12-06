# Перепись UB на голове N8 · перепривязка и разбор не-VERIFIED

Диагностика, `proof_credit=NONE` · [задание](UB-CENSUS-733-N8-TASK.md) · [handoff](UB-CENSUS-733-N8-HANDOFF.md) · исторический разбор на `791b83df97`: [UB-CENSUS-733-CLASSIFY.md](UB-CENSUS-733-CLASSIFY.md) (не переписывается)

Состояние: **READY_FOR_REVIEW, после прогона.** Run `47650109015` (trigger `2365183d91`, `success`, все job зелёные). Итог собран `final-n8.sh` на W8d `c17e9209c9`: якоря сверяются по полному множеству упавших проверок, см. [handoff, доработка 2](UB-CENSUS-733-N8-HANDOFF.md#доработка-2-якоря-по-множеству-упавших-проверок). Данные: `/root/ch8-artifacts/ub-census-n8-47650109015-set/` (`final/` — итог 255 × 5, `run/` — aggregate этого run). Перепривязка (разделы 1–2) выполнена до прогона и не менялась. Раздел 3 — факты; ожидания до прогона остались в истории коммита g0 `56d22d7944`.

## 1. Карта строк `791b83df97 → ba127f03ae`

Голова `ba127f03ae` меняет в `library/` три файла. Хунки `git diff -U0` записаны в `configs.json → std.previous.line_map`. Тест `LineMapTests.test_map_equals_git_diff` сверяет их с git, тест `test_known_shifts` — известные пары.

| Файл | Хунк (старое → новое) | Что | Сдвиг строк после хунка |
| --- | --- | --- | --- |
| `smallsort.rs` | `621,1 → 621,1` | комментарий у `insert_tail_contract_len` | 0, строка 621 изменена |
| `smallsort.rs` | `636,0 → 637,26` | новая `insert_tail_modifies_len` | +26 для старых ≥ 637 |
| `smallsort.rs` | `658,1 → 684,18` | длина в `modifies`, N8 `requires`/`ensures` | +43 для старых ≥ 659, строка 658 изменена |
| `verify.rs` | `28,0 → 29,3`, `43,0 → 47,5`, `79,0 → 88,1` | карта модулей, абзац, `mod fallback_n8` | +3 / +8 / +9 |
| `verify/fallback_n8.rs` | новый файл | 7 листов, Original, контроль | — |

Остальные файлы `library/` побайтно прежние. Поэтому места в `core::ptr`, `core::mem`, `core::hint`, `core::array`, в модели `kani_core` и во всех прочих `verify/*.rs` не сдвигаются.

## 2. Прежние находки на `ba127f03ae`

Каждая строка проверена так: текст строки на `791b83df97` равен тексту строки по карте на `ba127f03ae`.

| Находка (группа разбора) | На `791b83df97` | На `ba127f03ae` | Текст строки на новой голове |
| --- | --- | --- | --- |
| ITER, `for offset in [0, len_div_2]` | `smallsort.rs:321` | `smallsort.rs:321` | `for offset in [0, len_div_2] {` |
| SELECT, `swap_if_less` | `smallsort.rs:493–494` | `smallsort.rs:493–494` | `let v_a_swap = hint::select_unpredictable(...)` |
| SELECT, `sort4_stable` | `smallsort.rs:782–790` | **`smallsort.rs:825–833`** | `:825` `let min = hint::select_unpredictable(c3, c, a);` … `:833` `let hi = …` |
| SELECT, общий путь | `hint.rs:885` → `maybe_uninit.rs:744` → `mem/mod.rs:1293` | без изменений | файлы не менялись |
| ITER, общий путь | `array/iter.rs:77` → `iter_inner.rs:219` → `ptr/mod.rs:1801` | без изменений | файлы не менялись |
| ARGBUF | `kani_core` `lib.rs:365`, `mem_init.rs:586–596`; `iter_inner.rs:95` | без изменений | Kani U2 тот же `b66a0ebef3` |
| CLOSURE | `verify/types.rs:72, 84, 144, 155`, `verify/tag_permutation.rs:66` | без изменений | файлы не менялись |
| kani#5181, `modifies` у `bidirectional_merge` | `smallsort.rs:914` | **`smallsort.rs:957`** | `#[cfg_attr(kani, crate::kani::modifies(ptr::slice_from_raw_parts_mut(dst, v.len())))]` |
| UNSUPPORTED U, `MaybeUninit` scratch общего пути (22 строки U) | `smallsort.rs:262` | `smallsort.rs:262` | `let mut stack_array = MaybeUninit::<[T; SMALL_SORT_GENERAL_SCRATCH_LEN]>::uninit();` |
| UNSUPPORTED U, scratch `small_sort_network` (27 строк U) | `smallsort.rs:383` | `smallsort.rs:383` | `let mut stack_array = MaybeUninit::<[T; SMALL_SORT_NETWORK_SCRATCH_LEN]>::uninit();` |
| Контроли | `ub_census.rs:70`, `:97`, `:110` | без изменений | overlay `14ac8cfc3a` несёт тот же blob `be89758eb1` |

**Полный обход.** Пройдены все `failed_properties` в 78 `export.json` прогонов `46909974898`, `46932516397` и `46949698771` (census, retry, контроли). В `library/core/src/slice/sort/**` найдено 42 различных места упавших свойств. Все они лежат вне изменённых хунков, и текст строки по карте совпадает. Сдвиг затрагивает только текстовые ссылки разбора: `:782–790` и `:914`. Упавших свойств на строках 621, 658 или в новых диапазонах `637–662` и `684–701` в прежних данных нет.

## 3. Не-VERIFIED строки нового набора и V2b: факты

Источник — `final/ub-census.csv` (SHA-256 `4a76f941…7c51`) и `export.json` этого run. Все 271 census-строки этого run (U, V0, V1, U2 — по 16, V2b — 255) получены из export (`result_source=EXPORT_JSON`). 27 вызовов прошли свою и сквозную идентичность. Предупреждений нет, сторож никого не убил (минимум MemAvailable 7,4 GiB). Пик CBMC — 6,83 GiB (U2 `insertion_safety_u64_len2`). OOM нет. У всех VERIFIED-строк этого run покрыты все covers.

**Итог.** Кандидатов в реальное нарушение (в) нет. Новых групп отказов нет. Каждая не-VERIFIED строка нового набора — известный класс. Все 20 якорных пар совпали по исходу и полному множеству упавших проверок. Все ожидания до прогона сбылись, включая неуверенные: `n8_fallback_original` VERIFIED на U, U2 и V0.

### 3.1. Итог 255 × 5

| Config | Kani | Строк этого run | Перенесено с `791b83df97` | VERIFIED | FAILED | UNSUPPORTED | TIMEOUT | OOM_CAP | OOM_GUARD | VT, с |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| U | pin `87c87010ed` | 16 | 239 | 37 | 0 | 196 | 11 | 11 | 0 | 12503,4 |
| V0 | pin | 16 | 239 | 15 | 0 | 240 | 0 | 0 | 0 | 702,5 |
| V1 | `4caf097d84` | 16 | 239 | 245 | 0 | 0 | 10 | 0 | 0 | 21769,5 |
| V2b | `d712dc7880` | 255 | 0 | 247 | 0 | 0 | 8 | 0 | 0 | 20807,3 |
| U2 | `b66a0ebef3` | 16 | 239 | 71 | 76 | 46 | 33 | 23 | 6 | 39944,4 |

У каждой строки CSV есть `std_source` (`ba127f03ae` или `791b83df97`), `row_origin` и `carried_from`. Перенесённые TIMEOUT/OOM U и U2 — строки попыток 2–3 прошлой переписи; здесь они не пересчитывались. Все 76 FAILED U2 — 74 перенесённые строки плюс два якоря. Их группы — ITER, SELECT, ARGBUF, CLOSURE и kani#5181, [исторический разбор](UB-CENSUS-733-CLASSIFY.md#failed-u2-группы) с перепривязкой из раздела 2.

### 3.2. Строки, измеренные на `ba127f03ae`, не VERIFIED

Формат исторического разбора. Класс: (а) — известный дефект с issue или сообщённый, (б) — дефект инструмента без issue.

| Harness | Config | Исход | Первая упавшая проверка → место | Упавших | Класс | Issue | Доказательство |
| --- | --- | --- | --- | ---: | --- | --- | --- |
| `fallback_n8::n8_leaf_r1_check` … `_r7_check` (7) | U, U2 | UNSUPPORTED | `<for<'a, 'b> fn(&'a u64, &'b u64) -> bool as FnMut<(&u64, &u64)>>::call_mut.unsupported_construct.1` «…calls through function pointers…» → `ops/function.rs:166` | только unsupported | а | kani#3300, пункт «function pointer calls» | компаратор `LtU64::CMP` — `fn`-указатель, его зовёт настоящий `insert_tail` (`smallsort.rs:709, 734`). Тот же отказ, что у прежних `network::insert_tail_contract_u64_start1_*` с тем же компаратором. Проверка — assert + assume(false), путь за ней отсечён. На V1/V2b все семь VERIFIED |
| `fallback_n8::n8_leaf_r1_check` … `_r7_check` (7) | V0 | UNSUPPORTED | `ptr::copy_nonoverlapping::<u64>.unsupported_construct.1` → `ptr/mod.rs:587` | только unsupported | а | kani3762 (закрыт kani5205, есть в V1/V2b) | `insert_tail` двигает элементы через `copy_nonoverlapping` (`smallsort.rs:725`) |
| `helper_contracts::insert_tail_safety_u64_tail1_to4_backing5`, `insert_tail_contracts::…_tail1_to7`, `…_tail8_to15` | V0 | UNSUPPORTED | то же, `ptr/mod.rs:587` | только unsupported | а | kani3762 | как на `791b83df97` |
| якоря | U, V0 | UNSUPPORTED | как на `791b83df97` (таблица 3.3) | множество то же | а | kani#5151 (`[MaybeUninit<T>; N]`), kani#3300 (raw pointers and unions), kani3762 | сверка множеств |
| `network::network_correctness_u8_n10` (якорь) | U2 | FAILED | `mem::transmute_neo::<MaybeUninit<*mut u8>, *mut u8>.safety_check.1` → `mem/mod.rs:1293` | 1 | а | kani5196 SELECT (сообщено 2026-11-26) | то же множество, что на `791b83df97` |
| `types::sorted_permutation_traits_fallback_cell_u8_n0_to2` (якорь) | U2 | FAILED | `trait_properties::<Cell<u8>, 2>::{closure#1}.safety_check.1` → `verify/types.rs:84` | 4 | б | нет (CLOSURE) | то же множество из 4 проверок, что на `791b83df97` |

Других не-VERIFIED строк среди 64 строк подмножества нет. Все VERIFIED:
- **затронутые:** `n8_fallback_original` на U (210 с, 2,1 GiB), U2 (189 с), V0 (39 с) и V1 (66 с); три прежних Check `insert_tail` на U, U2 и V1; семь листов на V1;
- **якоря:** VERIFIED там же, где и раньше.

Три прежних Check `insert_tail` (код изменён: форма длины `modifies`, константные N8-клаузы для function item) сохранили исход на всех конфигурациях: U, U2, V1 VERIFIED, V0 UNSUPPORTED. Подстановка `insert_tail_modifies_len` (`pointer_object`/`pointer_offset`) unsupported-отказов в U/U2 не дала.

### 3.3. Якоря

20 пар, критерий — исход и полное множество упавших проверок (id, класс, описание, место после карты строк) из `export.json` обеих голов. Первая проверка показывается, но не сравнивается. Все **MATCH**.

| Якорь | U | V0 | V1 | U2 |
| --- | --- | --- | --- | --- |
| `helper_contracts::insertion_safety_u64_len2` | VERIFIED, 0 | UNSUPPORTED, 1 | VERIFIED, 0 | VERIFIED, 0 |
| `merge::drop_fallback_drop_count_n8` | UNSUPPORTED, 1 | UNSUPPORTED, 1 | VERIFIED, 0 | VERIFIED, 0 |
| `merge::fallback_sorted_permutation_u64_n7` | VERIFIED, 0 | UNSUPPORTED, 1 | VERIFIED, 0 | VERIFIED, 0 |
| `network::network_correctness_u8_n10` | UNSUPPORTED, 1 | UNSUPPORTED, 1 | VERIFIED, 0 | FAILED, 1 |
| `types::sorted_permutation_traits_fallback_cell_u8_n0_to2` | UNSUPPORTED, 3 | UNSUPPORTED, 1 | VERIFIED, 0 | FAILED, 4 |

Число — сколько проверок в совпавшем множестве. У U `fallback_cell_u8_n0_to2` те же три unsupported-проверки (`try_from_fn_erased` `array/mod.rs:930`, `try_from_fn::<…, 2, …>` и `try_from_fn::<…, 1, …>` `array/mod.rs:153`) идут в export в другом порядке, поэтому другая и первая. По прежнему критерию первой проверки это дало код 3 (run на W8c). Порядок не исследовался: множества равны, `array/mod.rs` и Kani не менялись.

### 3.4. Изменения против прошлой переписи

На U, V0, V1 и U2 ни одна строка, общая с прошлой переписью (якоря и три прежних Check `insert_tail`, 32 пары), не изменила исход.

**V2b против V2** (247 прежних harness, V2 — Kani `59ef3a579c` в run `46909974898` при `--jobs=2`; V2b — `d712dc7880` при `--jobs=1`):
- 246 из 247 — тот же исход: 238 VERIFIED и 8 TIMEOUT;
- одно изменение: `network::insertion_safety_u64_n20_offsets5_to8` — TIMEOUT 600 с → VERIFIED 501 с. Это граница таймаута, а не изменение класса. Строка близка к 600 с, на V1 при `--jobs=2` она тоже TIMEOUT, а в A без флага — 31,7 с;
- FAILED и UNSUPPORTED нет ни у V2, ни у V2b;
- VT на 238 harness, VERIFIED в обоих: сумма V2b/V2 = 0,94, медиана 0,95.

Дельта kani5234 (`BinOp::Cmp` на `bool`) на исходы SmallSort не повлияла.

Восемь TIMEOUT V2b: `insertion_safety_u64_n6_to10`, `_n11_to12`, `_n14`, `mutating_insertion_safety_cell_n20_offsets1_to4`, `5_to8`, `9_to12`, `mutating_route_safety_cell_n13_to16`, `network_safety_unstable_u64_n0_to17`. Все восемь были TIMEOUT на V2. Новые восемь harness на V2b — VERIFIED за 14–78 с.

**Контроли.**
- `v2b-off`: оба корня VERIFIED.
- `v2b-V2b`: положительный VERIFIED, мутант FAILED на двух ожидаемых проверках `ub_census.rs:70` — MATCH. Флаг на V2b ловит мутацию, как на V1/V2.
- pin, v1, u2 перенесены из `46909974898` с проверкой Std `0c101b2d39` и Kani.
- pr752-контроли: в каждой из пяти конфигураций оба — MATCH ровно с одной ожидаемой проверкой и без unsupported. `rejects_insert_tail_equal_begin_u64` падает на `requires` `smallsort.rs:668`, `n8_fallback_corrupt_low_bit` — на `N8_FALLBACK_FULL_MULTIPLICITY` `fallback_n8.rs:397`.

**Время против A** (A — `47588539110`, все 255 VERIFIED, только строки VERIFIED в обоих):

| Config | Пар | Σ VT / Σ VT A | Медиана отношения |
| --- | ---: | ---: | ---: |
| V2b | 247 | 2,52 | 1,84 |
| V1 | 245 | 2,51 | 1,81 |
| V0 | 15 | 0,89 | 1,07 |
| U | 37 | 7,18 | 5,19 |
| U2 | 71 | 7,57 | 5,19 |

Для U/U2/V1/V0 в отношения входят и перенесённые строки, измеренные на `791b83df97`. Сравнение оценочное, как в прошлой переписи.
