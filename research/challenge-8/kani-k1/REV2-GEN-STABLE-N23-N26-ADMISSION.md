# REV2 · черновик допуска stable u64 и general Wide на N23–N26

**Восемь строк готовы к независимому ревью допуска.** Во всех строках составное свидетельство, ожидаемый `FAILED/MATCHED`, exit 1. Run `46219279472/1` дал `GEN_STABLE_N23_N26_WITHIN_PROFILE`, 8/8 `MATCHED` на штатном pipe. На каждой длине контроль `u64` различает только кратности, контроль Wide — только устойчивость. Каждый контроль относится к одному литеральному входу. Произвольные входы покрывает составной довод. [Сводка C](/root/ch8-artifacts/run-46219279472/ch8-rev2-gen-stable-n23-n26-Linux-X64-46219279472-1/SUMMARY.md) · [Ревью C](REV2-GEN-STABLE-N23-N26-REVIEW.md) · [Утверждённый B](REV2-GEN-STABLE-N19-N22-ADMISSION.md) · [Правило композиции](REV2-COMPOSITION-RULE.md)

## Строки допуска и нативные контроли

Общий домен — эксклюзивный `S=v[1..N+1]` в живой инициализированной V(N+2) и отдельная изначально неинициализированная D48. Stable `u64` вызывает фактический `StableSmallSortTypeImpl::small_sort` с внешней D48 и числовым `<` над произвольными полными словами. Пост — неубывание и сохранение кратностей полных слов. General Wide вызывает фактический `UnstableSmallSortTypeImpl::small_sort` с внутренней D48. Тип Copy+Freeze, `repr(C)`, 24 байта, align 8, три произвольных поля `u64`. Сравнение только по полному ключу. Пост — неубывание по ключу, те же полные записи в тех же кратностях и исходный порядок равных ключей. Компараторы чистые и непаникующие. Посты относятся к нормальному возврату и сохраняют `v[0]` и `v[N+1]`.

Суффиксы selectors `gen_n{N}_stable_u64_witness_literal_corrupt` и `gen_n{N}_wide_witness_literal_corrupt` продолжают префикс `slice::sort::shared::smallsort::verify::rev2_gen_stable_n16_pilot::n23_n26::`. Все восемь plain Proof с пустыми Check target и Replace дали exit 1 и ровно один `assertion` failure. Метки и координаты в `rev2_gen_stable_n16_pilot.rs` совпали с request. ID отказа состоит из exact selector и суффикса в таблице.

| Строка | Половины | Единственная метка, координата и суффикс ID | VT / cold, с · RSS группы, KiB · covers |
| --- | --- | --- | --- |
| Stable `u64` N23 | 11+12 | `GEN_N23_STABLE_U64_MULTIPLICITY`, `.assertion.18` на `:5909:9` | 17,517 / 49,234 · 2 319 332 · 2/2 |
| General Wide N23 | 11+12 | `GEN_N23_WIDE_STABLE_EQUAL_KEYS`, `.assertion.25` на `:5859:9` | 17,399 / 49,531 · 2 769 060 · 3/3 |
| Stable `u64` N24 | 12+12 | `GEN_N24_STABLE_U64_MULTIPLICITY`, `.assertion.18` на `:5719:9` | 18,888 / 51,035 · 2 320 504 · 2/2 |
| General Wide N24 | 12+12 | `GEN_N24_WIDE_STABLE_EQUAL_KEYS`, `.assertion.25` на `:5668:9` | 19,584 / 52,235 · 2 402 868 · 3/3 |
| Stable `u64` N25 | 12+13 | `GEN_N25_STABLE_U64_MULTIPLICITY`, `.assertion.18` на `:5525:9` | 19,350 / 51,332 · 2 334 220 · 2/2 |
| General Wide N25 | 12+13 | `GEN_N25_WIDE_STABLE_EQUAL_KEYS`, `.assertion.25` на `:5473:9` | 19,288 / 51,336 · 2 767 620 · 3/3 |
| Stable `u64` N26 | 13+13 | `GEN_N26_STABLE_U64_MULTIPLICITY`, `.assertion.18` на `:5327:9` | 20,170 / 52,541 · 2 569 092 · 2/2 |
| General Wide N26 | 13+13 | `GEN_N26_WIDE_STABLE_EQUAL_KEYS`, `.assertion.25` на `:5275:9` | 21,303 / 54,635 · 2 657 776 · 3/3 |

Каждая строка — `FAILED/MATCHED`. Regular и stock совпали по единственному ID отказа, метке, файлу и строке. Regular также подтвердил колонку и функцию. Пять проверок `BEFORE` и все остальные обязательные посты имеют `SUCCESS`, как и шесть typed-copy свойств соответствующей мономорфизации. Unwinding включён, отдельных свойств `unwind` в этих проекциях нет. Достигнуты covers компаратора и фактического возврата, у Wide также cross-half tie.

