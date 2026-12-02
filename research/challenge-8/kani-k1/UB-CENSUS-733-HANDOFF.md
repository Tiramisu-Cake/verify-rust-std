# Перепись классов UB для Challenge 8 · handoff

**READY_FOR_REVIEW** (FIX2 после повторного ревью NO_GO, [раздел](#fix2-после-повторного-ревью-no_go); FIX1 — [раздел](#fix1-после-ревью-go_with_nits)) · `go=NOT_GRANTED` · `proof_credit=NONE` · ledger **Item 2** (строка предложена ниже). Ветка `ci/ch8-ub-census-20261202`: overlay контролей `0c101b2d39` (без изменений), workflow `6c9edda4de` + FIX1 `8ab8ab9c62` + FIX2 `dc8db0b493`, локальный trigger `906c3338a4` (прежние `faa001056c` и `f125aad5c6` заменены). Kani для V1/V2/U2 — три ветки `ch8-ub-census/*` для `Tiramisu-Cake/kani`. [Задание](UB-CENSUS-733-TASK.md)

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
| Trigger **T**, локально | `906c3338a436c290a76f393fc174476a06310174` | `3985c29d2cb2ed488ed09eaa6194a30be9646779` | W2; только `RUN-REQUEST.json`: `go` false→true, `attempt` 0→1. Без `[skip ci]` |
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

`results.csv` на вызов и общий `ub-census.csv` в `ub-census-summary`. Общий файл добавляет `identity_ok` (`true` / `false` / `n/a` для строки, достроенной из-за отсутствующего артефакта), `std_partition` (из discovery), а также `a_outcome` и `a_verification_time_s` (если передан `--baseline-a`).

| Колонка | Смысл |
| --- | --- |
| `config`, `invocation`, `kani`, `kani_commit`, `flags`, `std_commit`, `partition` | идентичность; у контролей `partition=0` |
| `harness`, `kind` | полное имя и `standard-harnesses` / `contract-harnesses` |
| `outcome` | `VERIFIED` = COMPLETED/SUCCESS. `FAILED`: есть упавшая проверка не класса `unsupported_construct`. `UNSUPPORTED`: все упавшие проверки этого класса. `FAILED_NO_CHECK` (FIX1): вердикт FAILURE без единой упавшей проверки, в описании `failure_kind` и число undetermined/error/unknown. `TIMEOUT`. `OOM` (в сводке — `OOM_CAP` / `OOM_OTHER`). `CRASH`: CBMC завершился аварийно или без результатов, в том числе «CBMC failed with status N» и «did not finish reporting» из output-файла. `NOT_RUN`: нет ни в export, ни в output-файле, например при ошибке компиляции или сборки Kani |
| `failed_id`, `failed_class`, `failed_description`, `failed_location` | первая упавшая проверка в порядке Kani, приоритет у не-unsupported; описание до 400 символов; `файл:строка` |
| `n_failed`, `n_failed_unsupported`, `unsupported_failed_ids` | число упавших и сколько из них unsupported |
| `n_properties`, `covers_total`, `covers_satisfied` | для оценки вакуумности: unsupported-проверка — assert+assume(false), за ней путь отсекается |
| `verification_time_s` | VT от Kani (export или output-файл) |
| `cbmc_wall_s`, `cbmc_peak_rss_kib`, `rss_source` | wall и пик CBMC. `rss_source`: `RU_MAXRSS` (точно) / `BEAT_LOWER_BOUND` (таймаут, нижняя граница) / `NONE` |
| `oom_source` | `CENSUS_RSS_CAP` или `CBMC_OR_KERNEL` |
| `harness_timeout` | `600s` |
| `issue_hint` | `HINT:<issue>` по [`known-issues.json`](/root/verify-rust-std-ub-census-20261202/ch8-ub-census/known-issues.json) или `UNCLASSIFIED`. Это подсказка, не вердикт |
| `result_source` | `EXPORT_JSON` / `OUTPUT_FILE` / `NONE` |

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

| Вход gate | SHA-256 |
| --- | --- |
| `configs.json` | `6eebb23d9db95e53601d8bf6d38f5dcec66dc9ab3fc4888696fcb9aa41e33c3a` |
| `harnesses.tsv` | `407c57479d14bda5a57caa78c5fa3e215b28535f0970941a743ea23decc18d0f` |
| `known-issues.json` | `ca0c83cbaa8b44131f83bed781609682d16d33397330203c2479bf8b2e35907e` |
| `census.py` | `d3e02d7e898a75ebc29f3c29c4edcd3eae6f571e7c0a3adad0da27c5b42d25b6` |
| `cbmc_wrap.py` | `dcf1875c81662f73248e3ef99611be2f1b8a508da446b2fe2912d38f8051eb50` |
| `run-invocation.sh` | `c7e9446606ec7f7165c60b83e3ee9aec222be7905ab2ae692f0f46e41494752e` |
| `pack-outputs.sh` (FIX2) | `c03e3c52f25446d483cfb5ff7e8090abb4d8b58a20610a5a4b5348ab8c9ccab2` |
| `.github/workflows/ch8-ub-census.yml` | `095aa55679a7805ddac3008dae708d9e6e6bc7d27afda004eef077fc183435f3` |

## Порядок запуска для координатора (после ревью и GO)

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

## Риски и границы

- **Вакуумность.** VERIFIED с флагом не доказывает, что проверки класса реально стояли на пути. Если flag-проверки срезаны unsupported-assume ранее по пути, VERIFIED не означает отсутствия UB. Колонки `covers_*` и `n_properties` в сравнении с A помогают это заметить. Контроли показывают, что флаг ловит мутацию на двух маршрутах, а не полноту на всех 247.
- **Компиляция одним вызовом.** Паника kani-compiler под флагом (класс 4850/4852/4854) роняет всю партицию: все её harnesses получают `NOT_RUN` с логом компиляции. Автоматического деления партиции нет. Решение о повторе принимается по логу.
- **Пик RSS** — только процессы CBMC. goto-instrument и kani-compiler не входят, их общий след виден в `memavailable.tsv`. При таймауте пик — нижняя граница.
- **macOS** не измеряется: по заданию только Ubuntu.
- **Время и соседство.** Census идёт на свежих раннерах. Сравнение с A по партициям — оценка стоимости флага, а не точное измерение.
- **Kani main.** К 2026-12-02 Kani main ушёл вперёд (`02261a064d`). V1/V2 намеренно сидят на `8c6dba5935` с 11-21, как в REV2 repin. В отчётах это «Kani main `8c6dba5935` с nightly-2026-11-21» с отдельными commit/tree кандидата.
