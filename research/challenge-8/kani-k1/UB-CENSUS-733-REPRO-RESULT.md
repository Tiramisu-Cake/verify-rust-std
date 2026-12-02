# Перепись UB — результат воспроизведений ARGBUF и CLOSURE

**READY_FOR_REVIEW** · `proof_credit=NONE` · диагностика. [Задание](UB-CENSUS-733-REPRO-ANALYSIS-TASK.md) · [Пакет и ожидания до прогона](UB-CENSUS-733-HANDOFF.md#воспроизведения) · [Группы переписи](UB-CENSUS-733-CLASSIFY.md#argbuf)

## Итог

- **ARGBUF — REPRODUCED.** `load_argument::<32, PolymorphicIter<[MaybeUninit<usize>; 2]>>.assertion.1` «the argument buffer holds an argument of another size» падает только в ARGBUF-ON. В ARGBUF-ITER-ON и ARGBUF-IF-ON это же свойство тоже есть, и там оно SUCCESS. Остальные три отказа ARGBUF-ON — уже сообщённые ITER и SELECT. Всё совпало с ожиданием до прогона.
- **CLOSURE — исход «нужен путь `from_fn`», в грубом смысле.** CLOSURE-ON падает одной проверкой «`&[u8; 2]`» в `from_fn_captured_ref::{closure#0}`, `closure.rs:12:52`. CLOSURE-NOCAP-ON и CLOSURE-CALL-ON — SUCCESS. В CLOSURE-CALL-ON проверки на чтение захвата в теле замыкания нет вовсе. Значит, SUCCESS там означает «проверка не поставлена», а не «проверка поставлена и прошла». Какой именно элемент пути `from_fn` нужен, контроль не показывает.
- Все шесть OFF — SUCCESS: все `assert!` SUCCESS, все covers SATISFIED. Во всех ON собственные `assert!` тоже SUCCESS, covers SATISFIED. Живых unsupported guards нет. Cutoff по 60/90 с нет: самый долгий корень, ARGBUF-ON, проверялся 5,3 с.
- Обе группы — ложные тревоги на коде без UB, и обе специфичны для головы kani#5196 `1c6e63b1f7` (см. [Где это в Kani](#где-это-в-kani)). Отдельных issue нет. Ближайшее: ветка ревью в kani#5196 с тем же текстом assertion, но про кортежные аргументы замыканий, и она уже исправлена в родителе `cfcd2eb1d`. Рекомендация — сообщить так же, как ITER/SELECT 26.11: комментарием в kani#5196. Решение за координатором.

## Идентичность прогона

| Поле | Значение | Сверка |
| --- | --- | --- |
| Run | `46984392312`, attempt 1, `job_status=success`, все шаги workflow `success` | — |
| Trigger | `31f0ea0db2a80c0354ad59c4a34c5dc6a0e53c87` | `index.json` `control.sha`, `trigger_sha`, `launch_inputs`, `closing_inputs` — совпадают |
| Tree | `f1865b1020dba608f225a3dc25b99ea1a9c695ac` | = control `d825d7e3aa` (Доработка 1) |
| Единственный родитель | `467af9cb8dba0e3be78a8d7d07672a1943c4806b` | совпадает |
| Request SHA-256 | `50d2b7d926992071f2a9b3be6a12637a1c70c03f6be95540455cee4aceca2fc9` | совпадает |
| Фикстуры | `argbuf.rs` `a4b65bf4…`, `closure.rs` `716d131e…` | совпадают с handoff и с control-коммитом |
| Tool | `feliperodri/kani` `1c6e63b1f7`, tree `724e184dc3`, `nightly-2026-11-23` | `launch_inputs` = `closing_inputs` |
| Версии | `Kani Rust Verifier 0.68.0 (1c6e63b) (standalone)`, `rustc 1.102.0-nightly (137d1d494 2026-11-22)`, CBMC 6.11.0, solver CaDiCaL (`resolved_solver`), runner `ubuntu-24.04` x86_64 | из setup receipt и `stock-export.json` |
| Артефакт | `/root/ch8-artifacts/run-46984392312/ch8-kani5196-diag-46984392312-1/`, 67 файлов | SHA-256 всех 6 `pairs/*.json` = `index.json`; SHA-256 всех 60 файлов корней = `pairs/*.json` |

У всех 12 корней `checks.json` в состоянии `CONSISTENT`, без issues и observer gaps, `requested/executed_pair_arguments_match=true`. `binding.json` у 11 корней `INCOMPLETE` с причиной «guard `core::panicking::panic_nounwind_fmt::runtime.unsupported_construct.1` lacks a source-attested originating operation». Это предел binder для guards. Сам guard не сработал: все `unsupported_constructs` во всех 12 корнях SUCCESS. У CLOSURE-CALL обоих режимов — `COMPLETE`. `typed_binding=MANUAL` у всех, как и было задумано. Привязка ниже ручная: по goto-инструкциям из `operation_links`.

## Корни

| Корень | Итог | Упало / всего | Covers | Проверка, с |
| --- | --- | --- | --- | --- |
| ARGBUF-OFF | SUCCESS | 0 / 96 | 2 / 2 | 0,13 |
| **ARGBUF-ON** | FAILED | **4 / 403** | 2 / 2 | 5,32 |
| ARGBUF-ITER-OFF | SUCCESS | 0 / 85 | 1 / 1 | 0,08 |
| ARGBUF-ITER-ON | FAILED | 2 / 366 | 1 / 1 | 3,02 |
| ARGBUF-IF-OFF | SUCCESS | 0 / 94 | 2 / 2 | 0,12 |
| ARGBUF-IF-ON | FAILED | 2 / 380 | 2 / 2 | 3,45 |
| CLOSURE-OFF | SUCCESS | 0 / 96 | 1 / 1 | 0,08 |
| **CLOSURE-ON** | FAILED | **1 / 284** | 1 / 1 | 1,53 |
| CLOSURE-NOCAP-OFF | SUCCESS | 0 / 82 | 1 / 1 | 0,07 |
| CLOSURE-NOCAP-ON | SUCCESS | 0 / 263 | 1 / 1 | 0,96 |
| CLOSURE-CALL-OFF | SUCCESS | 0 / 37 | 1 / 1 | 0,05 |
| CLOSURE-CALL-ON | SUCCESS | 0 / 69 | 1 / 1 | 0,20 |

Источник — терминальная сводка `regular.json`, совпадает с `stock-export.json`. Unreachable в ON — только служебные panic-ветки `kani::mem_init::MemoryInitializationState::*` и `fmt::Arguments::from_str`. Ни одна проверка фикстуры не unreachable.

## ARGBUF

### Отказы

| Корень | Свойство | Текст | Место |
| --- | --- | --- | --- |
| ARGBUF-ON | `std::ptr::read::<usize>.safety_check.1` | Reading from an uninitialized pointer of type `*const usize` | `core/src/ptr/mod.rs:1763:9` |
| ARGBUF-ON | `std::ptr::read::<usize>.safety_check.4` | Reading from an uninitialized pointer of type `usize` | `core/src/ptr/mod.rs:1763:9` |
| ARGBUF-ON | `kani::mem_init::load_argument::<32, std::array::iter::iter_inner::PolymorphicIter<[std::mem::MaybeUninit<usize>; 2]>>.assertion.1` | the argument buffer holds an argument of another size | `library/kani/src/lib.rs:65:1` (`kani_core::kani_lib!(kani);`) |
| ARGBUF-ON | `std::mem::transmute_neo::<std::mem::MaybeUninit<*const u64>, *const u64>.safety_check.1` | Reading from an uninitialized pointer of type `*const std::mem::MaybeUninit<*const u64>` | `core/src/mem/mod.rs:1279:14` |
| ARGBUF-ITER-ON | `std::ptr::read::<usize>.safety_check.1` и `.4` | как выше | как выше |
| ARGBUF-IF-ON | `std::ptr::read::<usize>.safety_check.1` и `.4` | как выше | как выше |

Пути std сокращены. Полностью они такие: `../../../../../.rustup/toolchains/nightly-2026-11-23-x86_64-unknown-linux-gnu/lib/rustlib/src/rust/library/core/…`. Чтение `*picked` (`argbuf.rs:25`, `if_then…:55`) и `assert!` на `:24`/`:25`/`:38`/`:54`/`:55` — SUCCESS.

### Вердикт: REPRODUCED

Правило до прогона: REPRODUCED, если `load_argument…assertion.1` есть только в ARGBUF-ON. Это выполнено, и сильнее, чем требовало правило:

- Свойство `load_argument::<32, PolymorphicIter<[MaybeUninit<usize>; 2]>>.assertion.1` **инструментировано во всех трёх ON** этой пары. В ARGBUF-ITER-ON и ARGBUF-IF-ON оно SUCCESS, в ARGBUF-ON — FAILURE. Значит, разница не в том, что проверка не была поставлена.
- ARGBUF-IF отличается от ARGBUF только тем, что выбор указателя сделан через `if`, а не через `core::hint::select_unpredictable`. Цикл, типы и вызов `into_iter` те же. В goto это видно так: в обоих корнях по anchor `*_into_iter` стоит один и тот же `CALL …IntoIterator9into_iter…`, затем `load_argument::<32, IntoIter<usize, 2>>(…, 0)`. По anchor `argbuf_select` в ARGBUF-ON стоит `CALL …core4hint20select_unpredictable…`, а по `if_select` в ARGBUF-IF-ON — `IF condition = 0 THEN GOTO` и два `ASSIGN picked`.
- Отказ assertion один, повторного нет. Это согласуется с тем, что модель сбрасывает буфер после загрузки (`1c6e63b1f7:library/kani_core/src/mem_init.rs:586–614`).
- Место — `library/kani/src/lib.rs:65:1`, то есть `kani_lib!(kani)`. В переписи было `lib.rs:365`, `kani_lib!(core)`: там модель собрана в крейте `core`. Это ожидалось и отмечено в handoff.

**Что не установлено (замечание ревью «правило называет функцию, а не шаг»).**
- Упавшее свойство — одно на мономорфный экземпляр `load_argument::<32, PolymorphicIter<…>>`. Какой вызов этого экземпляра упал, отчёт не показывает. Трасса не снималась (`dynamic.trace_available=UNAVAILABLE`). В корне harness по anchor привязан только `load_argument::<32, IntoIter<usize, 2>>`, и он SUCCESS. Экземпляр с `PolymorphicIter` вызывается глубже, внутри `into_iter` в `core`. Каждый из anchors этот вызов не покрывает. По исходнику это `LoadReturnValue` результата `PolymorphicIter`-конструктора (`iter_inner.rs`), как и в переписи, но трассой не подтверждено.
- Что устаревшая запись другого размера появляется на пути `select_unpredictable`, установлено дифференциально: ARGBUF против ARGBUF-IF. Что это именно `StoreArgument` на `Return` fallback-тела интринсика, у которого вызывающий не делает `LoadReturnValue`, — вывод по исходнику. Ветка `Intrinsic::Unimplemented { .. } if !uses_kani_model(&instance) => {}` пуста (`uninit_visitor.rs:667–668`). `TerminatorKind::Return if has_union_bytes(…)` → `StoreArgument { argument_no: 0 }` (`:764–771`). Шагом трассы это не подтверждено. Размер устаревшей записи — 8 по исходнику, в тексте отказа размера нет.
- Цикл записан как `IntoIterator::into_iter([0usize, 1])` + `while let`. Настоящий `for` добавил бы ещё вызов `IntoIterator::into_iter` на `IntoIter` (замечание ревью). Для настоящего `for` пример не запускался. Перепись видела отказ на настоящем `for` в SmallSort, но там был ещё и путь sort4/sort8.

### Пункт 2 задания

ARGBUF воспроизведён, поэтому следующая фикстура не обязательна. Если для issue захочется пример без шума ITER, вот кандидат. Он **не запускался**: `select_unpredictable` между указателями, затем вызов обычной функции `#[inline(never)]`, которая возвращает значение с union другого размера, например `[MaybeUninit<u8>; 32]` или `MaybeUninit<[u64; 4]>`, вместо `IntoIterator::into_iter`. По исходнику там тоже будет `LoadReturnValue` с размером ≠ 8. Отказ SELECT (`transmute_neo`) при этом останется: он внутри самого `select_unpredictable`.

## CLOSURE

### Отказ

| Корень | Свойство | Текст | Место |
| --- | --- | --- | --- |
| CLOSURE-ON | `from_fn_captured_ref::{closure#0}.safety_check.1` | Undefined Behavior: Reading from an uninitialized pointer of type `&[u8; 2]` | `closure.rs:12:52`, в `from_fn_captured_ref::{closure#0}` |

Привязка вручную по `binding.json` (anchor `capture_from_fn`, строка 12, caller — тело замыкания `…from_fn_captured_ref0B3_`): `ASSIGN var_6 := address_of(*var_1.0)` → `CALL var_5 := kani::mem_init::is_ptr_initialized::<8, &[u8; 2]>(var_6, …)` → `ASSERT var_5 ≠ 0 // Undefined Behavior: Reading from an uninitialized pointer of type &[u8; 2]`. Здесь `var_1` — ссылка на окружение замыкания, `.0` — поле окружения с захваченной `&input`. Проверяется 8-байтовая захваченная ссылка, а не элементы `u8`. Отказа на типе элемента нет ни в одном корне.

Проверку поставил анализ delayed UB, а не `ptr_uninit`. В `1c6e63b1f7` `ptr_uninit` ставит `Check` только при разыменовании сырого указателя и `CheckRef` только на полях union (`uninit_visitor.rs`, `visit_place`). `CheckRef` на поле окружения через ссылку ставит только `delayed_ub/instrumentation_visitor.rs:197`. Он срабатывает, когда место по points-to-анализу совпадает с целью анализа. Это и было ожидание до прогона, теперь его подтверждает goto-инструкция.

`input` — массив из `kani::any()`, `&input` и окружение замыкания инициализированы. В OFF тот же harness — SUCCESS, а `assert!(output == input)` и cover проходят в обоих режимах. Это ложная тревога.

### Контроли

- **CLOSURE-NOCAP-ON — SUCCESS.** В теле `|i| i as u8` нет чтения окружения, и проверки, которая могла бы упасть, нет. Путь `from_fn` при этом пройден: проверки в `try_from_fn`, `try_from_fn_erased`, `get_unchecked_mut`, `assume_init_mut`, `array_assume_init` — SUCCESS.
- **CLOSURE-CALL-ON — SUCCESS, но в теле `captured_ref_by_value_call::{closure#0}` нет ни одной `safety_check`.** Есть только bounds и `pointer_dereference`, как в OFF. В goto по anchors `call_closure`/`call_pass` нет вызова `is_ptr_initialized`. `call_twice` вызывает тело замыкания напрямую (`CALL …captured_ref_by_value_call0B3_(g, …)`). Цель `slot.write(0)` достигнута (anchor `call_target`: `CALL …MaybeUninit…write(var_4, 0)`, проверки в `assume_init_mut` SUCCESS). Но наблюдаемые проверки `assume_init_mut` типа «`*mut u8`» — это `Check` из `ptr_uninit`. Свойства, которое поставил бы только delayed UB, в этом корне нет. Поэтому что delayed UB в CLOSURE-CALL-ON вообще активен, видно только из исходника (правка 3 в handoff), а не из вывода.

### Вердикт: исход 1 — «нужен путь `from_fn`», грубо

Правило до прогона: SUCCESS CLOSURE-CALL-ON при отказе CLOSURE-ON — значит, нужен именно путь `from_fn`. Формально исход этот. Формулировка с учётом замечания ревью («CLOSURE-CALL разделяет механизм грубо»):

- **Установлено:** в этом минимальном окружении захват `&[u8; 2]` проверяется и падает, только когда замыкание проходит через `core::array::from_fn`. Захват ссылки, вызов через `&mut F` и цель delayed UB в том же harness (`MaybeUninit::<u8>::write`) без `from_fn` не дают даже постановки проверки.
- **Не установлено:** какой элемент пути `from_fn` нужен. Кандидаты: перенос замыкания в `NeverShortCircuit::wrap_mut_1` (вложенное замыкание, которое держит `&mut F`); вызов через `<&mut F as FnMut>` внутри `try_from_fn_erased`; то, что целью delayed UB служит буфер `[MaybeUninit<u8>; 2]`, куда пишется результат замыкания, а не посторонний `slot`. CLOSURE-CALL отличается от CLOSURE сразу по всем трём. Нельзя исключить и того, что delayed UB в CLOSURE-CALL не активировался вовсе (см. выше).
- Механизм потери состояния (окружение попало в набор целей, а запись окружения не отмечена как инициализирующая) — гипотеза по исходнику `instrumentation_visitor.rs` (`needs_get` против `needs_set`). Трассой не подтверждена.

Особых исходов нет: NOCAP не упал, отказа на типе элемента `u8` нет, живых guards нет, cutoff нет, все anchors достижимы (covers SATISFIED).

## Где это в Kani

- **PR kani#5196** — open, голова по-прежнему `1c6e63b1f7` (`gh pr view`, только чтение, 2026-12-03).
- **ARGBUF** требует `StoreArgument` на `Return` и `LoadReturnValue`. Обе операции добавлены в kani#5196 (`has_union_bytes`). В `uninit_visitor.rs` на `main` `02261a064d` (2026-11-30, `gh api`, только чтение) нет ни `LoadReturnValue`, ни `StoreArgument` на `Return`. `load_argument` на `main` проверяет размер голым `assert!(buffer.layout_size == LAYOUT_SIZE)`, текста «another size» там нет. На `main` этот пример не запускался. Что там отказа ARGBUF нет — вывод по исходнику.
- **CLOSURE**: на `main` не запускался. По переписи на пине U `87c87010ed` эти же harness SmallSort были UNSUPPORTED («Cannot determine layout for pointers to `{closure@…/ops/try_trait.rs:415}`», то есть `wrap_mut_1`). Голова kani#5196 добавила раскладку замыканий и открыла этот путь.

## Дубликаты в трекере

Искал в `model-checking/kani` (только чтение, `gh search issues`/`gh issue view`/`gh api`): `"argument buffer"`, `load_argument`, `StoreArgument`, `LoadReturnValue`, `select_unpredictable uninit`, `uninit-checks closure`, `from_fn uninit`, `delayed UB closure`, `uninit-checks false positive`, `captured reference uninitialized`, `array from_fn kani uninit`, а также PR по `uninit argument buffer`. Дубликатов нет. Родственное:

| Где | Что | Отношение |
| --- | --- | --- |
| kani#5196, ревью-ветка `uninit_visitor.rs:115` (rajath-mk 2026-11-24, ответ feliperodri 2026-11-25) | Тот же текст «the argument buffer holds an argument of another size» для замыкания с union в кортежных аргументах `Fn::call(&c, (u, x))`. Исправлено в `cfcd2eb1d` | Тот же assertion, другой путь. `cfcd2eb1d` — родитель `1c6e63b1f7`, то есть исправление уже входит в проверенную голову. В ARGBUF нет замыканий, запись идёт от `Return` интринсика. Не дубликат. Ссылку на эту ветку стоит дать в сообщении |
| kani#5196, комментарий 2026-11-26 (наш) | ITER и SELECT | Наши же группы. ARGBUF и CLOSURE там не упомянуты |
| kani#5199 (open) | Память `load_argument` в contract-harness с union | Та же модель, другой симптом (10–25 GB) |
| kani#4852, kani#3881 (open) | Паники компилятора в delayed UB | Тот же анализ, другой симптом |

## Минимальные примеры для сообщения

Оба примера — дословно фикстуры прогона, с SHA-256 из `index.json`. Маркеры `// @…` — служебные комментарии для anchors, на проверку не влияют. `extern crate core;` нужен потому, что standalone Kani компилирует файл как edition 2015.

**Версия:** Kani `0.68.0`, собранный из `feliperodri/kani` `1c6e63b1f786612b7302df6c94abe5248906de12` (голова PR kani#5196), toolchain `nightly-2026-11-23` (`rustc 1.102.0-nightly (137d1d494 2026-11-22)`), CBMC 6.11.0, CaDiCaL, Ubuntu 24.04 x86_64.

**Точная команда прогона** (`{fixture}` — файл, `{export}` — путь JSON):

```
kani {fixture} -Z unstable-options -Z export-json --export-json {export} --harness <harness> --exact --jobs=1 --output-format=regular --verbose --keep-temps --default-unwind 16 --harness-timeout 60s -Z uninit-checks --cbmc-args --object-bits 12
```

OFF — та же команда без `-Z uninit-checks`. Короткая форма для сообщения — `kani <file> --harness <harness> --exact --default-unwind 16 -Z uninit-checks --cbmc-args --object-bits 12` — это аргументы из сообщения 26.11. В ней убраны только флаги вывода и таймаута. Дословно в этой форме она не запускалась.

### ARGBUF — `argbuf.rs` (SHA-256 `a4b65bf44316066427f2c1d0a417d2231afa961c68c5182ca25abcbe7a95fb34`)

```rust
// Copyright Kani Contributors
// SPDX-License-Identifier: Apache-2.0 OR MIT

extern crate core;

const LEFT: u64 = 17;
const RIGHT: u64 = 43;

// The fallback body of the `select_unpredictable` intrinsic stores its union-typed return value
// in the argument buffer, and no caller loads it. The next call that loads a union-typed return
// value (`into_iter` of the array) may then find that stale entry of another size.
// The loop is `for offset in [0usize, 1]` written out as it desugars.
#[kani::proof]
fn select_then_iter_by_value() {
    let (left, right) = (LEFT, RIGHT);
    let (left_ptr, right_ptr) = (&left as *const u64, &right as *const u64);
    let condition: bool = kani::any();
    let picked = core::hint::select_unpredictable(condition, left_ptr, right_ptr); // @argbuf_select
    let mut sum = 0usize;
    let mut iter = IntoIterator::into_iter([0usize, 1]); // @argbuf_into_iter
    while let Some(offset) = iter.next() {
        sum += offset;
    }
    assert!(sum == 1); // @argbuf_assert_sum
    assert!(unsafe { *picked } == if condition { LEFT } else { RIGHT }); // @argbuf_assert_value
    kani::cover!(condition, "select then iter true arm"); // @argbuf_cover_true
    kani::cover!(!condition, "select then iter false arm"); // @argbuf_cover_false
}

// Control 1: the loop alone.
#[kani::proof]
fn iter_by_value_alone() {
    let mut sum = 0usize;
    let mut iter = IntoIterator::into_iter([0usize, 1]); // @alone_into_iter
    while let Some(offset) = iter.next() {
        sum += offset;
    }
    assert!(sum == 1); // @alone_assert_sum
    kani::cover!(sum == 1, "iter alone completed"); // @alone_cover
}

// Control 2: an `if` instead of `select_unpredictable`, then the same loop.
#[kani::proof]
fn if_then_iter_by_value() {
    let (left, right) = (LEFT, RIGHT);
    let (left_ptr, right_ptr) = (&left as *const u64, &right as *const u64);
    let condition: bool = kani::any();
    let picked = if condition { left_ptr } else { right_ptr }; // @if_select
    let mut sum = 0usize;
    let mut iter = IntoIterator::into_iter([0usize, 1]); // @if_into_iter
    while let Some(offset) = iter.next() {
        sum += offset;
    }
    assert!(sum == 1); // @if_assert_sum
    assert!(unsafe { *picked } == if condition { LEFT } else { RIGHT }); // @if_assert_value
    kani::cover!(condition, "if then iter true arm"); // @if_cover_true
    kani::cover!(!condition, "if then iter false arm"); // @if_cover_false
}
```

**Ожидается** для всех трёх harness с `-Z uninit-checks`: `VERIFICATION:- SUCCESSFUL`. Все значения инициализированы, UB нет. Без флага все три — SUCCESSFUL.

**Фактически** с флагом:
- `select_then_iter_by_value`: `4 of 403 failed (11 unreachable)`, `2 of 2 cover properties satisfied`, `VERIFICATION:- FAILED`. Новый отказ — `kani::mem_init::load_argument::<32, std::array::iter::iter_inner::PolymorphicIter<[std::mem::MaybeUninit<usize>; 2]>>.assertion.1`, «the argument buffer holds an argument of another size», `library/kani/src/lib.rs:65:1`. Остальные три отказа — уже сообщённые ITER (`ptr::read::<usize>` ×2) и SELECT (`transmute_neo`).
- `if_then_iter_by_value`: `2 of 380 failed` — только ITER. То же свойство `load_argument::<32, PolymorphicIter<…>>.assertion.1` — SUCCESS.
- `iter_by_value_alone`: `2 of 366 failed` — только ITER. `load_argument::<32, PolymorphicIter<…>>.assertion.1` — SUCCESS.

### CLOSURE — `closure.rs` (SHA-256 `716d131e94e3d1d9b24321a593806dfcece80601acf03c8d94d581b525f13638`)

```rust
// Copyright Kani Contributors
// SPDX-License-Identifier: Apache-2.0 OR MIT

extern crate core;

use core::mem::MaybeUninit;

// The closure captures `&input`. Its body reads the captured reference, then an element.
#[kani::proof]
fn from_fn_captured_ref() {
    let input: [u8; 2] = kani::any();
    let output: [u8; 2] = core::array::from_fn(|i| input[i]); // @capture_from_fn
    assert!(output == input); // @capture_assert
    kani::cover!(output == input, "captured ref from_fn returned"); // @capture_cover
}

// Control 1: the same from_fn path with a closure that captures nothing.
#[kani::proof]
fn from_fn_no_capture() {
    let output: [u8; 2] = core::array::from_fn(|i| i as u8); // @nocapture_from_fn
    assert!(output == [0, 1]); // @nocapture_assert
    kani::cover!(output == [0, 1], "no capture from_fn returned"); // @nocapture_cover
}

// Control 2: the same capture, moved by value into a generic function and called through
// `&mut F`, without from_fn. `MaybeUninit::<u8>::write` reaches the same pointer cast as the
// buffer in from_fn (`as_mut_ptr`), so the delayed UB pass has a target here too.
#[kani::proof]
fn captured_ref_by_value_call() {
    fn call_twice<F: FnMut(usize) -> u8>(mut f: F) -> [u8; 2] {
        let g = &mut f;
        [g(0), g(1)] // @call_closure
    }
    let input: [u8; 2] = kani::any();
    let mut slot = MaybeUninit::<u8>::uninit();
    let _written: &mut u8 = slot.write(0); // @call_target
    let output = call_twice(|i| input[i]); // @call_pass
    assert!(output == input); // @call_assert
    kani::cover!(output == input, "captured ref call returned"); // @call_cover
}
```

**Ожидается** для всех трёх с `-Z uninit-checks`: `VERIFICATION:- SUCCESSFUL`.

**Фактически** с флагом:
- `from_fn_captured_ref`: `1 of 284 failed (13 unreachable)`, `1 of 1 cover properties satisfied`, `VERIFICATION:- FAILED`. Отказ — `from_fn_captured_ref::{closure#0}.safety_check.1`, «Undefined Behavior: Reading from an uninitialized pointer of type `&[u8; 2]`», `closure.rs:12:52`. `assert!(output == input)` — SUCCESS.
- `from_fn_no_capture`: `0 of 263 failed`, SUCCESSFUL.
- `captured_ref_by_value_call`: `0 of 69 failed`, SUCCESSFUL. В теле замыкания проверки инициализации не ставятся.

Комментарий у `captured_ref_by_value_call` в фикстуре утверждает, что у delayed UB «есть цель и здесь». Это вывод по исходнику, из вывода Kani он не виден (см. [Контроли](#контроли)). Если пример пойдёт в сообщение, этот контроль лучше подать без такого утверждения или не включать.

## Границы

- Диагностика, `proof_credit=NONE`. Cargo, rustc, Kani и CBMC локально не запускались. Сообщений в трекерах нет. Чтение GitHub — только `gh search`/`gh issue view`/`gh pr view`/`gh api` GET.
- Привязка ручная (`typed_binding=MANUAL`): по goto-инструкциям `binding.json` и именам функций. Трасс нет. Шаги причинности в ARGBUF и CLOSURE — по исходнику `1c6e63b1f7`, кроме дифференциальных фактов, перечисленных выше.
- Nightly отличается от переписи (`nightly-2026-11-23` против `-11-21` в U2): номера строк std и крейт модели другие, тексты и типы свойств совпали.
- Ledger и исторические файлы не менялись. Строку результата run `46984392312` координатор уже записал (`d52ee83ecc`).
