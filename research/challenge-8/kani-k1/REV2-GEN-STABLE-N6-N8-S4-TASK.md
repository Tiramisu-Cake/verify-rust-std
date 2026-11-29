# REV2 · пакет 3: N6–N8 обоих типов, S4 FULL `u64`, stable N10

**Задание для pane 11 (Claude Code), новая стадия.** Черновик координатора 2026-11-29 (планер недоступен по этой теме). Одна Ubuntu job, восемь singleton на штатном pipe: один положительный нативный корень S4 FULL `u64` и семь литеральных контролей фактического маршрута. База — финальные пины пакета 2: Std `a8e7677d44e74c3e4d273c9050d45431ce227591`, Control `3c0a770eb7cf444ed0e9ee941363f1bae95fd5f9` / tree `d25d80f4678b6a66e6d20de904ffe51a1480572d`. Item 2, `proof_credit=NONE`, `go=NOT_GRANTED`. [План](REV2-GEN-STABLE-FULL-LENGTHS-PLAN.md) · [Перенос N2–N15](REV2-GEN-STABLE-N2-N15-OFFLINE-TRANSFER.md) · [Условия ревью переноса](REV2-GEN-STABLE-N2-N15-OFFLINE-TRANSFER-REVIEW.md) · [Форма пакета 2](REV2-GEN-STABLE-N2-N5-TASK.md)

## Слоты

| Слот, суффикс selector | Что | Ожидание / latest start |
| --- | --- | --- |
| `GEN-S4-U64-R48-FULL`, `gen_s4_u64_r48_full` | Положительный корень: actual `sort4_stable` с fn item `u64_less` | `VERIFIED/MATCHED` / 71:00 |
| `GEN-N8-STABLE-U64-WITNESS-CORRUPT`, `gen_n8_stable_u64_witness_literal_corrupt` | Контроль stable N8 (S4) | `FAILED/MATCHED`, `GEN_N8_STABLE_U64_MULTIPLICITY` / 74:25 |
| `GEN-N8-WIDE-WITNESS-CORRUPT`, `gen_n8_wide_witness_literal_corrupt` | Контроль Wide N8 (S4) | `FAILED/MATCHED`, `GEN_N8_WIDE_STABLE_EQUAL_KEYS` / 77:50 |
| `GEN-N10-STABLE-U64-WITNESS-CORRUPT`, `gen_n10_stable_u64_witness_literal_corrupt` | Контроль stable N10 (S4) | `FAILED/MATCHED`, `GEN_N10_STABLE_U64_MULTIPLICITY` / 81:15 |
| `GEN-N7-STABLE-U64-WITNESS-CORRUPT`, `gen_n7_stable_u64_witness_literal_corrupt` | Контроль stable N7 (seed) | `FAILED/MATCHED`, `GEN_N7_STABLE_U64_MULTIPLICITY` / 84:40 |
| `GEN-N7-WIDE-WITNESS-CORRUPT`, `gen_n7_wide_witness_literal_corrupt` | Контроль Wide N7 (seed) | `FAILED/MATCHED`, `GEN_N7_WIDE_STABLE_EQUAL_KEYS` / 88:05 |
| `GEN-N6-STABLE-U64-WITNESS-CORRUPT`, `gen_n6_stable_u64_witness_literal_corrupt` | Контроль stable N6 (seed) | `FAILED/MATCHED`, `GEN_N6_STABLE_U64_MULTIPLICITY` / 91:30 |
| `GEN-N6-WIDE-WITNESS-CORRUPT`, `gen_n6_wide_witness_literal_corrupt` | Контроль Wide N6 (seed) | `FAILED/MATCHED`, `GEN_N6_WIDE_STABLE_EQUAL_KEYS` / 94:55 |

Wide N10 в пакет не входит: его контроль `46089608921/1` перепривязывается к строке N10 по §2 в handoff (сверка blob `smallsort.rs`, cfg, selector, компаратора и профиля), как требует условие 3 ревью переноса.

## S4 FULL `u64`

Форма — как у `gen_n16_wide_s4_r48` и `check_right_sort8` в том же файле. V18 из произвольных `u64`, четыре входных слова `v[9..13]`, отдельная D48 с инициализированными произвольными значениями вне окна `[8,12)`, вызов `sort4_stable(s.add(8), d.add(8), &mut less)` с `less = u64_less` (тот же fn item, что в маршруте stable). Посты: упорядоченность `D[8..12)`; симметричный probe кратностей — для произвольного `probe: u64` число вхождений во входе равно числу вхождений в выходе; frame всей V и D вне `[8,12)`. Covers: инверсия во входе, равенство соседних входов, возврат. Без `assume`. Это нативная опора для stable N8–N15; до её `VERIFIED/MATCHED` строки stable N8–N15 не допускаются. Перенос на базы 0/m — офлайн-довод ревью переноса.

## Контроли

Вызовы как в пакете 2: `S=v[1..N+1]` в V(N+2), две различимые канарейки, actual `<u64 as StableSmallSortTypeImpl>::small_sort` с внешней D48 и `u64_less` или `<Wide as UnstableSmallSortTypeImpl>::small_sort` с `wide_less`. Литеральные входы, без `any`/`assume`. Предпроверки до порчи фиксируют точный выход, порядок, кратности, frame и у Wide устойчивость и выбранную пару; после порчи успешны все посты, кроме единственного назначенного.

