# REV2 · пакет 4: N9, N11, N13, N15 обоих типов

**Задание для pane 11 (Claude Code), новая стадия.** Таблица слотов — планер `07cb799241`, остальное — координатор 2026-11-29 по форме [пакета 3](REV2-GEN-STABLE-N6-N8-S4-TASK.md). Одна Ubuntu job, восемь singleton на штатном pipe: литеральные контроли фактического маршрута stable `u64` и general Wide на нечётных длинах N9–N15. База — финальные пины пакета 3: Std `74be1fecb89b83ec0cfe8edc85cde24fa43457e3` / tree `4bda3ae204e00780a3a9a6bea025db12040352dd`, Control `c15831a429f5f637d36a428889fbde2169e5725c` / tree `c0b3aa7486d8096ed604bfede8546617379ba393`. Item 2, `proof_credit=NONE`, `go=NOT_GRANTED`. [План](REV2-GEN-STABLE-FULL-LENGTHS-PLAN.md) · [Перенос N2–N15](REV2-GEN-STABLE-N2-N15-OFFLINE-TRANSFER.md) · [Условия ревью переноса](REV2-GEN-STABLE-N2-N15-OFFLINE-TRANSFER-REVIEW.md) · [Handoff пакета 3](REV2-GEN-STABLE-N6-N8-S4-HANDOFF.md) · [Ревью пакета 3](REV2-GEN-STABLE-N6-N8-S4-REVIEW.md)

Пакет 3 (run `46246808035`) на момент выдачи идёт. Его результат в пакет 4 не входит; S4 FULL `u64` — опора строк допуска stable N8–N15, а не условие подготовки. Если по run пакета 3 придут замечания, координатор сообщит отдельно.

## Слоты

Суффиксы selector — `gen_n{N}_stable_u64_witness_literal_corrupt` и `gen_n{N}_wide_witness_literal_corrupt`. Ожидание каждого — `FAILED/MATCHED`, exit 1, единственный отказ `GEN_N{N}_STABLE_U64_MULTIPLICITY` или `GEN_N{N}_WIDE_STABLE_EQUAL_KEYS`. Порядок слотов и latest start — по таблице.

| N | Половины | Слоты `u64` / Wide | Входные ключи L / R для обоих типов | `u64` маска до → после `S[3] ^= 1` | Wide метки до → после обмена `S[1]` и `S[2]` | Latest start `u64` / Wide |
| --- | --- | --- | --- | --- | --- | --- |
| 9 | 4+5 | `GEN-N9-STABLE-U64-WITNESS-CORRUPT` / `GEN-N9-WIDE-WITNESS-CORRUPT` | `[1,0,1,0]` / `[1,0,1,0,1]` | `0x1f0→0x1f8` | `[1,3,5,7,0,2,4,6,8]→[1,5,3,7,0,2,4,6,8]` | 71:00 / 74:25 |
| 11 | 5+6 | `GEN-N11-STABLE-U64-WITNESS-CORRUPT` / `GEN-N11-WIDE-WITNESS-CORRUPT` | `[1,0,1,0,1]` / `[1,0,1,0,1,1]` | `0x7f0→0x7f8` | `[1,3,6,8,0,2,4,5,7,9,10]→[1,6,3,8,0,2,4,5,7,9,10]` | 77:50 / 81:15 |
| 13 | 6+7 | `GEN-N13-STABLE-U64-WITNESS-CORRUPT` / `GEN-N13-WIDE-WITNESS-CORRUPT` | `[1,0,1,0,1,1]` / `[1,0,1,0,1,1,1]` | `0x1ff0→0x1ff8` | `[1,3,7,9,0,2,4,5,6,8,10,11,12]→[1,7,3,9,0,2,4,5,6,8,10,11,12]` | 84:40 / 88:05 |
| 15 | 7+8 | `GEN-N15-STABLE-U64-WITNESS-CORRUPT` / `GEN-N15-WIDE-WITNESS-CORRUPT` | `[1,0,1,0,1,1,1]` / `[1,0,1,0,1,1,1,1]` | `0x7ff0→0x7ff8` | `[1,3,8,10,0,2,4,5,6,7,9,11,12,13,14]→[1,8,3,10,0,2,4,5,6,7,9,11,12,13,14]` | 91:30 / 94:55 |

