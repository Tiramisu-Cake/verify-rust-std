# Перепись UB · разбор не-VERIFIED U и U2

**READY_FOR_REVIEW** · диагностика, `proof_credit=NONE` · [задание](UB-CENSUS-733-CLASSIFY-TASK.md) · [handoff переписи, раздел «Попытка 3»](UB-CENSUS-733-HANDOFF.md#попытка-3)

Входы: сводка run `46932516397` (U, U2; head `fc52e085d6`) поверх run `46909974898` (V0, V1, V2, контроли, discovery), `ub-census.csv` и сырые артефакты всех 16 job U/U2 (`export.json`, `result_output_dir.tar.gz`, `cbmc-rss.jsonl`) в `/root/ch8-artifacts/run-46932516397/{summary,raw}`. Std `791b83df97`. Kani: пин `87c87010ed` (U), голова kani5196 `1c6e63b1f7` с nightly-11-21 = `b66a0ebef3` (U2). Трасс в артефактах нет: export пишет `trace_available=false`, Regular-вывод terse. Доказательства ниже — id, функция и место упавшей проверки из `export.json` плюс исходники Std `791b83df97` и Kani `b66a0ebef3`. Cargo, rustc, Kani и CBMC локально не запускались. В трекерах только чтение.

## Итог

- **Среди строк FAILED кандидатов в реальное нарушение (в) нет.** Каждый из 71 FAILED U2 падает только в группах ниже. Читаемая память в каждой группе инициализирована по построению: литерал `[0, len_div_2]`, указатели на живые элементы, `kani::any()`, ссылка на инициализированный локальный массив. Вывод не распространяется на 71 harness с OOM/TIMEOUT в U2: вердикта uninit у них нет вовсе (см. [OOM и TIMEOUT](#oom-и-timeout)). В U FAILED нет.
- **Самый сильный довод — контроли U2** (в счёт census не входят, `partition 0`): на голове kani5196 положительный `ub_census::uninit_merge_scratch_u8_n04` (настоящий `bidirectional_merge` в scratch, чтение записанного слота) — VERIFIED, а мутант `…_unwritten` — FAILED на `ub_census.rs:110` («Reading from an uninitialized pointer of type `*mut u8`»). Значит, U2 ловит настоящее чтение незаписанного scratch на маршруте SmallSort, а в 71 FAILED такого отказа нет. На пине оба контроля U — UNSUPPORTED (`ub_census.rs:97`, «raw pointers and unions»), поэтому U реальный отказ от ложного не отличает.
- Вспомогательный довод: на V1 (Kani `4caf097d84`, `-Z valid-value-checks`, без `-Z uninit-checks`) все 71 harness — VERIFIED, то есть их утверждения и проверки validity проходят. Инициализацию V1 не проверяет и чтение неинициализированной памяти исключить не может.
- **Счёт без контролей.** Числа ниже — только census (247 на конфигурацию). В `ub-census.csv` есть ещё строки контролей: у U2 72-я FAILED — мутант `uninit_merge_scratch_u8_n04_unwritten`, у U 191 UNSUPPORTED — плюс оба контроля пина.
- Нет ни одного FAILED в `smallsort.rs`. Все отказы — в `core::ptr`, `core::mem`, модели `kani_core` или в замыканиях самих harness.
- Четыре из пяти групп — дефекты головы kani5196 `1c6e63b1f7`. Пятая — kani#5181. ITER и SELECT уже переданы в kani5196 ([комментарий 2026-11-26](https://github.com/model-checking/kani/pull/5196#issuecomment-7195661628)). Assertion буфера аргументов (ARGBUF) и замыкания с захватом ссылки (CLOSURE) не сообщены и issue не имеют, для них ниже черновики воспроизведений.
- UNSUPPORTED: голова kani5196 снимает все U-UNSUPPORTED классов «массив `MaybeUninit`», «сырой указатель и union» и «указатель на замыкание» (175 из 189). Остаются только вызовы через указатели на функции: kani#3300, 39 harness в U2.
- OOM и TIMEOUT: 95 строк, 71 harness. Это ограничение переписи (кап 6 GiB и сторож при `--jobs=2`), а не инструмента. Попытка 3 подготовлена: [handoff](UB-CENSUS-733-HANDOFF.md#попытка-3).

## FAILED U2: группы

71 harness. «Первая» — по колонке `failed_*` CSV, она показывает первую не-unsupported упавшую проверку. «Есть в harness» — сколько harness содержат проверку группы среди всех упавших (`export.json` → `failed_properties`). Сумма первых даёт 71, группы пересекаются.

| Группа | Первая | Есть в harness | Проверка (id → место) | Класс | Issue | Доказательство |
| --- | ---: | ---: | --- | --- | --- | --- |
| **ITER**: `for offset in [0, len_div_2]` | 35 | 47 | `ptr::read::<usize>.safety_check.1` «`*const usize`» и `.safety_check.4` «`usize`» → `ptr/mod.rs:1801` | а | kani5196, [комментарий](https://github.com/model-checking/kani/pull/5196#issuecomment-7195661628), пример 1; родственный kani#5229 | `smallsort.rs:321` → `array/iter.rs:77` → `iter_inner.rs:219` → `ptr/mod.rs:1801`; фикстура `iter.rs`, REPRODUCED на `1c6e63b1f7` в run `45842925562` |
| **SELECT**: `select_unpredictable` | 25 | 36 | `mem::transmute_neo::<MaybeUninit<*mut T>, *mut T>.safety_check.1` (и `*const`) «`*const MaybeUninit<*mut u8>`» → `mem/mod.rs:1293` | а | kani5196, тот же комментарий, пример 2 | `smallsort.rs:493–494` (`swap_if_less`), `:782–790` (`sort4_stable`) → `hint.rs:885` → `maybe_uninit.rs:744` → `mem/mod.rs:1293`; фикстура `select.rs`, REPRODUCED в run `45842925562` |
| **ARGBUF**: буфер аргументов `kani_core` | 6 | 16 | `kani::mem_init::load_argument::<32, PolymorphicIter<[MaybeUninit<usize>; 2]>>.assertion.1` «the argument buffer holds an argument of another size» → `lib.rs:365` (`kani_core::kani_lib!(core)`) | б | нет; не сообщено | модель `b66a0ebef3:library/kani_core/src/mem_init.rs:586–596`; все 16 harness содержат и ITER, и SELECT |
| **CLOSURE**: замыкание `array::from_fn` с захватом ссылки | 5 | 6 | `…::{closure#0}.safety_check.1`, `…::{closure#1}.safety_check.1` «`&[u8; N]`» / «`&[Cell<u8>; N]`» / «`&[DropKey; N]`» → `verify/types.rs:72, 84, 144, 155`, `verify/tag_permutation.rs:66` | б | нет; не сообщено | см. группу ниже; бесзахватные замыкания `from_fn` в тех же прогонах не падают |
| **5181**: `stub_verified` с `modifies` слайса на незаписанном назначении | 0 | 1 | `kani::internal::write_any_slice::<u64>.safety_check.1` «`*mut [u64]`» → `lib.rs:365` | а | kani#5181 (open) | `helper_contracts_wide::sort8_safety_u64_scratch48_src32_dst0_merge_stubbed`: `#[kani::stub_verified(bidirectional_merge)]`, `modifies(slice_from_raw_parts_mut(dst, v.len()))` (`smallsort.rs:914`), назначение `scratch[0..8]` не записано; тот же отказ — SLICE-REPLACE-ON run `45173202264` |

Сочетания по harness: только ITER — 30; только SELECT — 18; ARGBUF+ITER+SELECT — 16; только CLOSURE — 4; CLOSURE+ITER — 1 (`types::sorted_permutation_traits_general_drop_u8_n0_to2`); SELECT+CLOSURE — 1 (`tag_permutation::network_u8_n9`); SELECT+5181 — 1. У трёх contract-harness с ITER (`forwarding_contracts::freeze_noncopy_n2`, `trait_contracts::freeze_default_sorts_permutation_noncopy_u8_backing4`, `trait_contracts::stable_sorts_permutation_u64_len2`) есть ещё unsupported «calls through function pointers» (kani#3300) на `ops/function.rs:166`.

### ITER

**Откуда память.** `small_sort_general_with_scratch` идёт по `for offset in [0, len_div_2]` (`smallsort.rs:321`). Массив `[usize; 2]` — литерал из двух инициализированных слов.

**Кто пишет.** `IntoIterator::into_iter` (`array/iter.rs:77`) переписывает его в `[MaybeUninit<usize>; 2]` через `transmute_unchecked`. `PolymorphicIter::next` читает слот через `assume_init_read` → `ptr::read` → `read_via_copy` (`iter_inner.rs:219`, `ptr/mod.rs:1801`).

**Почему не видно.** В `b66a0ebef3:kani-compiler/src/kani_middle/transform/check_uninit/ptr_uninit/uninit_visitor.rs:359–400` запись целого значения с вложенным union копирует состояние union-байтов только для `Rvalue::Use` места (copy/move) или константы. Любое другое rvalue, в том числе `Cast(Transmute)`, в который rustc опускает `transmute_unchecked`, ставит union-байтам «не инициализировано». В комментарии кода сказано, что это «can only cause false alarms». Чтение слова затем падает на обеих проверках `read_via_copy`.

**Привязка.** Трассы нет, а `ptr::read::<usize>` — обобщённая функция, так что место вызова в export не названо. Привязка к `smallsort.rs:321` выведена: это единственная итерация массива по значению (`for … in [ … ]`, `[…].into_iter()`) во всём `library/core/src/slice/sort/**` кандидата `791b83df97`, включая harness. Набор затронутых harness ей соответствует.

**Покрытие.** Отказ стоит на любом маршруте general/stable со scratch: `merge::*general*`, `merge::stable_direct_*`, `merge::route_safety_all_routes_*`, `fixed_inputs::safety_stable_unit_*`, `scratch_geometry::*`, `trait_contracts::*`, `forwarding_contracts::freeze_noncopy_n2`. Фикстура `iter_by_value` из комментария kani5196 воспроизводит его без SmallSort. Контроль с `MaybeUninit::new` чист.

### SELECT

**Откуда память.** `hint::select_unpredictable` кладёт оба аргумента в `MaybeUninit` и возвращает `intrinsics::select_unpredictable(condition, true_val, false_val).assume_init()` (`hint.rs:885`). Аргументы — указатели `v_a`, `v_b` в `swap_if_less` (`smallsort.rs:493–494`) или `a…d` в `sort4_stable` (`:782–790`), все на живые элементы.

**Почему не видно.** У интринсика `select_unpredictable` есть fallback-тело, Kani его не моделирует. В `uninit_visitor.rs` (ветка `Intrinsic::Unimplemented { .. } if !uses_kani_model`, строки 667–669) такой вызов пропущен как «ordinary call». В отличие от вызова `InstanceKind::Item` (строки 676–692), здесь нет ни `store_union_arguments`, ни `LoadReturnValue`. Union-байты результата `MaybeUninit<*mut T>` не получают состояния. `assume_init` → `transmute_neo` (`maybe_uninit.rs:744`, `mem/mod.rs:1293`) делает `CheckMasked` по этим байтам и падает. Механизм установлен по исходнику, трассой не подтверждён.

**Покрытие.** Отказ стоит на `swap_safety_*`, `network::network_correctness_*`, `network::swap_same_position_u8`, `fixed_inputs::sorted_network_prefix_u8_n10`, `sorted_permutation_swap_u8_n2`, `merge::sort4_arbitrary_comparator_*`, `helper_contracts::sort4_safety_u64` и на всех general-маршрутах с `len ≥ 8` (sort4/sort8). Фикстура `select_pointer` воспроизводит его без SmallSort. Контроль с `if`-выбором чист.

### ARGBUF

**Что падает.** Внутренняя проверка модели `load_argument` (`b66a0ebef3:library/kani_core/src/mem_init.rs:586–596`): буфер занят под тот же номер аргумента, но размер раскладки другой. Пользовательская память не читается. Это несогласованность инструментовки, а не свойство кода.

**Наблюдение.** Отказ стоит у всех 16 harness, где есть и SELECT, и ITER: general-маршруты с `len ≥ 8` (`sort4_stable`/`sort8_stable` до цикла `[0, len_div_2]`). Только с ITER (30) или только с SELECT (18) его нет. Тип загрузки — `PolymorphicIter<[MaybeUninit<usize>; 2]>`, 32 байта. Это union-содержащее значение, которое возвращает `PolymorphicIter::new_unchecked` (`iter_inner.rs:95`) внутри `into_iter`.

**Механизм по исходнику, гипотеза.**
1. Fallback-тело `select_unpredictable` инструментируется как обычный MIR. На `Return` с union-типом оно делает `StoreArgument` номер 0 (`uninit_visitor.rs:764`, ветка `TerminatorKind::Return if has_union_bytes`).
2. Вызывающий для интринсика `LoadReturnValue` не ставит (см. SELECT), и буфер остаётся занят: номер 0, размер 8.
3. `store_argument` недетерминирован (`should_store: bool = any()`). На пути, где `new_unchecked` свой результат не сохранил, следующий `LoadReturnValue` в `into_iter` находит чужую запись размера 8 вместо 32, и assertion падает.

Класс (б): issue нет, в комментарии kani5196 не упомянуто. Корень, видимо, общий с SELECT: union-состояние не передаётся через вызов интринсика с fallback-телом.

### CLOSURE

**Что падает.** Проверка стоит в теле замыкания, переданного в `array::from_fn`. Тип проверки равен типу захвата: `&[u8; N]` для `|i| T::new(input[i])` (`types.rs:72, 144`), `&[T; N]` для `|i| values[i].value()` (`types.rs:84, 155`), `&[u8; 9]` для `|i| v[i] as u64` (`tag_permutation.rs:66`). Сама ссылка создана из `&input`/`&values`/`&v` — локальных массивов, заполненных `kani::any()`, `from_fn` или сортировкой.

**Что именно проверяется — по исходнику Kani `b66a0ebef3`.**
- Текст «Reading from an uninitialized pointer of type `X`» печатает тип операнда операции (`check_uninit/mod.rs:380–394`). У `Check` операнд — сам сырой указатель, и `X` — тип указателя (как `*const usize` в ITER). У `CheckRef` операнд — место, и `X` — тип этого места.
- `ptr_uninit` ставит `Check` только при разыменовании сырого указателя, а `CheckRef` — только для полей union. Ни то ни другое не даёт тип `&[u8; N]`.
- Значит, это почти наверняка `CheckRef` из анализа delayed UB (`check_uninit/delayed_ub/instrumentation_visitor.rs:197`). Он ставится на чтение места, которое points-to-анализ связал с памятью, затронутой небезопасными записями. Здесь это место захваченной ссылки в окружении замыкания.
- **Проверяется ссылка, а не элементы.** Для чтений после сортировки (`types.rs:84, 155`, `tag_permutation.rs:66`) это важно. Если бы SmallSort оставил элементы `values`/`v` неинициализированными, отказ показал бы тип элемента: `Cell<u8>`, `DropKey` или `u8`. Такого отказа нет. Та же ошибка бьёт и по чтению до сортировки (`types.rs:72, 144`), где массив пришёл из `kani::any()` и SmallSort его ещё не трогал.

**Наблюдение.**
- Падают только замыкания с захватом ссылки. Бесзахватные замыкания `from_fn` в тех же прогонах U2 не падают: `merge.rs:626` (`|tag| DropTaggedValue { … }`, harness `merge::drop_fallback_tag_permutation_n2/n4/n8` — VERIFIED), `network.rs:286, 557, 899`, `tag_permutation.rs:59` (`|i| i as u8`, первое замыкание того же `network_u8_n9`).
- На пине эти же harness были UNSUPPORTED на «Cannot determine layout for pointers to `{closure@…/ops/try_trait.rs:415}`»: это замыкание `NeverShortCircuit::wrap_mut_1`, внутри которого `from_fn` держит пользовательское замыкание (`array/mod.rs:113`, вызов через `&mut` в `try_from_fn_erased`, `:921`). Голова kani5196 добавила раскладку замыканий («laid out as the tuple of their captures») и стала проверять эти байты.

**Механизм.** Точный переход теневой памяти, на котором захват теряет состояние «инициализирован», по исходнику не установлен. Варианты:
- перенос по значению из `from_fn` в `wrap_mut_1` (агрегат замыкания) и в `try_from_fn`;
- вызов через `&mut F` без отметки окружения;
- переаппроксимация delayed UB: points-to связывает окружение замыкания с памятью, которую пишут небезопасно (scratch `[MaybeUninit<T>; N]` в `try_from_fn`), и `CheckRef` читает теневое состояние, которое для этого места никто не выставил.

Класс (б), issue нет.

### kani#5181

Единственный harness — `helper_contracts_wide::sort8_safety_u64_scratch48_src32_dst0_merge_stubbed`. Его первая проверка — SELECT (`transmute_neo::<MaybeUninit<*const u64>, …>`), вторая — `write_any_slice::<u64>` «`*mut [u64]`». Это havoc `modifies` при подмене `bidirectional_merge` контрактом. Назначение `scratch[0..8]` — `[MaybeUninit::<u64>::uninit(); 48]`, оно не записано, как и задумано в harness. Отказ совпадает с kani#5181 (open) и нашим SLICE-REPLACE-ON (run `45173202264`, [разбор](kani5196-uninit-smallsort-20261122/DIAG-FOLLOWUP-ANALYSIS.md#b-slice-and-issue-5181)). Класс (а).

## Подсказки `HINT:` шаблона

| Подсказка в CSV | Строк | Вердикт |
| --- | ---: | --- |
| `kani5196-ITER (comment draft, related kani#5229)` | 47 FAILED U2 | **подтверждено**. Шаблон ловит `ptr::read::<usize>` среди всех упавших, поэтому 12 строк с первой проверкой ARGBUF/SELECT/CLOSURE тоже получили ITER. Статус «comment draft» устарел: комментарий опубликован 2026-11-26 |
| `kani5196-SELECT (comment draft)` | 0 | **шаблон не сработал**: `transmute_neo::<std::mem::MaybeUninit<\*const ` не совпадает с фактическим id `mem::transmute_neo::<mem::maybe_uninit::MaybeUninit<*mut u8>, …>`: нет `std::`, другой путь модуля, есть `*mut`. Отсюда 18 SELECT-строк с `UNCLASSIFIED` |
| `kani#5181` | 1 | **подтверждено**, но вторая проверка; первая — SELECT |
| `kani#3300` | 39 UNSUPPORTED U2, 14 UNSUPPORTED U | **подтверждено**: сообщение Kani само ссылается на #3300, пункт трекинга «vtable and function pointer calls» не закрыт |
| `UNCLASSIFIED` U2 FAILED | 23 | 18 SELECT, 4 CLOSURE, 1 SELECT+CLOSURE (`network_u8_n9`) |
| `UNCLASSIFIED` U UNSUPPORTED | 175 | шаблоны kani#5151/kani5196 не совпали с текстами пина: «Checking memory initialization of type `[MaybeUninit<…>; N]` is not supported…» и «Interaction between raw pointers and unions is not yet supported». Разбор — в разделе UNSUPPORTED |

Подсказки в CSV не переписаны: сводки прогонов — исторические данные. Исправление шаблонов `known-issues.json` в попытку 3 не входит: оно изменило бы дайджест входа без пользы для данных. При следующем изменении входов стоит поправить SELECT, 5151 и сообщение «raw pointers and unions».

## Трекер Kani на 2026-12-02

| Issue / PR | Состояние | Что значит для переписи |
| --- | --- | --- |
| PR kani#5196 | open, голова `1c6e63b1f7` (не менялась с 11-26), `REVIEW_REQUIRED`, «Resolves #5151» | U2 = эта голова. Снимает раскладку `[MaybeUninit<T>; N]`, сырые указатели на union, раскладку замыканий. Не снимает вызовы через указатели на функции (#3300). Вносит ITER, SELECT (сообщены), ARGBUF и CLOSURE (не сообщены) |
| kani#3300 | open, трекинг | пункты «vtable and function pointer calls» и «unions as pointee of raw pointers / field of structs» открыты; второй закрывает kani5196 |
| kani#3762 | closed (kani#5205) | validity, к U/U2 не относится; V1/V2 содержат исправление |
| kani#4852 | open | delayed UB `Option::unwrap`; паник компилятора в U/U2 нет, не наблюдалось |
| kani#5151 | open, закрывается kani5196 | 98 U-UNSUPPORTED первой проверкой (115 в любой), на U2 сняты |
| kani#5164 | open | интринсики `integer_min/max`, `cold_path`; в U/U2 не встретились |
| kani#5165 | open | указатели на niche-enum; не встретились |
| kani#5166 | closed (kani#5192, входит в пин) | не встретилось |
| kani#5181 | open | 1 harness U2, вторая проверка |
| kani#5199 | open | память contract-harness с union-аргументами (10–25 GB). Наши `helper_contracts::insertion_safety_u64_len2/len3` — OOM_CAP на обеих конфигурациях; связь не установлена, попытка 3 покажет пик при 13 GiB |
| kani#5229 | open | `Rvalue::Repeat`; родственный ITER механизм (запись union-байтов не через copy), путь другой |
| kani#4850, #4851, #4854, #5020, #5179, #5208, #5239 | open | в U/U2 не встретились |
| PR kani#5240 (`realloc`), kani#5113, #5176 | open | к найденным группам не относятся |

Отдельных issue на ITER, SELECT, ARGBUF или CLOSURE в трекере нет: искал `"argument buffer"`, `uninit closure`, `from_fn`, `select_unpredictable`, `IntoIter`, `false alarm`. Решение о публикации — за координатором.

## UNSUPPORTED

Все упавшие проверки этих harness — класса `unsupported_construct`. Первая — по порядку Kani, «в любой» — среди всех упавших.

| Конструкция | Сообщение Kani | U: первая / в любой | U2 | Issue |
| --- | --- | ---: | ---: | --- |
| Раскладка `[MaybeUninit<T>; N]` (scratch, `try_from_fn`) | «Checking memory initialization of type `[MaybeUninit<…>; N]` is not supported. Cannot determine layout for a type that contains union…» | 98 / 115 | 0 | kani#5151 → kani5196 |
| Сырые указатели и union (`select_unpredictable`, `MaybeUninit::as_mut_ptr`, `check_merge_up`) | «Interaction between raw pointers and unions is not yet supported.» (`hint.rs:844` и др.) | 74 / 86 | 0 | kani#3300, пункт про union как pointee; снимает kani5196 |
| Указатели на замыкания (`swap_same_position_u8` и др., `network.rs:18`) | «Kani currently doesn't support checking memory initialization for pointers to `{closure@…}`. Cannot determine layout…» | 3 / 3 | 0 | issue нет; раскладку замыканий добавила kani5196 |
| Вызовы через указатели на функции (`<fn(&T, &T) -> bool as FnMut>::call_mut`) | «Kani does not support memory initialization checks across calls through function pointers…» (`ops/function.rs:166`) | 14 / 14 | 39 / 39 | kani#3300, пункт «function pointer calls» |
| **Итого harness** | | **189** | **39** | |

Что снимает голова kani5196 (U UNSUPPORTED → U2):

| U: первая unsupported-проверка | Harness | U2: VERIFIED | FAILED | UNSUPPORTED | OOM_CAP | OOM_GUARD | TIMEOUT |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `[MaybeUninit<T>; N]` | 98 | 14 | 38 | 10 | 19 | 17 | 0 |
| raw pointers and unions | 74 | 20 | 30 | 15 | 3 | 4 | 2 |
| pointers to closures | 3 | 0 | 3 | 0 | 0 | 0 | 0 |
| function pointers | 14 | 0 | 0 | 14 | 0 | 0 | 0 |
| **всего** | **189** | **34** | **71** | **39** | **22** | **21** | **2** |

Все 175 U-UNSUPPORTED первых трёх классов сняты. 25 из них упираются дальше в указатели на функции. Остаток U2-UNSUPPORTED — только kani#3300, «function pointer calls». Из 34 VERIFIED U на U2 VERIFIED 32. Ещё два, `network::insertion_safety_u64_n19_offsets13_to16` и `n15_offsets9_to12` (на U 540–560 с), сняты сторожем (`OOM_GUARD`) при соседстве двух CBMC, см. ниже.

**Вакуумность.** VERIFIED U на пине не означает, что проверки класса стояли на всём пути. Unsupported-проверка — это assert+assume(false). U-VERIFIED значит лишь, что на этом пути пин не встретил unsupported-конструкций и упавших проверок. Сверка с U2 (те же 32 VERIFIED на обеих) это не опровергает.

## OOM и TIMEOUT

95 строк: U 24 (22 OOM_CAP, 2 TIMEOUT), U2 71 (37 OOM_CAP, 31 OOM_GUARD, 3 TIMEOUT). Это 71 harness, все 24 U-harness есть и в списке U2. Режим попытки 2: `--jobs=2`, кап 6 GiB на группу процессов CBMC, сторож при MemAvailable < 1 GiB, таймаут 600 с. В штатном CI организаторов капа и сторожа нет, поэтому эти строки — ограничение переписи, а не инструмента. Вердикта uninit у этих 71 harness нет, вывод «кандидатов нет» на них не распространяется. Для оценки ресурсов: на V1 (validity, без uninit, `--jobs=2`, кап 13 GiB) 61 из 71 — VERIFIED (пик ≤ 5,1 GiB), 10 — TIMEOUT 600 с (пик к таймауту 4,0–6,8 GiB).

- **OOM_CAP** — CBMC дорос до 6 GiB за 29–161 с; пик 6,00–6,49 GiB (кап проверяется по сэмплу раз в 0,25 с).
- **OOM_GUARD** — сторож убил самую большую группу при MemAvailable < 1 GiB; пик жертвы 1,36–6,03 GiB. Это сумма двух CBMC, kani-driver и goto-instrument при `--jobs=2`. Жертва не обязательно сама велика: `trait_contracts::stable_sorts_permutation_u64_len3` (1,36 GiB) и `types::sorted_permutation_traits_general_drop_u8_n8` (1,64 GiB) убиты как наибольшие в тот момент. Обе были VERIFIED на V1.
- **TIMEOUT** — пик к таймауту (нижняя граница по heartbeat) 4,7–5,4 GiB.


**U** (24):

| Harness | Вид | Исход | VT, с | Пик RSS, GiB | Шард | V1: исход, VT с, пик GiB |
| --- | --- | --- | ---: | ---: | --- | --- |
| `helper_contracts::insertion_safety_u64_len2` | contract | OOM_CAP | 62 | 6.06 | U-p2s1 | VERIFIED, 47, 5.06 |
| `helper_contracts::insertion_safety_u64_len3` | contract | OOM_CAP | 51 | 6.04 | U-p3s1 | VERIFIED, 63, 5.06 |
| `network::insertion_safety_u64_n11_to12` | std | OOM_CAP | 66 | 6.02 | U-p1s1 | TIMEOUT, 600, 6.05 |
| `network::insertion_safety_u64_n13` | std | OOM_CAP | 83 | 6.22 | U-p2s1 | VERIFIED, 537, 3.98 |
| `network::insertion_safety_u64_n14` | std | OOM_CAP | 69 | 6.0 | U-p3s1 | TIMEOUT, 600, 5.27 |
| `network::insertion_safety_u64_n15_offsets1_to4` | std | OOM_CAP | 38 | 6.03 | U-p1s2 | VERIFIED, 160, 2.1 |
| `network::insertion_safety_u64_n15_offsets5_to8` | std | OOM_CAP | 161 | 6.01 | U-p2s2 | VERIFIED, 103, 1.74 |
| `network::insertion_safety_u64_n16_offsets1_to4` | std | OOM_CAP | 42 | 6.03 | U-p1s1 | VERIFIED, 161, 2.43 |
| `network::insertion_safety_u64_n16_offsets5_to8` | std | OOM_CAP | 55 | 6.02 | U-p2s1 | VERIFIED, 194, 2.04 |
| `network::insertion_safety_u64_n17_offsets1_to4` | std | OOM_CAP | 47 | 6.11 | U-p2s2 | VERIFIED, 295, 2.8 |
| `network::insertion_safety_u64_n17_offsets5_to8` | std | OOM_CAP | 54 | 6.04 | U-p3s2 | VERIFIED, 203, 2.39 |
| `network::insertion_safety_u64_n18_offsets1_to4` | std | OOM_CAP | 53 | 6.02 | U-p3s1 | VERIFIED, 417, 3.49 |
| `network::insertion_safety_u64_n18_offsets5_to8` | std | OOM_CAP | 47 | 6.01 | U-p4s1 | VERIFIED, 243, 2.79 |
| `network::insertion_safety_u64_n18_offsets9_to12` | std | OOM_CAP | 38 | 6.02 | U-p1s2 | VERIFIED, 108, 2.05 |
| `network::insertion_safety_u64_n19_offsets1_to4` | std | OOM_CAP | 75 | 6.07 | U-p4s2 | VERIFIED, 511, 3.96 |
| `network::insertion_safety_u64_n19_offsets5_to8` | std | OOM_CAP | 51 | 6.06 | U-p1s1 | VERIFIED, 296, 3.49 |
| `network::insertion_safety_u64_n19_offsets9_to12` | std | OOM_CAP | 58 | 6.04 | U-p2s1 | VERIFIED, 315, 2.44 |
| `network::insertion_safety_u64_n20_offsets13_to16` | std | OOM_CAP | 142 | 6.02 | U-p4s1 | VERIFIED, 106, 1.82 |
| `network::insertion_safety_u64_n20_offsets1_to4` | std | OOM_CAP | 61 | 6.08 | U-p2s2 | TIMEOUT, 600, 4.53 |
| `network::insertion_safety_u64_n20_offsets5_to8` | std | OOM_CAP | 75 | 6.02 | U-p3s2 | TIMEOUT, 600, 4.0 |
| `network::insertion_safety_u64_n20_offsets9_to12` | std | OOM_CAP | 61 | 6.02 | U-p4s2 | VERIFIED, 250, 2.89 |
| `network::insertion_safety_u64_n6_to10` | std | OOM_CAP | 62 | 6.01 | U-p1s1 | TIMEOUT, 600, 5.42 |
| `network::insertion_safety_u64_n16_offsets9_to12` | std | TIMEOUT | 600 | 4.99 (нижн. гр.) | U-p3s1 | VERIFIED, 68, 1.24 |
| `network::insertion_safety_u64_n17_offsets9_to12` | std | TIMEOUT | 600 | 5.28 (нижн. гр.) | U-p4s2 | VERIFIED, 82, 1.69 |

**U2** (71):

| Harness | Вид | Исход | VT, с | Пик RSS, GiB | Шард | V1: исход, VT с, пик GiB |
| --- | --- | --- | ---: | ---: | --- | --- |
| `helper_contracts::insertion_safety_u64_len2` | contract | OOM_CAP | 40 | 6.03 | U2-p2s1 | VERIFIED, 47, 5.06 |
| `helper_contracts::insertion_safety_u64_len3` | contract | OOM_CAP | 29 | 6.05 | U2-p3s1 | VERIFIED, 63, 5.06 |
| `merge::drop_general_drop_count_n16` | std | OOM_CAP | 38 | 6.05 | U2-p3s1 | VERIFIED, 57, 1.36 |
| `merge::route_safety_all_routes_n16` | std | OOM_CAP | 44 | 6.07 | U2-p3s1 | VERIFIED, 98, 2.29 |
| `network::dispatch_safety_stable_u8_n15_16_17` | std | OOM_CAP | 43 | 6.06 | U2-p3s1 | VERIFIED, 85, 1.71 |
| `network::dispatch_safety_stable_u8_n31_32` | std | OOM_CAP | 78 | 6.07 | U2-p4s1 | VERIFIED, 254, 3.71 |
| `network::dispatch_safety_stable_unstable_bytes16_n15` | std | OOM_CAP | 43 | 6.07 | U2-p2s2 | VERIFIED, 59, 1.56 |
| `network::dispatch_safety_stable_unstable_bytes17_n0_1_2_7_8` | std | OOM_CAP | 56 | 6.03 | U2-p1s1 | VERIFIED, 46, 1.51 |
| `network::dispatch_safety_stable_unstable_bytes17_n15` | std | OOM_CAP | 72 | 6.07 | U2-p2s1 | VERIFIED, 66, 1.62 |
| `network::dispatch_safety_stable_unstable_bytes17_n16` | std | OOM_CAP | 55 | 6.07 | U2-p3s1 | VERIFIED, 77, 1.76 |
| `network::dispatch_safety_stable_unstable_bytes17_n17` | std | OOM_CAP | 80 | 6.1 | U2-p4s1 | VERIFIED, 63, 1.97 |
| `network::dispatch_safety_stable_unstable_bytes85_n15_16_17` | std | OOM_CAP | 69 | 6.49 | U2-p2s2 | VERIFIED, 344, 4.65 |
| `network::dispatch_safety_stable_unstable_drop_u8_n15_16_17` | std | OOM_CAP | 94 | 6.0 | U2-p1s1 | VERIFIED, 167, 3.77 |
| `network::dispatch_safety_stable_unstable_drop_u8_n32` | std | OOM_CAP | 110 | 6.03 | U2-p2s1 | VERIFIED, 375, 3.96 |
| `network::dispatch_safety_unstable_bytes16_n32` | std | OOM_CAP | 63 | 6.01 | U2-p3s1 | VERIFIED, 242, 2.42 |
| `network::dispatch_safety_unstable_bytes17_n32` | std | OOM_CAP | 71 | 6.02 | U2-p4s1 | VERIFIED, 130, 3.36 |
| `network::dispatch_safety_unstable_u8_n18_31_32` | std | OOM_CAP | 145 | 6.01 | U2-p2s2 | VERIFIED, 412, 4.45 |
| `network::insertion_safety_u64_n11_to12` | std | OOM_CAP | 77 | 6.0 | U2-p1s1 | TIMEOUT, 600, 6.05 |
| `network::insertion_safety_u64_n13` | std | OOM_CAP | 80 | 6.06 | U2-p2s1 | VERIFIED, 537, 3.98 |
| `network::insertion_safety_u64_n14` | std | OOM_CAP | 65 | 6.02 | U2-p3s1 | TIMEOUT, 600, 5.27 |
| `network::insertion_safety_u64_n15_offsets1_to4` | std | OOM_CAP | 52 | 6.02 | U2-p1s2 | VERIFIED, 160, 2.1 |
| `network::insertion_safety_u64_n16_offsets1_to4` | std | OOM_CAP | 51 | 6.05 | U2-p1s1 | VERIFIED, 161, 2.43 |
| `network::insertion_safety_u64_n16_offsets5_to8` | std | OOM_CAP | 46 | 6.04 | U2-p2s1 | VERIFIED, 194, 2.04 |
| `network::insertion_safety_u64_n18_offsets1_to4` | std | OOM_CAP | 50 | 6.06 | U2-p3s1 | VERIFIED, 417, 3.49 |
| `network::insertion_safety_u64_n18_offsets5_to8` | std | OOM_CAP | 49 | 6.04 | U2-p4s1 | VERIFIED, 243, 2.79 |
| `network::insertion_safety_u64_n18_offsets9_to12` | std | OOM_CAP | 49 | 6.01 | U2-p1s2 | VERIFIED, 108, 2.05 |
| `network::insertion_safety_u64_n19_offsets5_to8` | std | OOM_CAP | 61 | 6.02 | U2-p1s1 | VERIFIED, 296, 3.49 |
| `network::insertion_safety_u64_n19_offsets9_to12` | std | OOM_CAP | 51 | 6.05 | U2-p2s1 | VERIFIED, 315, 2.44 |
| `network::insertion_safety_u64_n20_offsets13_to16` | std | OOM_CAP | 37 | 6.01 | U2-p4s1 | VERIFIED, 106, 1.82 |
| `network::insertion_safety_u64_n6_to10` | std | OOM_CAP | 73 | 6.03 | U2-p1s1 | TIMEOUT, 600, 5.42 |
| `network::mutating_insertion_safety_cell_n20_offsets13_to16` | std | OOM_CAP | 76 | 6.1 | U2-p3s1 | VERIFIED, 226, 2.72 |
| `network::mutating_insertion_safety_cell_n20_offsets17_to20` | std | OOM_CAP | 79 | 6.34 | U2-p4s1 | VERIFIED, 28, 0.88 |
| `network::mutating_insertion_safety_cell_n20_offsets1_to4` | std | OOM_CAP | 151 | 6.01 | U2-p1s2 | TIMEOUT, 600, 6.24 |
| `network::mutating_insertion_safety_cell_n20_offsets5_to8` | std | OOM_CAP | 106 | 6.01 | U2-p2s2 | TIMEOUT, 600, 5.59 |
| `network::mutating_route_safety_cell_n5_to8` | std | OOM_CAP | 47 | 6.0 | U2-p1s2 | VERIFIED, 48, 1.23 |
| `network::network_safety_unstable_u64_n31` | std | OOM_CAP | 120 | 6.37 | U2-p1s1 | VERIFIED, 71, 1.84 |
| `network::network_safety_unstable_u64_n32` | std | OOM_CAP | 135 | 6.01 | U2-p2s1 | VERIFIED, 101, 1.92 |
| `merge::route_safety_all_routes_n8` | std | OOM_GUARD | 78 | 4.11 | U2-p2s1 | VERIFIED, 31, 0.76 |
| `network::dispatch_reachability_network_u8_n18` | std | OOM_GUARD | 41 | 4.97 | U2-p2s2 | VERIFIED, 31, 0.78 |
| `network::dispatch_reachability_stable_u8_n17` | std | OOM_GUARD | 283 | 2.74 | U2-p3s2 | VERIFIED, 26, 0.63 |
| `network::dispatch_safety_stable_bytes16_n32` | std | OOM_GUARD | 54 | 5.1 | U2-p4s2 | VERIFIED, 85, 2.31 |
| `network::dispatch_safety_stable_bytes17_n32` | std | OOM_GUARD | 66 | 5.23 | U2-p1s1 | VERIFIED, 121, 2.54 |
| `network::dispatch_safety_stable_unstable_bytes16_n0_1_2_7_8` | std | OOM_GUARD | 35 | 2.91 | U2-p1s2 | VERIFIED, 41, 1.46 |
| `network::dispatch_safety_stable_unstable_bytes16_n16` | std | OOM_GUARD | 37 | 5.29 | U2-p3s2 | VERIFIED, 59, 1.51 |
| `network::dispatch_safety_stable_unstable_bytes16_n17` | std | OOM_GUARD | 35 | 3.68 | U2-p4s2 | VERIFIED, 49, 1.73 |
| `network::dispatch_safety_stable_unstable_bytes85_n0_1_2_7_8` | std | OOM_GUARD | 27 | 2.21 | U2-p1s2 | VERIFIED, 35, 1.22 |
| `network::dispatch_safety_stable_unstable_bytes85_n32` | std | OOM_GUARD | 70 | 5.29 | U2-p3s2 | VERIFIED, 468, 4.46 |
| `network::dispatch_safety_stable_unstable_drop_u8_n0_1_2_7_8` | std | OOM_GUARD | 84 | 5.37 | U2-p4s2 | VERIFIED, 31, 0.96 |
| `network::dispatch_safety_unstable_bytes86_n0_1_2_15_16` | std | OOM_GUARD | 71 | 6.01 | U2-p1s2 | VERIFIED, 70, 1.4 |
| `network::dispatch_safety_unstable_u8_n8_9_12_13_17` | std | OOM_GUARD | 83 | 5.18 | U2-p3s2 | VERIFIED, 112, 2.19 |
| `network::insertion_safety_u64_n15_offsets5_to8` | std | OOM_GUARD | 248 | 5.92 | U2-p2s2 | VERIFIED, 103, 1.74 |
| `network::insertion_safety_u64_n15_offsets9_to12` | std | OOM_GUARD | 204 | 3.95 | U2-p3s2 | VERIFIED, 50, 1.0 |
| `network::insertion_safety_u64_n17_offsets1_to4` | std | OOM_GUARD | 44 | 5.6 | U2-p2s2 | VERIFIED, 295, 2.8 |
| `network::insertion_safety_u64_n17_offsets5_to8` | std | OOM_GUARD | 38 | 4.77 | U2-p3s2 | VERIFIED, 203, 2.39 |
| `network::insertion_safety_u64_n17_offsets9_to12` | std | OOM_GUARD | 45 | 5.31 | U2-p4s2 | VERIFIED, 82, 1.69 |
| `network::insertion_safety_u64_n19_offsets13_to16` | std | OOM_GUARD | 184 | 5.54 | U2-p2s2 | VERIFIED, 73, 1.3 |
| `network::insertion_safety_u64_n19_offsets1_to4` | std | OOM_GUARD | 56 | 5.81 | U2-p4s2 | VERIFIED, 511, 3.96 |
| `network::insertion_safety_u64_n20_offsets1_to4` | std | OOM_GUARD | 62 | 5.85 | U2-p2s2 | TIMEOUT, 600, 4.53 |
| `network::insertion_safety_u64_n20_offsets5_to8` | std | OOM_GUARD | 55 | 5.01 | U2-p3s2 | TIMEOUT, 600, 4.0 |
| `network::insertion_safety_u64_n20_offsets9_to12` | std | OOM_GUARD | 46 | 5.71 | U2-p4s2 | VERIFIED, 250, 2.89 |
| `network::mutating_insertion_safety_cell_n20_offsets9_to12` | std | OOM_GUARD | 86 | 5.01 | U2-p3s2 | TIMEOUT, 600, 4.37 |
| `network::mutating_route_safety_cell_n13_to16` | std | OOM_GUARD | 95 | 5.66 | U2-p4s1 | TIMEOUT, 600, 6.75 |
| `network::mutating_route_safety_cell_n9_to12` | std | OOM_GUARD | 73 | 5.82 | U2-p2s2 | VERIFIED, 487, 3.43 |
| `network::network_safety_unstable_u64_n0_to17` | std | OOM_GUARD | 92 | 5.32 | U2-p3s2 | TIMEOUT, 600, 6.56 |
| `network::network_safety_unstable_u64_n30` | std | OOM_GUARD | 99 | 5.25 | U2-p4s2 | VERIFIED, 65, 1.56 |
| `tag_permutation::network_u8_n13` | std | OOM_GUARD | 189 | 6.03 | U2-p1s2 | VERIFIED, 27, 0.83 |
| `trait_contracts::stable_sorts_permutation_u64_len3` | contract | OOM_GUARD | 103 | 1.36 | U2-p1s2 | VERIFIED, 93, 1.31 |
| `types::sorted_permutation_traits_general_drop_u8_n8` | std | OOM_GUARD | 16 | 1.64 | U2-p1s2 | VERIFIED, 85, 0.85 |
| `helper_contracts_wide::unstable_network_safety_u8_n32_stubbed` | std | TIMEOUT | 600 | 4.71 (нижн. гр.) | U2-p2s1 | VERIFIED, 121, 2.05 |
| `network::insertion_safety_u64_n16_offsets9_to12` | std | TIMEOUT | 600 | 5.37 (нижн. гр.) | U2-p3s1 | VERIFIED, 68, 1.24 |
| `network::network_correctness_u8_n13` | std | TIMEOUT | 600 | 4.76 (нижн. гр.) | U2-p1s1 | VERIFIED, 39, 0.69 |


Список для попытки 3 — ровно эти 95 строк (явные списки в `RUN-REQUEST.json`, [handoff](UB-CENSUS-733-HANDOFF.md#попытка-3)).

## Черновики воспроизведений, класс (б)

Не запускались. Целевой Kani — голова kani5196 `1c6e63b1f7` (или `b66a0ebef3` с nightly-11-21), `-Z uninit-checks`, аргументы как в комментарии kani5196: `--harness <name> --exact --default-unwind 16 -Z uninit-checks --cbmc-args --object-bits 12`. Ожидания выведены из переписи, а не из прогона.

### ARGBUF: `select_unpredictable`, затем итерация массива по значению

```rust
// Expected with -Z uninit-checks on the kani5196 head: the SELECT and ITER reports, and
// `load_argument::<32, PolymorphicIter<[MaybeUninit<usize>; 2]>>.assertion.1`
// "the argument buffer holds an argument of another size". Without the flag: SUCCESS.
#[kani::proof]
fn select_then_iter_by_value() {
    let (left, right) = (17u64, 43u64);
    let condition: bool = kani::any();
    let picked = core::hint::select_unpredictable(condition, &left as *const u64,
                                                  &right as *const u64);
    let mut sum = 0usize;
    for offset in [0usize, 1] {
        sum += offset;
    }
    assert!(sum == 1);
    assert!(unsafe { *picked } == if condition { 17 } else { 43 });
}

// Control 1: the loop alone. Expected: only the ITER report, no buffer assertion.
#[kani::proof]
fn iter_by_value_alone() {
    let mut sum = 0usize;
    for offset in [0usize, 1] {
        sum += offset;
    }
    assert!(sum == 1);
}

// Control 2: `if` instead of select_unpredictable. Expected: only ITER.
#[kani::proof]
fn if_then_iter_by_value() {
    let (left, right) = (17u64, 43u64);
    let condition: bool = kani::any();
    let picked = if condition { &left as *const u64 } else { &right as *const u64 };
    let mut sum = 0usize;
    for offset in [0usize, 1] {
        sum += offset;
    }
    assert!(sum == 1);
    assert!(unsafe { *picked } == if condition { 17 } else { 43 });
}
```

Если гипотеза верна, assertion буфера даёт только первый harness. Если её даст и контроль 2, источник устаревшей записи — не `select_unpredictable`.

### CLOSURE: `array::from_fn` с захватом ссылки

```rust
// Expected with -Z uninit-checks on the kani5196 head: one failure in
// `from_fn_captured_ref::{closure#0}`, "Reading from an uninitialized pointer of type
// `&[u8; 2]`", at the closure's read of `input`. Without the flag: SUCCESS.
#[kani::proof]
fn from_fn_captured_ref() {
    let input: [u8; 2] = kani::any();
    let output: [u8; 2] = core::array::from_fn(|i| input[i]);
    assert!(output == input);
}

// Control 1: no capture. Expected: SUCCESS with the flag (as merge.rs:626 in the census).
#[kani::proof]
fn from_fn_no_capture() {
    let output: [u8; 2] = core::array::from_fn(|i| i as u8);
    assert!(output == [0, 1]);
}

// Control 2: the same capture through a generic call by value, without from_fn.
// Separates "closure moved by value and called through &mut" from the from_fn path
// (NeverShortCircuit::wrap_mut_1, try_from_fn_erased).
#[kani::proof]
fn captured_ref_by_value_call() {
    fn call_twice<F: FnMut(usize) -> u8>(mut f: F) -> [u8; 2] {
        let g = &mut f;
        [g(0), g(1)]
    }
    let input: [u8; 2] = kani::any();
    assert!(call_twice(|i| input[i]) == input);
}
```

ITER и SELECT уже имеют опубликованные фикстуры (`iter_by_value`, `select_pointer` и контроли в [комментарии kani5196](https://github.com/model-checking/kani/pull/5196#issuecomment-7195661628)). Тексты для трекеров не пишу, их готовит координатор.

## Как получено

- Группы: по `failed_properties` всех 31×16 export U/U2; первая — по колонке CSV `failed_id`. Скрипты разбора — во временном каталоге сессии, данные не менялись.
- U→U2 и V1: по `ub-census.csv` сводки `46932516397`, которая включает V0/V1/V2 из `46909974898`.
- Исходники: `git show 791b83df97:<path>` в `/root/verify-rust-std`. Kani — ветка `ch8-ub-census/u2` (`b66a0ebef3`) в `/root/kani-ub-census-tool-20261202`.
- Трекер: `gh api`/`gh search issues` 2026-12-02, только чтение.

## Правки по ревью

Ревью разбора `22957902cb`: CONFIRMED_WITH_CORRECTIONS. Главный вывод подтверждён независимо: по всем 16 сырым `export.json` U2 ни одно упавшее свойство не лежит в `smallsort.rs`. Исправлены формулировки:

1. **V1.** Был описан как «без флага, тот же код Kani без kani5196». На деле V1 — Kani `4caf097d84` с `-Z valid-value-checks`, U2 — `b66a0ebef3`. Теперь V1 — вспомогательный довод: утверждения и проверки validity проходят, инициализацию V1 не проверяет. Исправлено в «Итоге» и в «OOM и TIMEOUT».
2. **Контроли.** Явно сказано, что строки контролей в счёт не входят (у U2 в CSV 72 FAILED, у U 191 UNSUPPORTED). Пара контролей U2 (положительный VERIFIED, мутант FAILED на `ub_census.rs:110`) приведена как самый сильный довод. У пина оба контроля UNSUPPORTED, поэтому U реальный отказ от ложного не отличает.
3. **CLOSURE.** Добавлен разбор по исходнику: `CheckRef` печатает тип места, `Check` — тип указателя. Проверка с типом `&[u8; N]` — почти наверняка `CheckRef` delayed UB (`instrumentation_visitor.rs:197`) на захваченной ссылке, а не на элементах. Переаппроксимация delayed UB добавлена в список возможных механизмов.
4. **ITER.** Привязка к `smallsort.rs:321` описана как вывод: трассы нет, а это единственная итерация массива по значению в `library/core/src/slice/sort/**`.
5. **OOM и TIMEOUT.** У 71 harness нет вердикта uninit, поэтому «кандидатов нет» относится только к строкам FAILED. Сказано в «Итоге» и в разделе OOM.
