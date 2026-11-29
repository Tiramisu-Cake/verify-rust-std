# REV2 · черновик допуска stable u64 и general Wide на N19–N22

**Восемь строк к утверждению.** Во всех строках составное свидетельство, ожидаемый `FAILED/MATCHED`, exit 1. Run `46214349904/1` дал `GEN_STABLE_N19_N22_WITHIN_PROFILE`, 8/8 `MATCHED` на штатном pipe. На каждой длине контроль `u64` различает только кратности, контроль Wide — только устойчивость. Каждый контроль относится к одному литеральному входу. Произвольные входы покрывает составной довод. [Сводка B](/root/ch8-artifacts/run-46214349904/ch8-rev2-gen-stable-n19-n22-Linux-X64-46214349904-1/SUMMARY.md) · [Ревью B](REV2-GEN-STABLE-N19-N22-REVIEW.md) · [Утверждённый A](REV2-GEN-STABLE-N17-N30-FIRST-ADMISSION.md) · [Правило композиции](REV2-COMPOSITION-RULE.md)

## Строки допуска и нативные контроли

Общий домен — эксклюзивный `S=v[1..N+1]` в живой инициализированной V(N+2) и отдельная изначально неинициализированная D48. Stable `u64` вызывает фактический `StableSmallSortTypeImpl::small_sort` с внешней D48 и числовым `<` над произвольными полными словами. Пост — неубывание и сохранение кратностей полных слов. General Wide вызывает фактический `UnstableSmallSortTypeImpl::small_sort` с внутренней D48. Тип Copy+Freeze, `repr(C)`, 24 байта, align 8, три произвольных поля `u64`. Сравнение только по полному ключу. Пост — неубывание по ключу, те же полные записи в тех же кратностях и исходный порядок равных ключей. Компараторы чистые и непаникующие. Посты относятся к нормальному возврату и сохраняют `v[0]` и `v[N+1]`.

Суффиксы selectors `gen_n{N}_stable_u64_witness_literal_corrupt` и `gen_n{N}_wide_witness_literal_corrupt` продолжают префикс `slice::sort::shared::smallsort::verify::rev2_gen_stable_n16_pilot::n19_n22::`. Все восемь plain Proof с пустыми Check target и Replace дали exit 1 и ровно один `assertion` failure. Метки и координаты в `rev2_gen_stable_n16_pilot.rs` совпали с request. ID отказа состоит из exact selector и суффикса в таблице.

| Строка | Половины | Единственная метка, координата и суффикс ID | VT / cold, с · RSS группы, KiB · covers |
| --- | --- | --- | --- |
| Stable `u64` N19 | 9+10 | `GEN_N19_STABLE_U64_MULTIPLICITY`, `.assertion.18` на `:5117:9` | 18,007 / 55,844 · 2 664 664 · 2/2 |
| General Wide N19 | 9+10 | `GEN_N19_WIDE_STABLE_EQUAL_KEYS`, `.assertion.25` на `:5067:9` | 18,429 / 57,345 · 2 757 100 · 3/3 |
| Stable `u64` N20 | 10+10 | `GEN_N20_STABLE_U64_MULTIPLICITY`, `.assertion.18` на `:4939:9` | 19,445 / 57,942 · 2 594 736 · 2/2 |
| General Wide N20 | 10+10 | `GEN_N20_WIDE_STABLE_EQUAL_KEYS`, `.assertion.25` на `:4889:9` | 18,891 / 56,446 · 2 742 556 · 3/3 |
| Stable `u64` N21 | 10+11 | `GEN_N21_STABLE_U64_MULTIPLICITY`, `.assertion.18` на `:4758:9` | 20,002 / 58,846 · 2 312 804 · 2/2 |
| General Wide N21 | 10+11 | `GEN_N21_WIDE_STABLE_EQUAL_KEYS`, `.assertion.25` на `:4708:9` | 20,169 / 59,143 · 2 368 724 · 3/3 |
| Stable `u64` N22 | 11+11 | `GEN_N22_STABLE_U64_MULTIPLICITY`, `.assertion.18` на `:4574:9` | 20,929 / 59,748 · 2 641 804 · 2/2 |
| General Wide N22 | 11+11 | `GEN_N22_WIDE_STABLE_EQUAL_KEYS`, `.assertion.25` на `:4524:9` | 21,143 / 59,441 · 2 694 332 · 3/3 |

Каждая строка — `FAILED/MATCHED`. Regular и stock совпадают по единственному ID отказа, метке, файлу и строке. Regular также подтвердил колонку и функцию. Пять проверок `BEFORE` и все остальные обязательные посты, кроме назначенного отказа, имеют `SUCCESS`, как и шесть typed-copy свойств нужной мономорфизации и выведенные unwind. Достигнуты covers компаратора и фактического возврата, у Wide также cross-half tie.

