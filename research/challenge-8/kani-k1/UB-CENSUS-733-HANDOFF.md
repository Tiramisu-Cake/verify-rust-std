# Перепись классов UB для Challenge 8 · handoff

**READY_FOR_REVIEW** (воспроизведения ARGBUF и CLOSURE: [раздел](#воспроизведения), доработка 1 после run 46983185564: [раздел](#доработка-1); база A и финальная сводка: [раздел](#база-a); попытка 3, доработка после ревью: [раздел](#попытка-3-доработка); попытка 3: [раздел](#попытка-3), разбор U/U2 — [UB-CENSUS-733-CLASSIFY.md](UB-CENSUS-733-CLASSIFY.md); FIX3b после ревью FIX3, [раздел](#fix3b-после-ревью-fix3-go_with_nits); FIX3 после попытки 1, run `46909974898`, [раздел](#fix3-после-попытки-1-run-46909974898); FIX2 — [раздел](#fix2-после-повторного-ревью-no_go); FIX1 — [раздел](#fix1-после-ревью-go_with_nits)) · попытка 2: `go=NOT_GRANTED` · `proof_credit=NONE` · ledger **Item 2** (строка для попытки 2 — в разделе FIX3). Ветка `ci/ch8-ub-census-20261202`: overlay контролей `0c101b2d39` (без изменений), workflow `6c9edda4de` + FIX1 `8ab8ab9c62` + FIX2 `dc8db0b493`, trigger попытки 1 `906c3338a4` (в origin), FIX3 `0a897a1de9` + FIX3b `8e6b9d7af2` (локально), локальный trigger попытки 2 `fc52e085d6` (прежний `fc0be60908` заменён). Kani для V1/V2/U2 — три ветки `ch8-ub-census/*` в `Tiramisu-Cake/kani`. [Задание](UB-CENSUS-733-TASK.md)

Cargo, rustc, Kani и CBMC локально не запускались. Push, dispatch, изменений Actions variables и публикаций не было. Локально выполнены Git, статическая сверка, rustfmt и синтетические тесты.

## Что получится после прогона

Один run, 27 jobs, только `ubuntu-24.04`. Census: 5 конфигураций × 4 партиции по 247 SmallSort harnesses. Каждый вызов Kani идёт через штатный `scripts/run-kani.sh` кандидата `791b83df97`. Плюс 4 контрольных job с мутантами, discovery на пине и сводка. Итог — один артефакт `ub-census-summary`. В нём `ub-census.csv`: строка на harness × конфигурацию. В `SUMMARY.md` таблицы «конфигурация → исходы», VT по штатным партициям, список не-VERIFIED с подсказками по issues, список выше 120 с и вердикты контролей.

## Слои и идентичности

| Слой | Commit | Tree | Parents / дельта |
| --- | --- | --- | --- |
| Std кандидат (census) | `791b83df97499363218aac418cc6055f3856a812` | `ee5ae2e4d5d2166943cb3b50957faad7e2b4a7b6` | `7c81693d8c` + `f94155ef29`, без изменений |
| Std overlay контролей **M** | `0c101b2d3974ae57b4a3005d22c51a06b6ca09e8` | `21a67bba2bd13b2e9ee0f2517db7b7143c559b96` | `791b83df97`; `M smallsort.rs` (+5 строк, `#[cfg(kani)] mod ub_census;`), `A smallsort/ub_census.rs` |
| Workflow и инструменты **W** | `6c9edda4de3ee9ffe8c928f26378c78ff6e5a1d5` | `51187e7d04bdedb54a6be1c7bbed950afbeacbde` | M; только `.github/workflows/ch8-ub-census.yml` и `ch8-ub-census/` |
| Workflow FIX1 **W1** | `8ab8ab9c62430a5cc03b5a0a2921e8abbaf14993` | `88d9b47d86c26337905b277a6f75ba9a0c82873f` | W; только `ch8-ub-census.yml` и `ch8-ub-census/` |
| Workflow FIX2 **W2** | `dc8db0b4935bdc98b4c49b65481a15090c828e6d` | `aa6eb96c03f4a1348c76d3d3a93ea30c97e1d9a9` | W1; только `ch8-ub-census.yml` и `ch8-ub-census/`, голова ветки |
| Trigger **T** попытки 1 | `906c3338a436c290a76f393fc174476a06310174` | `3985c29d2cb2ed488ed09eaa6194a30be9646779` | W2; только `RUN-REQUEST.json`: `go` false→true, `attempt` 0→1. Без `[skip ci]`. Запущен координатором: run `46909974898` |
| Workflow FIX3 **W3**, локально | `0a897a1de9afba6575850aa2be44b5e953dc2bfe` | `6363bdfddb552643f13d24038d4a597c5d391344` | T попытки 1 (fast-forward); только `ch8-ub-census.yml` и `ch8-ub-census/`; `RUN-REQUEST.json` v2 с `go=false`; `[skip ci]` |
| Trigger T2 попытки 2, заменён | `fc0be609086deb61aeab85e9bed3d795469ef00f` | `fbbc9a78898af623d3e0231f0fba7a2f2c31bb10` | W3; не пушить |
| Workflow FIX3b **W3b**, локально | `8e6b9d7af27e8a94a45b0e8bd9aad3d30f4da9df` | `ef8110411e3fe9b7adb52d2399355655ebc19b26` | W3; только `ch8-ub-census.yml` и `ch8-ub-census/`; `go=false`; `[skip ci]`, голова ветки |
| Trigger **T2b** попытки 2, локально | `fc52e085d644053ccf6fc5f2df2949bd7fa93efc` | `f51c1aaf8f871e9325570bc097fe7b8eeaf727dd` | W3b; только `RUN-REQUEST.json`: `go` false→true, `attempt` 1→2. Без `[skip ci]`. Ветка `local/ch8-ub-census-trigger-20261202` |
| Kani pin (U, V0, A) | `87c87010eda7797d7fa14033ca68bcbe17184a63` | `dc193aee93e8b6f2764ae49705337d62e5611540` | upstream, из `tool_config/kani-version.toml` кандидата |
| Kani **V1** | `4caf097d845ae8b859a18c4327b3694efd6f743a` | `082872b48f061601c75aa8576963ee563b2198dd` | `8c6dba5935`; только `rust-toolchain.toml` = blob `7f0da183ec` из `87c87010ed`. Тот же кандидат, что в FIX7 `45916547252`. Относительно пина: kani5205 (valid-value checks), cargo update `9d3e7a9b27` (`Cargo.lock`) и macOS-правки kissat (`build-bundle/action.yml`, `install_kissat.sh`); исходники compiler/driver/library = пин + kani5205 |
| Kani **V2** | `59ef3a579c279b60b43831ad1095fd29b80087f6` | `653c48f2c1f89b537bb7175fb40271185f9924c7` | octopus: V1, kani5234 head `31edb353c5`, kani5235 head `3920b8659d` |
| Kani **U2** | `b66a0ebef349d092f381c4f5a1048c6e3641e242` | `1a7ae86bee3fa4100b3e1d3c70611ee36d0f8d4a` | kani5196 head `1c6e63b1f7` (tree `724e184dc3`); только `rust-toolchain.toml` = тот же blob `7f0da183ec` |

- **V2.** Дельта V1→V2 побайтно равна объединению дельт обоих PR от `8c6dba5935`. Затронуты `rvalue.rs`, `utils.rs`, `check_values.rs` и пять тестовых файлов. Конфликтов нет. Оба PR открыты, их base — `8c6dba5935`.
- **U2.** `git diff 8c6dba5935 1c6e63b1f7` не трогает `Cargo.lock` и `rust-toolchain.toml`: 22 файла compiler/library/tests. U2 — это код V1-базы плюс kani5196 на nightly-2026-11-21. На 2026-12-02 голова kani5196 — `1c6e63b1f7` (PR open, обновлён 11-26). Перед T сверить голову снова, см. «Порядок запуска».
- **Сборка на 11-21.** V1 собиралась на 11-21 в фазе 0 REV2 repin. Для V2 и U2 совместимость до CI **UNKNOWN**. Если сборка не сойдётся, jobs этой конфигурации получат `NOT_RUN` с логом сборки, остальные не затронуты. По заданию это фиксируется и пропускается.
- Worktrees: [Std census](/root/verify-rust-std-ub-census-20261202) на ветке `ci/ch8-ub-census-20261202` = W, trigger в `local/ch8-ub-census-trigger-20261202`. [Kani](/root/kani-ub-census-tool-20261202): ветки `ch8-ub-census/v1`, `/v2`, `/u2`. Автор и коммиттер всех новых коммитов — `Tiramisu-Cake <igkharin@gmail.com>`. Знака решётки перед цифрой нет. У M, W, V2 и U2 есть `[skip ci]`, у V1 он был изначально. У T его нет намеренно.

## Почему этот путь

- **Тот же скрипт, что у организаторов.** `run-kani.sh` уже умеет брать другой Kani через свои переменные `KANI_TOML_FILE` и `KANI_REPO_URL`. Для V1/V2/U2 workflow пишет TOML с `commit = <SHA>` и указывает репозиторий `https://github.com/Tiramisu-Cake/kani.git`. Скрипт сам делает `git fetch --depth 1 origin <SHA>`, submodules и `cargo build-dev --release`. Для пина берётся штатный TOML кандидата, `prepare` сверяет его с `87c87010ed` тем же grep, что и скрипт. Bundles и импорт не нужны: коммиты доступны по SHA из веток форка. После сборки job сверяет `kani_build` HEAD и tree с ожидаемыми, а `kani_commit` в export — с тем же SHA.
- **Без `WORKER_*`.** В этом режиме `run-kani.sh` выполняет одну команду, и наш явный список `--harness … --exact` попадает в неё через `--kani-args`. Порядок токенов совпадает с его партиционным режимом. Census-дополнения стоят в конце (см. argv).
- **Только push-trigger.** `workflow_dispatch` в FIX1 убран: dispatch нового workflow требует файла в default branch, а fork main не трогаем. Прецедент — `array-select-repro.yml`. Workflow слушает push только этой ветки и только по пути `ch8-ub-census/RUN-REQUEST.json`. Job `gate` дополнительно требует `go: true`, точный ref и SHA-256 семи входов, включая сам workflow. Первый push ветки — обязательно W1 с `[skip ci]`: для новой ветки фильтры путей не защищают, без `[skip ci]` стартовали бы `esbmc.yml`, `rustc.yml`, `verifast*.yml` (`library/**`). Второй push T меняет один файл, под фильтры остальных workflow дерева он не попадает (проверено по `on.push` всех 15 файлов). `kani.yml` форка остаётся выключенным, main не синхронизируется.
- **Структурированный результат.** Kani на всех четырёх ревизиях умеет `-Z export-json --export-json`: исход (`COMPLETED`/`TIMEOUT`/`OUT_OF_MEMORY`/`CRASHED`), упавшие свойства с id, классом, описанием, файлом и строкой, VT. Export пишется в конце вызова. На случай обрыва добавлен `--output-into-files`: Regular-вывод каждого harness сразу ложится в файл, и `collect` разбирает его как запасной источник (`result_source=OUTPUT_FILE`).
- **Пик RSS по harness.** kani-driver запускает `cbmc` по PATH, поэтому первым в PATH стоит shim [`cbmc_wrap.py`](/root/verify-rust-std-ub-census-20261202/ch8-ub-census/cbmc_wrap.py). Он форкает настоящий CBMC и ничего не пишет в stdout. Пик — `ru_maxrss` из `wait4`. По превышении cap shim убивает CBMC и выходит с 137, Kani видит `OUT_OF_MEMORY`, CSV — `oom_source=CENSUS_RSS_CAP`. При таймауте Kani убивает shim, CBMC умирает через `PR_SET_PDEATHSIG`. Тогда пик — нижняя граница по heartbeat VmHWM (`rss_source=BEAT_LOWER_BOUND`). Сопоставление goto-файла с harness идёт по `*.kani-metadata.json`.

## Конфигурации и точный argv

Общий шаблон (`<out>` — каталог вызова в `$RUNNER_TEMP`, `<H…>` — harnesses партиции):

```
head/scripts/run-kani.sh --path $GITHUB_WORKSPACE/head --kani-args \
  --harness <H1> … --harness <Hn> --exact --jobs=2 --output-format=terse \
  <флаги конфигурации> --harness-timeout 600s \
  -Z export-json --export-json <out>/export.json --output-into-files
```

`run-kani.sh` разворачивает это в `kani verify-std -Z unstable-options ./library -Z function-contracts -Z mem-predicates -Z float-lib -Z c-ffi -Z loop-contracts -Z quantifiers -Z stubbing --no-assert-contracts <хвост выше> --cbmc-args --object-bits 12`.

| Код | Kani | Флаги конфигурации | Окружение `run-kani.sh` |
| --- | --- | --- | --- |
| A | pin | — | не гоняется; база — run `46888811073` (worker-режим, `KANI_JOBS=2`) |
| U | pin | `-Z uninit-checks` | штатное |
| V0 | pin | `-Z valid-value-checks` | штатное |
| V1 | V1 | `-Z valid-value-checks` | `KANI_TOML_FILE=<out>/kani-version.toml`, `KANI_REPO_URL=…/Tiramisu-Cake/kani.git` |
| V2 | V2 | `-Z valid-value-checks` | то же |
| U2 | U2 | `-Z uninit-checks` | то же |

- От A вызов отличается только флагом класса и тремя census-добавками. `--harness-timeout 600s`: таймаут harness ровно 600 с, он отделяет «долго» от «не поддержано». Две другие добавки — export и output-files, на верификацию они не влияют. OB12, CaDiCaL по умолчанию, `--no-assert-contracts` и unwind из атрибутов не меняются.
- `run-invocation.sh` перед вызовом снимает `WORKER_INDEX`, `WORKER_TOTAL`, `KANI_JOBS`, `RUSTFLAGS`, `CARGO_ENCODED_RUSTFLAGS`, `RUSTUP_TOOLCHAIN`, `RUSTC*` и `CARGO_BUILD_RUSTFLAGS`. Затем он проверяет, что первый `cbmc` в PATH — shim.
- Контрольные вызовы используют тот же шаблон, в OFF без флага класса.

## Список harnesses

[`harnesses.tsv`](/root/verify-rust-std-ub-census-20261202/ch8-ub-census/harnesses.tsv), SHA-256 `407c5747…8d0f`: **247** имён, **186** standard и **61** contract, сортировка лексикографическая.

- **Как получен.** Взят `base_ordered` Ubuntu discovery CAL1 `45281488869` (`discovery.json`, SHA-256 `a5e6b98f…c05b`). Это `kani list --std` без opt-in cfg на `dab03cf510`. Отобраны селекторы с префиксом `slice::sort::shared::smallsort::`, их 245, все из `smallsort/verify/`. Добавлены два N7 из `7c81693d8c`: `verify::merge::fallback_sorted_permutation_u8_n7` и `_u64_n7`, standard. `git diff dab03cf510 791b83df97 -- library/core/src/slice/sort` — только эти два корня (+12 строк в `verify/merge.rs`). Upstream merge `f94155ef29` sort не трогает. Число совпадает с N7 run `45623832407`: 247 на ОС, 186 + 61.
- **Проверка в CI.** Job `discover` собирает пин через `run-kani.sh --run list`. Затем он запускает ту же команду, что `get_harnesses` скрипта: `kani list $unstable_args ./library --std --format json`, где `unstable_args` берётся sed-ом из самого скрипта. SmallSort-подмножество сверяется с TSV по именам и kind, `status=PASS|MISMATCH`. Он же пишет `std-partitions.tsv`: позицию каждого SmallSort harness в `ALL_HARNESSES` и его штатную Ubuntu-партицию по формуле скрипта `ceil(N/4)`. Census от discovery не зависит. При `MISMATCH` выводы census по составу не принимаются.
- **Партиции census.** Round-robin по порядку TSV: `p = index mod 4 + 1`, размеры 62/62/62/61. Каждая партиция проверяет в export `matched_count` = размеру и пустые `unmatched_filters`.

## Workflow и лимиты

[`ch8-ub-census.yml`](/root/verify-rust-std-ub-census-20261202/.github/workflows/ch8-ub-census.yml), SHA-256 `095aa556…35f3` (FIX2). `concurrency: ch8-ub-census` без отмены.

| Job | Matrix | Лимит job / основного шага | Что делает |
| --- | --- | --- | --- |
| `gate` | — | 10 мин | `census.py gate --ref $GITHUB_REF` |
| `discover` | — | 150 / 120 + 30 мин | сборка пина, list md + json, сверка, `std-partitions.tsv` |
| `census` | config × p1..p4 = 20 | 345 / 320 мин | identity, prepare, shim, `run-invocation.sh`, `collect`, upload, проверка |
| `controls` | pin, v1, v2, u2 | 240 / 220 мин | checkout M (depth 2), identity с дельтой к `791b83df97`, вызовы OFF/ON по очереди, Kani собирается один раз |
| `aggregate` | — | 15 мин | download `ub-census-*`, `census.py aggregate`, `SUMMARY.md` в step summary |

- Раннер — стандартный `ubuntu-24.04`: 4 vCPU и 16 GiB, диск освобождается как в `kani.yml`. `--jobs=2`, как `KANI_JOBS=2` у A. Cap RSS одного процесса CBMC — **13 GiB** (`13631488` KiB, FIX1; было 6 GiB): только защита раннера от гибели, ниже его 16 GiB. У организаторов капа нет, поэтому `OOM` от капа (`oom_source=CENSUS_RSS_CAP`) в `SUMMARY.md` идёт отдельным столбцом `OOM_CAP`, а не вместе с `OOM_OTHER`. `OOM_OTHER` может быть и от суммарной памяти двух CBMC при `--jobs=2` (каждый ниже капа); источник — `memavailable.tsv` вызова. Таймаут harness 600 с. Шаги collect и upload — `if: always()`, они укладываются в запас между шагом и job.
- Job `census` падает при нарушении идентичности (std, Kani, флаги в export), отсутствии export, `export_run_state` не `COMPLETE` (FIX2) или любом `NOT_RUN`. FAILED/UNSUPPORTED/TIMEOUT/OOM — это данные, job из-за них не падает. Грязные tracked-файлы в `kani_build` и `kani_commit_dirty` идут в `warnings`.
- Артефакты (30 дней): по job `ub-census-<cfg>-p<k>` и `ub-census-controls-<kani>`. В них `request.json`, `invocation.txt` (argv, `KANI_*`, PATH), `std.json`, `kani.json` (HEAD/tree/toolchain/cbmc), `export.json`, `result_output_dir.tar.gz` (FIX2: сырые файлы Kani с `::` в именах в загрузку не входят, только архивом), `cbmc-rss.jsonl`, `run-kani.stamped.log` (эпоха на каждой строке: сборка, компиляция, верификация), `memavailable.tsv` (каждые 5 с), `runner.txt`, `results.csv`, `summary.json`. Плюс `ub-census-discover` и `ub-census-summary`.

## Контроли «флаг ловит, где работает»

[`ub_census.rs`](/root/verify-rust-std-ub-census-20261202/library/core/src/slice/sort/shared/smallsort/ub_census.rs), только в overlay M. Ветка pr752 его не получает, census-jobs проверяют точный `791b83df97`. Модуль под `#[cfg(kani)]`, без отдельного cfg и без изменения `Cargo.toml`. Так `RUSTFLAGS` не попадают в сборку Kani внутри `run-kani.sh`. Корни выбираются только по точному имени.

| Класс | Положительный корень | Мутант | Маршрут | Строка чтения |
| --- | --- | --- | --- | --- |
| Недопустимое значение | `ub_census::valid_char_stable_n09` | `…_corrupt`: сырой суррогат `0xD800` в первый слот перед типизированным чтением | `<char as StableSmallSortTypeImpl>::small_sort`, 9 элементов, scratch 25: два `sort4`, вставка хвоста, нечётный merge | `ub_census.rs:70` |
| Неинициализированное чтение | `ub_census::uninit_merge_scratch_u8_n04`: чтение `dst[3]` | `…_unwritten`: чтение `dst[4]`, который merge не пишет | настоящий `bidirectional_merge` четырёх `u8` в scratch `MaybeUninit<[u8; 8]>`, выделенный как в `small_sort_general` | `ub_census.rs:110` |

- **Validity.** Тело совпадает с `stable_char_n09_body` FIX7 (overlay `30545a3ce3`) до имён, меток cover и комментариев; сверено diff-ом. На том же Kani `4caf097d84` в run `45916547252` положительный ON дал SUCCESS (VT 21,4 с, CBMC 1,46 GiB), corrupt ON — FAILURE на привязанном чтении, OFF — оба SUCCESS.
- **Uninit.** Маршрут выбран без двух конструкций, на которых kani5196 давал ложные отчёты на инициализированных данных: `for offset in [0, len_div_2]` в `small_sort_general_with_scratch` (ITER, `ptr::read::<usize>`) и `select_unpredictable` в `sort4_stable` (SELECT). Цель — мерить флаг, а не известные дефекты. `bidirectional_merge` используют и общий маршрут, и `sort8_stable`. Внутри у него `Range`-цикл и branchless `merge_up`/`merge_down`. Unwind 8, функциональных постусловий нет.
- **Вызовы и ожидания.** Вердикт пишет `collect`.
  - **OFF:** каждый корень VERIFIED.
  - **ON, MATCH:** положительный VERIFIED. Мутант FAILED, все его упавшие проверки на строке чтения, unsupported-отказов нет. Отдельно пишется `exactly_one_failed_check`, потому что одно чтение может дать две нативные проверки, как в канарейках kani5196.
  - **ON, FLAG_NOT_WORKING:** корень остановлен только unsupported-проверками.

| Job | Вызов | Корни | Ожидание до CI |
| --- | --- | --- | --- |
| pin | `pin-off` | 4 | MATCH |
| pin | `pin-U` | uninit | MATCH или **FLAG_NOT_WORKING**. На base main `5d80a641d3` (`45171406784`) ON-корни с `MaybeUninit`-массивами останавливались на unsupported (класс kani5151), CAL-NEG без вердикта |
| pin | `pin-V0` | validity | **FLAG_NOT_WORKING**: `copy_nonoverlapping` на пине — `UnsupportedCheck` (kani3762) |
| v1, v2 | `*-off`, `*-V1`/`*-V2` | validity | MATCH (данные FIX7 для V1) |
| u2 | `u2-off`, `u2-U2` | uninit | MATCH ожидается: на голове kani5196 CAL-NEG с `MaybeUninit`-массивом пойман. До CI **UNKNOWN** |

## Формат CSV

`results.csv` на вызов и общий `ub-census.csv` в `ub-census-summary`. Общий файл добавляет `source` (FIX3: `run <id>`, откуда строка), `identity_ok` (`true` / `false` / `n/a` для строки, достроенной из-за отсутствующего артефакта), `std_partition` (из discovery), а также `a_outcome` и `a_verification_time_s` (если передан `--baseline-a`). Рядом `aggregate.json` (FIX3): источники, ресурсы по конфигурациям, `cross_run_ok`, `identity_problems`, `coverage`, `ignored`.

| Колонка | Смысл |
| --- | --- |
| `config`, `invocation`, `kani`, `kani_commit`, `flags`, `std_commit`, `partition` | идентичность; у контролей `partition=0`; `partition` — стандартная партиция census 1–4 и при шардах |
| `harness`, `kind` | полное имя и `standard-harnesses` / `contract-harnesses` |
| `outcome` | `VERIFIED` = COMPLETED/SUCCESS. `FAILED`: есть упавшая проверка не класса `unsupported_construct`. `UNSUPPORTED`: все упавшие проверки этого класса. `FAILED_NO_CHECK` (FIX1): вердикт FAILURE без единой упавшей проверки, в описании `failure_kind` и число undetermined/error/unknown. `TIMEOUT`. `OOM` (в сводке — `OOM_CAP` / `OOM_GUARD` / `OOM_OTHER`). `CRASH`: CBMC завершился аварийно или без результатов, в том числе «CBMC failed with status N» и «did not finish reporting» из output-файла. `NOT_RUN`: нет ни в export, ни в output-файле, например при ошибке компиляции или сборки Kani |
| `failed_id`, `failed_class`, `failed_description`, `failed_location` | первая упавшая проверка в порядке Kani, приоритет у не-unsupported; описание до 400 символов; `файл:строка` |
| `n_failed`, `n_failed_unsupported`, `unsupported_failed_ids` | число упавших и сколько из них unsupported |
| `n_properties`, `covers_total`, `covers_satisfied` | для оценки вакуумности: unsupported-проверка — assert+assume(false), за ней путь отсекается |
| `verification_time_s` | VT от Kani (export или output-файл) |
| `cbmc_wall_s`, `cbmc_peak_rss_kib`, `rss_source` | wall и пик CBMC. `rss_source`: `RU_MAXRSS` (точно) / `BEAT_LOWER_BOUND` (таймаут, нижняя граница) / `NONE` |
| `oom_source` | `CENSUS_RSS_CAP`, `CENSUS_MEMGUARD` (FIX3) или `CBMC_OR_KERNEL` |
| `harness_timeout` | `600s` |
| `issue_hint` | `HINT:<issue>` по [`known-issues.json`](/root/verify-rust-std-ub-census-20261202/ch8-ub-census/known-issues.json) или `UNCLASSIFIED`. Это подсказка, не вердикт |
| `result_source` | `EXPORT_JSON` / `OUTPUT_FILE` / `NONE`; в общем файле ещё `MISSING_ARTIFACT` |
| `shard`, `jobs`, `rss_cap_kib` | FIX3: шард `k/n` внутри партиции, `--jobs` и кап RSS вызова (порог для `OOM_CAP`); у строк попытки 1 дополняются из `request.json`: `1/1`, `2`, `13631488` |

**Подсказки.** Строятся по тексту сообщений Kani на пине. Тексты: «checking validity of `{check}` for `{ty}`», «memory initialization for pointers to …», «memory initialization of intrinsic …», «dereference on a union field», «initialization checks across …». Состояния issues сверены 2026-12-02:
- kani3762 закрыт слиянием kani5205 (есть в V1/V2);
- kani5166 закрыт kani5192 `fca73e1318`, который входит в пин;
- открыты 5151, 5164, 5165, 4852, 5229, 5233, 5215, 5239, 5208, 5181, 5232, 3300.

Поиск по трекеру нашёл открытые issues по uninit, которых нет в списке задания: 4850, 4851, 4854, 5020, 5179, 5199. Они учитываются при ручном разборе.

**Разбор после прогона.** Каждый не-VERIFIED разбирается вручную по `export.json` и output-файлу, подсказка — только отправная точка. **Кандидат в реальное нарушение** (FAILED не-unsupported проверка на инициализированных или валидных по построению данных, без совпадения с известным дефектом) — сразу стоп и сообщение координатору, без дальнейших выводов.

## Длительность и стоимость, оценка до CI

Пер-harness VT у A до прогона неизвестны: `46888811073` ещё идёт. Опора — N7 run `45623832407`: Ubuntu p2 — 63 мин на 552 harnesses, из них 186 SmallSort. Отсюда A-подобная партиция census (62 harness) — порядка 10–15 мин верификации при jobs=2.

| Job | Оценка wall |
| --- | --- |
| `census` | около 30–40 мин на сборку Kani, deps и компиляцию std, плюс VT/2. Без таймаутов ориентир 45–120 мин. Каждый TIMEOUT добавляет до 300 с. Потолок шага 320 мин |
| `controls` | pin — три компиляции std, около 70–100 мин; v1/v2/u2 — две, около 50–80 мин |
| `discover` | 40–70 мин |
| весь run | 25 параллельных jobs: 20 census, 4 controls, discover. При лимите в 20 одновременных jobs 5 ждут в очереди. Ориентир 2–4 ч, около 30–45 runner-часов. Публичный форк, минуты не тарифицируются |

Время V1 и U против A по штатным партициям считает `aggregate`. Для этого нужен `--baseline-a a.tsv` (`harness`, `outcome`, `verification_time_s`) из terse-лога `46888811073`. VT census и A измерены при разном соседстве на раннере: у A в партиции не-SmallSort harnesses. Сравнение оценочное.

## Локальные проверки

- **YAML.** PyYAML разобрал workflow без дублей ключей: 5 jobs, триггеры как задуманы. Все 19 shell-блоков прошли `bash -n` после подстановки выражений `${{ }}`. `bash -n run-invocation.sh` — OK.
- **`git diff --check`** чист для M и W (`--cached` перед коммитом).
- **rustfmt** `nightly-2026-11-19` (`1.12.0-nightly 65ce8611fe`), `--edition 2024 --config skip_children=true,reorder_modules=false,use_small_heuristics=Max`: `ub_census.rs` и `smallsort.rs` — OK.
- **Синтетика.** [`test_census.py`](/root/verify-rust-std-ub-census-20261202/ch8-ub-census/test_census.py), 31 тест — OK после FIX2 (27 после FIX1, 23 до него). Покрыто:
  - партиции покрывают 247 ровно один раз в каждой конфигурации;
  - точный argv и TOML, который читает grep/sed `run-kani.sh`; отказ при чужом пине;
  - вызовы контролей и строки маркеров;
  - все исходы `classify`, подсказки, разбор Regular-вывода;
  - `collect`: полный, с пропущенным harness и чужим Kani, без export с fallback;
  - вердикты контролей MATCH/MISMATCH/FLAG_NOT_WORKING;
  - discover PASS/MISMATCH; aggregate с базой A;
  - gate: go, ref, digest workflow, полнота списка входов; совпадение `RUN-REQUEST.json` с файлами;
  - shim: stdout без изменений, `ru_maxrss`, cap → 137, зеркало сигнала, смерть CBMC вместе с убитым shim, отсутствие настоящего cbmc → 127;
  - `run-invocation.sh` с поддельным `run-kani.sh`: argv доходит без изменений, `WORKER_*` и `RUSTFLAGS` сняты, `KANI_*` выставлены, метки фаз.
- **На реальных коммитах.**
  - `std-identity --kind control` на M — без проблем: родитель и дельта совпадают с `configs.json`.
  - `--kind census` на `791b83df97` — без проблем; `791b83df97` как control отвергнут.
  - `control` для всех четырёх Kani нашёл маркеры на строках 70/110.
  - `prepare U p1` на штатном TOML кандидата прошёл сверку пина.
  - `gate` на дереве T вернул 0; на W (`go=false`) и для `refs/heads/main` — 1.

| Вход gate | SHA-256 на W3/T2 (FIX3) | Было на W2/T (попытка 1) |
| --- | --- | --- |
| `configs.json` | `7faa7a3ff41aa8e11caa675757c74111dbaa275dd574bae732daec1b76a1790a` | `6eebb23d9db95e53601d8bf6d38f5dcec66dc9ab3fc4888696fcb9aa41e33c3a` |
| `harnesses.tsv` | `407c57479d14bda5a57caa78c5fa3e215b28535f0970941a743ea23decc18d0f` | без изменений |
| `known-issues.json` | `ca0c83cbaa8b44131f83bed781609682d16d33397330203c2479bf8b2e35907e` | без изменений |
| `census.py` | `3408470e7ff3f9ce2c0285da785cefab1702a8e79ab0f4a3c550bfce408032fe` | `d3e02d7e898a75ebc29f3c29c4edcd3eae6f571e7c0a3adad0da27c5b42d25b6` |
| `cbmc_wrap.py` | `dcf1875c81662f73248e3ef99611be2f1b8a508da446b2fe2912d38f8051eb50` | без изменений |
| `run-invocation.sh` | `298f672c6d1171453e7b6b1e518e0c0ab685e01cd59a93890cfcdd2ac713aaf7` | `c7e9446606ec7f7165c60b83e3ee9aec222be7905ab2ae692f0f46e41494752e` |
| `pack-outputs.sh` | `c03e3c52f25446d483cfb5ff7e8090abb4d8b58a20610a5a4b5348ab8c9ccab2` | без изменений |
| `.github/workflows/ch8-ub-census.yml` | `e9bce346d6b4bb88df42128525955918564b52791c88047ecbf0a9503e6c4ec5` | `095aa55679a7805ddac3008dae708d9e6e6bc7d27afda004eef077fc183435f3` |

`test_census.py` в gate не входит; на W3 его SHA-256 `ad87568ae1cfde0e65aa8537c0887ebd9f671b498c82b6823fb5eec6813ac55c`.

## Порядок запуска для координатора (после ревью и GO)

Попытка 1 запущена по этому порядку (run `46909974898`). Порядок для попытки 2 — в [разделе FIX3](#порядок-запуска-попытки-2).

1. Сверить головы трёх PR (`gh api repos/model-checking/kani/pulls/<N> --jq .head.sha`): 5196 → `1c6e63b1f786612b7302df6c94abe5248906de12`, 5234 → `31edb353c5bbc5b04f7db478a172d360e7f74a50`, 5235 → `3920b8659de4a1e54a3542636b1ebddbbba40951`. На 2026-12-02 14:48Z все три совпадают. Если сдвинулась 5234 или 5235 — пересобрать V2 octopus-merge на новых головах и обновить `kani.v2`. Если сдвинулась 5196, U2 пересобрать на новой голове:
   - один коммит с blob `7f0da183ec` в `rust-toolchain.toml`;
   - обновить `kani.u2` в `configs.json` и `inputs_sha256`, добавить коммит поверх W1 и пересоздать T;
   - сверить, что дельта новой головы к `8c6dba5935`-базе не трогает `Cargo.lock`/toolchain; иначе U2 пропускается.
2. Push трёх Kani-веток в `https://github.com/Tiramisu-Cake/kani.git` из [Kani worktree](/root/kani-ub-census-tool-20261202): `ch8-ub-census/v1` → `4caf097d84`, `ch8-ub-census/v2` → `59ef3a579c`, `ch8-ub-census/u2` → `b66a0ebef3`. У всех голов `[skip ci]`, имена не попадают под `uninit-ci/**`.
3. **Первый push ветки — W2**: `dc8db0b493` (с предками W1, W, M) → `refs/heads/ci/ch8-ub-census-20261202` в `Tiramisu-Cake/verify-rust-std`. У головы `[skip ci]`, ни один workflow не стартует. Не пушить ветку сразу с T: для новой ветки сработали бы `esbmc`/`rustc`/`verifast`.
4. Push T: `906c3338a4` → та же ветка (fast-forward от W2). Стартует один run `CH8 UB census`, Actions variables не нужны.
5. Опрос не чаще раза в 10 мин. При «repository invocation blocked» — стоп и сообщение владельцу (прецедент 2026-11-12). Повтор — новый T с `attempt: 2` и `go: true`, без изменения входов.
6. После run: скачать `ub-census-summary`, построить `a.tsv` из `46888811073` и пересчитать `aggregate --baseline-a` локально. Затем ручной разбор не-VERIFIED по правилу выше.

Предлагаемая строка ledger:

> | `<дата>` | SmallSort UB census for verify-rust-std 733: 247 harnesses × U, V0, V1, V2, U2 (4 partitions each) through run-kani.sh, mutant controls on pin/V1/V2/U2, pin discovery | item 2 | fork Tiramisu-Cake/verify-rust-std ci/ch8-ub-census-20261202, std 791b83df97 (census) and overlay 0c101b2d39 (controls), workflow commit 6c9edda4de, workflow fixes 8ab8ab9c62 and dc8db0b493, trigger 906c3338a4; Kani pin 87c87010ed, V1 4caf097d84, V2 59ef3a579c, U2 b66a0ebef3 (branches ch8-ub-census/* in Tiramisu-Cake/kani); task g0 bec86834c0; review …; GO … | ch8-ub-census.yml … | RESERVED |

## FIX1 после ревью GO_WITH_NITS

M не менялся. Поверх W — коммит W1 `8ab8ab9c62` (только `ch8-ub-census/` и workflow), T пересоздан как `f125aad5c6` на W1. Gate на T: 0; на W1 (`go=false`) и чужом ref: 1.

1. **Результаты при обрыве шага.** `run-invocation.sh` до запуска делает `<std>/result_output_dir` симлинком на `<out>/result_output_dir`. Kani пишет Regular-вывод каждого harness сразу в каталог вызова, который загружается `if: always()`. После штатного завершения симлинк снимается. `collect --kani-dir head/kani_build` читает HEAD/tree Kani напрямую, если `kani.json` не успел появиться. В controls добавлен шаг `if: always()`, который собирает вызовы без `summary.json`. Сценарий 62 TIMEOUT × 600 с / 2 ≈ 310 мин + сборка теперь даёт результаты из output-файлов, а не сплошной `NOT_RUN`.
2. **Резервный парсер и исходы.** «CBMC failed with status N» и «CBMC did not finish reporting its results (exit status N)» → `CRASH` с этим текстом. Вердикт FAILURE без упавшей проверки (из export с `failure_kind` или из output-файла) → `FAILED_NO_CHECK`.
3. **Aggregate.** Для каждой из пяти конфигураций ожидаются все 247 имён `harnesses.tsv`. Недостающее — строка `NOT_RUN`, `result_source=MISSING_ARTIFACT`, с партицией по round-robin. Строки вызовов с `identity_ok=false` в счёт не идут: столбец `Excluded`, причина в «Invocation problems». Дубликаты (config, harness) отбрасываются с записью. 20 строк контролей (`partition=0`: pin 4+2+2, v1 2+2, v2 2+2, u2 2+2) считаются отдельно и в census-счёт не входят.
4. **Кап.** 13 GiB вместо 6 GiB (только защита раннера). `OOM_CAP` и `OOM_OTHER` в сводке разделены.

Ниты:
- `workflow_dispatch` убран, остался только push-trigger;
- порядок запуска явно требует первым пушем ветки W1 с `[skip ci]`;
- перед T сверяются головы kani5196, kani5234, kani5235 (на 2026-12-02 14:48Z совпадают);
- `collect` требует `kani_commit` в export, равный ожидаемому. По `enabled_unstable_features` он сверяет флаг класса: включён ровно запрошенный из `uninit-checks`/`valid-value-checks`, в OFF ни одного, и есть `export-json`. Ещё проверяются `harness_timeout_s == 600` и `--object-bits 12` в `configuration.cbmc_args`. Любое расхождение — `identity_ok=false`;
- в таблицу контролей `SUMMARY.md` добавлены `Exactly one` и состояние identity;
- формулировка V1 уточнена в таблице слоёв: относительно пина это kani5205 + cargo update `9d3e7a9b27` + macOS-правки kissat;
- census-счёт фильтрует строки контролей.

Новые тесты: проверки конфигурации export (5 случаев); `FAILED_NO_CHECK`; обрыв шага с чтением `kani_build`; CRASH-тексты и FAILURE без проверок в парсере; aggregate с достройкой 247 × 5, исключением по identity, раздельным OOM и одной строкой контроля; `run-invocation.sh`, убитый `SIGKILL` группы процессов посреди прогона, оставляет output-файл в каталоге вызова, и `collect` берёт его как `OUTPUT_FILE`. Повторены YAML (без дублей ключей, 20 shell-блоков `bash -n`), `bash -n run-invocation.sh`, `git diff --cached --check`.

## FIX2 после повторного ревью NO_GO

Блокер: Kani называет файлы `--output-into-files` полным именем harness (`result_output_dir/slice::sort::…`), а `actions/upload-artifact@v4` отвергает пути с `:` и роняет загрузку целиком. Так терялись бы все артефакты census и controls. M, W и W1 не менялись. Поверх W1 — коммит W2 `dc8db0b493` (только `ch8-ub-census/` и workflow), T пересоздан как `906c3338a4` на W2. Gate на T: 0; на W2 (`go=false`) и чужом ref: 1.

- **Загрузка.** Новый шаг `Pack per-harness output files` (`if: always()`, перед upload в census и controls) запускает [`pack-outputs.sh`](/root/verify-rust-std-ub-census-20261202/ch8-ub-census/pack-outputs.sh). Он кладёт каждый `<вызов>/result_output_dir` в `<вызов>/result_output_dir.tar.gz` и всегда выходит с 0. Обе загрузки исключают `!${{ runner.temp }}/census/**/result_output_dir/**`. Collect к этому моменту уже свёл эти файлы в `results.csv`, сырые данные едут архивом. Других путей с запрещёнными символами в загрузках нет: имена файлов фиксированы, каталоги — `<cfg>-p<k>` и id вызовов контролей.
- **Тест на пути.** `UploadPathTests` читает из workflow оба шага upload и pack: порядок, `if: always()`, точные строки `path`. Затем он строит каталоги вызовов с файлами `::`, прогоняет `collect` и `pack-outputs.sh` и применяет к дереву паттерны include/exclude из workflow. Проверяется, что ни один загружаемый путь не содержит ``:"<>|*?``, что загружаются оба архива и `results.csv` и что архивы содержат все исходные файлы.
- **`run_state` export.** Kani пишет export с `run_state=INCOMPLETE` до верификации и заменяет его в конце. `summary.json` теперь содержит `export_run_state`. Если он не `COMPLETE`, пишется предупреждение (результаты берутся из output-файлов или `NOT_RUN`). Шаги проверки census и controls требуют `COMPLETE`. Тест: export `INCOMPLETE` без harnesses и один output-файл дают identity ok, 1 VERIFIED и остальные NOT_RUN, плюс предупреждение.
- **Aggregate.** `summary.json` без `results.csv` и `results.csv` без `summary.json` выводятся как проблемы в «Invocation problems». Первый случай учитывается в identity, его harnesses достраиваются как `NOT_RUN`. Строки второго случая идут в `Excluded`. Добавлен тест.
- **Симлинк.** Тест на реальный путь: поддельный `run-kani.sh` читает `readlink <std>/result_output_dir` во время прогона, значение равно `<out>/result_output_dir`. После завершения симлинка нет.
- **OOM_OTHER.** `SUMMARY.md` и раздел лимитов: `OOM_OTHER` может возникнуть и от двух CBMC вместе при `--jobs=2`, когда каждый ниже капа. Источник надо смотреть в `memavailable.tsv` этого вызова.

Повторены: YAML (без дублей ключей, 22 shell-блока `bash -n`), `bash -n` обоих скриптов, `git diff --cached --check`, 31 синтетический тест.

## FIX3 после попытки 1 (run 46909974898)

Попытка 1: V0, V1, V2, все четыре контрольных job, discovery и aggregate прошли. Итог: V0 — 14 VERIFIED / 233 UNSUPPORTED, V1 — 237 / 10 TIMEOUT, V2 — 238 / 9 TIMEOUT. FAILED нет. Все 8 jobs U и U2 потеряли раннер (`The runner has received a shutdown signal`, exit 143) на 35–80-й минуте шага, артефактов U/U2 нет. M и W…W2 не менялись. Сначала подтянут коммит запуска (`git merge --ff-only origin/ci/ch8-ub-census-20261202` → `906c3338a4`). Поверх него — коммит **W3** `0a897a1de9` (только `ch8-ub-census/` и workflow, `[skip ci]`, `RUN-REQUEST.json` v2 с `go=false`). Trigger попытки 2 **T2** `fc0be60908` — на W3, локально. Gate на T2: 0 (16 census-job, controls `[]`, discover `false`, reuse `[46909974898]`); на W3 (`go=false`) и чужом ref: 1.

### Причина гибели раннеров

Версия координатора («`run-invocation.sh` снимает `KANI_JOBS`, и `run-kani.sh` идёт с голым `-j`») по коду и логам не подтверждается:

- `run-kani.sh` кандидата читает `KANI_JOBS` только в `run_verification_subset` (строки 222–228; вызов — строка 309), то есть в режиме `WORKER_INDEX`/`WORKER_TOTAL`. Census идёт неворкерной веткой (строки 310–317): `kani verify-std … "${command_args[@]}" --cbmc-args --object-bits 12`. Там `-j` нет вообще, а наш `--jobs=2` из `kani-args.txt` доходит как есть. Так было и в попытке 1: `kani-args.txt` вызовов в артефактах `controls-*` содержит `--jobs=2`. `unset KANI_JOBS` в `run-invocation.sh` на этой ветке ничего не меняет.
- В пяти доступных логах U/U2 (`cj-*.log`; p1/p2 GitHub не отдаёт) встречаются только `Thread 0:` (1595 строк) и `Thread 1:` (438). `Thread 2`/`Thread 3` нет, CBMC шло не больше двух одновременно.

Вероятная причина — сумма капов. При `--jobs=2` и капе 13 GiB на процесс два CBMC вместе могли занять 26 GiB, а раннер по `runner.txt` попытки 1 даёт 15 983 MiB всего, 14 967 MiB available и 3 GiB swap. Кап на процесс сумму не ограничивал. В момент гибели в логах обоих потоков шли тяжёлые сетевые u64-harness (`network::insertion_safety_u64_n20_offsets*`, `network::mutating_insertion_safety_cell_n20_offsets1_to4`, `helper_contracts::insertion_safety_u64_len3`). У V1 те же harnesses доходили до 4,0–6,2 GiB к таймауту, а `-Z uninit-checks` добавляет к ним инструментацию. Прямого замера нет: `memavailable.tsv` погиб вместе с раннером. Поэтому это вывод, а не измерение. V-jobs в том же окне (15:38–15:59Z) выжили, общей аварии платформы не видно.

### Что изменено

1. **Только U и U2.** `RUN-REQUEST.json` (схема v2) явно называет, что исполняет этот run (`run`) и что агрегат берёт из прежних прогонов (`reuse`: run id и полный `head_sha`). `gate` проверяет выбор:
   - оба поля есть, иначе gate падает и ничего не стартует;
   - конфигурации и контрольные job известны, каждая взята ровно одним источником, вместе они покрывают все пять конфигураций и все четыре job;
   - discovery — ровно из одного источника; `run_id` — целое, `head_sha` — 40 hex.

   Gate пишет выходы `census_matrix`, `census_count`, `controls`, `controls_count`, `discover`. Census и controls берут матрицы из них, у discover, census и controls есть `if:` по этим выходам. Для попытки 2: `run = {census_configs: [U, U2], controls: [], discover: false}`, `reuse = [{run_id: 46909974898, head_sha: 906c3338a4…, census_configs: [V0, V1, V2], controls: [pin, v1, v2, u2], discover: true}]`. Стартуют gate, 16 census-job и aggregate.
2. **Ресурсы.** В `configs.json` теперь `jobs: 2`, `rss_cap_kib: 6291456` (6 GiB на процесс CBMC), `runner_cap_budget_kib: 12582912`. `load_configs` отвергает конфиг, где `jobs × cap` больше бюджета. Сумма капов 12 GiB оставляет около 3 GiB из 15 GiB available на kani-driver, goto-instrument и раннер. Цена: harness, которому нужно больше 6 GiB, станет `OOM_CAP`, а не TIMEOUT. В V1 самый большой пик среди VERIFIED — 5,06 GiB (`helper_contracts::insertion_safety_u64_len3`), все шесть пиков выше 5,4 GiB — у TIMEOUT. `KANI_JOBS` не используется: неворкерная ветка `run-kani.sh` его не читает (см. выше), параллелизм задаёт `--jobs` из `kani-args.txt`.
3. **Memguard.** Вместо bash-сэмплера `run-invocation.sh` запускает `census.py memguard`:
   - каждые 5 с пишет `memavailable.tsv` в прежнем формате;
   - каждые 60 с пишет строку `census-mem: … MemAvailable … MiB; live CBMC RSS MiB: …` в лог job — обычно она сохраняется, даже если раннер умрёт до upload (но в попытке 1 GitHub не отдал логи p1/p2 вовсе);
   - раз в секунду проверяет порог: при `MemAvailable < 1 GiB` (`memguard_min_available_kib`) убивает `SIGKILL` самый большой живой CBMC. Кандидаты — только процессы, о старте которых сообщил shim, без записи `end`, с `comm == cbmc` (защита от переиспользования pid).

   Shim отдаёт 137, kani-driver пишет `OUT_OF_MEMORY`. `collect` по `memguard.jsonl` ставит `oom_source=CENSUS_MEMGUARD`, в сводке это отдельный столбец `OOM_GUARD`. В `summary.json` добавлены `resources`, `memguard_kills`, `min_mem_available_kib`.
4. **Шарды.** Каждая из 4 стандартных партиций (round-robin по `harnesses.tsv`, как раньше) делится на `shards: 2` по позиции внутри партиции. Получается 8 job на конфигурацию, id `U-p1s1` … `U2-p4s2`, размеры 31/31/31/31/31/31/31/30. Колонка `partition` в CSV — по-прежнему номер стандартной партиции census, новая колонка `shard` — `k/n`. `std_partition` (штатная партиция CI из discovery) от шардов не зависит. В `request.json` каждого вызова записаны `partition`, `shard`, `shards`, `jobs`, `rss_cap_kib`, `memguard_min_available_kib`. В CSV на каждой строке — `shard`, `jobs`, `rss_cap_kib`, `source`. Таблица «Sources and resources» в `SUMMARY.md` даёт по конфигурации источник, число вызовов, `--jobs`, кап в GiB, шарды и порог memguard, так что `OOM_CAP` читается с правильным порогом: у U/U2 6 GiB, у V0/V1/V2 попытки 1 — 13 GiB.
5. **Сводная агрегация.** Шаг aggregate (`permissions: actions: read`):
   - скачивает артефакты этого run;
   - для каждого `reuse` берёт запись run из API (`gh api …/actions/runs/<id>` → `run.json`) и его артефакты `ub-census-*` (`gh run download`);
   - запускает `census.py aggregate --request RUN-REQUEST.json --reuse-root … --run-id $GITHUB_RUN_ID`.

   Aggregate берёт из каждого источника только назначенное ему: census по `config`, controls по Kani, discovery. Прочее (например, частичный `U-p1` из прошлого run и старый `ub-census-summary`) идёт в список «Ignored». Проверка идентичности между прогонами:
   - запись reused run: `id`, `head_sha`, `head_branch` и `path` workflow совпадают с запросом;
   - в каждом выбранном вызове `request.json` называет Std `791b83df97`/`ee5ae2e4d5` (controls — `0c101b2d39`), Kani commit/tree и флаги из `configs.json`;
   - собственный `identity_ok` вызова истинен;
   - каждый запрошенный harness есть в `harnesses.tsv`, и ни один не запрошен дважды для одной конфигурации;
   - у каждого Kani (`pin` — общий для U, V0 и контролей pin) один набор версий `tools` по всем вызовам обоих прогонов.

   Результат — раздел «Cross-run identity» в `SUMMARY.md` и `aggregate.json` (`cross_run_ok`, `identity_problems`, `coverage` — сколько из 247 запрошено по каждой конфигурации, `ignored`, `sources`, `resources`). При расхождении aggregate всё равно пишет и загружает сводку, но шаг завершается с 1. Строки старого формата (`results.csv` без `shard`/`jobs`/`rss_cap_kib`) дополняются из `request.json` вызова.
6. **Контроли: два отказа у мутанта.** Разбор по артефактам `controls-v1`, `controls-v2`, `controls-u2` (`export.json` и Regular-вывод из `result_output_dir.tar.gz`):

   | Мутант | Упавшие проверки | Описание | Место |
   | --- | --- | --- | --- |
   | V1, V2 `valid_char_stable_n09_corrupt` | `valid_char_stable_n09_body::<true>.safety_check.21` и `.24` | обе «Undefined Behavior: Invalid value of type `char`» | обе `ub_census.rs:70:26`, `let first = unsafe { *values_ptr };` |
   | U2 `uninit_merge_scratch_u8_n04_unwritten` | `uninit_merge_scratch_u8_n04_body::<true>.safety_check.7` и `.10` | «Reading from an uninitialized pointer of type `*mut u8`» и «… of type `u8`» | обе `ub_census.rs:110:26`, `let value = unsafe { *dst.add(index) };` |

   В позитивных корнях (тот же код, чтение записанного слота) те же проверки `<false>.safety_check.21/.24` и `.7/.10` есть и проходят (`SUCCESS`). Это две проверки, которые Kani ставит на одно и то же чтение (одна и та же колонка выражения), а не два разных нарушения. Критерий в `census.py` теперь такой: мутант MATCH, если он `FAILED` и каждая упавшая проверка — ожидаемого класса в строке мутации. Класс = `class == safety_check` и описание по `controls.expected_checks` (`^Undefined Behavior: Invalid value of type ` для validity, `^Undefined Behavior: Reading from an uninitialized pointer of type ` для uninit), файл — `ub_census.rs`, строка — маркер. Число отказов показывается, но не обязано быть 1. Колонка `Exactly one` заменена на `All failed expected` и `Failed checks`. Вердикты контролей reused run aggregate пересчитывает по их `export.json`. На реальных артефактах `46909974898`: v1-V1, v2-V2, u2-U2 — MATCH, 2 ожидаемых отказа. pin-U и pin-V0 остаются `FLAG_NOT_WORKING`:
   - pin-U: `unsupported_construct` «Interaction between raw pointers and unions is not yet supported» на `ub_census.rs:97`, `MaybeUninit::as_mut_ptr`;
   - pin-V0: `copy_nonoverlapping` для `*const char`.

   Для U на пине это значит, что маршруты со scratch `MaybeUninit` скорее всего дадут UNSUPPORTED, как V0 в попытке 1.

### Длительность попытки 2, оценка

Худший шард: 31 harness, `--jobs=2`, все до таймаута 600 с — ⌈31/2⌉ = 16 волн × 10 мин = 160 мин верификации. Накладные расходы в попытке 1: 1–3 мин до шага Run, 3–5 мин внутри него до первой проверки (сборка Kani, компиляция std). Итого около 170–175 мин против 320 мин шага и 345 мин job. Без шардов худшая партиция (62 harness, 31 волна × 10 мин = 310 мин плюс накладные) упиралась бы в предел шага, поэтому шарды, а таймаут не поднят. Типичный шард U2 ближе к V1: самая долгая партиция V1 — 115 мин VT, то есть 60 мин VT на шард, около 30–40 мин wall при `--jobs=2`. U на пине, судя по контролю, будет быстрым, с массовым UNSUPPORTED. Одновременно 16 census-job + gate + aggregate, под лимитом 20. Минут не тарифицируют: форк публичный.

### Локальные проверки FIX3

- **Синтетика.** [`test_census.py`](/root/verify-rust-std-ub-census-20261202/ch8-ub-census/test_census.py): 38 тестов, OK; 8 прогонов подряд — OK после устранения гонки в тесте `run-invocation.sh` (фальшивый `run-kani.sh` ждёт первой записи memguard). Новое и изменённое:
  - шарды покрывают 247 ровно один раз в каждой конфигурации и не выходят за свою партицию; размеры 31…30; план U+U2 — 16 job;
  - ресурсы в `request.json`; бюджет `jobs × cap` отвергает кап 7 GiB; худший шард 160 мин;
  - gate с выходами (`census_matrix` из 16 id, `controls=[]`, `discover=false`, `reuse_runs=[7]`) и 10 негативных случаев выбора: нет `run`/`reuse`/поля, конфигурация занята дважды, конфигурация или job ничьи, discovery у двух источников, короткий `head_sha`, `run_id` строкой, неизвестная конфигурация;
  - закоммиченный `RUN-REQUEST.json` проходит выбор и называет `46909974898`/`906c3338a4`;
  - memguard: сквозной тест через настоящий shim (живой CBMC убит, shim 137, `memguard.jsonl`, `rss_by_harness` → `guarded`, `classify` → `CENSUS_MEMGUARD`, сводка → `OOM_GUARD`) и выбор жертвы на поддельном `/proc` (самый большой; переиспользованный pid и завершённый процесс не трогаются; порог 0 и достаточная память — без действия);
  - `run-invocation.sh` запускает memguard: `memavailable.tsv` и строка `census-mem:` в выводе;
  - контроли: два ожидаемых отказа → MATCH с `n_failed=2`; второй отказ другого класса, с описанием uninit или на другой строке → MISMATCH;
  - сводная агрегация: U/U2 из «этого run» в шардах с капом 6 GiB, V0/V1/V2 из run `46909974898` в старом формате (без `shard`/`jobs`/`rss_cap_kib`, кап 13 GiB), контроли с пересчётом вердикта, discovery, лишний `U-p1` в reused run → Ignored. Итог — 247 × 5 без `MISSING_ARTIFACT`, `cross_run_ok`. 9 негативных вариантов дают код 1 и «FAILED» в сводке: чужой `head_sha`, чужая ветка, чужой Kani в reused `V1-p2`, чужой Std, harness в двух шардах, harness вне списка, разные `tools` у одного Kani, вызов с `identity_ok=false`, непокрытая конфигурация;
  - структура workflow: выходы gate, `if:` и матрицы discover/census/controls, `--shard`, имя артефакта, права и шаги aggregate.
- **На реальных артефактах попытки 1.** Новый `aggregate` в режиме reuse на скачанных `ub-census-*` из `46909974898` (пустой «этот run»): идентичность OK. V0 14/233, V1 237/10, V2 238/9 и VT совпадают со сводкой попытки 1. U/U2 — 247 `NOT_RUN`. Вердикты 9 контрольных вызовов пересчитаны.
- YAML без дублей ключей, 23 shell-блока `bash -n`, `bash -n` обоих скриптов, `git diff --check` — чисто.

### Порядок запуска попытки 2

С FIX3b вместо W3/T2 пушатся W3b `8e6b9d7af2` и T2b `fc52e085d6` (см. [FIX3b](#fix3b-после-ревью-fix3-go_with_nits)); остальное без изменений.

1. Сверить головы kani5196/5234/5235 как в пункте 1 общего порядка (Kani-ветки и `configs.json` не менялись).
2. Push W3 `0a897a1de9` → `refs/heads/ci/ch8-ub-census-20261202` (fast-forward от `906c3338a4`). У головы `[skip ci]`; workflow и так не стартует, потому что у W3 `go=false`.
3. Push T2 `fc0be60908` → та же ветка. Стартует один run: gate, 16 census-job U/U2, aggregate. Discover и controls пропускаются.
4. Опрос не чаще раза в 10 мин. Если раннер всё же погибнет, последние строки `census-mem:` в логе job обычно покажут память. Повтор только упавших шардов этот механизм пока не умеет: `run` выбирает конфигурации целиком.

Предлагаемая строка ledger:

> | `<дата>` | SmallSort UB census for verify-rust-std 733, attempt 2: U and U2 only, 247 harnesses × 2 configs in 4 partitions × 2 shards, --jobs=2, CBMC RSS cap 6 GiB, memguard 1 GiB, aggregated with V0/V1/V2, controls and discovery of run 46909974898 | item 2 | fork Tiramisu-Cake/verify-rust-std ci/ch8-ub-census-20261202, std 791b83df97, workflow fix 0a897a1de9 on trigger 906c3338a4, trigger fc0be60908; Kani pin 87c87010ed, U2 b66a0ebef3; review …; GO … | ch8-ub-census.yml … | RESERVED |

## FIX3b после ревью FIX3 (GO_WITH_NITS)

Ревью W3 `0a897a1de9` + T2 `fc0be60908`: блокирующего нет, одно should-fix и пять нитов. Поверх W3 — коммит **W3b** `8e6b9d7af2` (только `ch8-ub-census/` и workflow, `[skip ci]`, `go=false`). Новый trigger попытки 2 **T2b** `fc52e085d6` на W3b, локально, в ветке `local/ch8-ub-census-trigger-20261202`. Старый T2 `fc0be60908` заменён, его не пушить. Gate на T2b: 0 (16 census-job, controls `[]`, discover `false`, reuse `[46909974898]`); на W3b (`go=false`) и чужом ref: 1.

### should-fix: внешний SAT-решатель вне кэпа и сторожа

`verify/network.rs:399` (`dispatch_safety_unstable_bytes16_n32`) идёт с `#[kani::solver(kissat)]`: CBMC запускает kissat дочерним процессом. Остальные `#[kani::solver(cadical)]` (`network.rs:1093`, `types.rs:112/126/163`) — встроенный в CBMC решатель, отдельного процесса нет. Раньше шим мерил и капил только сам CBMC, а сторож видел и убивал только его PID. Теперь:

- **Шим** ([`cbmc_wrap.py`](/root/verify-rust-std-ub-census-20261202/ch8-ub-census/cbmc_wrap.py)):
  - запускает CBMC в новой группе процессов (`setpgid` и в ребёнке, и в родителе), id группы = pid CBMC, поле `pgid` в записи `start`;
  - на каждом сэмпле (0,25 с) суммирует `VmRSS` всех процессов группы (по `/proc/<pid>/stat`, поле pgrp);
  - пик = максимум из `VmHWM` CBMC и суммы по группе. Кап сравнивается с этим пиком и убивает всю группу (`killpg SIGKILL`);
  - после того как CBMC собран (`wait4`), убивает всё, что осталось в группе, поэтому решатель не переживает свой CBMC;
  - запись `end` дополнена полями `group_peak_kib`, `max_procs`, `leftovers_killed`; `maxrss_kib` = max(`ru_maxrss`, пик группы). `cbmc_peak_rss_kib` в CSV — это пик группы CBMC + решатель.
- **Сторож** (`census.py memguard`): единица учёта — группа из журнала шима.
  - Живая группа: её лидер — процесс `cbmc` с pgrp = pgid. Размер — сумма `VmRSS` её процессов без зомби. Ниже порога убивается самая большая группа целиком (`killpg`).
  - **Сирота**: CBMC группы уже нет, а процессы с её pgid живы. Так бывает при таймауте: kani-driver убивает шим, CBMC умирает по `PDEATHSIG`, а kissat остаётся. Сирот сторож убивает на каждом шаге (раз в секунду) независимо от памяти и пишет запись `orphan_kill`. Поэтому решатель больше не держит память и сторож не добивает из-за него соседний невиновный CBMC.
  - Если pid лидера переиспользован лидером новой чужой группы, группа снимается с учёта без сигнала. Если переиспользован не-лидером, оставшиеся процессы старой группы считаются сиротами.
  - В `summary.json` добавлено `memguard_orphan_kills`, в строке `census-mem:` — МиБ и число процессов каждой группы.
- **Тесты на дерево процессов** (фальшивый CBMC запускает дочерний процесс-«решатель» в своей группе):
  - **кап по группе**: решатель растёт, CBMC сам маленький (`ru_maxrss` < капа); шим выходит с 137, `group_peak_kib` больше капа, `max_procs` ≥ 2, решатель мёртв;
  - **решатель не переживает CBMC**: CBMC завершился с 0, решатель убит, `leftovers_killed = 1`;
  - **сирота и группа**: шим убит `SIGKILL`, как при таймауте, и тест сначала проверяет, что решатель действительно остался жив. Один шаг сторожа без порога убивает сироту (`orphan_kill`, 1 процесс). Затем при пороге выше любой памяти сторож убивает живую группу целиком: шим 137, решатель мёртв, `memguard_kill`, 2 процесса, `rss_by_harness` → `guarded` только у второй;
  - **выбор на поддельном `/proc`**: группа CBMC + решатель (9000) больше одиночного CBMC (8000); сироты убиваются раньше и независимо от памяти; переиспользованный лидер, зомби и переиспользованный не-лидер не получают сигнала.

### Ниты

1. **Упавший сторож.** Перед остановкой сторожа `run-invocation.sh` проверяет `kill -0`. Если сторож уже мёртв, его код выхода пишется в `memguard.dead`, в stderr идёт предупреждение. `collect` добавляет в `summary.json` warning «memguard exited early (status N): no memory floor and no orphan cleanup for the rest of the run». Шаг проверки census выводит `warnings`. Тест: `memguard_min_available_kib` нечисловой, сторож падает сразу с 2, предупреждение есть в stderr и в `summary.json`.
2. **Лог job.** Формулировка смягчена: строки `census-mem:` в логе job **обычно** переживают гибель раннера; в попытке 1 GitHub не отдал логи p1/p2 вовсе. Исправлено в FIX3 ниже, в «Рисках» и в комментариях кода. Строка `census-mem:` теперь печатается до записи в `memavailable.tsv`.
3. **Сквозная идентичность и счёты.** Вызов, не прошедший сквозную проверку, получает в `summaries.json` `identity_ok=false` и `cross_run_problems`, его строки — `identity_ok=false`, они уходят в `Excluded`:
   - чужой Std или Kani, harness вне `harnesses.tsv` или собственный `identity_ok=false` — сам этот вызов;
   - несовпадение записи reused run — все вызовы этого источника;
   - harness, запрошенный дважды, — оба вызова;
   - разные `tools` у одного Kani — все вызовы этого Kani, потому что виноватого не определить.

   Тест: чужой Kani в reused `V1-p2` исключает ровно его 62 строки (V1: 185 VERIFIED, 62 Excluded). Чужой `head_sha` reused run исключает все 247 строк V0/V1/V2 и его контроли, а U/U2 этого run остаются в счёте.
4. **`conclusion`/`run_attempt`.** Записи `reuse` в `RUN-REQUEST.json` обязаны называть ожидаемые `conclusion` (`success`/`failure`/`cancelled`) и `run_attempt` (целое ≥ 1); иначе gate падает. Для попытки 2: `conclusion: failure` (U/U2 потеряли раннеры), `run_attempt: 1`. Это совпадает с API на 2026-12-02. Aggregate сверяет `run.json` с запросом: `id`, `head_sha`, `head_branch`, `path`, `status == completed`, `conclusion`, `run_attempt`. Тесты: три новых негативных случая в aggregate и два в gate.
5. **Незакрытый файл.** `records()` в тестах шима читает журнал через `with`. Заодно устойчивым к гонке стал `test_child_dies_with_killed_shim`: он ловил `ProcessLookupError` на `/proc/<pid>/stat` умирающего процесса, теперь использует общий `wait_dead`.

### Проверки FIX3b

- Синтетика: 43 теста OK, 10 прогонов подряд — OK.
- YAML без дублей ключей, 23 shell-блока `bash -n`, `bash -n` обоих скриптов, `git diff --check` — чисто.
- `aggregate` на реальных артефактах `46909974898` с новым `RUN-REQUEST.json` и записью run из API: идентичность OK, включая `status`, `conclusion=failure` и `run_attempt=1`; V0 14/233, V1 237/10, V2 238/9 как в попытке 1.

| Вход gate | SHA-256 на W3b/T2b (FIX3b) | Относительно W3 |
| --- | --- | --- |
| `configs.json` | `7faa7a3ff41aa8e11caa675757c74111dbaa275dd574bae732daec1b76a1790a` | без изменений к FIX3 |
| `harnesses.tsv` | `407c57479d14bda5a57caa78c5fa3e215b28535f0970941a743ea23decc18d0f` | без изменений |
| `known-issues.json` | `ca0c83cbaa8b44131f83bed781609682d16d33397330203c2479bf8b2e35907e` | без изменений |
| `census.py` | `1c5b76055123f6ebe3a44a5f7c341bd7dc9368042ffbbd9242727a64dae07def` | FIX3: `3408470e…32fe` |
| `cbmc_wrap.py` | `b51ec03ed44d5cd4ae7e1ba796846a371001c601932ee6c094f8b89fea48e4d1` | FIX3: `dcf1875c…eb50` |
| `run-invocation.sh` | `4b49d263c65bc69591fa3e6ba71b41f8b37e704aca6f8d135376622b06f4d1df` | FIX3: `298f672c…aaf7` |
| `pack-outputs.sh` | `c03e3c52f25446d483cfb5ff7e8090abb4d8b58a20610a5a4b5348ab8c9ccab2` | без изменений |
| `.github/workflows/ch8-ub-census.yml` | `539cb27883b391f646fac755ca414f3c53233a3e0a485881448e3a2dbd9f8cab` | FIX3: `e9bce346…4ec5` |

`test_census.py` в gate не входит; на W3b его SHA-256 `99c09a0885a0e85b909da4831f8d1021566800e8797bae53c8e56592a8c73d07`.

Порядок запуска попытки 2 — как в FIX3, с заменой: push W3b `8e6b9d7af2` (fast-forward от `906c3338a4`, `[skip ci]`), затем T2b `fc52e085d6`. W3 `0a897a1de9` входит в историю W3b; T2 `fc0be60908` не пушить. В строке ledger: workflow fix `0a897a1de9` + `8e6b9d7af2`, trigger `fc52e085d6`.

## Попытка 3

[Задание](UB-CENSUS-733-CLASSIFY-TASK.md) · [разбор не-VERIFIED U/U2](UB-CENSUS-733-CLASSIFY.md) · попытка 3: `go=NOT_GRANTED` · `proof_credit=NONE` · ledger **Item 2**

Попытка 2 (run `46932516397`, trigger `fc52e085d6`, `success`) дала U и U2 полностью, без гибели раннеров. Не досчитаны 95 строк: U — 22 OOM_CAP и 2 TIMEOUT, U2 — 37 OOM_CAP, 31 OOM_GUARD и 3 TIMEOUT. Это 71 harness. Пики и времена — в [разделе OOM и TIMEOUT разбора](UB-CENSUS-733-CLASSIFY.md#oom-и-timeout). Попытка 3 перезапускает только эти строки, по одному CBMC на раннер с капом 13 GiB. Остальное сводка берёт из двух прошлых прогонов.

### Коммиты

| Слой | Commit | Tree | Что |
| --- | --- | --- | --- |
| Ветка `ci/ch8-ub-census-20261202`, локально подтянута | `fc52e085d644053ccf6fc5f2df2949bd7fa93efc` | `f51c1aaf8f` | T2b попытки 2, уже в origin (`git merge --ff-only origin/…`) |
| Workflow **W4**, локально | `dd6ad3f0cfa9fdbf308ad8c727fd137d8013e48c` | `73b7120fcb29775766d78621f94c579820a7184b` | fast-forward от `fc52e085d6`; только `.github/workflows/ch8-ub-census.yml` и `ch8-ub-census/` (`census.py`, `configs.json`, `RUN-REQUEST.json` с `go=false`, `test_census.py`); `[skip ci]`; голова ветки |
| Trigger **T3**, локально | `0335a2d994043d440a890c52e48b9278639efea5` | `b4bcfd588658ff4fe10e9b78618a1d7a145c47d2` | W4; только `RUN-REQUEST.json`: `go` false→true, `attempt` 2→3. Без `[skip ci]`. Ветка `local/ch8-ub-census-trigger3-20261202` |

Std `791b83df97` и overlay `0c101b2d39` не менялись. Kani-ветки и `configs.json → kani` тоже не менялись: U — пин `87c87010ed`, U2 — `b66a0ebef3`. Голова kani5196 на 2026-12-02 по-прежнему `1c6e63b1f7` (обновлялась 11-26). Автор и коммиттер — `Tiramisu-Cake <igkharin@gmail.com>`, знака решётки перед цифрой нет.

### Что изменено

1. **`run.census_retry` в `RUN-REQUEST.json`.** Схема прежняя (v2), поле необязательное:
   - `base_run_id` — reused run, строки которого перезапускаются;
   - `outcomes` — какие исходы базы можно заменить, подмножество `OOM_CAP`, `OOM_GUARD`, `OOM_OTHER`, `TIMEOUT`;
   - `resources` — `jobs`, `rss_cap_kib`, `memguard_min_available_kib`;
   - `shard_size`;
   - `harnesses` — явный список имён по конфигурации.

   Gate (`check_retry`) проверяет:
   - базовый run есть в `reuse`, и каждая конфигурация retry — его census-конфигурация;
   - исходы из допустимого набора;
   - целые ресурсы, `jobs × rss_cap_kib` не больше бюджета;
   - `shard_size ≥ 1`;
   - списки непустые, без повторов, все имена — из `harnesses.tsv`.

   Прежний выбор (каждая конфигурация ровно у одного источника) не изменился: U и U2 принадлежат `46932516397`, а retry лишь накладывается на его строки.
2. **Retry-job.** `retry_plan` делит список конфигурации round-robin на ⌈n / shard_size⌉ шардов, id `<config>-r<k>`. Gate пишет их в ту же матрицу `census` с `mode: retry` (`partition: 0`, у обычных job — `mode: census`). Шаг prepare в workflow при `mode == retry` вызывает `prepare --config X --retry-shard k --request ctl/ch8-ub-census/RUN-REQUEST.json`.
   - `request.json` такого вызова: `retry` (база, исходы, `shard_size`), `shard`/`shards`, ресурсы retry; `partition: null`.
   - У каждого harness — его стандартная партиция census, `collect` пишет её в строку CSV.
   - `--jobs` в `kani-args.txt` — из ресурсов retry.

   Остальное без изменений: argv через `run-kani.sh`, флаги, `--harness-timeout 600s`, export, шим с капом группы процессов, сторож, collect, pack, upload, проверка identity/`COMPLETE`/`NOT_RUN == 0`.
3. **Замена строк в aggregate (`apply_retry`).**
   - Строка retry заменяет строку `(config, harness)` базового run, если harness есть в списке, исход базы входит в `outcomes` и retry-вызов прошёл свою и сквозную идентичность.
   - Заменённая строка остаётся в новых колонках `prev_outcome`, `prev_source`, `prev_invocation`, `prev_verification_time_s`, `prev_cbmc_peak_rss_kib`, `prev_jobs`, `prev_rss_cap_kib`.
   - Сквозная идентичность retry-вызова (`retry_identity`): та же база и исходы, ресурсы равны `census_retry.resources`, все harness — из списка его конфигурации. Плюс прежние проверки Std, Kani, флагов и `tools`, плюс «harness перезапущен дважды».
   - Нарушение: строка в счёт не идёт, базовая строка остаётся, aggregate завершается с 1.
   - Замена исхода базы, не входящего в `outcomes` (например VERIFIED), — тоже нарушение идентичности.
   - Строка из списка без засчитанного результата (артефакт не дошёл) — не нарушение: базовая строка остаётся, в «Invocation problems» пишется `retry: no counted result … stays`.

   В `SUMMARY.md` — строки `<config> retry` в «Sources and resources», `retry` в списке источников и раздел «Retried rows»: было (исход, `--jobs`/кап, пик, VT) → стало. В `aggregate.json` — `retry` (`listed`, `replaced`).
4. **Бюджет.** `configs.json → census.runner_cap_budget_kib` поднят с 12 до 13 GiB (`13631488`) с примечанием. Это потолок суммы капов одного вызова, ему подчиняются и `jobs × rss_cap_kib` попытки 2 (2 × 6 GiB), и retry (1 × 13 GiB). 13 GiB из 15 GiB available раннера, ещё 1 GiB — порог сторожа. Попытка 1 погибла при 2 × 13 GiB. Добавлена запись `attempt2` (run `46932516397`).

### Запрос попытки 3

`run = {census_configs: [], controls: [], discover: false, census_retry: …}`:

| Поле | Значение |
| --- | --- |
| `base_run_id` | `46932516397` |
| `outcomes` | `OOM_CAP`, `OOM_GUARD`, `TIMEOUT` |
| `resources` | `jobs: 1`, `rss_cap_kib: 13631488` (13 GiB на группу процессов CBMC), `memguard_min_available_kib: 1048576` |
| `shard_size` | 6 |
| `harnesses` | U — 24, U2 — 71: ровно строки `46932516397` с этими исходами, в порядке `harnesses.tsv` |

`reuse`:
- `46909974898`, head `906c3338a4…`, `conclusion: failure`, `run_attempt: 1`: V0, V1, V2, контроли pin/v1/v2/u2, discovery;
- `46932516397`, head `fc52e085d644053ccf6fc5f2df2949bd7fa93efc`, `conclusion: success`, `run_attempt: 1`: U, U2.

Оба совпадают с API на 2026-12-02. Таймаут harness — прежние 600 с из `configs.json`.

Gate на T3: 0, `census_jobs` 16 (`U-r1…U-r4`, `U2-r1…U2-r12`, по 6 harness, у `U2-r12` — 5), `controls []`, `discover false`, `reuse_runs [46909974898, 46932516397]`. На W4 (`go=false`) и чужом ref — 1. Стартуют gate, 16 retry-job и aggregate. Discover и controls пропускаются.

### Длительность, оценка

Худший шаг Run: 6 harness при `--jobs=1`, каждый до таймаута 600 с, — 60 мин верификации. Накладные расходы по попытке 2 (`phase_marks`): сборка Kani 4–5 мин до первой команды verify-std, затем компиляция std. До шага Run ещё 1–3 мин. Итого худший шаг около 70 мин при пределе шага 320 мин и job 345 мин. Ожидаемо меньше: в попытке 2 OOM-строки умирали на 16–283-й секунде, пять строк дошли до таймаута. На V1 без флага 61 из 71 укладывались в 25–540 с, 10 доходили до таймаута. 16 job идут одновременно (лимит 20), весь run — около 75–80 мин плюс aggregate (около 1 мин на скачивание двух прогонов). Минуты форка не тарифицируются.

Если при 13 GiB строка снова `OOM_CAP`, это всё ещё ограничение переписи (раннер 16 GiB), а не инструмента. Её пик в отчёте будет ≥ 13 GiB, против 6 GiB в попытке 2.

### Локальные проверки попытки 3

- **Синтетика.** [`test_census.py`](/root/verify-rust-std-ub-census-20261202/ch8-ub-census/test_census.py): 49 тестов OK, 5 прогонов подряд. Новое:
  - `RetryTests.test_committed_request_retry`: закоммиченный запрос — база, исходы, ресурсы, 24/71 в порядке TSV, reuse обоих прогонов. План — 16 job по ≤ 6, каждый список покрыт ровно один раз. `gate_outputs` даёт 16 retry-записей с `partition 0`;
  - `test_prepare_retry`: `U2-r3` — `--jobs=1`, кап 13 GiB, сторож, `retry`, список и порядок `--harness` = план, партиции = стандартные, TOML U2. Несуществующий шард и конфигурация вне retry — код 2;
  - `test_retry_request_checks`: 14 негативных случаев — чужая база, база без конфигурации, исход VERIFIED, пустые исходы, `jobs 2 × 13 GiB` сверх бюджета, `jobs 0`, нет поля ресурса, `shard_size 0`, повтор имени, имя вне TSV, неизвестная конфигурация, пустой список, нет `outcomes`, U одновременно в `run.census_configs`;
  - `test_aggregate_replaces_listed_rows`: три прогона (V0/V1/V2, контроли, discovery из run 1; U/U2 из run 2 с OOM_CAP у перечисленных; retry этого run). Итог: 247 × 5, `cross_run_ok`. Перечисленные строки — из retry с `jobs 1`, кап 13 GiB, стандартной партицией и `prev_*` = OOM_CAP / run 2 / 6 GiB / jobs 2. Остальные U/U2 — из run 2 без `prev_*`. Строка `U retry` в Sources, раздел «Retried rows»;
  - `test_retry_problems`: база VERIFIED для перечисленного → нарушение, базовая строка остаётся. Retry-вызов с чужим капом → нарушение, его строки не заменяют базу. Отсутствующий артефакт retry → код 0, базовые строки остаются с пометкой;
  - `WorkflowSelectionTests.test_prepare_step_runs_both_modes`: if/else шага prepare из YAML с подставленными записями матрицы gate (retry `U2-r3` и обычный `U-p1s1`) готовит вызов с тем же id и нужным `--jobs`.

  Прежние тесты попытки 2 (`CrossRunAggregateTests`) теперь собирают запрос попытки 2 сами, их ожидания не менялись.
- **На реальных артефактах** `46909974898` и `46932516397` (скачаны с записями run из API) с запросом W4 и пустым «этим run»:
  - aggregate — код 0, `cross_run_ok`, покрытие 247 × 5;
  - счёт как в сводке попытки 2: U 34/0/189/2/22, U2 66/71/39/3/37/31, V0 14/233, V1 237/10, V2 238/9;
  - `ub-census.csv` совпадает со сводкой попытки 2 во всех прежних колонках для всех 1255 строк, новые колонки `prev_*` пусты;
  - 95 пометок `retry: no counted result`, `retry.replaced` = 0/0.
- YAML без дублей ключей, 5 jobs, 23 shell-блока `bash -n`; `bash -n` обоих скриптов; `git diff --cached --check` — чисто.

| Вход gate | SHA-256 на W4/T3 | Относительно W3b |
| --- | --- | --- |
| `configs.json` | `94858e1737d531e42ac74fe436c6ee83b232c040440be7641963957751ed2245` | бюджет 13 GiB, `attempt2` |
| `harnesses.tsv` | `407c57479d14bda5a57caa78c5fa3e215b28535f0970941a743ea23decc18d0f` | без изменений |
| `known-issues.json` | `ca0c83cbaa8b44131f83bed781609682d16d33397330203c2479bf8b2e35907e` | без изменений |
| `census.py` | `1fba9bbb535c193bd87f748655b779fb2a1cf9f5f54f8c6a980d47acdff8ccbf` | retry |
| `cbmc_wrap.py` | `b51ec03ed44d5cd4ae7e1ba796846a371001c601932ee6c094f8b89fea48e4d1` | без изменений |
| `run-invocation.sh` | `4b49d263c65bc69591fa3e6ba71b41f8b37e704aca6f8d135376622b06f4d1df` | без изменений |
| `pack-outputs.sh` | `c03e3c52f25446d483cfb5ff7e8090abb4d8b58a20610a5a4b5348ab8c9ccab2` | без изменений |
| `.github/workflows/ch8-ub-census.yml` | `ff39ceb965f2550002f5181757c466225369c46ce8a0956713918ad474b579a5` | prepare по `matrix.mode` |

`known-issues.json` намеренно не тронут: шаблоны SELECT и 5151 не срабатывают (см. [разбор](UB-CENSUS-733-CLASSIFY.md#подсказки-hint-шаблона)), но подсказки — не вердикт. Правка сменила бы вход без пользы для попытки 3.

### Порядок запуска попытки 3

С доработкой вместо W4/T3 пушатся W4b `0685d8a3ef` и T3b `cc91a3ddd4` (см. [доработку](#попытка-3-доработка)); остальное без изменений.

1. Сверить голову kani5196 (`gh api repos/model-checking/kani/pulls/5196 --jq .head.sha` → `1c6e63b1f786612b7302df6c94abe5248906de12`). Если сдвинулась — U2 по-прежнему `b66a0ebef3`: retry меряет ту же ревизию, что попытка 2, иначе замена строк смешала бы ревизии. Новая голова — отдельная полная конфигурация.
2. Push W4 `dd6ad3f0cf` → `refs/heads/ci/ch8-ub-census-20261202` (fast-forward от `fc52e085d6`). У головы `[skip ci]`; gate и так не пустит: `go=false`.
3. Push T3 `0335a2d994` → та же ветка. Стартует один run: gate, 16 retry-job, aggregate.
4. Опрос не чаще раза в 10 мин. Сводка попытки 3 — `ub-census-summary` этого run: счёт U/U2 уже с заменой, раздел «Retried rows».

Предлагаемая строка ledger:

> | `<дата>` | SmallSort UB census for verify-rust-std 733, attempt 3: retry of the 95 OOM_CAP, OOM_GUARD and TIMEOUT rows of U (24) and U2 (71) from run 46932516397, 6 harnesses per job, --jobs=1, CBMC process-group RSS cap 13 GiB, memguard 1 GiB, timeout 600 s, aggregated over runs 46909974898 and 46932516397 | item 2 | fork Tiramisu-Cake/verify-rust-std ci/ch8-ub-census-20261202, std 791b83df97, workflow change dd6ad3f0cf on trigger fc52e085d6, trigger 0335a2d994; Kani pin 87c87010ed, U2 b66a0ebef3; task g0 5d395d5064; review …; GO … | ch8-ub-census.yml … | RESERVED |

## Попытка 3, доработка

Ревью W4 `dd6ad3f0cf` + T3 `0335a2d994`: GO_WITH_NITS, одно should-fix и два нита. Поверх W4 — коммит **W4b** `0685d8a3ef290000ce36f0817d7f998a4b3e5844` (tree `5e63845ae05edb73f09d9359a4fa6c5e3cd7a59b`). Он меняет только `ch8-ub-census/` (`census.py`, `configs.json`, `test_census.py`, хеши в `RUN-REQUEST.json`), с `[skip ci]` и `go=false`; это голова ветки `ci/ch8-ub-census-20261202`, локально. Новый trigger **T3b** `cc91a3ddd4d4df333f9280466df252b8c6903e23` (tree `cb75e9909425fd195ec821fd2e6eb0fdbb5958b5`) лежит на W4b в ветке `local/ch8-ub-census-trigger3b-20261202`. Он меняет только `go` false→true и `attempt` 2→3. T3 `0335a2d994` заменён, его не пушить. Gate на T3b: 0 (16 retry-job, controls `[]`, discover `false`, reuse `[46909974898, 46932516397]`). На W4b (`go=false`) и на чужом ref: 1. Список harness, ресурсы и workflow не менялись.

### should-fix: retry без результата затирал измеренный исход

Раньше retry-job, который не скомпилировался, был обрезан таймаутом шага или дал неполный export, получал от `collect` строки `NOT_RUN` (`result_source NONE`) с `identity_ok=true`: проблемы export в identity не входят. `apply_retry` принимал их и заменял измеренный OOM_CAP/OOM_GUARD/TIMEOUT базового прогона на NOT_RUN без пометки.

Теперь:
- `retry_has_result(row)` — ложь при `outcome == NOT_RUN` или `result_source == NONE`;
- такая retry-строка не участвует в замене, базовая строка остаётся в счёте. В «Invocation problems» пишется `retry: <config> <harness> has no result in <invocation> (NOT_RUN: <причина>); its run 46932516397 row stays`;
- это не нарушение идентичности, aggregate завершается с 0;
- docstring `apply_retry` описывает все три исхода retry-строки.

Тест `RetryTests.test_retry_problems`, случай `not_run`: в retry-job `U-r1` у одной перечисленной строки `NOT_RUN`, `result_source NONE`, «no export.json (compile or job failure)», вызов с `identity_ok=true`. Итог: код 0, строка остаётся из run 2 (`OOM`, `CENSUS_RSS_CAP`, без `prev_*`), пометка есть, `replaced` U 2 из 3, счёт U — 246 VERIFIED / 1 OOM_CAP / 0 Excluded. Отдельно проверено, что `TIMEOUT` с `result_source NONE` — тоже «нет результата».

### Нит: бюджет капа зависит от `--jobs`

`configs.json → census`: `runner_cap_budget_kib` вернулся к 12 GiB (`12582912`), это потолок `jobs × rss_cap_kib` при `--jobs ≥ 2`. Новый `runner_cap_budget_single_kib` = 13 GiB (`13631488`) действует только при `--jobs=1`. `cap_budget(census, jobs)` выбирает потолок. Его используют `load_configs` (2 × 6 GiB попытки 2) и `check_retry` (1 × 13 GiB попытки 3). Примечание в `configs.json` объясняет обе величины. Новые негативные случаи `test_retry_request_checks`: `jobs 2 × 6,5 GiB` (13 GiB) — отказ по бюджету `--jobs=2 (12582912 KiB)`; `jobs 1 × (13 GiB + 1 KiB)` — отказ по бюджету `--jobs=1`.

### Нит: отброшенные retry-строки остаются в CSV как Excluded

Retry-строка отбрасывается, если её вызов не прошёл свою или сквозную идентичность, harness не в списке, у базы нет строки, исход базы не из `outcomes` или строка пришла дважды. Теперь такая строка не исчезает: она остаётся в `ub-census.csv` с `identity_ok=false` и новой колонкой `retry_status = excluded: <причина>`. В сводке она попадает в столбец Excluded своей конфигурации рядом с базовой строкой, которая по-прежнему в счёте. Заменившие строки получают `retry_status=replaced`.

Retry-строки без `census_retry` в запросе (это уже нарушение идентичности) тоже остаются как Excluded. `complete_census_rows` пропускает такие строки мимо проверки дублей `(config, harness)`, чтобы не задеть базовую.

Тесты:
- база VERIFIED → retry-строка Excluded с причиной «was VERIFIED», базовая строка VERIFIED в счёте, U 247 / Excluded 1;
- чужой кап у `U-r1` → обе его строки Excluded (`excluded: invocation U-r1 failed its identity checks`), базовые OOM в счёте, U 245 / 2 OOM_CAP / Excluded 2.

### Проверки доработки

- Синтетика: 49 тестов OK, 5 прогонов подряд.
- YAML: 23 shell-блока `bash -n`; `git diff --cached --check` — чисто.
- `aggregate` на реальных артефактах `46909974898` и `46932516397` с запросом W4b и пустым «этим run»: код 0, `cross_run_ok`. Счёт как в попытке 2. `ub-census.csv` совпадает со сводкой попытки 2 во всех прежних колонках для всех 1255 строк, новые колонки пусты. 95 пометок `retry: no counted result`.

| Вход gate | SHA-256 на W4b/T3b | Относительно W4 |
| --- | --- | --- |
| `configs.json` | `c3a84462ee1057e5191d962481148e8f348ace459569bfab5c4181413ef3103e` | бюджет по `--jobs` |
| `census.py` | `33388cf06633a9f829b01c07d88927102c791aa2b6ec953a2159645b4cd0287f` | `retry_has_result`, Excluded, `cap_budget` |
| `.github/workflows/ch8-ub-census.yml` | `ff39ceb965f2550002f5181757c466225369c46ce8a0956713918ad474b579a5` | без изменений |
| `harnesses.tsv`, `known-issues.json`, `cbmc_wrap.py`, `run-invocation.sh`, `pack-outputs.sh` | как на W4 | без изменений |

Порядок запуска — [как в попытке 3](#порядок-запуска-попытки-3): сверить голову kani5196, push W4b `0685d8a3ef` (fast-forward от `fc52e085d6`, в историю входит W4 `dd6ad3f0cf`), затем T3b `cc91a3ddd4`. В строке ledger: workflow change `dd6ad3f0cf` + `0685d8a3ef`, trigger `cc91a3ddd4`.

## База A

[Задание](/tmp/claude-0/-root/5ce1713f-0d75-4ce2-92ab-bcf1e5df1b74/scratchpad/census-baseline-a.md) · `proof_credit=NONE` · коммит **W5** `813e810a6fcac6ccc35b7b99142a114375fb154b` (tree `7d5c8b3d17`) в `ci/ch8-ub-census-20261202`, локально. Он лежит поверх T3b `cc91a3ddd4` (голова origin), `[skip ci]`, добавляет пять файлов в `ch8-ub-census/`. `RUN-REQUEST.json` и входы gate не тронуты, поэтому push W5 workflow не запустит. Push не было.

**Источник A.** Артефакт `ubuntu-latest-results.tar.gz` run `46888811073` содержит только scan-анализ std (`*_scan_*.csv`, `summary.csv`), результатов верификации в нём нет. Job «Build JSON from logs», который собрал бы их, отменён. Поэтому A собрана, как и было запланировано в handoff, из terse-логов четырёх Ubuntu job партиций попытки 1 (все `success`, Std `791b83df97`, `WORKER_TOTAL=4`, `KANI_JOBS=2`, без `--harness-timeout`). Job ids: p1 `143487019223`, p2 `143487019392`, p3 `143487019325`, p4 `143487019185`. Логи взяты через `gh api …/jobs/<id>/logs` в `/root/ch8-artifacts/run-46888811073/logs/`. macOS не используется.

**`baseline_a.py build`.**
- Разбор по потокам: `Thread N: Checking harness …` → `VERIFICATION:- …` → `Verification Time`.
- Harness, которого нет ни в одном логе, получает `MISSING` без подстановки времени. Начатый без вердикта — `INCOMPLETE`. Повтор harness — ошибка.
- Проверка разбора: в каждом логе разобрано 552 harness, это совпадает со строкой job `Complete - 552 successfully verified harnesses, 0 failures, 552 total`.

**Итог.** [`baseline-a/a.tsv`](/root/verify-rust-std-ub-census-20261202/ch8-ub-census/baseline-a/a.tsv), SHA-256 `aa91dc64…f339af2`: все **247 VERIFIED**, MISSING нет. 186 в партиции 2 и 61 в партиции 4, совпадает с `std_partition` discovery для всех 247. VT A: сумма 6584 с, максимум 183,8 с, выше 120 с — 6 harness.

**`baseline_a.py report`** дописывает в `SUMMARY.md` раздел «Time against A» и пишет `time-vs-a.tsv`:
- по каждой конфигурации — harness, VERIFIED и там и в A: число, суммы VT, отношение сумм, медиана и максимум отношений;
- список V1 выше 120 с с исходом и VT A.

Сравнение оценочное: A шла при `--jobs 2` рядом с не-SmallSort harness, census — на своих раннерах.

**Проверка на двух готовых прогонах** (`final-with-a.sh none`: скачивание `46909974898` и `46932516397`, aggregate с `--baseline-a`, report):
- код 0, идентичность OK;
- строка «A (baseline)» в таблице VT по партициям: p2 4000,1 с, p4 2584,0 с;
- `a_outcome` заполнен у всех 1235 census-строк.

| Конфигурация | VERIFIED и там и в A | Σ VT / Σ VT A | Медиана отношения | Максимум | Не VERIFIED |
| --- | ---: | ---: | ---: | ---: | ---: |
| V1 | 237 | 2,57 | 1,95 | 16,1 | 10 |
| V2 | 238 | 2,66 | 2,04 | 17,0 | 9 |
| U | 34 | 7,95 | 5,60 | 70,6 | 213 |
| U2 | 66 | 6,18 | 5,10 | 75,3 | 181 |

V1 выше 120 с — 45 harness: 10 TIMEOUT при 31–97 с у A и 35 VERIFIED. Самые дорогие относительно A — сетевые `insertion_safety_u64_*`, примерно ×10–19. U/U2 до попытки 3 — по малой и смещённой выборке (только VERIFIED), после неё числа изменятся.

**Тесты.** `test_baseline_a.py` — 3 синтетических теста, OK:
- чередование потоков, `SUCCESSFUL (… panics as expected)`, FAILED, INCOMPLETE, MISSING, чужой harness игнорируется, строка `Complete`;
- партиции и повторы — код 2;
- отчёт: отношения, исключение строк без идентичности и контролей, отсутствующий в A harness.

`test_census.py` — 49 OK (`census.py` не менялся). `bash -n final-with-a.sh`, `git diff --cached --check` — чисто.

**Команда финальной сводки** — после завершения run `46949698771`, из worktree на W5 (или после push W5):

```
cd /root/verify-rust-std-ub-census-20261202
bash ch8-ub-census/final-with-a.sh 46949698771 /root/ch8-artifacts/ub-census-final-46949698771
```

Скрипт качает `ub-census-*` этого run и обоих reused run из `RUN-REQUEST.json` с записями API, запускает `census.py aggregate --request … --baseline-a ch8-ub-census/baseline-a/a.tsv`, затем `baseline_a.py report`. Итог — `…/summary/SUMMARY.md` (счёт с заменой retry-строк, «Retried rows», A, «Time against A»), `ub-census.csv`, `time-vs-a.tsv`. Выходной каталог должен быть новым. Код выхода — код aggregate.

## Риски и границы

- **Вакуумность.** VERIFIED с флагом не доказывает, что проверки класса реально стояли на пути. Если flag-проверки срезаны unsupported-assume ранее по пути, VERIFIED не означает отсутствия UB. Колонки `covers_*` и `n_properties` в сравнении с A помогают это заметить. Контроли показывают, что флаг ловит мутацию на двух маршрутах, а не полноту на всех 247.
- **Компиляция одним вызовом.** Паника kani-compiler под флагом (класс 4850/4852/4854) роняет весь вызов (с FIX3 для U/U2 — шард): все его harnesses получают `NOT_RUN` с логом компиляции. Автоматического деления нет. Решение о повторе принимается по логу.
- **Пик RSS** — процессы CBMC, с FIX3b вместе с их внешним SAT-решателем (группа процессов). goto-instrument и kani-compiler не входят, их общий след виден в `memavailable.tsv` и, с FIX3, в строках `census-mem:` лога job. При таймауте пик — нижняя граница. Memguard убивает только группы процессов CBMC, запущенных через shim (CBMC и его решатель), и сирот таких групп.
- **Гибель раннера.** Если раннер всё же умрёт, артефакта шарда не будет, его 30–31 harness станут `NOT_RUN` (`MISSING_ARTIFACT`), а последние строки `census-mem:` в логе job обычно покажут память до гибели (если GitHub отдаст лог; в попытке 1 логи p1/p2 не отдал).
- **macOS** не измеряется: по заданию только Ubuntu.
- **Время и соседство.** Census идёт на свежих раннерах. Сравнение с A по партициям — оценка стоимости флага, а не точное измерение.
- **Kani main.** К 2026-12-02 Kani main ушёл вперёд (`02261a064d`). V1/V2 намеренно сидят на `8c6dba5935` с 11-21, как в REV2 repin. В отчётах это «Kani main `8c6dba5935` с nightly-2026-11-21» с отдельными commit/tree кандидата.

## Воспроизведения

**READY_FOR_REVIEW** · `go=NOT_GRANTED` · `proof_credit=NONE` · ledger Item 1, как перепроверка ITER/SELECT 26.11. [Задание](UB-CENSUS-733-REPRO-TASK.md) · [Черновики и группы](UB-CENSUS-733-CLASSIFY.md#черновики-воспроизведений-класс-б)

Пакет для одного Ubuntu job. Он запускает шесть standalone harness из черновиков ARGBUF и CLOSURE, каждый OFF и ON (`-Z uninit-checks`), всего 12 корней. Путь тот же, что у run `45842925562`: control `5ff3ce8735`, триггер в `uninit-ci/ch8-q-pilot-v1` форка `Tiramisu-Cake/kani`, Kani — голова kani5196 `1c6e63b1f7` с `nightly-2026-11-23`. Голова PR на 2026-12-02 та же (`gh api`, только чтение).

### Коммиты

| Поле | Значение |
| --- | --- |
| Worktree | `/root/kani-ch8-kani5196-argbuf-closure-control-20261202` |
| Control branch | `ch8-kani5196-argbuf-closure-control` |
| Control commit | `dc0a9ce0d53937c57cc510a35463642fe659fee5` |
| Control parent | `5ff3ce873558c80003b32851bc2223988f098ca4` (перепроверка ITER/SELECT) |
| Control tree | `427077ba9a00908a2170ee2beb629ab74700046b` |
| Review-trigger branch | `ch8-kani5196-argbuf-closure-review-trigger` |
| Review-trigger commit | `a6f0f5ecd434652a523f23580bd033efc720fadf` (`[skip ci]`) |
| Review-trigger tree | `427077ba9a00908a2170ee2beb629ab74700046b` |
| Единственный родитель review-trigger | `467af9cb8dba0e3be78a8d7d07672a1943c4806b` |
| Author и committer | `Tiramisu-Cake <igkharin@gmail.com>` |
| SHA-256 `CI-REQUEST.json` | `39b7b8f431dc1b96e00d95dacf9249d8640c20c62560f2004f7b54f0830b8bf5` |
| SHA-256 `fixtures/argbuf.rs` | `a4b65bf44316066427f2c1d0a417d2231afa961c68c5182ca25abcbe7a95fb34` |
| SHA-256 `fixtures/closure.rs` | `716d131e94e3d1d9b24321a593806dfcece80601acf03c8d94d581b525f13638` |
| Tool | `feliperodri/kani` `1c6e63b1f786612b7302df6c94abe5248906de12`, tree `724e184dc3978a7c2f08059a556eb1a291ca3b7f`, `nightly-2026-11-23`, CBMC 6.11.0, Kissat 4.0.1, CaDiCaL — без изменений |

Push не было. В payload 37 SHA-256: прежние 35 плюс две новые фикстуры. Инвентарь tool (41 файл) не менялся.

**Что изменено относительно `5ff3ce8735`.** Только roster и то, что от него зависит:

- `fixtures/argbuf.rs`, `fixtures/closure.rs` — новые. `iter.rs`, `select.rs`, `slice.rs` и канарейки остаются в дереве с прежними хэшами, но не запускаются.
- `diag_request.py` — 12 корней, `roster_seconds` 1 464, `job_margin_seconds` 666.
- `native_binding.py` — шесть новых пар добавлены в список известных как anchor-only. Binder для них сохраняет fixture anchors, rooted call edges, `operation_links` и guards и пишет `typed_binding=MANUAL`. Typed callee для новых отчётов не заданы, их привязка — ручная, после run. Для прежних пар поле равно `PREPARED`, логика не менялась.
- Workflow: только имя шага collection.
- Тесты: roster, часы, синтетический прогон 12 корней (timeout на `CLOSURE-ON`, нативный exit 1 на `ARGBUF-ON`), observer-тест на паре ARGBUF, cap-тест на ARGBUF, новый тест anchor-only binder.

### Правки черновиков до прогона

1. **Edition 2015.** Kani не передаёт `--edition` для standalone-файла (в `kani-driver` нет такого аргумента). Поэтому, как в `iter.rs`/`select.rs`, в начале стоит `extern crate core;`. На захват в замыканиях edition здесь не влияет: `|i| input[i]` захватывает `&[u8; 2]` в обеих.
2. **Цикл ARGBUF записан так, как его раскрывает `for`:** `let mut iter = IntoIterator::into_iter([0usize, 1]); while let Some(offset) = iter.next() { … }`. Причина — rustfmt `nightly-2026-11-19` переносит комментарий-маркер после `{` у `for`. Писать `for offset in iter` нельзя: это добавило бы вызов тождественного `IntoIterator::into_iter` для `IntoIter`, а он тоже передаёт union через возврат. Аргументы `select_unpredictable` вынесены в локальные указатели, чтобы вызов уместился в строку с маркером. Значения 17/43 те же, через константы.
3. **Контроль `captured_ref_by_value_call` дополнен `MaybeUninit::<u8>::write`.** Delayed UB ставит проверки только при непустом наборе целей (`delayed_ub/mod.rs`, `transform`). Цели — `copy`-интринсики и касты указателей между раскладками, которые `tys_layout_equal_to_size` не признаёт равными (`initial_target_visitor.rs`). Для указателя на union (`MaybeUninit`) она всегда возвращает `false` (`ty_layout.rs`, ветка `PointeeLayout::Union`). Поэтому в `from_fn` цель есть: `MaybeUninit::write` → `assume_init_mut` → `as_mut_ptr` (`self as *mut _ as *mut T`). В черновике у этого контроля нет ни `MaybeUninit`, ни копий, то есть нет и целей. Его SUCCESS не отличил бы «нужен путь `from_fn`» от «delayed UB вообще не включился». `slot.write(0)` даёт ту же цель (`MaybeUninit<u8>::as_mut_ptr`), не связанную с замыканием.
4. Во всех harness добавлены `kani::cover!` на выходе и маркеры `// @…` для anchors. `assert!` — по одному на строку.

### Roster и argv

Корни идут в этом порядке. ON отличается от OFF только `-Z uninit-checks` перед `--cbmc-args`.

| Пара | Fixture | Harness | Anchors (строки) | Ожидание OFF / ON в request |
| --- | --- | --- | --- | --- |
| `ARGBUF` | `argbuf.rs` | `select_then_iter_by_value` | `argbuf_select` 18, `argbuf_into_iter` 20 | `SUCCESS` / `MEASURE` |
| `ARGBUF-ITER` | `argbuf.rs` | `iter_by_value_alone` | `alone_into_iter` 34 | `SUCCESS` / `MEASURE` |
| `ARGBUF-IF` | `argbuf.rs` | `if_then_iter_by_value` | `if_select` 48, `if_into_iter` 50 | `SUCCESS` / `MEASURE` |
| `CLOSURE` | `closure.rs` | `from_fn_captured_ref` | `capture_from_fn` 12 | `SUCCESS` / `MEASURE` |
| `CLOSURE-NOCAP` | `closure.rs` | `from_fn_no_capture` | `nocapture_from_fn` 20 | `SUCCESS` / `SUCCESS` |
| `CLOSURE-CALL` | `closure.rs` | `captured_ref_by_value_call` | `call_closure` 32, `call_target` 36, `call_pass` 37 | `SUCCESS` / `MEASURE` |

```
{launcher} {fixture} -Z unstable-options -Z export-json --export-json {export}
  --harness <harness> --exact --jobs=1 --output-format=regular --verbose --keep-temps
  --default-unwind 16 --harness-timeout 60s [-Z uninit-checks] --cbmc-args --object-bits 12
```

Аргументы черновиков (`--harness <name> --exact --default-unwind 16 -Z uninit-checks --cbmc-args --object-bits 12`) сохранены. Остальное — штатные флаги пакета 26.11: export, regular-вывод, `--keep-temps`, timeout 60 с, сторож 90 с. Standalone, stock sysroot, штатные safety/unwind checks.

### Ожидания до прогона

**OFF, все шесть:** `SUCCESS`, все `assert!` SUCCESS, все covers SATISFIED. Иначе `EXPECTED_CONTROL_NOT_EXERCISED` в checks, и разбор этой пары невозможен.

**ARGBUF-ON (`select_then_iter_by_value`)** — VERIFICATION FAILED, три группы отказов:
- SELECT: `std::mem::transmute_neo::<std::mem::MaybeUninit<*const u64>, *const u64>.safety_check.1` «`*const MaybeUninit<*const u64>`», `core/src/mem/mod.rs:1279:14`. Так же, как SELECT-ON в `45842925562`.
- ITER: `std::ptr::read::<usize>.safety_check.1` «`*const usize`» и `.4` «`usize`», `core/src/ptr/mod.rs:1763:9`.
- ARGBUF: одна проверка `kani::mem_init::load_argument::<32, …PolymorphicIter<[MaybeUninit<usize>; 2]>>.assertion.1` «the argument buffer holds an argument of another size». Место — `library/kani/src/lib.rs` (`kani_core::kani_lib!(kani)`), а не `lib.rs:365` (`kani_lib!(core)`) из переписи.
- `assert!` на `:24` и `:25`, чтение `*picked` и обе covers — SUCCESS / SATISFIED.

Путь по исходнику `1c6e63b1f7`. Fallback-тело интринсика `select_unpredictable` на `Return` с union-типом делает `StoreArgument` номер 0 размером 8 (`uninit_visitor.rs`, ветка `TerminatorKind::Return if has_union_bytes`). Вызывающий `hint::select_unpredictable` для интринсика `LoadReturnValue` не ставит (ветка `Intrinsic::Unimplemented … if !uses_kani_model` пуста). Запись сохраняется на пути, где недетерминированные `store_argument` при `assume_init` в `hint.rs` и при `new_unchecked` внутри `into_iter` не сохранили своё (`should_store = any()`, `mem_init.rs`). Тогда `LoadReturnValue` результата `new_unchecked` (номер 0, размер 32) находит запись размера 8, и assertion падает (`load_argument`, `mem_init.rs:586–596`). Буфер после этого сбрасывается, поэтому второй такой отказ не ожидается.

**ARGBUF-ITER-ON** — только ITER: две `ptr::read::<usize>`. `load_argument` нет.
**ARGBUF-IF-ON** — только ITER. Чтение `*picked` SUCCESS, как `select.rs:22` в SELECT-INIT. `load_argument` и `transmute_neo` нет.

Решение по ARGBUF: **REPRODUCED**, если `load_argument…assertion.1` есть только в ARGBUF-ON. Если он есть и в ARGBUF-IF-ON, устаревшая запись идёт не от `select_unpredictable`, и гипотеза неверна. Если его нет и в ARGBUF-ON, пример не воспроизводит перепись (**NOT_REPRODUCED**). Тогда недостающее условие — в маршрутах sort4/sort8, и следующий шаг — фикстура ближе к `sort4_stable`.

**CLOSURE-ON (`from_fn_captured_ref`)** — гипотеза: VERIFICATION FAILED с одной проверкой в `from_fn_captured_ref::{closure#0}`, `safety_check` «Reading from an uninitialized pointer of type `&[u8; 2]`», место `closure.rs:12`. Это `CheckRef` delayed UB на захваченной ссылке, а не на элементах. `assert!` `:13` и cover — SUCCESS / SATISFIED.

Уверенность ниже, чем у ARGBUF. По исходнику установлено, что цель delayed UB в пути `from_fn` есть (правка 3). Не установлено, свяжет ли points-to-анализ окружение замыкания с этой целью без SmallSort. Анализ нечувствителен к полям и контексту (`instrumentation_visitor.rs`), а в переписи целей было много: `copy_nonoverlapping` SmallSort. Возможен SUCCESS. Тогда минимальный пример неполон, и следующий шаг — вариант с `copy_nonoverlapping` в отдельный буфер.

**CLOSURE-NOCAP-ON** — SUCCESS. Окружение нулевого размера, проверять нечего. Так же вели себя бесзахватные замыкания в переписи, в том числе в том же `network_u8_n9`.

**CLOSURE-CALL-ON** разделяет механизм:
- SUCCESS при отказе CLOSURE-ON — нужен именно путь `from_fn` (`wrap_mut_1`, `try_from_fn_erased`, буфер `[MaybeUninit<u8>; 2]`);
- тот же отказ «`&[u8; 2]`» в `captured_ref_by_value_call::{closure#0}` — `from_fn` не нужен: хватает захваченной ссылки, вызова через `&mut F` и любой цели delayed UB.

Если CLOSURE-NOCAP-ON упадёт или CLOSURE-ON упадёт на типе элемента `u8`, механизм отличается от переписи. Это записывается отдельно.

Отдельные исходы при разборе: живой unsupported guard, cutoff по 60/90 с, недостижимость anchor. Привязку отчётов к anchors проверять вручную по `regular.json`/`stock-export.json` и `binding.json` (`operation_links`, rooted edges). `trace_available` без шагов причинности не даёт.

### Время

Run `45842925562` на том же tool и runner занял 6 мин: зависимости 1 мин, сборка 4,5 мин, восемь корней 13 с. Здесь ожидается 6–7 мин, корни — до минуты. Пакет держит прежний бюджет: job 75 мин (4 500 с), setup и сборка до 1 800 с, слот корня `90+3+6+15+8=122` с, 12 слотов — 1 464 с, финализация и upload 540 с, резерв запуска 30 с, запас `4500−1800−1464−540−30=666` с. Память 8 GiB child / 12 GiB outer, резерв 2 GiB. Проекция 4 MiB на корень, артефакт 72 MiB (12 × 4 = 48 MiB). Синтетические тесты на CI: локально 21 с против 14 с у пакета 26.11, там шаг занял 5 с при лимите 2 мин.

### Локальные проверки

| Проверка | Результат |
| --- | --- |
| Чистый shallow-клон review-trigger, глубина 3 | `diagnostic.py validate` прошёл. Проверены event, ref, attempt, SHA, единственный родитель, ровно 18 изменённых путей, 37 хэшей payload, 7 фикстур, selector, атрибуты, anchors, covers, assertions. Отклонены `workflow_dispatch`, чужой ref, attempt 2 и чужой SHA. |
| Чистая копия tool `1c6e63b1f7` (shared clone) | `diagnostic.py check-source` прошёл: commit, tree, `nightly-2026-11-23`, 41 SHA-256, хэши канареек. |
| Синтетические тесты из клона | `ch8-kani5196-diag-control` — 27 OK (было 26, плюс anchor-only binder). `ch8-kani5196-control` — 28 OK, `ch8-q-pilot-control` — 14 OK. |
| rustfmt `nightly-2026-11-19` | `kani-fmt-check.sh` по control-коммиту: `argbuf.rs`, `closure.rs` — `FMT_OK`. |
| Статика | YAML: один job, `ubuntu-24.04`, 75 мин. `bash -n` для 7 run-блоков, AST всех `*.py`. `git diff --check` для control и trigger. Изменение workflow — только имя шага. |

Cargo, rustc, Kani и CBMC локально не запускались. Push, Actions variables и сообщений в трекерах не было.

### Запуск (координатор, после ревью)

Как в [GO 26.11](kani5196-uninit-smallsort-20261122/DIAG-RECHECK-GO.md):
1. Создать trigger без `[skip ci]` с tree `427077ba9a…` и единственным родителем `467af9cb8d…`. Сверить tree и parent.
2. Убедиться, что в concurrency-группе `ch8-s2-fork` нет идущего run.
3. Push этого SHA в `Tiramisu-Cake/kani` `refs/heads/uninit-ci/ch8-q-pilot-v1`. Это force: сейчас там `1232c7149c` (REV2 N12-N14 package 5), у него тот же родитель.
4. В опубликованном `index.json` сверить trigger SHA, tree, parent и request SHA-256 `39b7b8f4…`.

Артефакт: `ch8-kani5196-diag-<run_id>-1`, хранение 7 дней. Строка ledger (Item 1): «kani5196 ARGBUF/CLOSURE reproducers on 1c6e63b1f7 (nightly-2026-11-23), Ubuntu-only, twelve standalone roots (ARGBUF/ARGBUF-ITER/ARGBUF-IF/CLOSURE/CLOSURE-NOCAP/CLOSURE-CALL × OFF/ON); control dc0a9ce0d5 (tree 427077ba9a, parent 5ff3ce8735); review-trigger a6f0f5ecd4, sole parent 467af9cb8d; request SHA-256 39b7b8f431».

### Известные пробелы

- Typed-привязки новых отчётов в binder нет (`typed_binding=MANUAL`). Привязка — ручная, по месту проверки, функции и anchors.
- Nightly отличается от переписи: в U2 был `b66a0ebef3` = `1c6e63b1f7` с `nightly-2026-11-21`. Номера строк std и имя крейта модели (`kani` против `core`) будут другими. Механизм от этого не зависит.
- Ожидание CLOSURE-ON — гипотеза (см. выше). Ожидания ARGBUF выведены из исходника, трассой не подтверждены.

## Доработка 1

**READY_FOR_REVIEW** · `go=NOT_GRANTED` · `proof_credit=NONE`. Run `46983185564` (trigger `bf85356de7`, tree `427077ba9a`, parent `467af9cb8d`) упал на шаге «Validate frozen control and run synthetic tests», до первого корня. Тест `test_admission_reserves_inspector_cleanup_and_full_watchdogs` проверял точное равенство `now - start == 1800`, где `start` — сырое чтение `time.monotonic()`. На раннере `(start + 1800) - start` округлилось до `1799.9999999999998`. Локально база часов была «удачной».

**Что исправлено.** В тесте эпоха теперь целая (`float(int(time.monotonic()))`). Все суммы и разности лимитов в нём — целые числа меньше 2^53, поэтому в двоичной плавающей точке они точны, и проверки ровно на границе (`admission(now, end)` даёт слот, `end - 0.01` — `None`) остаются точными. Отдельно проверена дробная эпоха (`start - 0.9`), как на реальном раннере: три границы `job_boundary` совпадают с целыми с допуском `1e-6`. Старая версия теста с подставленной базой `14658.518927319832` падает (`4500.000000000002 != 4500`), новая на пяти таких базах проходит. По оценке на случайных базах из `[1, 1e6)` старое точное сравнение ломается примерно в 0,8% случаев.

**Логика допуска не затронута.** В `diagnostic.py` нет сравнений разностей часов на равенство. `admission` и проверка перед запуском child (`now + wall + cleanup > checker_deadline`) сравнивают через `>`, а между ними 3 с `worker_startup_seconds`. Ошибка округления в один ulp (~1e-12 с) меньше дрожания самих часов, и запас job 666 с её поглощает. `job_boundary` в `ch8-kani5196-control/campaign.py` только складывает и не сравнивает. В унаследованном `test_campaign.py` есть такие же точные `assertEqual` по deadline-полям, но там `start = 1000` и смещения двоичные (±0,5, 0,25), так что сравнение точно. К тому же CI запускает только `discover -s control/ch8-kani5196-diag-control`.

| Поле | Значение |
| --- | --- |
| Control commit | `d825d7e3aaf53f20eceb2e73a2ccc1c118f9472b`, родитель `dc0a9ce0d5` |
| Control tree | `f1865b1020dba608f225a3dc25b99ea1a9c695ac` |
| Review-trigger branch | `ch8-kani5196-argbuf-closure-review-trigger-r1` |
| Review-trigger commit | `a0b185e06670dbc3a231c07dce571430263ab996` (`[skip ci]`), единственный родитель `467af9cb8d`, tree `f1865b1020` |
| SHA-256 `CI-REQUEST.json` | `50d2b7d926992071f2a9b3be6a12637a1c70c03f6be95540455cee4aceca2fc9` |
| SHA-256 `test_diagnostic.py` | `ace0155291889380404e81d7d68aa60ff11191c3cbd71e2849d13ae1bb23b7c3` |

Изменились только `test_diagnostic.py` и его хэш в `CI-REQUEST.json`. Roster, фикстуры, лимиты, workflow и ожидания те же, что в разделе [Воспроизведения](#воспроизведения).

**Проверки.** Из чистого shallow-клона `-r1` (глубина 3) `diagnostic.py validate` прошёл: SHA, tree, единственный родитель, 18 путей, 37 хэшей payload. Неверные attempt, SHA, ref и event отклонены. `unittest discover` — 27 OK, 21 с. `git diff --check` чистый. rustfmt, YAML и `bash -n` не повторялись, потому что фикстуры и workflow не менялись. Push не было.

**Запуск.** Порядок тот же, что в разделе «Запуск», но tree `f1865b1020…` и request SHA-256 `50d2b7d9…`. Сейчас в `uninit-ci/ch8-q-pilot-v1` лежит `bf85356de7`, у него тот же родитель. Run `46983185564` упал на самопроверке до любого корня. По прецеденту CAL2 `45326209217` («self-test defect before any root») его можно учесть как charged 0. Решение за координатором.
