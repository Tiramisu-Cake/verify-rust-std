# REV2 закрытие general Wide и stable u64 на N31 · GO

**GO** на один Ubuntu-прогон без повтора в `Tiramisu-Cake/kani`, Item 2, `proof_credit=NONE`. Решение координатора 2026-11-29; задание планера `8e81e3af12`. [Ревью R1](REV2-GEN-STABLE-N31-CLOSURE-REVIEW.md) · [Handoff](REV2-GEN-STABLE-N31-CLOSURE-HANDOFF.md)

- **Control.** `0c9e93adf1535a3e4baa347f0f15c025571d0feb`, tree `25f0d0277d8846ce8e93b791a3083cba96afb180`.
- **Trigger.** Новый коммит без `[skip ci]` с этим tree и единственным родителем `467af9cb8dba0e3be78a8d7d07672a1943c4806b`. `CH8_REV2_GEN_STABLE_N31_CLOSURE_TRIGGER_TREE` → `25f0d0277d8846ce8e93b791a3083cba96afb180`.
- **Входы.** Std `7fa6113ff5`, request `752db147…`, roster `16c81e23…`, bindings `eeb15557…`, bundle `55f7f9c8…`, stock Kani `9834c96ce9`; relay выключен.
- **Ожидание.** Три Check `u64` (Down, Up, нечётный центр) — `VERIFIED/MATCHED`, exit 0. Контроль stable `u64` N31 — `FAILED/MATCHED` с единственным отказом `GEN_N31_STABLE_U64_MULTIPLICITY`; контроль Wide N31 — `FAILED/MATCHED` с единственным отказом `GEN_N31_WIDE_STABLE_EQUAL_KEYS`. Все на штатном pipe. Пределы 120 с VT / 180 с cold / 4 GiB на корень. Риск — RSS контроля Wide на штатном pipe (оценка 3,23 GiB); при выходе из профиля пригодные слоты сохраняют исходы, relay возможен только отдельным решением.
- **Окна.** Prepare 70 мин, job 120 мин.
