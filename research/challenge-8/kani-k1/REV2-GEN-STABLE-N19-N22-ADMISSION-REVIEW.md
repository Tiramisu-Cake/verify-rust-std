# REV2 строки допуска general Wide и stable u64 на N19–N22 · ревью

## R1

Независимое ревью (Claude, `smallsort-reviewer`) 2026-11-29 черновика планера `2a9be04ca9` (ADMISSION sha256 `11e40ae0…c70b`). Идентичности run `46214349904/1` сверены вручную: sha256 `request.json` = `e8b99ea7…`; roster `aea1fc5a…`, bindings `a8c110b4…`, bundle `dbe538ba…`; trigger `2bef10c29c`, tree `c182b18630`, parent `467af9cb8d`; overlay `6403a199aa` / `e2352943f4`, tool `9834c96ce9`; аттестация COMPLETE, setup READY 3300,451 с; размер и SHA-256 всех 32 членов index совпали.

**Решение: GO_WITH_NITS.** Все восемь строк (stable `u64` и general Wide на N19, N20, N21, N22) — **ACCEPT_WITH_CONDITIONS**; условия только текстовые (пункты 1 и 2), блокеров нет.

### Находки

1. **Should-fix, `ADMISSION.md:3`, `:34`.** Нет формулировки «составное свидетельство» (есть только «составной довод»); `REV2-COMPOSITION-RULE.md:8` п. 4 требует её в исследовательской строке, в A она есть (`N17-N30-FIRST-ADMISSION.md:11`). Исправление: «Во всех строках составное свидетельство, ожидаемый `FAILED/MATCHED`, exit 1».
2. **Should-fix, `ADMISSION.md:24`.** Пропущено ограничение A (`:26`, одобрение `:5`): литеральные контроли проходят fill только ранними возвратами на `:706`, цикл сдвига `:722` не исполняют, его покрывают только нативные корни fill N16/N32 (в handoff B `:57` это есть).
3. **Nit, `ADMISSION.md:48–53`.** Шаги переноса названы «Внешние шаги», но не помечены как офлайн-доводы, принятые R1(B) пакета A и R2(B) пакета B; не сказано, что `n17_n30_offline_transfer_map` проверяет только адресную арифметику (handoff `:69`); не повторена оговорка A про отсутствие `stdout_delivery` у двух прогонов N16 (до relay). Предложение: раздел «Внешние доводы, принятые R1(B)/R2(B)» и одна фраза про карту.
4. **Nit, `ADMISSION.md:51`.** `D[0..N]` вместо полуинтервала `D[0..N)` (как и в A `:49`).
5. **Nit вне файла, `CH8-DISPATCH-LEDGER.md:334`.** «group RSS ≤2.76 GiB», а 2 757 100 KiB = 2,63 GiB. **Исправлено координатором** в строках A и B ledger.

### Проверено

- Числа таблицы (`:13–20`): VT, cold, групповой RSS по projection/receipt и SUMMARY во всех восьми строках; covers 2/2 у `u64`, 3/3 у Wide; максимумы 21,143 с, 59,748 с, 2 757 100 KiB.
- Отказы: ровно один `assertion.FAILURE` — `.assertion.18` (`*_MULTIPLICITY`) или `.assertion.25` (`*_STABLE_EQUAL_KEYS`) на `:5117/:5067/:4939/:4889/:4758/:4708/:4574/:4524`, колонка 9, функция — корень; regular и stock совпадают; exit 1, `FAILED/MATCHED`, reaped, `STOCK_PIPE`, `proof_credit=NONE`.
- Пять BEFORE и все обязательные посты SUCCESS (9 у `u64`, 8 у Wide); шесть typed-copy `ptr/mod.rs:587:14` своей мономорфизации и unwind SUCCESS; UNREACHABLE (5 и 9) в тех же мёртвых ветках std, что в A; receipts вовремя, 39 cfg с `…n19_n22`.
- Std B — побайтное продолжение A; `smallsort.rs` `0b77c3dbb3`, `ptr/mod.rs` `9220ac5ab6`, `rev2_u64_n13.rs` `47c129a11d` как в A; в `smallsort.rs` нет гейтов `kani_smallsort_rev2_gen_stable_*`.
- Порча: `v[8]^=1` у stable, обмен `v[2]`/`v[3]` (метки 3 и m+1) у Wide; нет `kani::any`, `assume`, `stub`, `unsafe`.
- 16 receipts опор в шести прогонах: run/attempt, selector и цели Check (`actual_merge_{up,down}_{u64,wide}_n32`, `transcribed_odd_center_{wide,u64}_n31`) как в утверждённом A; все `VERIFIED/MATCHED`, exit 0, Replace пуст, covers полные.
- Четыре правки R1 пакета A внесены: транскрипция `:329:17` + actual `insert_tail` (`:41–42`); различаемые свойства и граница литерала (`:3`, `:24`); selector → target (`:43–46`); центр `D[j] ↔ D_ref[j+(30−2m)]` (+12 у N19, +10 у N21), правый остаток `D[2m−a] ↔ D_ref[30−a]` — пересчитано (`smallsort.rs:1025–1036`).
- Ранговая композиция и инициализация D внешние (`:51–52`); `:1034` только у N19/N21 как вывод по потоку управления (`:24`); pr752 и upstream CI не опираются (`:28`); паника компаратора, uninit/validity и `stub_verified` вне области (`:55`).

### Остаточные риски

Перенос S8, S4/rel4–7, сведение rel8–14 к rel15, Up/Down на m = 9, 10, 11 и центр со сдвигом — офлайн-доводы, машинно сверена только адресная арифметика. Центр — Check транскрипции. Инициализация scratch не проверена инструментом (uninit/validity OFF). RSS мог быть занижен (Linux TID). Цикл сдвига fill литеральными контролями не исполняется.

NOT_RUN: Kani, CBMC, rustc, Cargo, Miri; `smallsort-session review check` (пакета не было); unit-suite и гейты `run.py`; `timeline.json` и сырые логи; карта переноса заново не выводилась.