| N | Половины, seed | `u64` маска до → после, порча | Wide метки до → после |
| --- | --- | --- | --- |
| 6 | 3+3, каждая `[0,1,1]` | `0x3c → 0x3e`, `S[1]=v[2]` | `[0,3,1,2,4,5] → [3,0,1,2,4,5]`, обмен `S[0]`/`S[1]` (метки 0 и m) |
| 7 | 3+4, `[0,1,1]` и `[0,1,1,1]` | `0x7c → 0x7e`, `S[1]=v[2]` | `[0,3,1,2,4,5,6] → [3,0,…]`, обмен `S[0]`/`S[1]` |
| 8 | 4+4, каждая `[1,0,1,0]` | `0xf0 → 0xf8`, `S[3]=v[4]` | `[1,3,5,7,0,2,4,6] → [1,5,3,7,…]`, обмен `S[1]`/`S[2]` (метки 3 и m+1) |
| 10 | 5+5, `[1,0,1,0,1]` | `0x3f0 → 0x3f8`, `S[3]=v[4]` | — (Wide N10 — перепривязка) |

Маска — бит i при `S[i]=1` в выходе. Порча `u64` XOR 1 меняет последний ноль, сохраняя порядок и frame; Wide обменивает полные записи с равным ключом из разных половин.

## Привязка

Гейт source bindings по pinned file, строке, колонке и токену (по форме гейта пакета 2 и условию 2 ревью переноса): N6/N7 — seed `:315:13`/`:316:13`, fill `:329:17`, merge `:885:9`/`:918:9`, центр `:1034:13` только у N7; N8/N10 — S4 `:310`/`:311` (точные колонки по pinned source), fill `:329:17` только у N10, merge, центра нет. Компаратор маршрута — тот же fn item, что в опорах. Синтетические отклонения: отсутствующая seed-копия или S4, чужая ветка (seed против S4), неверная чётность, подмена компаратора, лишний второй отказ. Для S4 FULL — отдельная строка без маршрута trait, с координатой вызова `sort4_stable` в harness. Unwind-свойства необязательны; при наличии — `SUCCESS`.

В handoff по §2 привяжи к длинам: seed (N6/N7), S4 FULL `u64` и Wide S4 N16 (N8/N10) с переносом на базы 0/m, fill через rel15, Up/Down N32 и центр N31 (N7). Инициализация scratch при uninit OFF, ранговая композиция и транскрипция центра — внешние шаги. Собственные контроли — «ещё не измерены».

## Профиль и сдача

- Stock Kani `9834c96ce9`, CBMC 6.11.0/CaDiCaL 3.0.0, OB12, unwind36, `--exact --jobs=1 --no-assert-contracts`, прежние `-Z`, uninit/validity OFF, `STOCK_PIPE`. **120 с VT / 180 с cold / 4 GiB группы**, резерв 2 GiB. Prepare 70 мин, job 120 мин, восемь окон по 205 с, план 118:20. Сохрани compile preflight, дедлайны receipts, reap, аттестацию и caps публикации 4/96 MiB. Self-test на четырёх шкалах, 150 с на запуск и 10 мин на pins.
- **Self-test до пакета.** По ревью пакета 2 (nit 2) локальный запас suite ≈ 6 с (144 из 150 с при load ~2). Первым коммитом Control разнеси suite внутри шага pins на две непересекающиеся группы на каждой из четырёх шкал (свежий процесс на группу, `timeout --kill-after=5s 150s` на каждый запуск, 10 мин на весь шаг) или облегчи тесты; покажи, что объединение групп равно discovery на каждой шкале, и приведи худший запуск и сумму шага. Лимиты не поднимать. Это единственная допустимая правка workflow сверх имён. Попутно nit 1 ревью пакета 2: `results.py:467` — `(row.get("covers") or [None])[0]`.
- Отдельные Std/Control worktrees. Append-only модуль `n6_n8_s4` под `kani_smallsort_rev2_gen_stable_n6_n8_s4`, check-cfg и точная дельта discovery на восемь корней. Bundle от `dab03cf510`, request, roster, bindings, независимый tree gate `CH8_REV2_GEN_STABLE_N6_N8_S4_TRIGGER_TREE`, прежние guards fork/ref/push/attempt/payload, review-trigger с sole parent `467af9cb8dba0e3be78a8d7d07672a1943c4806b`. Rust-видимость (`sort4_stable` уже импортирован в модуле), rustfmt `nightly-2026-11-19`, TOML/YAML, `bash -n`, `git diff --check`, shallow bundle, detached trigger.
- Сдай `REV2-GEN-STABLE-N6-N8-S4-HANDOFF.md` с `READY_FOR_REVIEW`, `go=NOT_GRANTED`, `proof_credit=NONE`, полными commit/tree/parent и SHA-256 request/roster/bindings/bundle, exact argv, clocks, перепривязкой Wide N10 и сверкой ролей. Без Cargo, rustc, Kani, CBMC, CI, push и Actions variables. Стоп после handoff, затем независимое ревью и отдельный GO.

Все коммиты с `[skip ci]`. Для `commit` и `commit-tree` используй `git -c user.name=Tiramisu-Cake -c user.email=igkharin@gmail.com`. В любом сообщении коммита запрещён знак решётки непосредственно перед цифрой.
