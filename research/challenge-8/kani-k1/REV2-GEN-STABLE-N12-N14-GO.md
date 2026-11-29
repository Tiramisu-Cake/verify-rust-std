# REV2 пакет 5 (stable `u64` N12 и N14) · GO

**GO** на один Ubuntu-прогон без повтора в `Tiramisu-Cake/kani`, Item 2, `proof_credit=NONE`. Решение координатора 2026-11-29; задание `36e8119533`. [Ревью R1](REV2-GEN-STABLE-N12-N14-REVIEW.md) · [Handoff](REV2-GEN-STABLE-N12-N14-HANDOFF.md)

- **Control.** `b5f33520f47b0055a1fb928054bedcf7f90532ea`, tree `d31b55264325f5dfab68d1fd960db7762f62dbea`.
- **Trigger.** Новый коммит без `[skip ci]` с этим tree и единственным родителем `467af9cb8dba0e3be78a8d7d07672a1943c4806b`. `CH8_REV2_GEN_STABLE_N12_N14_TRIGGER_TREE` → `d31b55264325f5dfab68d1fd960db7762f62dbea`.
- **Входы.** Std `d79b660757`, request `5bcbcd86…`, roster `3f71039f…`, bindings `096f6b10…`, bundle `af35366b…`, stock Kani `9834c96ce9`; relay выключен.
- **Ожидание.** Два литеральных контроля stable `u64` N12 и N14 — `FAILED/MATCHED`, exit 1, единственный отказ `GEN_N{N}_STABLE_U64_MULTIPLICITY`. На штатном pipe. Пределы 120 с VT / 180 с cold / 4 GiB на корень.
- **Окна.** Prepare 70 мин, job 120 мин, два окна по 205 с, план 97:50.
- **Шаг pins.** Локальная сумма около 600 с принята по запасу на CI (nit 1 ревью).
