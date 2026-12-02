# Перепись классов UB для Challenge 8 · handoff

**READY_FOR_REVIEW** · `go=NOT_GRANTED` · `proof_credit=NONE` · ledger **Item 2** (строка предложена ниже). Ветка `ci/ch8-ub-census-20261202`: overlay контролей `0c101b2d39`, workflow `6c9edda4de`, локальный trigger `faa001056c`. Kani для V1/V2/U2 — три ветки `ch8-ub-census/*` для `Tiramisu-Cake/kani`. [Задание](UB-CENSUS-733-TASK.md)

Cargo, rustc, Kani и CBMC локально не запускались. Push, dispatch, изменений Actions variables и публикаций не было. Локально выполнены Git, статическая сверка, rustfmt и синтетические тесты.

## Что получится после прогона

Один run, 27 jobs, только `ubuntu-24.04`. Census: 5 конфигураций × 4 партиции по 247 SmallSort harnesses. Каждый вызов Kani идёт через штатный `scripts/run-kani.sh` кандидата `791b83df97`. Плюс 4 контрольных job с мутантами, discovery на пине и сводка. Итог — один артефакт `ub-census-summary`. В нём `ub-census.csv`: строка на harness × конфигурацию. В `SUMMARY.md` таблицы «конфигурация → исходы», VT по штатным партициям, список не-VERIFIED с подсказками по issues, список выше 120 с и вердикты контролей.

## Слои и идентичности

| Слой | Commit | Tree | Parents / дельта |
| --- | --- | --- | --- |
| Std кандидат (census) | `791b83df97499363218aac418cc6055f3856a812` | `ee5ae2e4d5d2166943cb3b50957faad7e2b4a7b6` | `7c81693d8c` + `f94155ef29`, без изменений |
| Std overlay контролей **M** | `0c101b2d3974ae57b4a3005d22c51a06b6ca09e8` | `21a67bba2bd13b2e9ee0f2517db7b7143c559b96` | `791b83df97`; `M smallsort.rs` (+5 строк, `#[cfg(kani)] mod ub_census;`), `A smallsort/ub_census.rs` |
| Workflow и инструменты **W** | `6c9edda4de3ee9ffe8c928f26378c78ff6e5a1d5` | `51187e7d04bdedb54a6be1c7bbed950afbeacbde` | M; только `.github/workflows/ch8-ub-census.yml` и `ch8-ub-census/` |
| Trigger **T**, локально | `faa001056c4ca50267921282a3d2889035dc1ed2` | `88f66648654441d806d15aa56078c689d99f2464` | W; только `RUN-REQUEST.json`: `go` false→true, `attempt` 0→1. Без `[skip ci]` |
| Kani pin (U, V0, A) | `87c87010eda7797d7fa14033ca68bcbe17184a63` | `dc193aee93e8b6f2764ae49705337d62e5611540` | upstream, из `tool_config/kani-version.toml` кандидата |
| Kani **V1** | `4caf097d845ae8b859a18c4327b3694efd6f743a` | `082872b48f061601c75aa8576963ee563b2198dd` | `8c6dba5935`; только `rust-toolchain.toml` = blob `7f0da183ec` из `87c87010ed`. Тот же кандидат, что в FIX7 `45916547252` |
| Kani **V2** | `59ef3a579c279b60b43831ad1095fd29b80087f6` | `653c48f2c1f89b537bb7175fb40271185f9924c7` | octopus: V1, kani5234 head `31edb353c5`, kani5235 head `3920b8659d` |
| Kani **U2** | `b66a0ebef349d092f381c4f5a1048c6e3641e242` | `1a7ae86bee3fa4100b3e1d3c70611ee36d0f8d4a` | kani5196 head `1c6e63b1f7` (tree `724e184dc3`); только `rust-toolchain.toml` = тот же blob `7f0da183ec` |