У stable порча после фактического возврата переворачивает последний ноль в `v[8]=S[7]`. Порядок и frame сохраняются, различаются только кратности. У Wide обмен полных `v[2]` и `v[3]` с ключом 0 и метками 3 и `m+1` из разных половин сохраняет ключевой порядок, кратности и frame. Различается только устойчивость. На этих литералах fill проходит только через ранний возврат на `smallsort.rs:706–708`. Цикл сдвига с копией на `:722` не исполняется, его покрывают только нативные корни fill N16/N32. По потоку управления нечётная копия `smallsort.rs:1034:13` входит в маршруты N23/N25, у N24/N26 ветка пропускается. Групповые typed-copy на `ptr/mod.rs:587:14` привязаны к мономорфизации, без отдельного замера исполнения этого call site. [Литералы и привязка C](REV2-GEN-STABLE-N23-N26-HANDOFF.md)

## Профиль и сверка результата

Ubuntu X64, stock Kani `9834c96ce90ff57d8495416530b080dc3d52ce25`, CBMC 6.11.0/CaDiCaL 3.0.0, OB12, unwind36, jobs=1, `--no-assert-contracts`. Safety, overflow, unwinding, undefined-function и assertion-reach ON, uninit/validity OFF. Пределы 120 с VT / 180 с cold / 4 GiB группы, резерв ОС 2 GiB. Все восемь `STOCK_PIPE`. Максимум VT и cold у Wide N26 — 21,303 и 54,635 с. Максимум группового RSS у Wide N23 — 2 769 060 KiB (2,64 GiB). RSS по выборкам с оговоркой Linux TID. Setup READY через 2 750,688 с от начала job, аттестация `COMPLETE`. `proof_credit=NONE`. pr752 и upstream CI на эти строки не опираются.

Сверены размер и SHA-256 всех 32 членов индекса, хэши request/roster/bindings/bundle, exact selectors и пины. У всех восьми полные своевременные receipts и проекции, подтверждены sampler и reap. Run `46219279472/1`, trigger `de3c9348f7d233d557fffdc52219f0cef8ef55e3`, tree `c78adc1f2b31ad999694b2663e216530255b6763`, sole parent `467af9cb8dba0e3be78a8d7d07672a1943c4806b`. Std `49d889f8837f895b5b7e1ed2ad15578ce9ea9e5a` / tree `d6505775228695196f710f4b0bdd51250e1b3a65`. [Индекс C](/root/ch8-artifacts/run-46219279472/ch8-rev2-gen-stable-n23-n26-Linux-X64-46219279472-1/index.json) · [Пины и request](REV2-GEN-STABLE-N23-N26-HANDOFF.md) · [GO C](REV2-GEN-STABLE-N23-N26-GO.md)

Сверка по §2 подтверждает дельту cfg B→C (39→40) в каждом receipt. Добавлен только `kani_smallsort_rev2_gen_stable_n23_n26`, которого нет в `smallsort.rs`. Существенные blobs `smallsort.rs`, `ptr/mod.rs` и `rev2_u64_n13.rs` совпадают с B. Старый модуль harness — побайтный префикс нового. Это сохраняет привязку исходных опор и мономорфизаций к Std C. [Правило композиции](REV2-COMPOSITION-RULE.md) · [Ревью исходной привязки](REV2-GEN-STABLE-N23-N26-REVIEW.md)

## Нативные опоры составного свидетельства