Порча stable после фактического возврата переворачивает последний ноль в `v[8]=S[7]`, сохраняет порядок и frame, поэтому различает только кратности. Wide обменивает полные `v[2]` и `v[3]` с ключом 0 и метками 3 и `m+1` из разных половин. Кратности полных записей, ключевой порядок и frame сохраняются, различается только устойчивость. Область контроля ограничена выбранным входом, произвольные входы покрывает применение опор ниже. Литеральные контроли проходят fill только через ранний возврат на `smallsort.rs:706–708`. Цикл сдвига с копией на `:722` на этих входах не исполняется, его покрывают только нативные корни fill N16/N32. По потоку управления копия `smallsort.rs:1034:13` входит в маршруты N19/N21, на N20/N22 нечётная ветка пропускается. Групповые typed-copy на `ptr/mod.rs:587:14` привязаны к мономорфизации, без отдельного замера исполнения этого call site. [Точные литералы и source bindings B](REV2-GEN-STABLE-N19-N22-HANDOFF.md)

## Профиль и сверка результата

Ubuntu X64, stock Kani `9834c96ce90ff57d8495416530b080dc3d52ce25`, CBMC 6.11.0/CaDiCaL 3.0.0, OB12, unwind36, jobs=1, `--no-assert-contracts`. Safety, overflow, unwinding, undefined-function и assertion-reach ON, uninit/validity OFF. Пределы 120 с VT / 180 с cold / 4 GiB группы, резерв ОС 2 GiB. Все восемь `STOCK_PIPE`. Максимум VT — 21,143 с (Wide N22), cold — 59,748 с (stable `u64` N22), групповой RSS — 2 757 100 KiB (Wide N19, 2,63 GiB). RSS по выборкам с оговоркой Linux TID. Setup READY через 3 300,451 с от начала job, аттестация `COMPLETE`. `proof_credit=NONE`. pr752 и upstream CI на эти строки не опираются.

Сверены размер и SHA-256 всех 32 членов индекса, хэши request/roster/bindings/bundle, exact selectors и пины. У всех восьми полные своевременные receipts и проекции, подтверждены sampler и reap. Run `46214349904/1`, trigger `2bef10c29c5497e46d9cfd9f426075fa6bf863bf`, tree `c182b18630b51607c5a9f7e97af1b9c5f1b59157`, sole parent `467af9cb8dba0e3be78a8d7d07672a1943c4806b`. Std `6403a199aa6c6bc4e9b37d60195be86aa10f854f` / tree `e2352943f471fa00404a7cd9b667fcc006f240f2`. [Индекс B](/root/ch8-artifacts/run-46214349904/ch8-rev2-gen-stable-n19-n22-Linux-X64-46214349904-1/index.json) · [Пины и request](REV2-GEN-STABLE-N19-N22-HANDOFF.md) · [GO](REV2-GEN-STABLE-N19-N22-GO.md)

Сверка по §2 подтверждает дельту cfg A→B (38→39) в каждом receipt. Добавлен только `kani_smallsort_rev2_gen_stable_n19_n22`, которого нет в `smallsort.rs`. Существенные blobs `smallsort.rs`, `ptr/mod.rs` и `rev2_u64_n13.rs` совпадают с A. Старый модуль harness — побайтный префикс нового. Это сохраняет привязку исходных опор и мономорфизаций к Std B. [Правило композиции](REV2-COMPOSITION-RULE.md) · [Ревью исходной привязки](REV2-GEN-STABLE-N19-N22-REVIEW.md)

## Нативные опоры составного свидетельства