Маска — бит i при `S[i]=1` в выходе. Входы литеральные: левая половина — `v[1..m+1]`, правая — `v[m+1..N+1]`; у Wide метка записи равна её исходной позиции в `S`, ключи по таблице. Порча `u64` `S[3] ^= 1` меняет последний ноль, сохраняя порядок и frame. Wide обменивает полные записи `S[1]` и `S[2]` с ключом 0 и метками 3 и m+1 из разных половин. Координатор пересчитал маски и метки всех четырёх длин; пересчитай их независимо в handoff (модель S4, insert_tail, merge и центра без рендера Control).

## Контроли

Вызовы как в пакетах 2 и 3: `S=v[1..N+1]` в V(N+2), две различимые канарейки, actual `<u64 as StableSmallSortTypeImpl>::small_sort` с внешней D48 и `u64_less` или `<Wide as UnstableSmallSortTypeImpl>::small_sort` с `wide_less`. Литеральные входы, без `any`/`assume`. Предпроверки до порчи фиксируют точный выход, порядок, кратности, frame и у Wide устойчивость и выбранную пару; после порчи успешны все посты, кроме единственного назначенного.

## Привязка

Гейт source bindings по pinned file, строке, колонке и токену (по форме гейта пакета 3 и условию 2 ревью переноса). У всех четырёх длин: S4 `:310`/`:311` (presorted 4), fill `:329:17` (`max(m,r) > 4`; у N9 только справа), merge `:885:9`/`:918:9`, центр `:1034:13` — все четыре длины нечётные. Seed `:315/:316` запрещён. Компаратор маршрута — тот же fn item, что в опорах. Синтетические отклонения: отсутствующая S4-копия, чужая ветка (seed вместо S4), неверная чётность, неверный fill, подмена компаратора, лишний второй отказ. Unwind-свойства необязательны; при наличии — `SUCCESS`.

В handoff по §2 привяжи к длинам: Wide S4 N16 и S4 FULL `u64` пакета 3 с переносом на базы 0/m, fill через rel15 (вставки rel4–rel7, у N15 справа до rel7), Up/Down N32 и центр N31. Инициализация scratch при uninit OFF, ранговая композиция и транскрипция центра — внешние шаги. Собственные контроли — «ещё не измерены».

## Профиль и сдача

- Stock Kani `9834c96ce9`, CBMC 6.11.0/CaDiCaL 3.0.0, OB12, unwind36, `--exact --jobs=1 --no-assert-contracts`, прежние `-Z`, uninit/validity OFF, `STOCK_PIPE`. **120 с VT / 180 с cold / 4 GiB группы**, резерв 2 GiB. Prepare 70 мин, job 120 мин, восемь окон по 205 с, план 118:20. Сохрани compile preflight, дедлайны receipts, reap, аттестацию и caps публикации 4/96 MiB. Self-test — разнесение на две группы из пакета 3, без изменений workflow сверх имён. Лимиты не поднимать.
- Nit ревью пакета 3: размеры blob в handoff указывай в байтах (`wc -c` / `git cat-file -s`), не в символах. Если по ходу локальная сумма шага pins превысит 600 с, облегчи `test_results` или `test_run` отдельным коммитом и покажи замер; это допустимая правка сверх имён.
- Отдельные Std/Control worktrees. Append-only модуль `n9_n15` под `kani_smallsort_rev2_gen_stable_n9_n15`, check-cfg и точная дельта discovery на восемь корней. Bundle от `dab03cf510`, request, roster, bindings, независимый tree gate `CH8_REV2_GEN_STABLE_N9_N15_TRIGGER_TREE`, прежние guards fork/ref/push/attempt/payload, review-trigger с sole parent `467af9cb8dba0e3be78a8d7d07672a1943c4806b`. rustfmt `nightly-2026-11-19`, TOML/YAML, `bash -n`, `git diff --check`, shallow bundle, detached trigger.
- Сдай `REV2-GEN-STABLE-N9-N15-HANDOFF.md` с `READY_FOR_REVIEW`, `go=NOT_GRANTED`, `proof_credit=NONE`, полными commit/tree/parent и SHA-256 request/roster/bindings/bundle, exact argv, clocks и сверкой ролей. Без Cargo, rustc, Kani, CBMC, CI, push и Actions variables. Стоп после handoff, затем независимое ревью и отдельный GO.

Все коммиты с `[skip ci]`. Для `commit` и `commit-tree` используй `git -c user.name=Tiramisu-Cake -c user.email=igkharin@gmail.com`. В любом сообщении коммита запрещён знак решётки непосредственно перед цифрой.