- **V2.** Дельта V1→V2 побайтно равна объединению дельт обоих PR от `8c6dba5935`. Затронуты `rvalue.rs`, `utils.rs`, `check_values.rs` и пять тестовых файлов. Конфликтов нет. Оба PR открыты, их base — `8c6dba5935`.
- **U2.** `git diff 8c6dba5935 1c6e63b1f7` не трогает `Cargo.lock` и `rust-toolchain.toml`: 22 файла compiler/library/tests. U2 — это код V1-базы плюс kani5196 на nightly-2026-11-21. На 2026-12-02 голова kani5196 — `1c6e63b1f7` (PR open, обновлён 11-26). Перед T сверить голову снова, см. «Порядок запуска».
- **Сборка на 11-21.** V1 собиралась на 11-21 в фазе 0 REV2 repin. Для V2 и U2 совместимость до CI **UNKNOWN**. Если сборка не сойдётся, jobs этой конфигурации получат `NOT_RUN` с логом сборки, остальные не затронуты. По заданию это фиксируется и пропускается.
- Worktrees: [Std census](/root/verify-rust-std-ub-census-20261202) на ветке `ci/ch8-ub-census-20261202` = W, trigger в `local/ch8-ub-census-trigger-20261202`. [Kani](/root/kani-ub-census-tool-20261202): ветки `ch8-ub-census/v1`, `/v2`, `/u2`. Автор и коммиттер всех новых коммитов — `Tiramisu-Cake <igkharin@gmail.com>`. Знака решётки перед цифрой нет. У M, W, V2 и U2 есть `[skip ci]`, у V1 он был изначально. У T его нет намеренно.

## Почему этот путь

- **Тот же скрипт, что у организаторов.** `run-kani.sh` уже умеет брать другой Kani через свои переменные `KANI_TOML_FILE` и `KANI_REPO_URL`. Для V1/V2/U2 workflow пишет TOML с `commit = <SHA>` и указывает репозиторий `https://github.com/Tiramisu-Cake/kani.git`. Скрипт сам делает `git fetch --depth 1 origin <SHA>`, submodules и `cargo build-dev --release`. Для пина берётся штатный TOML кандидата, `prepare` сверяет его с `87c87010ed` тем же grep, что и скрипт. Bundles и импорт не нужны: коммиты доступны по SHA из веток форка. После сборки job сверяет `kani_build` HEAD и tree с ожидаемыми, а `kani_commit` в export — с тем же SHA.
- **Без `WORKER_*`.** В этом режиме `run-kani.sh` выполняет одну команду, и наш явный список `--harness … --exact` попадает в неё через `--kani-args`. Порядок токенов совпадает с его партиционным режимом. Census-дополнения стоят в конце (см. argv).
- **Push-trigger, а не `workflow_dispatch`.** Dispatch нового workflow требует файла в default branch, а fork main не трогаем. Прецедент — `array-select-repro.yml`. Workflow слушает push только этой ветки и только по пути `ch8-ub-census/RUN-REQUEST.json`. Job `gate` дополнительно требует `go: true`, точный ref и SHA-256 семи входов, включая сам workflow. Первый push W несёт `[skip ci]` и ничего не запускает. Второй push T меняет один файл, под фильтры остальных workflow дерева он не попадает (проверено по `on.push` всех 15 файлов). `kani.yml` форка остаётся выключенным, main не синхронизируется.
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

[`ch8-ub-census.yml`](/root/verify-rust-std-ub-census-20261202/.github/workflows/ch8-ub-census.yml), SHA-256 `aa98e64c…21b7`. `concurrency: ch8-ub-census` без отмены.

| Job | Matrix | Лимит job / основного шага | Что делает |
| --- | --- | --- | --- |
| `gate` | — | 10 мин | `census.py gate --ref $GITHUB_REF` |
| `discover` | — | 150 / 120 + 30 мин | сборка пина, list md + json, сверка, `std-partitions.tsv` |
| `census` | config × p1..p4 = 20 | 345 / 320 мин | identity, prepare, shim, `run-invocation.sh`, `collect`, upload, проверка |
| `controls` | pin, v1, v2, u2 | 240 / 220 мин | checkout M (depth 2), identity с дельтой к `791b83df97`, вызовы OFF/ON по очереди, Kani собирается один раз |
| `aggregate` | — | 15 мин | download `ub-census-*`, `census.py aggregate`, `SUMMARY.md` в step summary |

