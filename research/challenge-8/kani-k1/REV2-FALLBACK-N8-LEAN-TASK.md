# REV2 fallback N8 под lenform · тощие корни композиции

**Задание для pane 11 (Claude Code), новая стадия.** Координатор, 2026-12-05. Диагностика, `proof_credit=NONE`, ledger Item 2. Цель к 16.12 — нативный `VERIFIED` для N8 в Original-форме поверх проверенных в той же job листов.

## Зачем

Run `47549465227`: семь листов `insert_tail` под lenform `VERIFIED`, gate `OPEN`. Original и контроль: CBMC завершился, но драйвер `kani` превысил 4 GiB при разборе JSON-трасс; Check целого fallback упёрся в память самого CBMC до SSA. Разбор — раздел «Разбор 47549465227» в [handoff compose](REV2-FALLBACK-N8-LENFORM-COMPOSE-HANDOFF.md) (g0 `507386e2f7`), пункт 4 — рекомендация, которую принимаем.

## Состав (один Ubuntu-job, argv профиля без изменений)

- **Std:** новый коммит поверх `1c20bfe6b0`, только дописывание двух корней под lenform cfg; тела, контракты, прежние корни и cfg-off код не трогать.
  - `n8_fallback_original_lenform_lean`: вход, активация и region-утверждение как сейчас; covers входных классов — **до** вызова; после вызова — один `kani::assert` комбинированного поста (порядок по ключу, кратность probe, канарейки, неизменность probe и начала) и один cover возврата; пост читает через указатели с константными индексами, без срезов, индексации и циклов.
  - `n8_fallback_lean_corrupt_low_bit`: литерал и probe прежние; один комбинированный assert «до порчи», поиск слова без цикла, порча, один assert сохранения ключа/порядка/канареек, итоговый assert кратности; отказать обязан только итоговый.
- **Control:** семь листов как в compose (gate в той же job, контракт и identity прежние), затем два lean-слота. Check целого fallback не включать. Якоря lean-корней — по комбинированным меткам; приёмка в остальном прежняя.
- Правило ledger прежнее (`projection_state=COMPLETE`, `contract_matches=true`). В receipt важно иметь пик памяти драйвера после выхода CBMC.

## Ожидания и исходы

До прогона записать ожидания по каждому слоту (по разбору: Original-lean `VERIFIED`, ≈235–240 тыс. шагов, CBMC ≈1 GiB, драйвер ≤0,5 GB; контроль `FAILED/MATCHED` на итоговой метке). Если драйвер снова выше лимита — гипотеза о длинных трассах неверна; тогда следующий вариант — `--no-assertion-reach-checks` с covers на значимых точках, это смена профиля и отдельное решение координатора. Не готовить его в этом пакете.

## Границы

- Профиль прежний: Kani `87c87010ed`, `--exact --jobs=1 --no-assert-contracts`, OB12, unwind36, CaDiCaL, uninit/validity OFF, 120 с VT, 180 с cold wall, 4 GiB группы.
- Локальные проверки как раньше, в том числе self-test от непривилегированного пользователя. Без cargo/rustc/Kani/CBMC локально, без push, CI и Actions variables.
- Коммиты — `git -c user.name=Tiramisu-Cake -c user.email=igkharin@gmail.com`, `[skip ci]` для research, без знака решётки перед цифрой.

## Сдача

`REV2-FALLBACK-N8-LEAN-HANDOFF.md` (коммиты, деревья, argv, ожидания, имя Actions variable, расписание), `READY_FOR_REVIEW`, стоп.