Опоры сверены для утверждённых A и B. Для Check указаны цели, у остальных plain Proof с пустыми targets. Прогоны N16 `46054351048/1` и `46073528434/1` прошли на штатном pipe до появления relay, поэтому поля `stdout_delivery` в их receipts нет. Из `46165159029/1` используется только S8 `gen_n32_u64_s8_l48_full` (`STOCK_PIPE`). [Сверка 16 исходных receipts](REV2-GEN-STABLE-N17-N30-FIRST-ADMISSION.md#профиль-и-нативные-опоры) · [Привязка B](REV2-GEN-STABLE-N19-N22-ADMISSION.md#нативные-опоры-составного-свидетельства)

| Опора | Run/attempt и exact selector → target | Пост |
| --- | --- | --- |
| S8 FULL `u64` L/R | `46165159029/1` `n32_closure::gen_n32_u64_s8_l48_full`, `46146034746/1` `n32_pilot::gen_n32_u64_s8_r48_full` | Числовой порядок, кратность произвольного полного probe, обе tmp-четвёрки и frame. |
| Wide S4 L/R и правые rel4–7 | `46054351048/1` `gen_n16_wide_s4_r48`, `gen_n16_wide_fill_r48_rel4`. `46073528434/1` `close::gen_n16_wide_s4_l48`, `close::gen_n16_wide_fill_r48_rel{5,6,7}` | S4 сохраняет порядок равных и полные записи. У fill копия в хвост транскрибирует `smallsort.rs:329:17`, затем вызывается actual `insert_tail`. Exact вставка после равных и frame. |
| Правые rel15 обоих типов | `46146034746/1` `n32_pilot::gen_n32_{u64,wide}_fill_r48_rel15` | Произвольная полная x и упорядоченный префикс. Копия в хвост транскрибирует `smallsort.rs:329:17`, затем вызывается actual `insert_tail`. Exact вставка после равных и frame. |
| `u64` Up/Down N32 | `46146034746/1`, `n32_pilot::gen_n32_u64_merge_up` → Check `actual_merge_up_u64_n32`, `n32_pilot::gen_n32_u64_merge_down` → Check `actual_merge_down_u64_n32` | Actual копии `:885:9` / `:918:9`, полные слова, tie, курсоры, read/write/disjoint и frame. |
| Wide Up/Down N32 | `46146034746/1`, `n32_pilot::gen_n32_wide_merge_up` → Check `actual_merge_up_wide_n32`, `n32_pilot::gen_n32_wide_merge_down` → Check `actual_merge_down_wide_n32` | Те же обязательства на полных записях. |
| Wide нечётный центр N31 | `46186078621/1`, `n31_pilot::gen_n31_wide_odd_center` → Check `transcribed_odd_center_wide_n31` | Транскрипция `:1027–1036`, оба остатка, sentinel, точная запись и конечные курсоры. |
| `u64` нечётный центр N31 | `46195499341/1`, `n31_closure::gen_n31_u64_odd_center` → Check `transcribed_odd_center_u64_n31` | Те же обязательства на полном слове. |

## Внешние доводы, принятые R1(B) пакета A и R2(B) пакета C

`n17_n30_offline_transfer_map` проверяет только адресную арифметику. Применимость переноса и ранговую композицию обосновывают доводы по исходнику. [Ревью A](REV2-GEN-STABLE-N17-N30-FIRST-REVIEW.md) · [Ревью C](REV2-GEN-STABLE-N23-N26-REVIEW.md)

1. **Seed и frame.** S8 `u64` переносится из N32 на базы src/dst 0 и m, tmp `D[N..N+8]` и `D[N+8..N+16]`. Окна раздельны, tmp инициализируются S4 до чтения. Wide S4 слева сохраняет базу 0, справа переносится с 8 на m. Фактические записи ограничены окнами D, канарейки V сохраняются.
2. **Fill и инициализация.** Wide rel4–7 переносится из правых корней N16 с базы 8 на 0/m. Rel8–14 обоих типов ограничены длиной каждой половины и сводятся к правому rel15 N32 дополнением ключом 0, `D[B+j]↔D_ref[16+(15−R)+j]`. При полном сдвиге эталон делает одно лишнее чистое сравнение с нулём и останавливается. Предыдущий exact post снимает посылку sorted, копия `:329` пишет хвост перед чтением. Инициализация `D[0..N)` перед merge — внешний вывод при uninit OFF.
3. **Up/Down и ранги.** До каждого шага `a+b=c+d=k<m`, поддомен N32. Up читает `D[a],D[m+b]`, пишет `S[k]`. Down читает `D[m−1−c],D[N−1−d]`, пишет `S[N−1−k]`. Смещения ролей сохраняют выбор, tie и обновление курсоров. D остаётся неизменной. Индукция по `(key, исходная позиция)` даёт ранги k и `N−1−k`. Это внешний шаг по §1.
4. **Конец и нечётный центр.** N24/N26 достигают обоих равенств `:1042` после m пар. У N23/N25 остаётся ранг m. При тех же a и стороне остатка фактические правые курсоры отображаются в N31 как `D[j] ↔ D_ref[j+(30−2m)]`, где сдвиг +8 записей для N23 и +6 для N25. Правый остаток `D[2m−a] ↔ D_ref[30−a]`. Левые смещения и sentinel `D−1` сохраняются. Применение Check транскрипции центра к фактическому циклу — внешний довод. Merge пишет в S, `mem::forget` на `:347` исключает восстановительную копию при нормальном возврате. [Карта C](REV2-GEN-STABLE-N23-N26-HANDOFF.md)

Паника компаратора и её восстановление, инструментальные uninit/validity и `stub_verified` верхнего вызова вне области. Заполненные по receipts строки подлежат независимому ревью и утверждению. [Прецедент контроля своей длины](REV2-N13-ADMISSION-APPROVAL.md)
