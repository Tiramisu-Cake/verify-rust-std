# REV2 пакет 4 (N9, N11, N13, N15) · GO

**GO** на один Ubuntu-прогон без повтора в `Tiramisu-Cake/kani`, Item 2, `proof_credit=NONE`. Решение координатора 2026-11-29; задание `32e40f426f`. [Ревью R1](REV2-GEN-STABLE-N9-N15-REVIEW.md) · [Handoff](REV2-GEN-STABLE-N9-N15-HANDOFF.md)

- **Control.** `0dd22c688389a713685003562b3c445957944767`, tree `2fb76257982f0bc1b5b8d55e500d67196bea5831`.
- **Trigger.** Новый коммит без `[skip ci]` с этим tree и единственным родителем `467af9cb8dba0e3be78a8d7d07672a1943c4806b`. `CH8_REV2_GEN_STABLE_N9_N15_TRIGGER_TREE` → `2fb76257982f0bc1b5b8d55e500d67196bea5831`.
- **Входы.** Std `18021b1cfc`, request `ce88f54b…`, roster `b0cb36a8…`, bindings `1c81f8a4…`, bundle `81bafdb6…`, stock Kani `9834c96ce9`; relay выключен.
- **Ожидание.** Восемь литеральных контролей (stable `u64` и Wide на N9, N11, N13, N15) — `FAILED/MATCHED`, exit 1, единственный отказ `GEN_N{N}_STABLE_U64_MULTIPLICITY` или `GEN_N{N}_WIDE_STABLE_EQUAL_KEYS`. Все на штатном pipe. Пределы 120 с VT / 180 с cold / 4 GiB на корень.
- **Окна.** Prepare 70 мин, job 120 мин, восемь окон по 205 с, план 118:20.
