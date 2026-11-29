# REV2 пакет 3 (N6–N8, S4 FULL `u64`, stable N10) · GO

**GO** на один Ubuntu-прогон без повтора в `Tiramisu-Cake/kani`, Item 2, `proof_credit=NONE`. Решение координатора 2026-11-29; задание `56738f5c44`. [Ревью R1](REV2-GEN-STABLE-N6-N8-S4-REVIEW.md) · [Handoff](REV2-GEN-STABLE-N6-N8-S4-HANDOFF.md)

- **Control.** `c15831a429f5f637d36a428889fbde2169e5725c`, tree `c0b3aa7486d8096ed604bfede8546617379ba393`.
- **Trigger.** Новый коммит без `[skip ci]` с этим tree и единственным родителем `467af9cb8dba0e3be78a8d7d07672a1943c4806b`. `CH8_REV2_GEN_STABLE_N6_N8_S4_TRIGGER_TREE` → `c0b3aa7486d8096ed604bfede8546617379ba393`.
- **Входы.** Std `74be1fecb8`, request `e1e90945…`, roster `a521e1ca…`, bindings `d61d580e…`, bundle `77c7735b…`, stock Kani `9834c96ce9`; relay выключен.
- **Ожидание.** `GEN-S4-U64-R48-FULL` — `VERIFIED/MATCHED`, exit 0. Семь литеральных контролей (stable `u64` N6/N7/N8/N10, Wide N6/N7/N8) — `FAILED/MATCHED`, exit 1, единственный отказ `GEN_N{N}_STABLE_U64_MULTIPLICITY` или `GEN_N{N}_WIDE_STABLE_EQUAL_KEYS`. Все на штатном pipe. Пределы 120 с VT / 180 с cold / 4 GiB на корень.
- **Окна.** Prepare 70 мин, job 120 мин, восемь окон по 205 с, план 118:20.
