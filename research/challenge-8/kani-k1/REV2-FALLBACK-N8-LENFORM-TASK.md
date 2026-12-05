# REV2 fallback · форма длины `modifies` на шаге N7→N8

**Задание для pane 11 (Claude Code), новая стадия.** Координатор, 2026-12-05. Диагностика, `proof_credit=NONE`, ledger Item 2. Согласовано с планером.

## Зачем

Run `47534722252` (rel7): A `VERIFIED`, B `VERIFIED`, C `FAILED` как ожидалось. Разбор — раздел «Разбор 47534722252» в [handoff rel7](REV2-FALLBACK-N8-REL7-HANDOFF.md) (g0 `e39f98c40e`). Два вывода:

1. У B и C `projection_state=UNKNOWN` из-за ожиданий раннера: замороженный список Replace `["insert_tail"]` сравнивается точным равенством с полным путём из экспорта.
2. При Replace длина области `modifies` (`insert_tail_contract_len`) не сворачивается в константу: `fill_with.unwind.0` доходит до границы 36. Это главный множитель стоимости целого fallback N8 и N16.

## Один пакет, один job

1. **Control: сравнение Replace.** Сверять **полный** путь подстановки (`core::slice::sort::shared::smallsort::insert_tail`), заморозив его в roster, и проверять длину списка. Тесты: положительный на фикстуре с полным путём экспорта; отрицательный с одноимённой функцией `insert_tail` из другого модуля — должен отклоняться.
2. **Повтор B и C на текущей форме длины** (тот же Std overlay `1bf4ab1e43`, те же корни). Цель — `projection_state=COMPLETE`, чтобы засчитать их по правилу ledger. Ожидания — как в rel7.
3. **Новая форма длины под экспериментальным cfg.** Отдельный opt-in cfg (предложи имя), который подменяет только способ вычисления длины области `modifies` для `insert_tail` на форму, которую symex может свернуть при `tail = begin + k` внутри одной allocation. Опубликованный контракт и тела функций при выключенном новом cfg — байт в байт прежние; валидатор overlay должен это проверять. Под новым cfg — те же B и C (`N8-REL7-REPLACE-LENFORM`, `N8-REL7-REPLACE-LENFORM-CORRUPT-LOW-BIT`).
   - Подтвердить, что область записи та же: ровно 8 слов `begin..=tail` при `r = 7` (якорь или утверждение в корне, не только рассуждение).
   - Критерии: нет `fill_with`-unwind-свойства в коде заполнения (по правилу ledger — только при завершённом слоте); шаги symex намного меньше 111 тыс. у B; вердикты как у B и C. Unwind прежний, 36.
   - Вывод относится только к шагу rel7; на целый fallback не обобщать без замера.

Слот A не повторять. Если для новой формы нужен свой cfg-on discovery, это допустимо в том же job.

## Границы

- Профиль прежний: Kani `87c87010ed`, `--exact --jobs=1 --no-assert-contracts`, OB12, unwind36, CaDiCaL, uninit/validity OFF, 120 с VT, 180 с cold wall, 4 GiB группы.
- Std: изменения только под cfg; при обоих cfg выключенных roster и код совпадают с базой `791b83df97`.
- До прогона в handoff — ожидания по каждому слоту.
- Локальные проверки как раньше (rustfmt `nightly-2026-11-19`, YAML, `bash -n`, `git diff --check`, self-test, в том числе от непривилегированного пользователя). Без cargo/rustc/Kani/CBMC локально, без push, CI и Actions variables.
- Коммиты — `git -c user.name=Tiramisu-Cake -c user.email=igkharin@gmail.com`, `[skip ci]` для research, без знака решётки перед цифрой.

## Сдача

`REV2-FALLBACK-N8-LENFORM-HANDOFF.md` (коммиты, деревья, argv, ожидания, имя Actions variable, оценка времени), `READY_FOR_REVIEW`, стоп.
