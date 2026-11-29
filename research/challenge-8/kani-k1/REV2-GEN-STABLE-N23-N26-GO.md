# REV2 пакет C general Wide и stable u64 на N23–N26 · GO

**GO** на один Ubuntu-прогон без повтора в `Tiramisu-Cake/kani`, Item 2, `proof_credit=NONE`, после завершения run B `46214349904` (одна полоса). Решение координатора 2026-11-29; задание планера `5d0caa8dc1`. [Ревью R2](REV2-GEN-STABLE-N23-N26-REVIEW.md) · [Handoff](REV2-GEN-STABLE-N23-N26-HANDOFF.md)

- **Control.** `32d86a3491cd5b75b3b0c3c0a0bae315b58dadb0`, tree `c78adc1f2b31ad999694b2663e216530255b6763`.
- **Trigger.** Новый коммит без `[skip ci]` с этим tree и единственным родителем `467af9cb8dba0e3be78a8d7d07672a1943c4806b`. `CH8_REV2_GEN_STABLE_N23_N26_TRIGGER_TREE` → `c78adc1f2b31ad999694b2663e216530255b6763`.
- **Входы.** Std `49d889f883`, request `ea6cad98…`, roster `297c03d7…`, bindings `8d3d610f…`, bundle `6fcbc0a0…`, stock Kani `9834c96ce9`; relay выключен.
- **Ожидание.** Восемь литеральных контролей (Wide и stable `u64` для N26, N25, N24, N23) — `FAILED/MATCHED`, exit 1, единственный отказ `GEN_N{N}_WIDE_STABLE_EQUAL_KEYS` или `GEN_N{N}_STABLE_U64_MULTIPLICITY`. Все на штатном pipe. Пределы 120 с VT / 180 с cold / 4 GiB на корень. Открытый слот одной длины не снимает результатов других длин.
- **Окна.** Prepare 70 мин, job 120 мин, план 118:20.
- **Условие.** Если результат B даст замечание, относящееся к C, GO приостанавливается до его разбора.
