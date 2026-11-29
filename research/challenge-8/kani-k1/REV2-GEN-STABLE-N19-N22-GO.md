# REV2 пакет B general Wide и stable u64 на N19–N22 · GO

**GO** на один Ubuntu-прогон без повтора в `Tiramisu-Cake/kani`, Item 2, `proof_credit=NONE`. Решение координатора 2026-11-29; задание планера `5092e7c85c`. [Ревью R2](REV2-GEN-STABLE-N19-N22-REVIEW.md) · [Handoff](REV2-GEN-STABLE-N19-N22-HANDOFF.md)

- **Control.** `6fa9b695776b7fa21e40d77fbe5cb450fcffd53e`, tree `c182b18630b51607c5a9f7e97af1b9c5f1b59157`.
- **Trigger.** Новый коммит без `[skip ci]` с этим tree и единственным родителем `467af9cb8dba0e3be78a8d7d07672a1943c4806b`. `CH8_REV2_GEN_STABLE_N19_N22_TRIGGER_TREE` → `c182b18630b51607c5a9f7e97af1b9c5f1b59157`.
- **Входы.** Std `6403a199aa`, request `e8b99ea7…`, roster `aea1fc5a…`, bindings `a8c110b4…`, bundle `dbe538ba…`, stock Kani `9834c96ce9`; relay выключен.
- **Ожидание.** Восемь литеральных контролей (Wide и stable `u64` для N22, N21, N20, N19) — `FAILED/MATCHED`, exit 1, единственный отказ `GEN_N{N}_WIDE_STABLE_EQUAL_KEYS` или `GEN_N{N}_STABLE_U64_MULTIPLICITY`. Все на штатном pipe. Пределы 120 с VT / 180 с cold / 4 GiB на корень. Открытый слот одной длины не снимает результатов других длин.
- **Окна.** Prepare 70 мин, job 120 мин, план 118:20.
