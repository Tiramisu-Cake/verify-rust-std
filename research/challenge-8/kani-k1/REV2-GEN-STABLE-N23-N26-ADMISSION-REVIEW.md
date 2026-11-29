# REV2 строки допуска general Wide и stable u64 на N23–N26 · ревью

## R1

Независимое ревью (Claude, `smallsort-reviewer`) 2026-11-29 черновика планера `136b968319` (ADMISSION sha256 `cd5e5199…5c55`). Идентичности run `46219279472/1` сверены вручную: все 32 члена `index.json` совпали по байтам и SHA-256; request `ea6cad98…`, roster `297c03d7…`, bindings `8d3d610f…`, bundle `6fcbc0a0…`, relay `c8b4c070…`; trigger `de3c9348f7`, tree `c78adc1f2b`, parent `467af9cb8d`; overlay `49d889f883` / `d650577522`, Kani `9834c96ce9` / `938e9932cb`; аттестация `COMPLETE`, setup READY 2750,688 с.

**Решение: GO_WITH_NITS.** Все восемь строк (stable `u64` и general Wide на N23, N24, N25, N26) — **ACCEPT**. Блокеров и should-fix нет; все правки, требовавшиеся для A и B, в черновике есть.

### Находки

1. **Nit, `ADMISSION.md:36`.** «В N32 closure используется stock S8» потеряло «только» из A (`N17-N30-FIRST-ADMISSION.md:30`): в `46165159029` слот `gen_n32_wide_witness_literal_corrupt` шёл через relay (`SPILL_THEN_REPLAY`, `stdout_delivery=COMPLETE`), опора `gen_n32_u64_s8_l48_full` — `STOCK_PIPE`. Исправление: «Из `46165159029/1` используется только S8 `gen_n32_u64_s8_l48_full` (STOCK_PIPE)».
2. **Nit, `ADMISSION.md:22`.** «Отдельных свойств `unwind` в этих проекциях нет» верно (ни в одной из восьми проекций нет класса или ID unwind) и расходится с handoff C `:67`/`:197» («выведенные unwind должны иметь SUCCESS») — для этих проекций требование пустое; формулировку оставить. То же относится к B: `N19-N22-ADMISSION.md:24` и R1 B `:21` («unwind SUCCESS») неточны, в проекции B N19 unwind-свойств тоже нет. Историю не переписывать; **координатор учитывает как поправку к R1 B** (на вердикт не влияет: литеральные циклы завершаются до unwind36). Правдоподобное объяснение — unwinding assertions CBMC 6 включены по умолчанию, а циклы короче предела; не проверено, `--unwinding-assertions` в argv нет.
3. **Nit, `ADMISSION.md:24`.** «Исполнение исходного места копии выводится отдельно» расплывчатее B `:26` («без отдельного замера исполнения этого call site»); вернуть формулировку B.

### Проверено

- Все 8 строк: `FAILED/MATCHED`, `EXIT_1`, `STOCK_PIPE`; ровно один `assertion.FAILURE` — `.assertion.18` (u64) или `.assertion.25` (Wide) на `:5909/:5859/:5719/:5668/:5525/:5473/:5327/:5275`, колонка 9, функция — корень; regular и stock совпадают; check=None, replace=[]; receipts вовремя, reaped.
- Пять BEFORE и все обязательные посты SUCCESS (9 у u64, 8 у Wide); шесть typed-copy `ptr/mod.rs:587:14` своей мономорфизации SUCCESS; UNREACHABLE 5 и 9, как в B.
- Covers 2/2 и 3/3 (у Wide с cross-half tie); VT, cold, групповой RSS совпадают с `memory_telemetry.group_peak` и SUMMARY; максимумы 21,303 с, 54,635 с, 2 769 060 KiB (2,64 GiB).
- 40 cfg, дельта к B — только `kani_smallsort_rev2_gen_stable_n23_n26`, в `smallsort.rs` флага нет; Std C — один коммит поверх `6403a199aa`, модуль B — побайтный префикс; blobs `smallsort.rs` `0b77c3db`, `ptr/mod.rs` `9220ac5a`, `rev2_u64_n13.rs` `47c129a1`.
- Литералы: `v[8]^=1` у stable (маска N23 `0x7f_ff00→…80`), обмен `v[2]`/`v[3]` у Wide (метки 3 и m+1), нулевые метки `[1,3,m+1,m+3]`; нет `kani::any`/`assume`/`stub`/`unsafe`.
- Координаты исходника: `:329`, `:347`, `:706–708`, `:722`, `:1034`, `:1042`. Центр: 30−2m = 8 (N23), 6 (N25); правый остаток `D[2m−a] ↔ D_ref[30−a]`.
- 16 receipts опор: VERIFIED/MATCHED, EXIT_0, хэши по индексам своих run; цели Check `actual_merge_{up,down}_{u64,wide}_n32`, `transcribed_odd_center_{wide,u64}_n31`; у N16 нет `stdout_delivery`.
- Форма: «составное свидетельство» (`:3`), транскрипция `:329:17` + actual `insert_tail` (`:41–42`), границы контролей и литерала (`:3`, `:24`), ограничение fill (`:24`), selector → target (`:43–46`), раздел внешних доводов с оговорками (`:36`, `:48–55`), `D[0..N)` (`:53`), `:1034` только N23/N25, `proof_credit=NONE`, pr752/upstream CI не опираются (`:28`).

### Остаточные риски

Офлайн-доводы (перенос S8, Wide S4/rel4–7, сведение rel8–12 к rel15, Up/Down на m = 11…13, отображение центра), машинно сверена только адресная арифметика. Центр — Check транскрипции; «левые смещения 0» верно только при тех же a и стороне остатка. Инициализация scratch не проверена инструментом. RSS мог быть занижен (Linux TID). Цикл сдвига `:722` литеральными контролями не исполняется.

NOT_RUN: Kani, CBMC, rustc, Cargo, Miri; `smallsort-session review check`, unit-suite, гейты `run.py`; `timeline.json`, сырые логи, проекции опор (проверены только receipts); карта переноса заново не выводилась.

**Координатор к п. 2.** Проверено по проекциям опор: у merge Up/Down N32 (`46146034746`) и Wide N31 Up/Down/центра (`46186078621`) есть `unwind.SUCCESS` = 4, у корней S8, fill rel15 и литеральных контролей (`46146034746`, `46165159029`) свойств unwind нет. Это согласуется с объяснением: unwinding assertions появляются там, где цикл не разворачивается полностью константным распространением, и в символических опорах они проверены.
