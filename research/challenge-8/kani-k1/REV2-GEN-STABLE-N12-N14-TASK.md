# REV2 · пакет 5: stable `u64` N12 и N14

**Задание для pane 11 (Claude Code), новая стадия.** Координатор 2026-11-29 по форме [пакета 4](REV2-GEN-STABLE-N9-N15-TASK.md). Одна Ubuntu job, два singleton на штатном pipe: литеральные контроли фактического маршрута stable `u64` на чётных длинах N12 и N14. Wide N12 и N14 уже утверждены и в пакет не входят. База — финальные пины пакета 4 после его ревью: Std `18021b1cfcd6462f409f72cd21474565bdda3057` / tree `7b77180ebd25609ba0d2c95e3174c8a43d4de982`, Control `0dd22c688389a713685003562b3c445957944767` / tree `2fb76257982f0bc1b5b8d55e500d67196bea5831`. Если ревью пакета 4 потребует правок, координатор сообщит новые пины до старта. Item 2, `proof_credit=NONE`, `go=NOT_GRANTED`. [План](REV2-GEN-STABLE-FULL-LENGTHS-PLAN.md) · [Перенос N2–N15](REV2-GEN-STABLE-N2-N15-OFFLINE-TRANSFER.md) · [Условия ревью переноса](REV2-GEN-STABLE-N2-N15-OFFLINE-TRANSFER-REVIEW.md) · [Handoff пакета 4](REV2-GEN-STABLE-N9-N15-HANDOFF.md) · [Допуск N6–N10](REV2-GEN-STABLE-N6-N10-ADMISSION.md)

Нативная опора S4 FULL `u64` уже измерена: run `46246808035/1`, `VERIFIED/MATCHED`.

## Слоты

Суффикс selector — `gen_n{N}_stable_u64_witness_literal_corrupt`. Ожидание — `FAILED/MATCHED`, exit 1, единственный отказ `GEN_N{N}_STABLE_U64_MULTIPLICITY`.

| N | Половины | Слот | Входные ключи L / R | Маска до → после `S[3] ^= 1` | Latest start |
| --- | --- | --- | --- | --- | --- |
| 12 | 6+6 | `GEN-N12-STABLE-U64-WITNESS-CORRUPT` | `[1,0,1,0,1,1]` / `[1,0,1,0,1,1]` | `0xff0→0xff8` | 71:00 |
| 14 | 7+7 | `GEN-N14-STABLE-U64-WITNESS-CORRUPT` | `[1,0,1,0,1,1,1]` / `[1,0,1,0,1,1,1]` | `0x3ff0→0x3ff8` | 74:25 |

Маска — бит i при `S[i]=1` в выходе. Левая половина — `v[1..m+1]`, правая — `v[m+1..N+1]`. Порча `S[3] ^= 1` меняет последний ноль, сохраняя порядок и frame. Координатор пересчитал маски; пересчитай их независимо в handoff (модель S4, insert_tail и merge без рендера Control).

## Контроли

Вызов как в пакетах 2–4: `S=v[1..N+1]` в V(N+2), две различимые канарейки, actual `<u64 as StableSmallSortTypeImpl>::small_sort` с внешней D48 и `u64_less`. Литеральные входы, без `any`/`assume`. Предпроверки до порчи фиксируют точный выход, порядок, кратности и frame; после порчи успешны все посты, кроме единственного назначенного.

## Привязка

Гейт source bindings по форме пакета 4: S4 `:310`/`:311` с копиями `:832–835`, fill `:329:17` (`max(m,r) > 4`, на обеих половинах), merge `:885:9`/`:918:9`; центр `:1034` запрещён (длины чётные), seed `:315/:316` запрещён. Компаратор — тот же fn item `u64_less`, что в опорах. Синтетические отклонения: отсутствующая S4-копия, seed вместо S4, неверная чётность (лишний центр), неверный fill, подмена компаратора, лишний второй отказ. Unwind-свойства необязательны; при наличии — `SUCCESS`.

В handoff по §2 привяжи к длинам: S4 FULL `u64` пакета 3 с переносом на базы 0/m, fill через rel15 (вставки rel4–rel6), Up/Down N32. Инициализация scratch при uninit OFF и ранговая композиция — внешние шаги. Собственные контроли — «ещё не измерены».

## Профиль и сдача

- Stock Kani `9834c96ce9`, CBMC 6.11.0/CaDiCaL 3.0.0, OB12, unwind36, `--exact --jobs=1 --no-assert-contracts`, прежние `-Z`, uninit/validity OFF, `STOCK_PIPE`. **120 с VT / 180 с cold / 4 GiB группы**, резерв 2 GiB. Prepare 70 мин, окна по 205 с. Job и план выведи по той же формуле, что у пакетов 3–4, для двух окон, и приведи в handoff; job не больше 120 мин. Сохрани compile preflight, дедлайны receipts, reap, аттестацию и caps публикации 4/96 MiB. Self-test — две группы из пакетов 3–4, без изменений workflow сверх имён. Лимиты не поднимать.
- Размеры blob в handoff — в байтах. Если локальная сумма шага pins превысит 600 с при сравнимой нагрузке, облегчи тесты отдельным коммитом и покажи замер. По ревью пакета 4 (nit 1) локальный запас уже тонкий (экстраполяция ревьюера 610–620 с); первый кандидат — `test_pins_cli_rejects_changed_tree_with_matching_trailer_and_missing_pin`. Сравнимость замеров — парой база/кандидат подряд.
- Отдельные Std/Control worktrees. Append-only модуль `n12_n14` под `kani_smallsort_rev2_gen_stable_n12_n14`, check-cfg и точная дельта discovery на два корня. Bundle от `dab03cf510`, request, roster, bindings, независимый tree gate `CH8_REV2_GEN_STABLE_N12_N14_TRIGGER_TREE`, прежние guards fork/ref/push/attempt/payload, review-trigger с sole parent `467af9cb8dba0e3be78a8d7d07672a1943c4806b`. rustfmt `nightly-2026-11-19`, TOML/YAML, `bash -n`, `git diff --check`, shallow bundle, detached trigger.
- Сдай `REV2-GEN-STABLE-N12-N14-HANDOFF.md` с `READY_FOR_REVIEW`, `go=NOT_GRANTED`, `proof_credit=NONE`, полными commit/tree/parent и SHA-256 request/roster/bindings/bundle, exact argv, clocks и сверкой ролей. Без Cargo, rustc, Kani, CBMC, CI, push и Actions variables. Стоп после handoff, затем независимое ревью и отдельный GO.

Все коммиты с `[skip ci]`. Для `commit` и `commit-tree` используй `git -c user.name=Tiramisu-Cake -c user.email=igkharin@gmail.com`. В любом сообщении коммита запрещён знак решётки непосредственно перед цифрой.
