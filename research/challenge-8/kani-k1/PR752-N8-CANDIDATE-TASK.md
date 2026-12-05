# pr752 · кандидат N8: lenform в опубликованном контракте

**Задание для pane 11 (Claude Code), новая стадия.** Координатор, 2026-12-06. Ledger Item 2. Владелец 06.12 разрешил перенести lenform в `modifies` опубликованного `insert_tail` и готовить N8 для штатного набора pr752. План — [PLAN-16-12-AFTER-N8.md](PLAN-16-12-AFTER-N8.md) (g0 `128fd1cd26`), этапы 1–2. Путь переноса — раздел 4 разбора в [handoff lean](REV2-FALLBACK-N8-LEAN-HANDOFF.md#4-что-нужно-чтобы-результат-пошёл-в-pr752) (g0 `fd4b92db63`).

## Std: чистый кандидат поверх головы pr752

Новый worktree и ветка от `791b83df97`, не от цепочки overlay. В кандидат идёт только то, что нужно штатному набору:

1. **Перенос lenform.** Опубликованный `modifies` у `insert_tail` считает длину через `insert_tail_modifies_len` безусловно под `cfg(kani)`. `requires` остаются на `insert_tail_contract_len`, runtime-тело байт в байт прежнее. Cfg `kani_smallsort_insert_tail_lenform` убрать из кода и `Cargo.toml`. Рядом с функцией длины — короткий комментарий для upstream-ревью: почему при выполненных `requires` обе длины равны и почему функций две.
2. **N8 по умолчанию (вариант б).** Семь листов `insert_tail` и lean Original fallback N8 — штатные harness под `cfg(kani)`. Lean-контроль порчи — под существующим `kani_smallsort_controls`. Диагностические корни прошлых проб (rel7, прежний Original, `n8_fallback_check`, компоновки) в кандидат не переносить. Контракт `small_sort_fallback` переносить, только если он нужен lean-корню.
3. **Границы новых клауз.** Функциональные клаузы листа обязаны вырождаться в `true` вне точной u64-сессии N8. Это нужно показать в коде и тестом или якорем в прогоне, а не только рассуждением. Отдельно оценить их влияние на три прежних `proof_for_contract(insert_tail)`.
4. Ожидаемый roster штатного набора — 255 (247 + 7 листов + lean Original). Точное число — по discovery.

Коммиты Std идут в PR: обычное английское сообщение, без `[skip ci]`.

## Control: один целевой Ubuntu-job

На базе control lean `f48a3323d1`, новый worktree.

- **Телеметрия драйвера.** Исправить замер из раздела 1 разбора, чтобы пик драйвера после выхода CBMC не читался как `0`/`null`. Тест на случай «драйвер вышел раньше сэмпла».
- **Слоты на кандидате:**
  1. семь листов → gate, как в lean, но с identity контракта опубликованной формы;
  2. lean Original;
  3. lean-контроль (ожидается единственный отказ на итоговой метке);
  4. три прежних `proof_for_contract(insert_tail)`: `insert_tail_safety_u64_backing17_tail1_to7`, `…_tail8_to15`, `insert_tail_safety_u64_tail1_to4_backing5`;
  5. `rejects_insert_tail_equal_begin_u64` (должен падать на `begin < tail`).
- Для слотов 4–5 сравнить время и память с последним замером на `791b83df97`. Источник базы указать в handoff.
- Правило ledger прежнее: `projection_state=COMPLETE`, `contract_matches=true` для композиции.
- Новая Actions variable: `CH8_PR752_N8_CANDIDATE_TRIGGER_TREE`.

## Ожидания и перепривязка

- До прогона записать ожидания по каждому слоту (вердикт, шаги, память, VT).
- Отдельным списком — что ломает сдвиг строк `smallsort.rs`: якоря и номера строк в описании #752 и в таблице классов UB для #733, с новыми координатами. Внешние тексты и исторические строки ledger не править.
- Повтор трёх harness под uninit и validity для #733 — следующим пакетом, не здесь.
- Полную матрицу на обеих ОС (fork verify-rust-std, workflow `375854656`) после целевого job запускает координатор. Не готовь для неё отдельных изменений workflow.

## Границы

- Профиль прежний: Kani `87c87010ed`, `--exact --jobs=1 --no-assert-contracts`, OB12, unwind36, CaDiCaL, uninit/validity OFF, 120 с VT, 180 с cold wall, 4 GiB группы.
- Локальные проверки как раньше (rustfmt `nightly-2026-11-19`, YAML, `bash -n`, `git diff --check`, self-test, в том числе от непривилегированного пользователя). Без cargo/rustc/Kani/CBMC локально, без push, CI и Actions variables.
- Коммиты — `git -c user.name=Tiramisu-Cake -c user.email=igkharin@gmail.com`, `[skip ci]` для research и control, без знака решётки перед цифрой.

## Сдача

`PR752-N8-CANDIDATE-HANDOFF.md`: коммиты и деревья, дифф кандидата против `791b83df97`, argv, ожидания, список перепривязки, имя Actions variable, расписание job. Затем `READY_FOR_REVIEW`, стоп.
