# REV2 пакет D general Wide и stable u64 на N27–N28 · GO

**GO** на один Ubuntu-прогон без повтора в `Tiramisu-Cake/kani`, Item 2, `proof_credit=NONE`, после завершения run C `46219279472` (одна полоса). Решение координатора 2026-11-29; задание планера `99e2cb6ffc`. [Ревью R2](REV2-GEN-STABLE-N27-N28-REVIEW.md) · [Handoff](REV2-GEN-STABLE-N27-N28-HANDOFF.md)

- **Control.** `d31d024d8a74e9fcc5f548342569e4d0c8524ad8`, tree `976c7f5270c5fa49a5f87a98c13290be4e617b75`.
- **Trigger.** Новый коммит без `[skip ci]` с этим tree и единственным родителем `467af9cb8dba0e3be78a8d7d07672a1943c4806b`. `CH8_REV2_GEN_STABLE_N27_N28_TRIGGER_TREE` → `976c7f5270c5fa49a5f87a98c13290be4e617b75`.
- **Входы.** Std `65ba601cc3`, request `1acd8bd9…`, roster `5494e61d…`, bindings `f3efc9fd…`, bundle `42da4254…`, stock Kani `9834c96ce9`; relay выключен.
- **Ожидание.** Четыре литеральных контроля (Wide и stable `u64` для N28, N27) — `FAILED/MATCHED`, exit 1, единственный отказ `GEN_N{N}_WIDE_STABLE_EQUAL_KEYS` или `GEN_N{N}_STABLE_U64_MULTIPLICITY`. Все на штатном pipe. Пределы 120 с VT / 180 с cold / 4 GiB на корень. Открытый слот одной длины не снимает результатов другой.
- **Окна.** Prepare 70 мин, job 120 мин, план 104:40, measure 20 мин.
- **Условие.** Если результат C даст замечание, относящееся к D, GO приостанавливается до его разбора.
