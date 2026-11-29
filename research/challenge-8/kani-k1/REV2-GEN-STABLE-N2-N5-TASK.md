# REV2 · пакет 2 для stable u64 и general Wide на N2–N5

**Черновик для pane 11 (Claude Code).** Одна Ubuntu job, восемь singleton на штатном pipe. По одному литеральному контролю фактического маршрута на каждую длину и тип. База Std/Control — финальные пины пакета N0/N1, которые закрепит координатор. Item 2, `proof_credit=NONE`, `go=NOT_GRANTED`. [План](REV2-GEN-STABLE-FULL-LENGTHS-PLAN.md) · [Принятый перенос и условия](REV2-GEN-STABLE-N2-N15-OFFLINE-TRANSFER-REVIEW.md)

## Корни и привязка

Все вызовы на `S=v[1..N+1]` в V(N+2) с двумя различимыми внешними канарейками. Stable вызывает `<u64 as StableSmallSortTypeImpl>::small_sort` с внешней D48 и точным fn item `u64_less`. Wide вызывает `<Wide as UnstableSmallSortTypeImpl>::small_sort` с внутренней D48 и точным fn item `wide_less`. Переиспользуй тип и компараторы опор без обёрток. Plain Proof, пустые Check/Replace, литеральные входы без `any` и `assume`.

| N | Половины | `u64` маска до → после | Wide метки до → после обмена | Latest start `u64` / Wide |
| --- | --- | --- | --- | --- |
| 2 | 1+1 | `0x0→0x2` | `[0,1]→[1,0]` | 71:00 / 74:25 |
| 3 | 1+2 | `0x4→0x6` | `[0,1,2]→[1,0,2]` | 77:50 / 81:15 |
| 4 | 2+2 | `0xc→0xe` | `[0,2,1,3]→[2,0,1,3]` | 84:40 / 88:05 |
| 5 | 2+3 | `0x1c→0x1e` | `[0,2,1,3,4]→[2,0,1,3,4]` | 91:30 / 94:55 |

Обе половины начинают ключом 0, остальные ключи 1. Метки Wide — исходные позиции с различимым payload. После фактического возврата `u64` меняет последний ноль `S[1]=v[2]` через XOR 1. Wide обменивает полные `S[0]` и `S[1]` с равным ключом и метками 0 и `m=⌊N/2⌋`. Проверки до порчи фиксируют точный выход, порядок, кратности, рамки и для Wide устойчивость и выбранную пару. После порчи проверь изменённый ожидаемый выход, порядок и рамки, у Wide также сохранность кратностей. Используй скалярные сравнения. На каждом слоте единственный отказ `GEN_N{N}_STABLE_U64_MULTIPLICITY` или `GEN_N{N}_WIDE_STABLE_EQUAL_KEYS`, `FAILED/MATCHED`, exit 1. Covers компаратора и возврата, у Wide также cross-half tie.

Гейт source bindings сверяет pinned file, строку, колонку и токен копий `smallsort.rs:315:13` и `:316:13` в каждом корне. Fill `:329:17` привяжи на N3–N5, у N2 цикл пуст. Центр `:1034:13` только у N3/N5. Сверь merge `:885:9` и `:918:9`, exact trait-вызов и исходные координаты тех же fn items. Добавь синтетические отклонения для отсутствующей seed-копии, чужой ветки S4, неверной чётности и подмены компаратора. Regular/stock сверяются по ID и Location отказа, остальным обязательствам и covers. Шесть grouped typed-copy проверяют мономорфизацию. Исполнение call sites выводится из исходника и литеральной геометрии. Unwinding включён, все выведенные `unwind` должны быть `SUCCESS`, отсутствие таких свойств допустимо и записывается.

В handoff привяжи обе seed-копии, fill rel1/rel2, Up/Down N32 и центр N31 к своим длинам по §2 правила композиции. Инициализация scratch при uninit OFF, ранги и применение транскрипции центра остаются внешними шагами. На этих литералах fill возвращается на первом сравнении. Трассу со сдвигом покрывает перенос rel15. В пакет входят только восемь контролей. [Довод N2–N15](REV2-GEN-STABLE-N2-N15-OFFLINE-TRANSFER.md) · [Правило композиции](REV2-COMPOSITION-RULE.md)

## Профиль и сдача

- Stock Kani `9834c96ce9`, CBMC 6.11.0/CaDiCaL 3.0.0, OB12, unwind36, `--exact --jobs=1 --no-assert-contracts`, прежние `-Z`, uninit/validity OFF, `STOCK_PIPE`. **120 с VT / 180 с cold / 4 GiB группы**, резерв 2 GiB. Prepare 70 мин, job 120 мин, восемь окон по 205 с, план 118:20. Сохрани compile preflight, дедлайны receipts, reap, аттестацию и caps публикации. Self-test запускается на четырёх шкалах с прежними 150 с на запуск и 10 мин на pins. [Пакет N0/N1](REV2-GEN-STABLE-N0-N1-TASK.md)
- Отдельные Std/Control worktrees. Новый append-only модуль `n2_n5` под `kani_smallsort_rev2_gen_stable_n2_n5`, check-cfg и точная дельта discovery на восемь корней. Подготовь bundle, request, roster, bindings, независимый tree gate `CH8_REV2_GEN_STABLE_N2_N5_TRIGGER_TREE`. Сохрани fork/ref/push/attempt/payload и sole parent review-trigger `467af9cb8dba0e3be78a8d7d07672a1943c4806b`. Сверь видимость Rust, rustfmt, TOML/YAML, `bash -n`, `git diff --check`, bundle и detached trigger.
- Сдай `REV2-GEN-STABLE-N2-N5-HANDOFF.md` с `READY_FOR_REVIEW`, полными commit/tree/parent и SHA-256 request/roster/bindings/bundle, exact argv, clocks и сверкой ролей. Без Cargo, rustc, Kani, CBMC, CI, push и Actions variables. Стоп после handoff, затем независимое ревью и отдельный GO.

Все коммиты с `[skip ci]`. Для `commit` и `commit-tree` используй `git -c user.name=Tiramisu-Cake -c user.email=igkharin@gmail.com`. В любом сообщении коммита запрещён знак решётки непосредственно перед цифрой.