- Раннер — стандартный `ubuntu-24.04`: 4 vCPU и 16 GiB, диск освобождается как в `kani.yml`. `--jobs=2`, как `KANI_JOBS=2` у A. Cap RSS одного процесса CBMC — **6 GiB** (`6291456` KiB): research cap, при двух параллельных CBMC до 12 GiB, около 2 GiB резерва. Таймаут harness 600 с. Шаги collect и upload — `if: always()`, они укладываются в запас между шагом и job.
- Job `census` падает при нарушении идентичности (std или Kani), отсутствии export или любом `NOT_RUN`. FAILED/UNSUPPORTED/TIMEOUT/OOM — это данные, job из-за них не падает. Грязные tracked-файлы в `kani_build` и `kani_commit_dirty` идут в `warnings`.
- Артефакты (30 дней): по job `ub-census-<cfg>-p<k>` и `ub-census-controls-<kani>`. В них `request.json`, `invocation.txt` (argv, `KANI_*`, PATH), `std.json`, `kani.json` (HEAD/tree/toolchain/cbmc), `export.json`, `result_output_dir/`, `cbmc-rss.jsonl`, `run-kani.stamped.log` (эпоха на каждой строке: сборка, компиляция, верификация), `memavailable.tsv` (каждые 5 с), `runner.txt`, `results.csv`, `summary.json`. Плюс `ub-census-discover` и `ub-census-summary`.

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

`results.csv` на вызов и общий `ub-census.csv` в `ub-census-summary`. Общий файл добавляет `std_partition` (из discovery), а также `a_outcome` и `a_verification_time_s` (если передан `--baseline-a`).

| Колонка | Смысл |
| --- | --- |
| `config`, `invocation`, `kani`, `kani_commit`, `flags`, `std_commit`, `partition` | идентичность; у контролей `partition=0` |
| `harness`, `kind` | полное имя и `standard-harnesses` / `contract-harnesses` |
| `outcome` | `VERIFIED` = COMPLETED/SUCCESS. `FAILED`: есть упавшая проверка не класса `unsupported_construct`. `UNSUPPORTED`: все упавшие проверки этого класса. `TIMEOUT`. `OOM`. `CRASH`: CBMC завершился аварийно или без результатов. `NOT_RUN`: нет ни в export, ни в output-файле, например при ошибке компиляции или сборки Kani |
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
- **Синтетика.** [`test_census.py`](/root/verify-rust-std-ub-census-20261202/ch8-ub-census/test_census.py), 23 теста — OK. Покрыто:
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
| `configs.json` | `91712d4416650e6c8eb75bbffc0a8a6203fc4c2e2d2b382302bae862fa0639bd` |
| `harnesses.tsv` | `407c57479d14bda5a57caa78c5fa3e215b28535f0970941a743ea23decc18d0f` |
| `known-issues.json` | `ca0c83cbaa8b44131f83bed781609682d16d33397330203c2479bf8b2e35907e` |
| `census.py` | `fb8c482071dd9bb0f9fa7576ddfed49ea3842338a91cb5912401f8e49c3c92a2` |
| `cbmc_wrap.py` | `dcf1875c81662f73248e3ef99611be2f1b8a508da446b2fe2912d38f8051eb50` |
| `run-invocation.sh` | `382b957d7f30a7279cac180d6aa4e0c251d7ec70853aa28fcba7645f55526286` |
| `.github/workflows/ch8-ub-census.yml` | `aa98e64c8d2d6c3111ebcd3dd61bc082c35e5e3c411803c8bbf02bf0374021b7` |

