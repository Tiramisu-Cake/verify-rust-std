# REV2 пакет 2 (N2–N5) stable u64 и general Wide · GO

**GO** на один Ubuntu-прогон без повтора в `Tiramisu-Cake/kani`, Item 2, `proof_credit=NONE`. Решение координатора 2026-11-29; задание `21358c39be`. [Ревью R2](REV2-GEN-STABLE-N2-N5-REVIEW.md) · [Handoff](REV2-GEN-STABLE-N2-N5-HANDOFF.md)

- **Control.** `3c0a770eb7cf444ed0e9ee941363f1bae95fd5f9`, tree `d25d80f4678b6a66e6d20de904ffe51a1480572d`.
- **Trigger.** Новый коммит без `[skip ci]` с этим tree и единственным родителем `467af9cb8dba0e3be78a8d7d07672a1943c4806b`. `CH8_REV2_GEN_STABLE_N2_N5_TRIGGER_TREE` → `d25d80f4678b6a66e6d20de904ffe51a1480572d`.
- **Входы.** Std `a8e7677d44`, request `31a27dc0…`, roster `aff6d63d…`, bindings `08f12cf1…`, bundle `501be807…`, stock Kani `9834c96ce9`; relay выключен.
- **Ожидание.** Восемь литеральных контролей (stable `u64` и Wide для N2–N5) — `FAILED/MATCHED`, exit 1, единственный отказ `GEN_N{N}_STABLE_U64_MULTIPLICITY` или `GEN_N{N}_WIDE_STABLE_EQUAL_KEYS`. Все на штатном pipe. Пределы 120 с VT / 180 с cold / 4 GiB на корень.
- **Окна.** Prepare 70 мин, job 120 мин, восемь окон по 205 с, план 118:20.
