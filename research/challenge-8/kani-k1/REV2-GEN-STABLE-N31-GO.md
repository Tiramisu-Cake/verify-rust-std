# REV2 пилот нечётного слияния general Wide на N31 · GO

**GO** на один Ubuntu-прогон без повтора в `Tiramisu-Cake/kani`, Item 2, `proof_credit=NONE`. Решение координатора 2026-11-28; задание планера `1482986fec`. [Ревью R1](REV2-GEN-STABLE-N31-REVIEW.md) · [Handoff](REV2-GEN-STABLE-N31-HANDOFF.md)

- **Control.** `df868551b9aeb076666c89ebdfb81b748d30305a`, tree `9b64e7b30a5dc0460d8fef4a6976785e9ff3cb37`.
- **Trigger.** Новый коммит без `[skip ci]` с этим tree и единственным родителем `467af9cb8dba0e3be78a8d7d07672a1943c4806b`. `CH8_REV2_GEN_STABLE_N31_PILOT_TRIGGER_TREE` → `9b64e7b30a5dc0460d8fef4a6976785e9ff3cb37`.
- **Входы.** Std `0b3f4a9043`, request `2e485b59…`, roster `f1196725…`, bindings `89a27237…`, bundle `bb63afa1…`, stock Kani `9834c96ce9`; relay выключен.
- **Ожидание.** Три singleton Wide — actual Down, actual Up, транскрибированный нечётный центр — `VERIFIED/MATCHED`, exit 0. Пределы 120 с VT / 180 с cold / 4 GiB на корень. Риск VT для Up/Down высокий (запас на N32 — 17,8 и 21,7 с); при выходе из профиля пригодные слоты сохраняют исходы, проблемное направление остаётся открытым до отдельного решения о разбиении.
- **Окна.** Prepare 70 мин, job 120 мин.
