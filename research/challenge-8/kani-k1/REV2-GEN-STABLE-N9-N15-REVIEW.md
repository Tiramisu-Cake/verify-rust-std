# REV2 пакет 4 (N9, N11, N13, N15) · ревью

## R1

Независимое ревью (Claude, `smallsort-reviewer`) 2026-11-29 по [handoff](REV2-GEN-STABLE-N9-N15-HANDOFF.md) `c18e276be8` + `a2b0719c5d` и [заданию](REV2-GEN-STABLE-N9-N15-TASK.md). Пины по git: Std `18021b1cfcd6462f409f72cd21474565bdda3057` / tree `7b77180ebd25609ba0d2c95e3174c8a43d4de982`, sole parent `74be1fecb8`; Control `10b9b1002c` → `0dd22c688389a713685003562b3c445957944767` / tree `2fb76257982f0bc1b5b8d55e500d67196bea5831`, база `c15831a429`; review-trigger `fc08c80b9fb7f3399545b0550919513ce9d9e0fc`, тот же tree, sole parent `467af9cb8d`, detached. Пересчитаны и совпали: request `ce88f54b…` (2 817 977 байт), roster `b0cb36a8…`, bindings `1c81f8a4…`, bundle `81bafdb6…` (125 025 байт, `git bundle verify` rc 0, HEAD `18021b1cfc`, prerequisite `dab03cf510`, 49 коммитов без слияний), relay `c8b4c070…` как в пакете 3.

### Вердикт: GO_WITH_NITS

Блокеров и should-fix нет.

1. **Append-only.** Модуль +634 строки и check-cfg `core/Cargo.toml:93`; старый blob `5b49dc081e` (286 012 байт) — побайтный префикс нового `3b67523b0a` (308 545 байт); `smallsort.rs` `0b77c3dbb3`, `ptr/mod.rs` `9220ac5ab6`, `rev2_u64_n13.rs` не изменены. rustfmt `nightly-2026-11-19 --check` и `git diff --check` rc 0. В модуле нет `any`, `assume`, `unsafe`, `stub`, `ptr::`.
2. **Маршрут по pinned source.** При `len` 8–15 S8 пропускается, S4 `:310/:311`; fill `:329` (у N9 только справа); merge `:885/:918`; центр `:1034`.
3. **Литералы — независимая Python-симуляция** `sort4_stable`, `insert_tail`, `bidirectional_merge` без модели автора. u64: N9 `0x1f0→0x1f8`, N11 `0x7f0→0x7f8`, N13 `0x1ff0→0x1ff8`, N15 `0x7ff0→0x7ff8`, падает только `MULTIPLICITY`. Wide: метки по таблице, обмен меток 3 и m+1, падает только `STABLE_EQUAL_KEYS`, cross-half tie достижим. Центр у всех длин берётся из левой половины; сдвиг `:722` и drop `:362` не исполняются.
4. **Все 96 координат roster** совпали с исходником.
5. **Гейт сайтов** `check_n9_n15_copy_sites` и `_validate_n9_n15_properties`; синтетические отклонения в `test_results.py:1424`.
6. **Roster.** 8 plain, `check=None`, `replace=[]`, OB12, unwind36, `STOCK_PIPE`, 45 cfg; latest starts 71:00…94:55, план 118:20; `LIMITS`, `verify_z`, tool, base, fork, ref, `trigger_parent` как в пакете 3.
7. **YAML** к `c15831a429` — шесть имён; `TRIGGER_TREE_ENV` = `CH8_REV2_GEN_STABLE_N9_N15_TRIGGER_TREE`.
8. **Suite** в свежем клоне trigger, шкалы native и 60: rc 0, `135 + 140 = 275, disjoint`.
9. **Гигиена.** Четыре коммита: Tiramisu-Cake, `[skip ci]`, нет решётки перед цифрой, нет Co-Authored-By.

### Замечания (nit)

1. Локальный запас шага pins тонкий: у ревьюера при load 1,4–1,8 группы 70,8/80,2 с (native) и 71/83 с (60), экстраполяция на четыре шкалы около 610–620 с. Лимит 150 с на запуск соблюдается с запасом. **Координатор:** на CI шаг шёл около 117 с, для CI риск низкий; при следующем пакете — облегчить `test_pins_cli_rejects_changed_tree_with_matching_trailer_and_missing_pin`, лимит не поднимать.
2. Облегчение `test_results` (коммит 2, `test_results.py:2412–2460`) сужает перебор меток: все метки — у четырёх представителей групп, у остальных 34 исторических строк — первая, последняя и метка отказа; остальные проверки строк сохранены. Код якоря общий, строки исторические, новые N9–N15 покрыты своими тестами. Допустимо.

Остаточные риски: исполнение call sites выведено из исходника; путь со сдвигом в fill и правый остаток центра покрывают только опоры переноса.

NOT_RUN у ревьюера: `smallsort-session review check`; шкалы 1 и 5; `run.py pins/sources/finish/upload-gate`; `check_source_bindings` и `request.load` на реальном Std; скрипты автора (вместо них своя симуляция); cfg-on discovery; receipts пакета 3 и опор; Kani, CBMC, rustc, Cargo, CI.