Ниже опоры, сверенные для утверждённого A. Используем те же stock-профиль, точные selector/target и посты. Для Check указаны цели, у остальных Plain Proof с пустыми targets. Прогоны N16 `46054351048/1` и `46073528434/1` прошли на штатном pipe до появления relay, поэтому поля `stdout_delivery` в их receipts нет. [Сверка 16 исходных receipts](REV2-GEN-STABLE-N17-N30-FIRST-ADMISSION.md#профиль-и-нативные-опоры)

| Опора | Run/attempt и exact selector → target | Пост |
| --- | --- | --- |
| S8 FULL `u64` L/R | `46165159029/1` `n32_closure::gen_n32_u64_s8_l48_full`, `46146034746/1` `n32_pilot::gen_n32_u64_s8_r48_full` | Порядок, кратность произвольного полного probe, две tmp-четвёрки и frame. |
| Wide S4 L/R и правые rel4–7 | `46054351048/1` `gen_n16_wide_s4_r48`, `gen_n16_wide_fill_r48_rel4`. `46073528434/1` `close::gen_n16_wide_s4_l48`, `close::gen_n16_wide_fill_r48_rel{5,6,7}` | У S4 порядок и устойчивость полных записей. У fill копия в хвост транскрибирует `smallsort.rs:329:17`, затем actual `insert_tail`, exact вставка после равных и frame. |
| Правые rel15 обоих типов | `46146034746/1` `n32_pilot::gen_n32_{u64,wide}_fill_r48_rel15` | Произвольная полная x и sorted prefix. Копия в хвост транскрибирует `smallsort.rs:329:17`, затем вызывается actual `insert_tail`. Exact вставка после равных и frame. |
| `u64` Up/Down N32 | `46146034746/1`, `n32_pilot::gen_n32_u64_merge_up` → Check `actual_merge_up_u64_n32`, `n32_pilot::gen_n32_u64_merge_down` → Check `actual_merge_down_u64_n32` | Actual копии `:885:9` / `:918:9`, полные слова, tie, курсоры, read/write/disjoint и frame. |
| Wide Up/Down N32 | `46146034746/1`, `n32_pilot::gen_n32_wide_merge_up` → Check `actual_merge_up_wide_n32`, `n32_pilot::gen_n32_wide_merge_down` → Check `actual_merge_down_wide_n32` | Те же обязательства на полных записях. |
| Wide нечётный центр N31 | `46186078621/1`, `n31_pilot::gen_n31_wide_odd_center` → Check `transcribed_odd_center_wide_n31` | Транскрипция `:1027–1036`, оба остатка, sentinel, точное значение и конечные курсоры. |
| `u64` нечётный центр N31 | `46195499341/1`, `n31_closure::gen_n31_u64_odd_center` → Check `transcribed_odd_center_u64_n31` | Те же обязательства на полном слове. |

## Внешние доводы, принятые R1(B) пакета A и R2(B) пакета B

`n17_n30_offline_transfer_map` проверяет только адресную арифметику. Применимость переноса и ранговую композицию обосновывают доводы по исходнику ниже. [Ревью A](REV2-GEN-STABLE-N17-N30-FIRST-REVIEW.md) · [Ревью B](REV2-GEN-STABLE-N19-N22-REVIEW.md)

1. **Seed и frame.** S8 `u64` переносится из N32 на базы src/dst 0 и m, tmp `D[N..N+8]` и `D[N+8..N+16]`. Окна раздельны, tmp инициализируются S4 до чтения. У Wide S4 слева сохраняется база 0, справа 8→m. Фактические записи ограничены окнами D, канарейки V сохраняются.
2. **Fill и инициализация.** Wide rel4–7 переносится из правых корней N16 с базы 8 на 0/m. Rel8–14 обоих типов ограничены длиной каждой половины и сводятся к правому rel15 N32 дополнением ключом 0, `D[B+j]↔D_ref[16+(15−R)+j]`. При полном сдвиге эталон делает одно лишнее чистое сравнение с нулём и останавливается. Предыдущий exact post снимает посылку sorted, копия `:329` пишет хвост перед чтением. Инициализация `D[0..N)` перед merge — внешний вывод при uninit OFF.
3. **Up/Down и ранги.** До каждого шага `a+b=c+d=k<m`, поддомен N32. Up читает `D[a],D[m+b]`, пишет `S[k]`. Down читает `D[m−1−c],D[N−1−d]`, пишет `S[N−1−k]`. Смещения ролей сохраняют порядок выбора, tie и обновление курсоров. D не меняется. Индукция по `(key, исходная позиция)` даёт ранги k и `N−1−k`. Это внешний шаг по §1.
4. **Конец и нечётный центр.** N20/N22 достигают обоих равенств `:1042` после m пар. У N19/N21 остаётся ранг m. При том же a и стороне остатка правый фактический курсор отображается в N31 как `D[j] ↔ D_ref[j+(30−2m)]` (+12 записей для N19, +10 для N21). Поэтому правый остаток `D[2m−a] ↔ D_ref[30−a]`. Левые смещения и sentinel `D−1` сохраняются. Применение Check транскрипции центра к фактическому циклу — внешний довод. Merge пишет в S, `mem::forget` на `:347` исключает восстановительную копию при нормальном возврате. [Карта B и условия композиции](REV2-GEN-STABLE-N19-N22-HANDOFF.md)

Паника компаратора и её восстановление, инструментальные uninit/validity и `stub_verified` верхнего вызова вне области. [Прецедент контроля своей длины](REV2-N13-ADMISSION-APPROVAL.md)
