# Перепись классов UB для #733 на голове N8 · handoff

**READY_FOR_REVIEW** (итог run `47650109015` и доработка 2 — критерий якорей: [раздел](#доработка-2-якоря-по-множеству-упавших-проверок); доработка 1 — хэши прошлой сводки: [раздел](#доработка-1-хэши-прошлой-сводки-в-carry)) · `proof_credit=NONE` · ledger **Item 2** · [задание](UB-CENSUS-733-N8-TASK.md) (g0 `919a2c6fb1`) · [перепривязка и ожидания по строкам](UB-CENSUS-733-N8-CLASSIFY.md) · прежняя перепись: [handoff](UB-CENSUS-733-HANDOFF.md), [разбор](UB-CENSUS-733-CLASSIFY.md)

Cargo, rustc, Kani и CBMC локально не запускались. Push, dispatch, изменений Actions variables и публикаций не было. Локально — Git, статическая сверка, rustfmt, синтетические тесты (в том числе от `nobody`) и проверка `carry` на настоящей сводке `791b83df97`. В трекере только чтение: `gh api` голов трёх PR.

## Что получится после прогона

Один run, 24 jobs, только `ubuntu-24.04`. Каждый вызов Kani идёт через `scripts/run-kani.sh` кандидата `ba127f03ae`. Тот же скрипт и тот же пин, что у `791b83df97`: `scripts/` и `tool_config/` между головами не менялись.

| Что | Jobs | Harness |
| --- | --- | --- |
| **V2b** (= V2' задания) | 12: 4 стандартные партиции × 3 шарда, `V2b-p1s1` … `V2b-p4s3` | все 255 |
| **U, V0, V1, U2**, подмножество | по 2: `U-s1`, `U-s2`, … `U2-s2` | 16: 11 затронутых + 5 якорей |
| pr752-контроли под `kani_smallsort_controls` | второй вызов в `U-s2`, `V0-s2`, `V1-s2`, `U2-s2`, `V2b-p4s3` | `rejects_insert_tail_equal_begin_u64`, `n8_fallback_corrupt_low_bit` |
| Контроли «флаг ловит» | 1: `controls v2b` на overlay `14ac8cfc3a` | `v2b-off`, `v2b-V2b` |
| Discovery на пине | 1 | `kani list` новой головы, сверка с 255 |
| gate, aggregate | 2 | — |

Ресурсы всех вызовов одинаковые: `--jobs=1`, кап 13 GiB на группу процессов CBMC (CBMC + решатель), memguard 1 GiB, таймаут harness 600 с. Это режим попытки 3. Он не повторяет потерь попытки 2 (два CBMC по 6 GiB). Если строка всё же упрётся в кап, это `OOM_CAP` с пиком ≥ 13 GiB, а не догадка.

Затем локально, командой ниже, `census.py carry` собирает итог 255 × 5. Строки V2b, подмножества и контролей берутся из этого run. Остальные 239 строк каждой из U, V0, V1, U2 — из прошлой переписи `791b83df97`. В каждой строке CSV есть `std_source` (коммит Std, на котором она измерена), `row_origin` (`this run` / `carried`) и `carried_from` (run-источник). Якоря сверяются автоматически.

## Набор harness

Список выведен из кода `ba127f03ae`. Дифф `791b83df97..ba127f03ae` — три файла `library/`: `smallsort.rs` (+45/−2), `verify.rs` (+9), новый `verify/fallback_n8.rs`.

### Затронутые (11)

Затронут harness, у которого в goto-модели меняется код. Новый код — это клаузы `insert_tail` (`requires`/`ensures` N8, `modifies` через `insert_tail_modifies_len`) и модуль `fallback_n8`. Клаузы попадают в модель только через замыкания контракта, то есть только в режимах Check и Replace для `insert_tail`.

| Harness | Режим `insert_tail` | Почему затронут |
| --- | --- | --- |
| `fallback_n8::n8_leaf_r1_check` … `_r7_check` (7, новые, contract) | Check | новые harness |
| `fallback_n8::n8_fallback_original` (новый, standard) | Replace | новый harness, `stub_verified(insert_tail)` |
| `helper_contracts::insert_tail_safety_u64_tail1_to4_backing5` | Check | `proof_for_contract(insert_tail)`: новая форма длины в `modifies`, новые (для function item — константные) `requires`/`ensures` |
| `insert_tail_contracts::insert_tail_safety_u64_backing17_tail1_to7` | Check | то же |
| `insert_tail_contracts::insert_tail_safety_u64_backing17_tail8_to15` | Check | то же |

Других `proof_for_contract(insert_tail)` и `stub_verified(insert_tail)` в 255 нет (`git grep` по `verify/`). Ещё два потребителя `stub_verified(insert_tail)` стоят под `#[cfg(kani_smallsort_controls)]` и в 255 не входят: `helper_contracts::rejects_insert_tail_equal_begin_u64` и `fallback_n8::n8_fallback_corrupt_low_bit`. Они идут отдельным вызовом (см. «pr752-контроли»). `stub_verified(insert_tail_profile)` (`merge/profiles.rs:389`, тоже под controls) подменяет обёртку, `insert_tail` там не вызывается.

### Почему остальные 244 не затронуты

У остальных harness нет `proof_for_contract`/`stub_verified` на `insert_tail`. `run-kani.sh` всегда передаёт `--no-assert-contracts` (`scripts/run-kani.sh:231, 315`). Проверено по исходнику Kani всех четырёх ревизий: пин `87c87010ed`, V1 `4caf097d84`, U2 `b66a0ebef3`, V2b `d712dc7880`. `contracts.rs`, `reachability.rs` и `kani_macros` у них побайтно одинаковы с пином.

1. `FunctionWithContractPass::contract_mode` (`contracts.rs:583–599`): функция с контрактом, которая не цель Check и не цель Replace, при `assert_contracts == false` получает `ContractMode::Original`.
2. В режиме Original `mark_unused` (`contracts.rs:684–690`) отмечает все четыре замыкания контракта: recursion, check, replace, assert. `transform` очищает тело каждого до `TerminatorKind::Unreachable` (`contracts.rs:367–372`). Переменная режима — константа 0 (`set_mode`), то есть исполняется ветка `_ => { original body }`.
3. Проход контрактов — stub-проход. Он добавлен раньше `ValidValuePass` и `UninitPass` (`transform/mod.rs:120` против `:126`, `:138/139`). Сбор достижимых элементов идёт по уже преобразованным телам (`reachability.rs:174`, `self.transformer.body_ref`). Поэтому `tail_pre`, `tail_snapshot`, `tail_post`, `insert_tail_modifies_len` и статики `fallback_n8` из незатронутого harness недостижимы. Они не попадают ни в goto-модель, ни в инструментовку U/V, ни в глобальный анализ delayed UB у U2.
4. Тело `insert_tail` (ветка Original) побайтно прежнее: `smallsort.rs:704–741` на новой голове равно `:661–698` на старой. То же для `insertion_sort_shift_left` и всех прочих функций, кроме двух клауз-функций.

**Что всё же меняется в модели незатронутых.** В мёртвых ветках `match` тела `insert_tail` создаются четыре замыкания: те же захваты (`begin`, `tail`, `is_less`), но другие типы и пустые (`Unreachable`) тела. Ветки мёртвые: режим — константа. Свойства, которые инструментовка поставит на создание этих замыканий, недостижимы и не могут упасть. Число свойств (`n_properties`) может отличаться на единицы. Поэтому `n_properties` в сверке якорей показывается, но не сравнивается. Исход и первая упавшая проверка от этого не зависят. Эмпирически это проверяют якоря.

**Пункт 3 задания** (пересчёт всех 255 для U/V0/V1/U2) не нужен: обоснование держится для всех ревизий Kani переписи. Если якорь разойдётся, `carry` вернёт 3 — это сигнал на стоп и пересмотр.

### Якоря (5)

Прежние harness, которые доходят до настоящего `insert_tail` через `insertion_sort_shift_left`. Микс исходов прошлой переписи:

| Якорь | Маршрут до `insert_tail` | U | V0 | V1 | U2 |
| --- | --- | --- | --- | --- | --- |
| `helper_contracts::insertion_safety_u64_len2` (contract) | Check `insertion_sort_shift_left` → `insert_tail` (Original) | VERIFIED* | UNSUPPORTED | VERIFIED | VERIFIED* |
| `merge::fallback_sorted_permutation_u64_n7` | `small_sort_fallback` → `insertion_sort_shift_left` | VERIFIED | UNSUPPORTED | VERIFIED | VERIFIED |
| `merge::drop_fallback_drop_count_n8` | `insertion_sort_shift_left` или `small_sort_fallback` | UNSUPPORTED | UNSUPPORTED | VERIFIED | VERIFIED |
| `network::network_correctness_u8_n10` | `small_sort_network` → `sort9_optimal` → `insertion_sort_shift_left(…, 9)` (`smallsort.rs:405`) | UNSUPPORTED | UNSUPPORTED | VERIFIED | **FAILED** (SELECT) |
| `types::sorted_permutation_traits_fallback_cell_u8_n0_to2` | `Cell<u8>` → fallback → `insertion_sort_shift_left` | UNSUPPORTED | UNSUPPORTED | VERIFIED | **FAILED** (CLOSURE) |

\* строка попытки 3 (`--jobs=1`, 13 GiB). Остальные прежние строки U/U2 — из попытки 2 (`--jobs=2`, 6 GiB), V0/V1 — из попытки 1 (`--jobs=2`, 13 GiB). На исход это не влияет: у этих строк нет OOM/TIMEOUT, пики 0,05–2,5 GiB (у `len2` — 6,3/6,8 GiB). Сверяются 20 пар (5 × U, V0, V1, U2). V2b на якорях с прошлой V2 не сравнивается как якорь: это другой Kani. Изменения исхода V2 → V2b выводятся отдельным списком.

**Критерий сверки** (`census.py carry`). Совпадают категория исхода (`VERIFIED`, `FAILED`, `UNSUPPORTED`, …, `OOM_CAP`/`OOM_GUARD`), `failed_id`, `failed_class`, `failed_description` и место первой упавшей проверки после карты строк (`configs.json → std.previous.line_map`). Результат: `MATCH`, `MISMATCH` или `NO_RESULT` (TIMEOUT/OOM/NOT_RUN на новой голове). Любой не-MATCH даёт код выхода 3 и стоп.

## Слои и идентичности

| Слой | Commit | Tree | Parents / дельта |
| --- | --- | --- | --- |
| Std кандидат (census) | `ba127f03ae0e850257ffa8f280a82c53b784b289` | `d86ab26b91860be1619448d8189dd031469f7d06` | `791b83df97`; голова verify-rust-std#752 |
| Std overlay контролей **M8** | `14ac8cfc3a8ad883e52508e7442e69181fd5d211` | `73816ff6ec1498d09d5f1ef12e1b125307d59a7b` | `ba127f03ae`; `A ub_census.rs` (blob `be89758eb1`, тот же, что в `0c101b2d39`), `M smallsort.rs` (те же 5 строк в конце файла, сдвига строк нет) |
| Инструменты, копия **W8a** | `76d8979a0e1f04408206edda68772614271d07d8` | `1b72da54a0e913788270a0e82c01a2e91c568077` | M8; `ch8-ub-census/` и workflow побайтно из `813e810a6f` (W5 прошлой переписи) |
| Инструменты N8 **W8b** | `efdd64b2702c94833294fa575dd176998465ca9a` | `0d5b84b7d70378f1213b4641b8d111d0e53ebe2d` | W8a; только `ch8-ub-census/` и `.github/workflows/ch8-ub-census.yml`; `go=false`; `[skip ci]`; голова ветки `ci/ch8-ub-census-20261206` |
| Trigger **T8**, локально | `2365183d9186766e6fdc89444101e95c50c7f1a9` | `a09c9cf219bdca343eb7ab954cf26df42992fe32` | W8b; только `RUN-REQUEST.json`: `go` false→true, `attempt` 0→1; без `[skip ci]`; ветка `local/ch8-ub-census-trigger-20261206` |
| Kani pin (U, V0, A, discovery) | `87c87010eda7797d7fa14033ca68bcbe17184a63` | `dc193aee93…` | из `tool_config/kani-version.toml` кандидата, без изменений |
| Kani V1 | `4caf097d845ae8b859a18c4327b3694efd6f743a` | `082872b48f…` | без изменений, ветка `ch8-ub-census/v1` (уже в форке) |
| Kani U2 | `b66a0ebef349d092f381c4f5a1048c6e3641e242` | `1a7ae86bee…` | без изменений, ветка `ch8-ub-census/u2` (уже в форке) |
| Kani **V2b** (= V2'), локально | `d712dc78802392b35eab554bb65feed046a9437d` | `5dd88b550f2ded4997afed0bd51f3b761784d5de` | octopus: V1 `4caf097d84`, kani5234 `48bb291524`, kani5235 `7669852f4d`; `[skip ci]`; ветка `ch8-ub-census/v2b-20261206` в `/root/kani-ub-census-tool-20261202` |

- **V2b.** Дельта V1→V2b побайтно равна объединению дельт обоих PR от `8c6dba5935`. Синтетическое дерево — V1 плюс `git diff 8c6dba5935 48bb291524` и `git diff 8c6dba5935 7669852f4d` во временном индексе — равно `5dd88b550f`. Пересечения файлов между PR нет. `Cargo.lock` и `rust-toolchain.toml` PR не трогают. Base обоих по-прежнему `8c6dba5935`. Относительно прежней V2 `59ef3a579c` меняются только `kani-compiler/.../rvalue.rs` (kani5234: `BinOp::Cmp` убран из приведения `bool`) и два файла тестов kani5235. Головы на 2026-12-06 (`gh api`, только чтение): 5196 → `1c6e63b1f7` (open), 5234 → `48bb291524` (open), 5235 → `7669852f4d` (open).
- **Почему V2b на всех 255.** Строк этой ревизии Kani в прошлой переписи нет, а перенос строк чужого Kani `carry` запрещает (проверка `kani_commit`). Прежние строки V2 остаются только как сравнение в колонках `n8_prev_*` (`configs.json → configs.V2b.replaces = "V2"`).
- **U2.** Голова kani5196 не сдвинулась, U2 = `b66a0ebef3` без изменений. Перед T8 сверить снова (порядок запуска, шаг 1).
- **Контроли «флаг ловит».** Новый job только для V2b: на M8, `v2b-off` и `v2b-V2b`, корни `valid_char_stable_n09` и `_corrupt` (`ub_census.rs:70`). pin, v1 и u2 переиспользуются из `46909974898`. Kani тот же, `ub_census.rs` — тот же blob, строка модуля та же. Маршруты контролей (`sort4` ×2, вставка хвоста через `small_sort_general_with_scratch` → `insert_tail` в режиме Original, `bidirectional_merge`) доходят до `insert_tail` только в режиме Original, а его тело прежнее. `carry` переносит их строки и вердикты с проверкой Std `0c101b2d39` и Kani-коммита.
- Автор и коммиттер новых коммитов — `Tiramisu-Cake <igkharin@gmail.com>`. Знака решётки перед цифрой нет. M8, W8a, W8b, V2b — с `[skip ci]`. T8 — без него, намеренно.
- Worktrees: [Std](/root/verify-rust-std-ub-census-20261206) (ветки `ci/ch8-ub-census-20261206`, `local/ch8-ub-census-trigger-20261206`), [Kani](/root/kani-ub-census-tool-20261202) (`ch8-ub-census/v2b-20261206`).

## Что изменено в инструментах (W8a → W8b)

`git -C /root/verify-rust-std-ub-census-20261206 diff 76d8979a0e efdd64b270`: 16 файлов.

1. **`configs.json`.**
   - `std`: census `ba127f03ae`, control M8 и его дельта, `harness_count: 255`.
   - `std.previous`: коммит, дерево и control-коммит `791b83df97`, файл и SHA-256 прежнего списка (`407c5747…8d0f`), SHA-256 итоговой сводки прошлой переписи (`e7017416…1710`) и карта строк.
   - Конфигурация `V2` заменена на `V2b` (Kani `v2b`, `replaces: "V2"`).
   - Ресурсы `census`: `jobs 1`, `rss_cap_kib 13631488`, `shards 3`.
   - `controls.jobs`: только `v2b`.
   - Новый блок `pr_controls`: два корня, `rustflags` и ожидаемый отказ каждого (описание, файл, диапазон строк).
2. **`harnesses.tsv`:** 255 = прежние 247 + 7 листов (contract) + `n8_fallback_original` (standard). Имена и виды сверены с Ubuntu-логами `47588539110`: p2 — 187 standard, p4 — 68 contract. Прежний список лежит в `previous/harnesses-791b83df97.tsv` и тоже входит в gate.
3. **Подмножество** (`run.census_subset`): `configs`, `affected`, `anchors`, `shard_size`.
   - `check_subset`: каждый harness, новый на голове, обязан быть в `affected`; якорь обязан иметь прежнюю строку; пересечений и повторов нет.
   - План `<config>-s<k>`, prepare `--subset-shard`, в `request.json` у каждого harness есть `role` и стандартная партиция.
   - В aggregate: `subset_identity` (конфигурация, роли, ресурсы = census), NOT_RUN достраиваются только по списку подмножества, покрытие — 16.
   - В CSV добавлена колонка `role`.
4. **pr752-контроли** (`run.pr_controls`).
   - Gate помечает `prc: yes` последний job каждой конфигурации.
   - Workflow после основного вызова этого job готовит `<config>-prc` (`prepare --pr-controls`) и запускает его тем же `run-invocation.sh`.
   - `run-invocation.sh` ставит `RUSTFLAGS=--cfg kani_smallsort_controls` только при `request.rustflags`. Сначала он проверяет, что `kani_build` уже на нужном коммите и `target/kani/bin/kani-driver` собран. Тогда `run-kani.sh` пропускает сборку (`check_binary_exists`), и флаг не попадает в `cargo build-dev` Kani. Иначе вызов не стартует: `run-kani.exit = no-prior-kani-build`, строки NOT_RUN. Посторонний `RUSTFLAGS` окружения по-прежнему снимается.
   - kani-driver добавляет `RUSTFLAGS` к каждому rustc своей сборки std (`call_single_file.rs:321`). Это документированный путь контролей (`verify.rs:82–85`).
   - Вердикт `pr_control_verdicts`: `MATCH` — FAILED, и каждая упавшая не-unsupported проверка — ожидаемая; `FLAG_NOT_WORKING` — только unsupported; иначе `MISMATCH`. В сводке это отдельная таблица, census-счёт их не включает.
5. **`census.py carry`** — новая подкоманда, работает после run, локально.
   - Проверки: SHA-256 прежней сводки и прежнего списка; `cross_run_ok` обеих сводок; прежний список ⊂ нового; каждая переносимая строка — Std `791b83df97`, Kani-коммит и флаги своей конфигурации, `identity_ok=true`; каждая новая на голове строка измерена в этом run.
   - Сверка якорей, колонки `std_source`, `row_origin`, `carried_from`, `n8_prev_*`, `anchor_verdict`.
   - Перенос контролей pin/v1/u2.
   - Выход: `carry.json`, `ub-census.csv`, `SUMMARY.md`.
   - Код выхода: 3 при расхождении якоря, 1 при проблеме идентичности, иначе 0.
6. **База A** (`baseline-a/a.tsv`, SHA-256 `cc3b3e06…9640`) — из четырёх Ubuntu-логов `47588539110`: p1 `145889220303`, p2 `145889220226`, p3 `145889220266`, p4 `145889220234`. Все 255 VERIFIED, MISSING нет, сумма VT 6817 с. Прежняя A перенесена в `previous/`. `baseline_a.py`: число harness A в тексте берётся из файла, умолчания — V2b и новая A.
7. **Workflow:** ветка `ci/ch8-ub-census-20261206`, `STD_CENSUS_SHA`/`STD_CONTROL_SHA` новые, prepare умеет `mode == subset`. Шаг Run — 260 мин, шаг pr752-контролей — 50 мин, job — 345 мин. Проверка identity/`COMPLETE`/`NOT_RUN == 0` идёт по обоим вызовам job.
8. `final-with-a.sh` удалён (он для reuse-схемы `791b83df97`). Вместо него `final-n8.sh`.

`kani.yml` форка не тронут. Fork main не синхронизируется. `cbmc_wrap.py`, `pack-outputs.sh` и `known-issues.json` не менялись.

## Конфигурации и точный argv

Шаблон прежний (`<out>` — каталог вызова в `$RUNNER_TEMP/census/<id>`):

```
head/scripts/run-kani.sh --path $GITHUB_WORKSPACE/head --kani-args \
  --harness <H1> … --harness <Hn> --exact --jobs=1 --output-format=terse \
  <флаги конфигурации> --harness-timeout 600s \
  -Z export-json --export-json <out>/export.json --output-into-files
```

`run-kani.sh` разворачивает его в `kani verify-std -Z unstable-options ./library -Z function-contracts -Z mem-predicates -Z float-lib -Z c-ffi -Z loop-contracts -Z quantifiers -Z stubbing --no-assert-contracts <хвост> --cbmc-args --object-bits 12`.

| Код | Kani | Флаги | Окружение `run-kani.sh` | Jobs |
| --- | --- | --- | --- | --- |
| U | pin | `-Z uninit-checks` | штатное | `U-s1`, `U-s2` (+ `U-prc`) |
| V0 | pin | `-Z valid-value-checks` | штатное | `V0-s1`, `V0-s2` (+ `V0-prc`) |
| V1 | V1 | `-Z valid-value-checks` | `KANI_TOML_FILE=<out>/kani-version.toml`, `KANI_REPO_URL=https://github.com/Tiramisu-Cake/kani.git` | `V1-s1`, `V1-s2` (+ `V1-prc`) |
| V2b | V2b | `-Z valid-value-checks` | то же | `V2b-p1s1` … `V2b-p4s3` (+ `V2b-prc`) |
| U2 | U2 | `-Z uninit-checks` | то же | `U2-s1`, `U2-s2` (+ `U2-prc`) |

`<config>-prc`: тот же argv с двумя корнями (`--harness …::helper_contracts::rejects_insert_tail_equal_begin_u64 --harness …::fallback_n8::n8_fallback_corrupt_low_bit`) и `RUSTFLAGS='--cfg kani_smallsort_controls'` в окружении `run-kani.sh`. Контроли V2b: `v2b-off` (без флага) и `v2b-V2b` — тот же шаблон на M8.

Состав шардов подмножества (порядок `harnesses.tsv`, round-robin):
- `*-s1`: `n8_fallback_original`, `n8_leaf_r2`, `r4`, `r6`, `insert_tail_safety_u64_tail1_to4_backing5`, `…_backing17_tail1_to7`, якоря `drop_fallback_drop_count_n8`, `network_correctness_u8_n10`;
- `*-s2`: `n8_leaf_r1`, `r3`, `r5`, `r7`, якорь `insertion_safety_u64_len2`, `…_backing17_tail8_to15`, якоря `fallback_sorted_permutation_u64_n7`, `sorted_permutation_traits_fallback_cell_u8_n0_to2`.

## Ожидания по строкам до прогона

Подробно — [раздел 3 разбора](UB-CENSUS-733-N8-CLASSIFY.md#3-не-verified-строки-нового-набора-ожидания-до-прогона). Кратко:

| Строки | U | V0 | V1 | V2b | U2 |
| --- | --- | --- | --- | --- | --- |
| 7 листов `n8_leaf_r*_check` | UNSUPPORTED (kani#3300, вызов `fn`-указателя `LtU64::CMP`) | UNSUPPORTED (`copy_nonoverlapping`, kani3762) | VERIFIED | VERIFIED | UNSUPPORTED (kani#3300) |
| `n8_fallback_original` | VERIFIED, неуверенно | VERIFIED или UNSUPPORTED | VERIFIED | VERIFIED | VERIFIED, неуверенно |
| 3 прежних Check `insert_tail` | VERIFIED, как раньше | UNSUPPORTED, как раньше | VERIFIED | VERIFIED | VERIFIED, как раньше |
| 5 якорей | как в таблице якорей (MATCH) | MATCH | MATCH | — | MATCH |
| 247 прежних в V2b | — | — | — | ≈ V2: 238 VERIFIED, ≤ 9 TIMEOUT, FAILED нет | — |
| `rejects_insert_tail_equal_begin_u64` | MATCH | MATCH | MATCH | MATCH | MATCH |
| `n8_fallback_corrupt_low_bit` | MATCH | MATCH или FLAG_NOT_WORKING | MATCH | MATCH | MATCH |
| Контроли V2b | — | — | — | off: оба VERIFIED; on: MATCH (мутант — 2 проверки на `ub_census.rs:70`) | — |

Итог после `carry`, если ожидания сбудутся:
- U ≈ 37 VERIFIED (прежние 36 + `n8_fallback_original`), 196 UNSUPPORTED (+7 листов), 11 TIMEOUT, 11 OOM_CAP;
- U2 ≈ 71 VERIFIED, 76 FAILED, 46 UNSUPPORTED (+7), 33 TIMEOUT, 23 OOM_CAP, 6 OOM_GUARD;
- V0 ≈ 14–15 VERIFIED, 240–241 UNSUPPORTED;
- V1 ≈ 245 VERIFIED, 10 TIMEOUT.

Перенесённые строки — это прежние TIMEOUT/OOM, их пересчёт не запрашивался.

**Стоп-условия:** не-MATCH якоря (`carry` → 3); не-unsupported FAILED вне известных групп (ITER, SELECT, ARGBUF, CLOSURE, kani#5181) на инициализированных или валидных данных, в том числе у V2b и у pr752-контроля с `MISMATCH` из-за UB-проверки. В этих случаях — сообщение координатору без дальнейших выводов.

## Длительность, оценка

Прокси — VT тех же harness в прошлой переписи (V2 для V2b) и A для новых.

| Job | VT по прокси | Wall, оценка | Худший случай |
| --- | --- | --- | --- |
| `V2b-p*s*` (21–22 harness) | 14–51 мин (у трёх шардов 2–3 прежних TIMEOUT) | 25–65 мин: сборка Kani 4–5 мин и компиляция std | 22 × 600 с = 220 мин + ≈ 15 мин при шаге 260 мин |
| `U/V0/V1/U2-s*` (8) | 4–13 мин | 15–30 мин | 80 мин |
| `+ <config>-prc` | 2 корня, компиляция std под cfg | +10–15 мин | шаг 50 мин |
| `controls v2b` | 4 корня по 20–50 с | 25–40 мин | 220 мин |
| `discover` | `kani list` | 40–70 мин | 150 мин |

24 job при лимите 20 одновременных: 4 ждут первых освободившихся. Весь run — около 1,5–2 ч, 15–20 runner-часов. Минуты публичного форка не тарифицируются. Худшая граница — около 4,5 ч.

## Команда финальной сводки

После завершения run `<RUN_ID>`, из Std-worktree на ветке `local/ch8-ub-census-n8-anchor-sets` (W8d `c17e9209c9`, [доработка 2](#доработка-2-якоря-по-множеству-упавших-проверок); поверх W8c `8cea0b6679`, [доработка 1](#доработка-1-хэши-прошлой-сводки-в-carry)): на W8b/T8 `carry` не сверяет хэши `aggregate.json` и `summaries.json` прошлой сводки.

```
cd /root/verify-rust-std-ub-census-20261206
bash ch8-ub-census/final-n8.sh <RUN_ID> \
  /root/ch8-artifacts/ub-census-final-46949698771/summary \
  /root/ch8-artifacts/ub-census-n8-<RUN_ID>
```

Что делает скрипт:
- качает `ub-census-*` этого run с записью API;
- запускает `aggregate` этого run с новой A и `baseline_a.py report`, результат — `<out>/run/`;
- запускает `carry` против прошлой сводки (её SHA-256 сверяется с `configs.json`), результат — `<out>/final/`;
- запускает `report` на итоге.

Итог — `<out>/final/SUMMARY.md` (счёт 255 × 5 с разбивкой this run/carried, якоря, строки новой головы, изменения исхода против прошлой переписи, контроли, не-VERIFIED), `ub-census.csv` и `carry.json`. Код выхода 3 — расхождение якоря, стоп. Выходной каталог должен быть новым. Прошлую сводку при отсутствии можно восстановить из ветки 2026-12-02: `final-with-a.sh 46949698771` на `813e810a6f`.

## Локальные проверки

- **Синтетика.** `test_census.py` — 63 теста OK, 3 прогона подряд и от `nobody` (там 2 теста, которым нужен git-репозиторий, пропущены). `test_baseline_a.py` — 3 OK. Прежние тесты переведены на V2b, 255 и ресурсы `--jobs=1`; механика reuse и retry проверяется на своих запросах. Новое:
  - **`SubsetTests`**:
    - закоммиченный запрос: 11 + 5, 8 новых ⊂ affected, якоря ⊂ прежнего списка, план из восьми job по 8;
    - prepare подмножества: роли, партиции, ресурсы, TOML U2; чужой шард и конфигурация → 2;
    - prepare pr752-контролей: `kind`, `rustflags`, корни; конфигурация вне `pr_controls` → 2;
    - ожидаемые строки контролей сверены с исходником `ba127f03ae`;
    - 12 негативных случаев выбора, плюс «якорь без прежней строки».
  - **`PrControlTests`**: MATCH, MATCH с unsupported, MISMATCH с лишней UB-проверкой, FLAG_NOT_WORKING, чужая строка или описание, TIMEOUT.
  - **`RustflagsGuardTests`**: без прежней сборки и с чужим коммитом `kani_build` вызов не стартует и `RUSTFLAGS` не выставлен; с собранным тем же коммитом `run-kani.sh` получает ровно `--cfg kani_smallsort_controls`, посторонний `RUSTFLAGS` снят.
  - **`SubsetAggregateTests`**:
    - полный run по закоммиченному запросу: покрытие U/V0/V1/U2 = 16, V2b = 255; 10 строк pr752-контролей вне счёта; таблицы Sources и pr752;
    - пропавший шард даёт 8 NOT_RUN только своих harness;
    - чужая роль, `jobs`, кап, harness вне списка, чужие `rustflags` → нарушение идентичности.
  - **`LineMapTests`**: хунки равны `git diff -U0`; изменённые файлы `library/` — ровно эти три; пары `782→825`, `790→833`, `914→957`, `637→663`, `659→702`, `621`/`658` → `CHANGED`.
  - **`CarryTests`**:
    - перенос 239 × 4 с пометками; 20 якорей MATCH, в том числе с местом `:782` → `:825`; V2b с колонками V2; контроли pin/v1/u2 перенесены, v2 нет;
    - якорь с другим исходом, со старым местом без сдвига или с TIMEOUT → код 3;
    - чужой Kani в переносимой строке, нет строки этого run, `cross_run_ok=false`, изменённая прошлая сводка → код 1.
  - **`WorkflowSelectionTests`**: if/elif/else шага prepare из YAML для `U2-s1` и `V2b-p1s1`; шаг pr752-контролей для `U-s2` и `V2b-p4s3`; хосты — ровно `U-s2`, `U2-s2`, `V0-s2`, `V1-s2`, `V2b-p4s3`.
- **`carry` на настоящей сводке `791b83df97`** (`/root/ch8-artifacts/ub-census-final-46949698771/summary`, SHA-256 совпал). «Этот run» синтетический: строки прошлой сводки с местами по карте, V2b из V2. Код 0, 20 якорей MATCH, по 239 перенесённых строк на конфигурацию, контроли pin/v1/u2 перенесены.
- **Обход мест** всех 78 прошлых `export.json`: 42 места в `slice/sort`, все вне изменённых хунков ([разбор, раздел 2](UB-CENSUS-733-N8-CLASSIFY.md#2-прежние-находки-на-ba127f03ae)).
- **Gate:** на T8 — 0 (20 census-job, controls `["v2b"]`, discover `true`, reuse `[]`, хосты pr752 — выше); на W8b (`go=false`) и на `refs/heads/main` — 1.
- **YAML** без дублей ключей, 5 jobs; 25 shell-блоков `bash -n` после подстановки `${{ }}`; `bash -n` для `run-invocation.sh`, `final-n8.sh`, `pack-outputs.sh`; `git diff --cached --check` чисто.
- **Push-фильтры** дерева T8: из 15 workflow на push ветки с изменением только `ch8-ub-census/RUN-REQUEST.json` срабатывает лишь `ch8-ub-census.yml`. Workflow `.github/` между `791b83df97` и `ba127f03ae` не менялись.
- **rustfmt** `nightly-2026-11-19` (`1.12.0-nightly 65ce8611fe`, `--edition 2024 --config skip_children=true,reorder_modules=false,use_small_heuristics=Max`): `smallsort.rs` и `ub_census.rs` M8 — OK.

| Вход gate | SHA-256 на W8b/T8 |
| --- | --- |
| `configs.json` | `5b6a1942d83965af9fd27c8631455ed4e690d7d0746fe6904e6253bc170e7d69` |
| `harnesses.tsv` | `b7c28233bd183505eda88ae0efadd2889e1eeaba98ec640844f06f43f135d7ff` |
| `previous/harnesses-791b83df97.tsv` | `407c57479d14bda5a57caa78c5fa3e215b28535f0970941a743ea23decc18d0f` |
| `known-issues.json` | `ca0c83cbaa8b44131f83bed781609682d16d33397330203c2479bf8b2e35907e` |
| `census.py` | `f493a36a0608d0d9691130db991ad1749d77ea268e73af1058041489c3eac2c6` |
| `cbmc_wrap.py` | `b51ec03ed44d5cd4ae7e1ba796846a371001c601932ee6c094f8b89fea48e4d1` |
| `run-invocation.sh` | `f31e161ea5145619f38d1e92065d48a48b31e88103ca9dda21c688b2bdf28357` |
| `pack-outputs.sh` | `c03e3c52f25446d483cfb5ff7e8090abb4d8b58a20610a5a4b5348ab8c9ccab2` |
| `.github/workflows/ch8-ub-census.yml` | `daa77f00eb9eb77aa924de874d2fe7eb730e7043a3d43a1e1e363766fb3615d6` |

Вне gate: `test_census.py` `458ece6e…76b5`, `baseline-a/a.tsv` `cc3b3e06…9640`, `final-n8.sh` `43ae5c17…7f57`, `RUN-REQUEST.json` на T8 `dec93f39…ba6f`.

## Порядок запуска для координатора (после ревью и GO)

1. Сверить головы (`gh api repos/model-checking/kani/pulls/<N> --jq .head.sha`):
   - 5196 → `1c6e63b1f786612b7302df6c94abe5248906de12`;
   - 5234 → `48bb291524c226ade850f8b39fa34c44ac742396`;
   - 5235 → `7669852f4d381ff5447f1bb26b8e564bb3ce5935`.

   На 2026-12-06 все три совпадают. Если сдвинулась 5234 или 5235 — пересобрать V2b, обновить `kani.v2b` и дайджест `configs.json`, пересоздать W8b/T8. Если сдвинулась 5196 — U2 остаётся `b66a0ebef3` (данные подмножества сверяются с его прежними строками), новая голова — отдельная задача.
2. Push Kani: `ch8-ub-census/v2b-20261206` → `d712dc7880` в `https://github.com/Tiramisu-Cake/kani.git`, из [Kani worktree](/root/kani-ub-census-tool-20261202). У головы `[skip ci]`, имя не попадает под `uninit-ci/**`. Ветки `v1` и `u2` уже в форке.
3. **Первый push новой ветки — W8b:** `efdd64b270` (с предками W8a, M8 и `ba127f03ae`) → `refs/heads/ci/ch8-ub-census-20261206` в `Tiramisu-Cake/verify-rust-std`. У головы `[skip ci]`, и gate всё равно не пустит: `go=false`. Не пушить ветку сразу с T8: для новой ветки сработали бы `esbmc`/`rustc`/`verifast` (`library/**`).
4. Push T8: `2365183d91` → та же ветка (fast-forward от W8b). Стартует один run `CH8 UB census`. Actions variables не нужны.
5. Опрос не чаще раза в 10 мин. При «repository invocation blocked» — стоп и сообщение владельцу.
6. После run — команда финальной сводки выше. Затем разбор фактических не-VERIFIED строк нового набора в [N8-CLASSIFY](UB-CENSUS-733-N8-CLASSIFY.md), раздел 3. При коде 3 или кандидате (в) — стоп.

Предлагаемая строка ledger:

> | `<дата>` | SmallSort UB census for verify-rust-std 733 on the N8 head ba127f03ae: V2b (V1 + kani5234 48bb291524 + kani5235 7669852f4d) on all 255; U, V0, V1, U2 on 16 harnesses (11 whose checked code changed, 5 anchors); pr752 controls rejects_insert_tail_equal_begin_u64 and n8_fallback_corrupt_low_bit under kani_smallsort_controls in every config; v2b controls; pin discovery; --jobs=1, 13 GiB cap per CBMC process group, memguard 1 GiB, 600 s; the other 239 rows of U/V0/V1/U2 carried offline from the census of 791b83df97 with std_source per row | item 2 | fork Tiramisu-Cake/verify-rust-std ci/ch8-ub-census-20261206: overlay 14ac8cfc3a, tools copy 76d8979a0e, tools efdd64b270, trigger 2365183d91; Kani pin 87c87010ed, V1 4caf097d84, U2 b66a0ebef3, V2b d712dc7880 (branch ch8-ub-census/v2b-20261206 in Tiramisu-Cake/kani); baseline A 47588539110; task g0 919a2c6fb1; review …; GO … | ch8-ub-census.yml … | RESERVED |

## Доработка 2: якоря по множеству упавших проверок

Run `47650109015` (trigger `2365183d91`, `success`, все job зелёные). Первый `final-n8.sh` на W8c (`/root/ch8-artifacts/ub-census-n8-47650109015`) вернул **код 3**: якорь U `types::sorted_permutation_traits_fallback_cell_u8_n0_to2` разошёлся по первой упавшей проверке. Исход в обоих прогонах UNSUPPORTED. В обоих `export.json` те же три `unsupported_construct`-проверки с теми же id, классом, описанием, файлом и строкой, и то же `n_properties` 734. Отличается только порядок в `failed_properties`. Остановка и сообщение — по правилу. Решение координатора — вариант 1 со строгим критерием.

**Критерий изменён после того, как был виден результат.** Это отмечено явно. Новый критерий строже прежнего, а не мягче:
- прежний сравнивал исход и одну проверку — первую по порядку Kani — по id, классу, описанию и месту. Он пропустил бы лишнюю или пропавшую проверку, если первая совпала;
- новый требует совпадения исхода и **всего мультимножества** упавших проверок (id, класс, описание, `файл:строка` после карты строк). Любая лишняя, недостающая или изменённая проверка, а также отсутствующий export, дают код 3;
- первая проверка показывается в сводке, но не сравнивается: Kani не фиксирует порядок `failed_properties`. Это единственное, в чём новый критерий не требует большего, чем прежний.

Каждое из множеств привязано к закреплённой строке CSV: первая проверка строки входит в множество, а число проверок равно `n_failed` строки. Иначе вердикт `NO_SET` и тоже код 3. Порядок не исследовался: множества равны, `array/mod.rs` и Kani не менялись.

**Коммит.** **W8d** `c17e9209c99dc989867d88871ba2c633c258c03f` (tree `1611d7fdebd31eab3f4419487daa95d0647caff6`). Родитель — W8c `8cea0b6679`, `[skip ci]`, локальная ветка `local/ch8-ub-census-n8-anchor-sets`, без push. Ветка `ci/…`, trigger и W8c не тронуты.
- `census.py`: `anchor_compare` и `exported_failed` вместо `anchor_key`.
  - Export находится по `source` и `invocation` строки: `reuse/<id>/artifacts` или `in/` по `this-run.json`.
  - В `carry.json` пишутся критерий, число проверок и SHA-256 обоих `export.json` каждого якоря.
  - Новые аргументы `--old-artifacts` и `--new-artifacts`; без них якоря не сравниваются, код 3.
- `final-n8.sh` передаёт каталог прошлой сводки (`ub-census-final-46949698771` с `in/`, `reuse/`) и свой выходной каталог.
- Тест `CarryTests.test_anchor_sets` на множестве из двух проверок:
  - перестановка порядка → MATCH (код 0);
  - дубль, недостающая проверка, изменённое описание → MISMATCH (код 3);
  - первая проверка строки вне export → NO_SET (код 3);
  - нет каталогов артефактов → код 3.

  Прежние случаи `test_anchor_mismatch_stops` (другой исход, несдвинутое место, TIMEOUT) остаются кодом 3.
- `test_census.py` — 64 OK, два прогона подряд и от `nobody`. `test_baseline_a.py` — 3 OK. Дайджесты `RUN-REQUEST.json` на этой ветке обновлены (`go=false`), как в доработке 1.

| Файл на W8d | SHA-256 |
| --- | --- |
| `census.py` | `889314fc30e905ee41ce6aa7ae5770553c44536079680908a387753cf830e632` |
| `test_census.py` | `68c37a839b314430bf9f137d04e8930ec4cfc35d2aa31c786f0543a98b592ff4` |
| `final-n8.sh` | `d03b266e2c6efdd1ca53c8bc8fb0e686358a550e6a4411ce6e2bb1332293d1a6` |

### Итог run 47650109015

`final-n8.sh 47650109015 … /root/ch8-artifacts/ub-census-n8-47650109015-set` на W8d: aggregate — код 0, `carry` — код 0.
- Идентичность: 27 вызовов, сквозная OK; три файла прошлой сводки сверены с `configs.json`.
- Якоря: **20/20 MATCH**.
- Кандидатов в реальное нарушение нет. Разбор — [N8-CLASSIFY, раздел 3](UB-CENSUS-733-N8-CLASSIFY.md#3-не-verified-строки-нового-набора-и-v2b-факты).

| Config | Этот run / перенесено | VERIFIED | FAILED | UNSUPPORTED | TIMEOUT | OOM_CAP | OOM_GUARD |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| U | 16 / 239 | 37 | 0 | 196 | 11 | 11 | 0 |
| V0 | 16 / 239 | 15 | 0 | 240 | 0 | 0 | 0 |
| V1 | 16 / 239 | 245 | 0 | 0 | 10 | 0 | 0 |
| V2b | 255 / 0 | 247 | 0 | 0 | 8 | 0 | 0 |
| U2 | 16 / 239 | 71 | 76 | 46 | 33 | 23 | 6 |

Все ожидания до прогона сбылись.
- Листы на U/U2 — UNSUPPORTED (kani#3300), на V0 — UNSUPPORTED (kani3762), на V1/V2b — VERIFIED.
- `n8_fallback_original` VERIFIED во всех пяти конфигурациях.
- Три прежних Check `insert_tail` сохранили исход.
- pr752-контроли — MATCH во всех пяти, по одной ожидаемой проверке.
- Контроль V2b — MATCH.
- V2b против V2: 246 из 247 без изменений, одно TIMEOUT → VERIFIED (`insertion_safety_u64_n20_offsets5_to8`, 501 с).

Ресурсы: пик CBMC 6,83 GiB, OOM нет, memguard не срабатывал, минимум MemAvailable 7,4 GiB.

Выход (`/root/ch8-artifacts/ub-census-n8-47650109015-set/`):

| Файл | SHA-256 |
| --- | --- |
| `final/ub-census.csv` | `4a76f94134a73424a014d540ba9dd5c43278a42d60b608d41d091e73ce567c51` |
| `final/carry.json` | `2df6d8491e9b09a6fade310380d010befd5114674aa40096e73447cc7e5e847f` |
| `final/SUMMARY.md` | `3cdf0f35e48b58e16c626a0560fca9da316e09de5555c7aef32a4d258389cf1e` |
| `run/ub-census.csv` | `f88dfb61f57f29e3ad47fdb576aff755e87dcad12c94ee17f4ed97eb9be328fe` |

**Нит в сводке, данные не затронуты.** В `final/SUMMARY.md`, таблица «Rows measured on this head», `render_carry` заменяет `|` на `/` во всей строке, а не только в описании проверки. Строки этой таблицы поэтому не рендерятся как Markdown. CSV и остальные таблицы верны, а разбор в N8-CLASSIFY сделан по CSV. Исправление — одна скобка в `render_carry`, в этот раунд не вносилось.

Предлагаемая строка ledger (итог):

> | 2026-12-06 | SmallSort UB census for verify-rust-std 733 on the N8 head ba127f03ae, result | item 2 | run 47650109015 on fork Tiramisu-Cake/verify-rust-std ci/ch8-ub-census-20261206 (overlay 14ac8cfc3a, tools efdd64b270, trigger 2365183d91; Kani pin 87c87010ed, V1 4caf097d84, U2 b66a0ebef3, V2b d712dc7880); final summary offline with census.py carry at W8d c17e9209c9 (local; W8c 8cea0b6679 pins the previous summary files; the anchor criterion was changed after the W8c run stopped with code 3 on an order-only difference, to the stricter full multiset of failed checks); task g0 919a2c6fb1, handoff g0 …; review …; GO … | ch8-ub-census.yml 47650109015 | SUCCESS: 24/24 jobs. 255 × 5 (this run / carried from 791b83df97): U 16/239 → 37 VERIFIED, 196 UNSUPPORTED, 11 TIMEOUT, 11 OOM_CAP; V0 16/239 → 15 VERIFIED, 240 UNSUPPORTED; V1 16/239 → 245 VERIFIED, 10 TIMEOUT; V2b 255/0 → 247 VERIFIED, 8 TIMEOUT; U2 16/239 → 71 VERIFIED, 76 FAILED, 46 UNSUPPORTED, 33 TIMEOUT, 23 OOM_CAP, 6 OOM_GUARD. Anchors 20/20 MATCH (outcome and full set of failed checks). New leaves UNSUPPORTED on U/U2 (kani#3300 fn-pointer comparator) and V0 (kani3762), VERIFIED on V1/V2b; n8_fallback_original VERIFIED in all five; the three earlier insert_tail Checks unchanged; pr752 controls rejects_insert_tail_equal_begin_u64 and n8_fallback_corrupt_low_bit MATCH in all five; v2b controls MATCH; V2b vs V2 on 247: 246 same, 1 TIMEOUT→VERIFIED (insertion_safety_u64_n20_offsets5_to8, 501 s). No FAILED outside the known groups, no new group, no candidate violation. Peak CBMC 6.83 GiB, no OOM, memguard idle. VT vs A (47588539110) sum/median: V2b 2.52/1.84, V1 2.51/1.81, U 7.18/5.19, U2 7.57/5.19. Out /root/ch8-artifacts/ub-census-n8-47650109015-set |

## Доработка 1: хэши прошлой сводки в carry

Ревью W8b/T8: GO_WITH_NITS. Run `47650109015` запущен координатором (Kani-ветка `v2b`, W8b, затем T8). Замечания 2–3 приняты как есть. Ветка `ci/ch8-ub-census-20261206` (`efdd64b270`) и trigger `2365183d91` не тронуты, push не было.

**Замечание 1.** `census.py carry` читал из прошлой сводки `aggregate.json` (вердикт `cross_run_ok`, на W8b `census.py:2311`) и `summaries.json` (переносимые вердикты контролей pin/v1/u2, `:2425`) без проверки хэша. Закреплён был только `ub-census.csv`.

**Что изменено.** Коммит **W8c** `8cea0b6679df2eb9db91bd36cbd514041eb624fe` (tree `946647f09b079520d0c889108f7c89c28d33b024`). Родитель — `efdd64b270`. `[skip ci]`, локальная ветка `local/ch8-ub-census-n8-carry-pins`, не `ci/…`, без push.

- `configs.json → std.previous`: добавлены `summary_aggregate_sha256` = `6d9cb22e0f2db9a98de98e9c9ce26be4beb2c58c3a5d9e2529afa131a57d8e15` и `summary_summaries_sha256` = `9184912de9f101e2c9ddec3157f7b39688dc00dc80d9dc55ca95ace160671ac9`. Это файлы `/root/ch8-artifacts/ub-census-final-46949698771/summary/`, рядом с уже закреплённым `ub-census.csv` (`e7017416…1710`). Других изменений в `configs.json` нет.
- `census.py carry`: список `PREVIOUS_SUMMARY_FILES` — три файла и их ключи. Каждый сверяется до чтения одинаково.
  - Отсутствие файла или другой SHA-256 — проблема идентичности: `<путь>: SHA-256 differs from configs.json std.previous <ключ>` или `<путь>: missing`. Код выхода 1, раздел «Carry checks» — FAILED.
  - Отсутствующий файл больше не роняет `carry` трассой: он читается как пустой, проблема уже записана.
  - Все три хэша пишутся в `carry.json` и в строку OK раздела «Carry checks».
- `RUN-REQUEST.json` на этой ветке: только `inputs_sha256` для `census.py` и `configs.json` (`go=false` как на W8b). Gate работает только в CI, а run `47650109015` идёт на `efdd64b270`. Aggregate этого run на W8c даёт тот же результат: у `census.py` изменена только `carry`, у `configs.json` — только два новых ключа `std.previous`. Census/control-коммиты, Kani, конфигурации и pr752-контроли не менялись.

**Тесты** (`CarryTests.test_carry_identity`, новые случаи). Фикстура закрепляет хэши всех трёх файлов синтетической прошлой сводки. Каждый случай даёт код 1 и проблему с нужным ключом:
- подменённый `aggregate.json`, который по-прежнему заявляет `cross_run_ok: true`;
- подменённый вердикт контроля в `summaries.json`;
- удалённый `summaries.json`.

**Проверки.**
- `test_census.py` — 63 OK, два прогона подряд и от `nobody` (2 git-зависимых пропуска). `test_baseline_a.py` — 3 OK. `git diff --cached --check` чисто.
- `carry` на настоящей сводке `791b83df97` с прежним синтетическим «этим run»: код 0, строка OK называет все три хэша.
- Тот же вызов с `summaries.json`, переписанным с другим отступом (содержание то же): код 1, `summaries.json: SHA-256 differs from configs.json std.previous summary_summaries_sha256`.

| Файл на W8c | SHA-256 |
| --- | --- |
| `census.py` | `4fa3a64689758fc232a5bec157e069eed2afd2fbf350ee5ef4a0d7326a199052` |
| `configs.json` | `77e0932c3d4bfe015501333393a59e28d59223292d098f95a48bf832c00d7f10` |
| `test_census.py` | `be5db5b0124c67500e65c577b03e4b15522bffe46c38ccd2fe749f5af55aaf51` |

**Финальная сводка run `47650109015`** — с W8c:

```
git -C /root/verify-rust-std-ub-census-20261206 switch local/ch8-ub-census-n8-carry-pins
cd /root/verify-rust-std-ub-census-20261206
bash ch8-ub-census/final-n8.sh 47650109015 \
  /root/ch8-artifacts/ub-census-final-46949698771/summary \
  /root/ch8-artifacts/ub-census-n8-47650109015
```

## Риски и границы

- **Вакуумность** — как в прошлой переписи. VERIFIED под флагом не доказывает, что проверки класса стояли на всём пути. Unsupported-проверка — это assert + assume(false).
- **pr752-контроли зависят от основного вызова.** Если основной вызов job упадёт до сборки Kani или шаг Run будет обрезан таймаутом, шаг контролей пропускается или даёт NOT_RUN (`no-prior-kani-build`). Остальные строки это не затрагивает. Повтор — отдельным запросом.
- **Компиляция std под cfg** собирает весь `verify` с контролями, включая `mod mutations`. Если она упадёт, это NOT_RUN двух контролей, census-строки не затронуты.
- **`n_properties` якорей** может отличаться на единицы из-за мёртвых веток с замыканиями контракта. В критерий сверки не входит, показывается.
- **Ресурсы против прошлых строк.** Перенесённые U/U2 частично измерены при `--jobs=2`/6 GiB с retry при 13 GiB. Это видно по колонкам `jobs`/`rss_cap_kib` каждой строки. Их TIMEOUT/OOM здесь не пересчитываются.
- **macOS** не измеряется, по заданию.