## Порядок запуска для координатора (после ревью и GO)

1. Сверить голову kani5196: `gh api repos/model-checking/kani/pulls/5196 --jq .head.sha` должен вернуть `1c6e63b1f786612b7302df6c94abe5248906de12`. Если голова сдвинулась, U2 пересобрать на новой голове:
   - один коммит с blob `7f0da183ec` в `rust-toolchain.toml`;
   - обновить `kani.u2` в `configs.json` и `inputs_sha256`, пересоздать W и T;
   - сверить, что дельта новой головы к `8c6dba5935`-базе не трогает `Cargo.lock`/toolchain; иначе U2 пропускается.
2. Push трёх Kani-веток в `https://github.com/Tiramisu-Cake/kani.git` из [Kani worktree](/root/kani-ub-census-tool-20261202): `ch8-ub-census/v1` → `4caf097d84`, `ch8-ub-census/v2` → `59ef3a579c`, `ch8-ub-census/u2` → `b66a0ebef3`. У всех голов `[skip ci]`, имена не попадают под `uninit-ci/**`.
3. Push W: `6c9edda4de` → `refs/heads/ci/ch8-ub-census-20261202` в `Tiramisu-Cake/verify-rust-std`. `[skip ci]`, ни один workflow не стартует.
4. Push T: `faa001056c` → та же ветка. Стартует один run `CH8 UB census`, Actions variables не нужны.
5. Опрос не чаще раза в 10 мин. При «repository invocation blocked» — стоп и сообщение владельцу (прецедент 2026-11-12). Повтор — новый T с `attempt: 2` и `go: true`, без изменения входов.
6. После run: скачать `ub-census-summary`, построить `a.tsv` из `46888811073` и пересчитать `aggregate --baseline-a` локально. Затем ручной разбор не-VERIFIED по правилу выше.

Предлагаемая строка ledger:

> | `<дата>` | SmallSort UB census for verify-rust-std 733: 247 harnesses × U, V0, V1, V2, U2 (4 partitions each) through run-kani.sh, mutant controls on pin/V1/V2/U2, pin discovery | item 2 | fork Tiramisu-Cake/verify-rust-std ci/ch8-ub-census-20261202, std 791b83df97 (census) and overlay 0c101b2d39 (controls), workflow commit 6c9edda4de, trigger faa001056c; Kani pin 87c87010ed, V1 4caf097d84, V2 59ef3a579c, U2 b66a0ebef3 (branches ch8-ub-census/* in Tiramisu-Cake/kani); task g0 bec86834c0; review …; GO … | ch8-ub-census.yml … | RESERVED |

## Риски и границы

- **Вакуумность.** VERIFIED с флагом не доказывает, что проверки класса реально стояли на пути. Если flag-проверки срезаны unsupported-assume ранее по пути, VERIFIED не означает отсутствия UB. Колонки `covers_*` и `n_properties` в сравнении с A помогают это заметить. Контроли показывают, что флаг ловит мутацию на двух маршрутах, а не полноту на всех 247.
- **Компиляция одним вызовом.** Паника kani-compiler под флагом (класс 4850/4852/4854) роняет всю партицию: все её harnesses получают `NOT_RUN` с логом компиляции. Автоматического деления партиции нет. Решение о повторе принимается по логу.
- **Пик RSS** — только процессы CBMC. goto-instrument и kani-compiler не входят, их общий след виден в `memavailable.tsv`. При таймауте пик — нижняя граница.
- **macOS** не измеряется: по заданию только Ubuntu.
- **Время и соседство.** Census идёт на свежих раннерах. Сравнение с A по партициям — оценка стоимости флага, а не точное измерение.
- **Kani main.** К 2026-12-02 Kani main ушёл вперёд (`02261a064d`). V1/V2 намеренно сидят на `8c6dba5935` с 11-21, как в REV2 repin. В отчётах это «Kani main `8c6dba5935` с nightly-2026-11-21» с отдельными commit/tree кандидата.
