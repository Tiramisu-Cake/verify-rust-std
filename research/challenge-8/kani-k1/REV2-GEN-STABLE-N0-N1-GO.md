# REV2 пакет 1 (N0/N1) stable u64 и general Wide · GO

**GO** на один Ubuntu-прогон без повтора в `Tiramisu-Cake/kani`, Item 2, `proof_credit=NONE`. Решение координатора 2026-11-29; задание `d1f4dc9717` с [решением](REV2-GEN-STABLE-N0-N1-TASK-DECISION.md). [Ревью R2](REV2-GEN-STABLE-N0-N1-REVIEW.md) · [Handoff](REV2-GEN-STABLE-N0-N1-HANDOFF.md)

- **Control.** `8381f136c987521f30cb62225ae97d575eb53e08`, tree `ba5f993842f689b70160f62f3bd3b94036b14768` (поверх принятой правки self-test `e084889928`).
- **Trigger.** Новый коммит без `[skip ci]` с этим tree и единственным родителем `467af9cb8dba0e3be78a8d7d07672a1943c4806b`. `CH8_REV2_GEN_STABLE_N0_N1_TRIGGER_TREE` → `ba5f993842f689b70160f62f3bd3b94036b14768`.
- **Входы.** Std `91f79c40f4`, request `49c8f7ba…`, roster `4b887fbf…`, bindings `fe6b6a7d…`, bundle `dbcaaaed…`, stock Kani `9834c96ce9`; relay выключен.
- **Ожидание.** Четыре положительных корня `VERIFIED/MATCHED`, exit 0, cover возврата достигнут, cover компаратора не `SATISFIED`. Четыре контроля `FAILED/MATCHED`, exit 1, единственный отказ `GEN_N0_{STABLE_U64,WIDE}_FRAME` или `GEN_N1_{STABLE_U64,WIDE}_MULTIPLICITY`. Все на штатном pipe. Пределы 120 с VT / 180 с cold / 4 GiB на корень. Открытый слот не снимает результатов других.
- **Окна.** Prepare 70 мин, job 120 мин, восемь окон по 205 с, план 118:20.
