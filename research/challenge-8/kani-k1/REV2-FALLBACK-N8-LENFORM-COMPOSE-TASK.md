# REV2 fallback N8 под lenform · листы, gate, композиция

**Задание для pane 11 (Claude Code), новая стадия.** Координатор, 2026-12-05. Диагностика, `proof_credit=NONE`, ledger Item 2. Согласовано с планером. Цель к 16.12 — N8; N16 переносится.

## Зачем

Run `47541859728`: новая форма длины `modifies` (cfg `kani_smallsort_insert_tail_lenform`) свернула havoc на шаге rel7. Разбор и предложенный состав — раздел «Разбор 47541859728» в [handoff lenform](REV2-FALLBACK-N8-LENFORM-HANDOFF.md) (g0 `1cb6b28055`), пункт 4. Ревью требует Check `insert_tail` под lenform до любой композиции, использующей эту форму.

## Один job на overlay lenform

Std — новым коммитом поверх `7268a1a0ed`, только дописывание корней под теми же cfg; тела, контракты и cfg-off код не менять.

1. **Семь листов `N8-LEAF-R{r}-CHECK-LENFORM`**, порядок `r = 7, 1, 2, …, 6`. `proof_for_contract(insert_tail)` под lenform, корень через фактический `insertion_sort_shift_left` с одной итерацией и `tail = begin + r`, упорядоченный префикс через `any_where`, frame, covers. Ожидание `VERIFIED/MATCHED`, все `assigns` `SUCCESS`.
2. **Gate в раннере.** Дальнейшие слоты стартуют, только если все семь листов `VERIFIED` с `projection_state=COMPLETE`. Иначе — `NOT_STARTED` с явной причиной. Gate также сверяет, что семь листов покрывают все вызовы `r = 1…7` **тем же** контрактом lenform (тот же целевой путь, те же клаузы, тот же cfg-набор, что у Replace в композиции), а не просто семь зелёных строк.
3. **После gate первым — `N8-FALLBACK-ORIGINAL-LENFORM`**: plain Proof, фактический `small_sort_fallback` на полном произвольном N8 с `stub_verified(insert_tail)`, пост fallback (порядок по ключу, кратность probe, frame) утверждается в корне. Ожидание `VERIFIED`.
4. **`N8-FALLBACK-CHECK-LENFORM`**: существующий `n8_fallback_check` (`proof_for_contract(small_sort_fallback)` + `stub_verified(insert_tail)`) под обоими cfg. Ожидание `VERIFIED`; засчитывается только `COMPLETE` в пределах 4 GiB и 120 с VT. Это первый замер, исход неизвестен.
5. **`N8-FALLBACK-LENFORM-CORRUPT-LOW-BIT`**: тощий контроль в стиле rel7 C (литеральный вход, ≤10 утверждений, Original + 7 Replace), ожидание `FAILED` на одной метке. Прежний 15-утвердительный контроль не повторять.

## Границы

- Профиль прежний: Kani `87c87010ed`, `--exact --jobs=1 --no-assert-contracts`, OB12, unwind36, CaDiCaL, uninit/validity OFF, 120 с VT, 180 с cold wall, 4 GiB группы. Расписание job — по твоей оценке в разборе, в пределах 120 мин cap.
- Правила чтения ledger прежние: `projection_state=COMPLETE`; `havoc_unwind` ABSENT только у завершённого слота.
- До прогона в handoff — ожидания по каждому слоту (вердикт, порядок шагов и памяти) и что будет означать каждый исход для 16.12.
- Локальные проверки как раньше, в том числе self-test от непривилегированного пользователя и тесты gate (зелёные листы с другим контрактом/cfg — отказ; шесть из семи — отказ). Без cargo/rustc/Kani/CBMC локально, без push, CI и Actions variables.
- Коммиты — `git -c user.name=Tiramisu-Cake -c user.email=igkharin@gmail.com`, `[skip ci]` для research, без знака решётки перед цифрой.

## Сдача

`REV2-FALLBACK-N8-LENFORM-COMPOSE-HANDOFF.md` (коммиты, деревья, argv, ожидания, имя Actions variable, расписание), `READY_FOR_REVIEW`, стоп.
