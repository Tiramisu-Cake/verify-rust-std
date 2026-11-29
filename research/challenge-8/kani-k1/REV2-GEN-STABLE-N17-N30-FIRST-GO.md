# REV2 первый пакет general Wide и stable u64 на N17–N30 · GO

**GO** на один Ubuntu-прогон без повтора в `Tiramisu-Cake/kani`, Item 2, `proof_credit=NONE`. Решение координатора 2026-11-29; план и задание планера `03d477bd64`. [Ревью R1](REV2-GEN-STABLE-N17-N30-FIRST-REVIEW.md) · [Handoff](REV2-GEN-STABLE-N17-N30-FIRST-HANDOFF.md)

- **Control.** `ed790409f6ee34ca35f5b187d211f6bb3af74bf6`, tree `08465fa19618c78e539b0a9d215d4fd24126d690`.
- **Trigger.** Новый коммит без `[skip ci]` с этим tree и единственным родителем `467af9cb8dba0e3be78a8d7d07672a1943c4806b`. `CH8_REV2_GEN_STABLE_N17_N30_FIRST_TRIGGER_TREE` → `08465fa19618c78e539b0a9d215d4fd24126d690`.
- **Входы.** Std `591175803b`, request `00340811…`, roster `e90c7e44…`, bindings `f1a0cf65…`, bundle `669138ba…`, stock Kani `9834c96ce9`; relay выключен.
- **Ожидание.** Восемь литеральных контролей (Wide и stable `u64` для N30, N29, N17, N18) — `FAILED/MATCHED`, exit 1, единственный отказ `GEN_N{N}_WIDE_STABLE_EQUAL_KEYS` или `GEN_N{N}_STABLE_U64_MULTIPLICITY`. Все на штатном pipe. Пределы 120 с VT / 180 с cold / 4 GiB на корень. Открытый слот одной длины не снимает результатов других длин.
- **Окна.** Prepare 70 мин, job 120 мин, план 118:20.
