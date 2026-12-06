# Перепись UB на голове N8 · перепривязка и разбор не-VERIFIED

Диагностика, `proof_credit=NONE` · [задание](UB-CENSUS-733-N8-TASK.md) · [handoff](UB-CENSUS-733-N8-HANDOFF.md) · исторический разбор на `791b83df97`: [UB-CENSUS-733-CLASSIFY.md](UB-CENSUS-733-CLASSIFY.md) (не переписывается)

Состояние: **до прогона.** Перепривязка координат прежних находок выполнена и проверена. Классификация не-VERIFIED строк нового набора — пока ожидание по исходникам и прежним данным (раздел 3). Фактические строки разбираются после run по `export.json` в том же формате, а этот раздел заменяется таблицей фактов.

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

## 3. Не-VERIFIED строки нового набора: ожидания до прогона

Формат как в историческом разборе. «Класс»: (а) — известный дефект с issue или сообщённый; (б) — дефект инструмента без issue; (в) — кандидат в реальное нарушение. Здесь ожидания, а не данные. Основания — исходник `ba127f03ae`, Kani тех же ревизий и строки прошлой переписи для тех же конструкций.

### Новые и затронутые harness (U, V0, V1, U2; V2b — на всех 255)

| Harness | Ожидание | Проверка (место) | Класс | Issue | Основание |
| --- | --- | --- | --- | --- | --- |
| `fallback_n8::n8_leaf_r{1…7}_check` | U, U2: UNSUPPORTED | `<fn(&u64, &u64) -> bool as FnMut>::call_mut` … «calls through function pointers» → `ops/function.rs:166` | а | kani#3300 | компаратор — `fn`-указатель `LtU64::CMP`, его зовёт настоящий `insert_tail` (`smallsort.rs:709, 734`). Так же в прошлой переписи `network::insert_tail_contract_u64_start1_*` с тем же компаратором — UNSUPPORTED на U и U2 |
| то же | V0: UNSUPPORTED | `ptr::copy_nonoverlapping::<u64>.unsupported_construct.1` → `ptr/mod.rs:587` | а | kani3762, исправлен kani5205 в V1/V2b | `insert_tail` двигает элементы через `copy_nonoverlapping` (`:725`) |
| то же | V1, V2b: VERIFIED | — | — | — | в A 17–40 с. Клаузы читают только инициализированные `u64` (`n8_sorted`, `n8_count`) |
| `fallback_n8::n8_fallback_original` | U, U2: VERIFIED, неуверенно | при отказе: `kani::internal::write_any_slice` (как kani#5181) или unsupported | а/б | kani#5181 при отказе | вызовы `insert_tail` подменены контрактом. Компаратор не вызывается: `active` сравнивает указатель, а не зовёт его. Назначение havoc целиком инициализировано, а 5181 падал на незаписанном scratch |
| то же | V0: VERIFIED или UNSUPPORTED | при отказе `copy_nonoverlapping` | а | kani3762 | на пути без настоящего `insert_tail` `copy_nonoverlapping` может не встретиться |
| то же | V1, V2b: VERIFIED | — | — | — | A 32,9 с |
| `helper_contracts::insert_tail_safety_u64_tail1_to4_backing5`, `insert_tail_contracts::…_tail1_to7`, `…_tail8_to15` | как раньше: U, U2 VERIFIED; V0 UNSUPPORTED (`ptr/mod.rs:587`); V1, V2b VERIFIED | — | — | — | компаратор — function item `arbitrary_less::<u64>`, поэтому выбирается blanket impl `N8Model`: `requires` — `true`, `ensures` — `|_| true`. Меняется только форма длины в `modifies` (`pointer_object`/`pointer_offset`). Если U/U2 дадут на `insert_tail_modifies_len` unsupported, это изменение исхода затронутого harness, а не якоря. Оно разбирается здесь |

### Якоря (должны совпасть с прошлой переписью)

Исход и первая упавшая проверка (id, класс, описание, место после карты) сверяются автоматически в `census.py carry`. Расхождение даёт код 3 и стоп.

| Якорь | U | V0 | V1 | U2 |
| --- | --- | --- | --- | --- |
| `helper_contracts::insertion_safety_u64_len2` (Check `insertion_sort_shift_left`) | VERIFIED | UNSUPPORTED `copy_nonoverlapping` `ptr/mod.rs:587` | VERIFIED | VERIFIED |
| `merge::fallback_sorted_permutation_u64_n7` | VERIFIED | UNSUPPORTED `ptr/mod.rs:587` | VERIFIED | VERIFIED |
| `merge::drop_fallback_drop_count_n8` | UNSUPPORTED `array::try_from_fn` `array/mod.rs:153` | UNSUPPORTED `ptr/mod.rs:587` | VERIFIED | VERIFIED |
| `network::network_correctness_u8_n10` | UNSUPPORTED raw pointers and unions `smallsort.rs:383` | UNSUPPORTED `ptr/mod.rs:587` | VERIFIED | FAILED, SELECT `mem/mod.rs:1293` (класс а) |
| `types::sorted_permutation_traits_fallback_cell_u8_n0_to2` | UNSUPPORTED `array::try_from_fn_erased` `array/mod.rs:930` | UNSUPPORTED `ptr/mod.rs:587` | VERIFIED | FAILED, CLOSURE `verify/types.rs:84` (класс б) |

### pr752-контроли под `kani_smallsort_controls` (не census-строки)

| Контроль | Ожидание во всех пяти конфигурациях | Основание |
| --- | --- | --- |
| `helper_contracts::rejects_insert_tail_equal_begin_u64` | FAILED только на `requires` `begin < tail && insert_tail_contract_len(begin, tail) > 1 && …` (`smallsort.rs:668–679`), вердикт MATCH | подмена контрактом. Нарушенный `requires` проверяется в точке вызова до любого доступа к памяти |
| `fallback_n8::n8_fallback_corrupt_low_bit` | V1, V2b: FAILED только на `N8_FALLBACK_FULL_MULTIPLICITY` (`fallback_n8.rs:397`), MATCH. U, U2: то же, если `n8_fallback_original` VERIFIED. V0: MATCH или FLAG_NOT_WORKING, как у `n8_fallback_original` | тот же путь, что `n8_fallback_original`, плюс запись в инициализированное слово |

### V2b на всех 255

Ожидание — как у V2 прошлой переписи: 238 VERIFIED и 9 TIMEOUT на 247 прежних, FAILED нет. При `--jobs=1` часть TIMEOUT может стать VERIFIED. Восемь новых — VERIFIED. Дельта V2 → V2b — только `rvalue.rs`: `BinOp::Cmp` на `bool` больше не приводится к `u8`, плюс тесты. Изменения исхода из-за неё не ожидается. Каждое такое изменение выводится в разделе «Outcome changes» сводки `carry` (V2b против V2 той же строки) и разбирается.

**Правило стопа.** Не-unsupported FAILED на инициализированных или валидных по построению данных без совпадения с ITER, SELECT, ARGBUF, CLOSURE или kani#5181 — кандидат в реальное нарушение (в). Тогда стоп и сообщение координатору. То же при расхождении якоря.
