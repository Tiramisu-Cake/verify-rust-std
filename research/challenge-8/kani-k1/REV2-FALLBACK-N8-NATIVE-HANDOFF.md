# REV2 fallback · первая нативная композиция N8

**READY_FOR_REVIEW (Раунд 1)** · `go=NOT_GRANTED` · `proof_credit=NONE` · ledger Item 2. Актуальные control и tree — в [Раунде 1](#раунд-1). Подготовлен один Ubuntu-пакет из трёх последовательных слотов: Check фактического `insert_tail`, Check фактического `small_sort_fallback` с `stub_verified(insert_tail)` и matched-контроль порчи младшего бита. Следующий этап — независимое ревью Std overlay и control, затем запись в журнале и отдельный GO. [Задание](REV2-FALLBACK-N8-NATIVE-TASK.md) · [Таблица композиции](REV2-PROOF-COMPOSITION-MAP-20261202.md)

## Коммиты и замороженные входы

| Объект | Commit | Tree | Единственный parent |
| --- | --- | --- | --- |
| Std база (голова pr752) | `791b83df97499363218aac418cc6055f3856a812` | `ee5ae2e4d5d2166943cb3b50957faad7e2b4a7b6` | merge: `7c81693d8c…`, `f94155ef29…` |
| Std overlay | `c66fd4f3cbc1c570f74511e78ec0e4e842ce7777` | `59041df53b22eaea23ba85ed148dd179e1efdf2f` | `791b83df97…` |
| Control | `9a2bbacc2aa0c532b3a05425ef77245f8d8ed7bb` | `362d291ce4619cc91a63a92cba82e3cb06fda12c` | `efcee7470a89d29e4da964a012856ba01318bb36` |
| Будущий trigger | Формируется после GO | `362d291ce4619cc91a63a92cba82e3cb06fda12c` | `467af9cb8dba0e3be78a8d7d07672a1943c4806b` |
| Stock Kani | `87c87010eda7797d7fa14033ca68bcbe17184a63` | `dc193aee93e8b6f2764ae49705337d62e5611540` | — |

Std — worktree `/root/verify-rust-std-rev2-fallback-n8-native-w11`, ветка `work/rev2-fallback-n8-native-w11`. Control — worktree `/root/kani-rev2-fallback-n8-native-control-w11`, ветка `work/rev2-fallback-n8-native-control-w11`. Подготовительная база `7f961eda87` не использовалась: координатор дал точный `791b83df97`. Между ними только +12 строк двух корней N7 в `verify/merge.rs`, пин `tool_config/kani-version.toml` у обоих `87c87010ed`, blob `smallsort.rs` у обоих `73e28985803ad6999e76395819df29fda6300c26`. CBMC в `kani-dependencies` пина — `6.11.0`. [Overlay](/root/verify-rust-std-rev2-fallback-n8-native-w11/library/core/src/slice/sort/shared/smallsort/verify/fallback_n8.rs) · [Runner](/root/kani-rev2-fallback-n8-native-control-w11/ch8-cal1/fallback_run.py)

```bash
git -C /root/verify-rust-std-rev2-fallback-n8-native-w11 diff 791b83df97 c66fd4f3cb
git -C /root/kani-rev2-fallback-n8-native-control-w11 diff efcee7470a 9a2bbacc2aa0c532b3a05425ef77245f8d8ed7bb
git -C /root/kani-rev2-fallback-n8-native-control-w11 diff 467af9cb8d 362d291ce4619cc91a63a92cba82e3cb06fda12c
```

| Вход | SHA-256 |
| --- | --- |
| `ch8-cal1/FALLBACK-REQUEST.json` | `a3e675b548238fd4cc9760baff8902edf7b8c08b0555565c1fa3733003c4a242` |
| `ch8-cal1/fallback-overlay.bundle` | `ffbfb21f62e56a39b0b55d46778d8dc305ce87679ce4c39d2d81721b43bab530` |
| Roster, канонический JSON `roster` | `e618ad8afb4919242a658bc2032c3a33d5537ef23a26214c52b1be55b8d79c62` |
| Bindings: `id`, `check`, `replace`, `anchors`, `call_site` по слотам | `29af6ad6038ca0c0fc98ea170a1c6f067d8c839ceb8bf47d30d158226c1abc79` |

Bundle рекламирует только overlay как `HEAD` с предпосылкой `791b83df97`. Импорт в shallow checkout базы не меняет refs и HEAD. Gate принимает только push attempt 1 в `refs/heads/uninit-ci/ch8-q-pilot-v1` репозитория `Tiramisu-Cake/kani`, точный tree из новой Actions variable `CH8_REV2_FALLBACK_N8_NATIVE_TRIGGER_TREE` и единственный parent `467af9cb8d`.

## Std overlay

Четыре файла, +404 строки, удалений нет. `Cargo.toml` объявляет cfg `kani_smallsort_fallback_n8`. `verify.rs` подключает `pub(super) mod fallback_n8` только под этим cfg. В `smallsort.rs` добавлены два охраняемых блока: пять `#[cfg_attr(all(kani, kani_smallsort_fallback_n8), …)]` и две строки комментария. Тела `small_sort_fallback`, `insertion_sort_shift_left`, `insert_tail` и `CopyOnDrop` не изменены. Валидатор control вырезает оба блока регулярным выражением и требует побайтового совпадения с blob базы. При cfg-off модуль и атрибуты отсутствуют, roster обнаружения прежний. [Атрибуты](/root/verify-rust-std-rev2-fallback-n8-native-w11/library/core/src/slice/sort/shared/smallsort.rs:255) · [Валидатор](/root/kani-rev2-fallback-n8-native-control-w11/ch8-cal1/fallback_request.py)

| Функция | Новые клаузы под cfg | Существующие клаузы |
| --- | --- | --- |
| `insert_tail` | `requires(tail_pre(begin, tail, is_less))`, `ensures(tail_post(old(tail_snapshot(…)), begin, tail))` | `safety::requires`: `begin < tail`, длина > 1, чтение и запись `begin..=tail`. `modifies(begin..insert_tail_contract_len)` |
| `small_sort_fallback` | `requires(fallback_pre(v.as_ptr(), v.len(), is_less))`, `modifies(v)`, `ensures(fallback_post(old(fallback_snapshot(…)), v.as_ptr(), v.len()))` | нет |

Модель — трейт `N8Model<T, F>` для `()` с default-реализацией без требований и без чтений (`pre=true`, `post=true`). Специализация только для `u64` и `F = fn(&u64, &u64) -> bool`. Активность требует ненулевого зарегистрированного начала и `profile_canonical_comparator::<LtU64>` — того же точного `lt_u64` по `x >> 1`. При активной модели `tail_pre` проверяет адреса до typed reads: `begin` равен зарегистрированному `&v[1]`, один allocation, оба указателя в границах, `r = tail − begin ∈ 1..=7`, чтение и запись `begin..=tail`. Затем по ключу проверяется упорядоченность `begin..tail`. Пост листа — упорядоченность `begin..=tail` и равенство скалярного счётчика `u8 ≤ 8` полных слов, равных probe. `old` хранит снимок `{active, framed, count}`. Пост fallback — упорядоченность всего `[1..9]` и равенство счётчика. Сортированный вход потребителю не требуется. Сводки без циклов, без срезового `==`, `memcmp` и вложенного пересчёта.

`insert_tail_contract_len(begin, tail)` при активной геометрии равен `r + 1`. Значит, safety `requires` следует из N8 `requires`, а существующий `modifies` совпадает с областью поста. Probe — существующий `LtU64::probe` (`PROFILE_PROBE_LT_U64`), начало — новый `static mut N8_BEGIN`. Оба статика ставит корень один раз, ни один не входит в `modifies`. Корни проверяют их неизменность после вызова. У Check-корней Kani передаёт `--nondet-static-exclude`, поэтому статики стартуют произвольными, и корень записывает их до вызова. Видимость сверена статически: `small_sort_fallback`, `insert_tail` приватны в `smallsort` и видны потомку `verify::fallback_n8`, `merge::profiles` — `pub(super)` в `verify`, `N8Model`/`N8Snapshot` — `pub(in super::super)` как у `trait_model`. Специализация на `()` повторяет образец `trait_model::SortModel` под `min_specialization`. Формы `crate::kani::{requires, ensures, modifies}` уже применяются в этом файле и в `profiles`.

## Три слота

Префикс селекторов — `slice::sort::shared::smallsort::verify::fallback_n8::`. Cfg-on discovery должен дать ровно 3 регистрации в `fallback_n8.rs`: 2 contract и 1 standard.

| Слот | Корень | Роль · Check · Replace | Ожидание | Обязательные привязки |
| --- | --- | --- | --- | --- |
| `N8-INSERT-TAIL-CHECK` | `n8_insert_tail_check` | Check `insert_tail` · `[]` | `VERIFIED/MATCHED` | Активный `ensures` `tail_post` на `smallsort.rs:690–697`. Активация, обе канарейки, остаток за `tail`, неизменность probe и начала. Все `assigns` `SUCCESS`. 10 covers: `r=1…7`, ранний возврат, сдвиг до `begin`, равные ключи с разными словами |
| `N8-FALLBACK-CHECK` | `n8_fallback_check` | Check `small_sort_fallback` · `[insert_tail]` | `VERIFIED/MATCHED` | `ensures` `fallback_post` на `:265–276`. Оба `requires` заменённого вызова: safety на `:664–675` и N8 на `:684–689`. Unwind цикла `insertion_sort_shift_left` на `:758`. Активация, frame, `assigns`. 5 covers входных классов и возврата |
| `N8-FALLBACK-CORRUPT-LOW-BIT` | `n8_fallback_corrupt_low_bit` | Original · `[insert_tail]` | `FAILED/MATCHED`, exit 1 | Единственный отказ `REV2_N8_FALLBACK_FULL_MULTIPLICITY` на `fallback_n8.rs:358`. До порчи `SUCCESS`: кратность входа 1, активация, порядок, кратность 1, канарейки, остаток, probe. После скалярного поиска единственного слова 16 и `^1` — `SUCCESS` ключа, порядка и канареек. Оба заменённых `requires` и unwind цикла — `SUCCESS` |

Во всех слотах unwind 36, OB12, ordinary stubs пусты. В контроле литерал `[14, 2, 3, 4, 7, 6, 11, 16]`, `probe=16`, канарейки `v[0]`/`v[9]` произвольны. Covers контроля — один возврат. `failure_kind` пина `87c87010ed` для провала `kani::assert` — `OTHER` (класс `assertion` больше не считается panic). Приёмка допускает `OTHER` и `PANICS_ONLY` и отклоняет `ERROR`.

## Привязка в ограниченной проекции

Новый автоматический разбор DFCC не добавлялся. GOTO-инспектор control сохранён без изменений, но все три строки имеют `inspect_write_set=false`. Привязка собирается из verbose-команд, regular-свойств и stock export. Check target сверяется с `target_fn` без пробелов (`insert_tail`, `small_sort_fallback` или путь с этим суффиксом). Exact Replace сверяется с `verified_stubs`, ordinary stubs должны быть пусты. У Check нужна единственная `goto-instrument --dfcc <root> --enforce-contract <contracted_function_name>` с тем же подготовленным GOTO, что у CBMC. У Original команда `--enforce-contract` запрещена. Каждый якорь из request ищется по файлу, диапазону строк, классу, точной метке или маркеру `stringify` без пробелов, функции и владельцу в ID. Он должен совпасть ровно с одним свойством и иметь ожидаемый статус. [Binding](/root/kani-rev2-fallback-n8-native-control-w11/ch8-cal1/fallback_binding.py) · [Якоря](/root/kani-rev2-fallback-n8-native-control-w11/ch8-cal1/fallback_request.py)

Вызов базы `smallsort.rs:724` (цикл `:721–727`) в overlay сдвинут на 37 строк вставленных атрибутов: `:761` (цикл `:758–764`). Валидатор фиксирует текст обеих строк и единственность вызова `insert_tail(v_base, tail, is_less)` в файле. Собственного нативного свойства у инструкции вызова нет. Поэтому ребро «цикл → заменённый контракт» публикуется как `call_site.state=UNKNOWN` с источниками ручной сверки: подготовленный GOTO, `goto-cc --function`, координата CBMC-команды и функция `insertion_sort_shift_left`. Привязанными остаются unwind-свойство цикла и одно свойство каждого заменённого `requires`. CBMC выпускает свойство на инструкцию, поэтому все семь итераций проходят через одну пару ID. `binding.projection_state` покрывает всё привязываемое. `binding.state` у двух Replace-слотов остаётся `UNKNOWN` из-за `unbound_roles=[call_edge]`. `expectation_matches` требует `projection_state=COMPLETE`, нативный вердикт и VT ≤ 120 с.

## Профиль и часы

Одна job `ubuntu-24.04`, cap 120 мин. Setup до 70:00 от epoch, шаг prepare — 70 мин. Каждый слот: supervisor-дедлайн 180 с cold wall, окно 205 с с запасом на reap, проекцию и receipt, плюс 10 с между слотами. Stock Kani `87c87010ed`, `--exact --jobs=1 --no-assert-contracts`, `--cbmc-args --object-bits 12`, unwind 36, CaDiCaL (stock проверяет `resolved_solver=cadical`), uninit и validity выключены, прежний набор `-Z`. Группа — 4 GiB RSS с резервом ОС 2 GiB. Приёмка требует завершённого VT ≤ 120 с. `RSS_LIMIT` и `TIMEOUT` сохраняют стадию, первую CNF, поздний сэмпл (`monotonic_observation_end`) и reap в receipt. Последующие слоты продолжаются, если reap подтверждён.

| Граница | От epoch |
| --- | ---: |
| Setup (pins + self-test, checkout, build, preflight, discovery) | 70:00 |
| Три слота по 205 с + 3 × 10 с | 80:45 |
| Пост-аттестация | 82:45 |
| Финализация (finish ≤ 5 мин + upload ≤ 7 мин) | 94:45 |
| Резерв 9 мин | 103:45 |
| Остаток до cap | 16:15 |

## Изменения control

База — fallback runner `efcee7470a`. Переписаны `fallback_request.py` (пины, roster, якоря, статическая сверка overlay), `fallback_binding.py` (Check target, exact Replace, якоря, call site) и `fallback_projection.py` (приёмка по якорям и VT). Адаптированы `fallback_run.py` (discovery 2+1, cold wall, аттестация пина, собственный `close_measurements`), `fallback_report.py` (поля N8 вместо typed-сравнения) и `results.py` (target и пин для fallback). В `tool_attestation.attest` добавлен параметр `expected_tool`, CAL2 по умолчанию сохраняет прежний пин. Из `b5f33520f4` взяты `supervisor.py` (`pid_records_skipped` на сэмпл, `monotonic_observation_end`), `test_supervisor.py`, `telemetry.py` (census группы) и `selftest_groups.py` с тестом. Группы переназначены на модули этого control. Pins-шаг workflow гоняет обе группы на шкалах `native/1/5/60`, каждый запуск с `timeout 150s`. Фикстура failed-control брала epoch `1000` и падала на сдвинутых часах. Теперь epoch берётся из текущих часов, тесты не зависят от аптайма.

## Локальная проверка

- Std: `rustfmt --edition 2024 --config use_small_heuristics=Max,skip_children=true --check` для трёх изменённых `.rs` (тулчейн `nightly-2026-11-19`) и `git diff --check` — без замечаний.
- `fallback_request.check_overlay_layout` на реальном overlay прошёл. Мутационные тесты отклоняют: неохраняемый атрибут, изменённое тело `insert_tail`, сдвиг якоря на строку, удалённый `stub_verified`, другой unwind, `kani::assume` в модуле, чужие base tree и blob.
- `python3 -B -m unittest discover -s ch8-cal1` — 175 тестов прошли за ~60 с. Pins-шаг воспроизведён локально: группы 1/2 (107 + 68) на шкалах `native/1/5/60` прошли за 256 с, объединение совпало с discovery на каждой шкале. Тесты, читающие локальный Std worktree, в CI пропускаются как отсутствующие. Межпроцессные тесты берут реальный `CLOCK_MONOTONIC`, как дочерние процессы в production.
- Подменённые пины: аттестация отклоняет прежний Kani `9834c96ce9` при ожидании `87c87010ed` и наоборот, prepare останавливается на CBMC `6.12.0` до компиляции overlay. Точное argv, cfg и капы слотов зафиксированы тестом.
- Точное будущее дерево `362d291ce4` прошло gate с синтетическим trigger над `467af9cb8d`, загрузка request прошла, нулевой и старый tree batch4 отклонены, `git diff --check 467af9cb8d` чист.
- PyYAML разбирает workflow, `bash -n` проходит для всех `run`-шагов, `py_compile` проходит. Gate проверен синтетическим push с единственным parent, отклонены другое событие, attempt 2, чужие SHA/ref/repository, второй parent и лишний файл в tree.
- Cargo, rustc, Kani, CBMC, push, CI и Actions variables не запускались и не менялись.

## Узкие места для ревью

1. **Компиляция не проверена локально.** Риски — разбор пяти `cfg_attr`-клауз Kani-макросами рядом с `safety::requires`, специализация `N8Model` на `fn(&u64, &u64) -> bool` и coercion `&mut F → &F` в замыканиях клауз. Все три формы уже встречаются в базе. Отказ compile/preflight сохраняет первые диагностические строки в `setup.json` и `error.json`.
2. **Якоря `requires`/`ensures` выведены из исходника макросов.** Описание берётся из `stringify!` клаузы, локация — из span атрибута. Диапазоны строк накрывают весь `cfg_attr`. Если Kani поставит другую строку или класс, якорь станет `UNKNOWN`, а `expectation_matches=false` при сохранённом нативном вердикте. Это отказ в сторону осторожности.
3. **Стоимость Check листа.** Исторический profile Check rel1–7 занимал 185/281 с на двух ОС, P-3 с rel1–16 — 447 с. Здесь домен уже: V10, `r ≤ 7`, счётчик `u8` и восьмишаговые сводки без цикла. 120 с VT не гарантированы. Если лист не уложится, следующий шаг по заданию — фиксированный rel7 с фактическим `insertion_sort_shift_left(v, 7, cmp)` на упорядоченном префиксе N7. Подстановка опоры только rel7 во весь цикл запрещена.
4. **Ребро вызова `:724 → :761` не имеет нативного свойства** и остаётся `UNKNOWN` до ручной сверки GOTO. Остальные роли привязаны.
5. **Self-test в pins** добавляет несколько минут к setup. Шаг ограничен 12 мин, бюджет setup 70 мин.

## Раунд 1

**READY_FOR_REVIEW** · `go=NOT_GRANTED` · `proof_credit=NONE`. Ревью Round 0 — GO_WITH_NITS. Run `47527881493` (trigger `c8a5797c31` = tree `362d291ce4` над `467af9cb8d`) остановился в шаге `Validate control and frozen request` на шкале `native` до Kani: `self-test groups: discovered modules outside both groups: ['unittest.loader']`, exit 2. Лог job прочитан только grep: других строк ошибки в шаге нет.

**Причина — моя правка Round 0.** В `test_fallback_request.py` декоратор `@unittest.skipUnless(STD_SOURCE.is_dir(), …)` вычисляется при импорте модуля, `STD_SOURCE` — `/root/verify-rust-std-rev2-fallback-n8-native-w11`. На раннере тесты идут от пользователя `runner`, а `/root` имеет права `drwx------`. В Python 3.12 `Path.is_dir()` возвращает `False` только для `ENOENT/ENOTDIR/EBADF/ELOOP`, а `EACCES` пробрасывает как `PermissionError`. Импорт `test_fallback_request` падал, вместе с ним падал и `test_fallback_run`, который его импортирует. Discovery подставлял два `unittest.loader._FailedTest`. Локально я работал от root, поэтому не воспроизводилось. Версия Python совпадает (3.12.3), пакеты и состав checkout ни при чём: tree `362d291ce4` по файлам равен локальному каталогу. Воспроизведено от `nobody` на чистом `git archive 362d291ce4`, получены `PermissionError: [Errno 13] … '/root/verify-rust-std-rev2-fallback-n8-native-w11'` и те же два `_FailedTest`.

| Объект | Commit | Tree | Единственный parent |
| --- | --- | --- | --- |
| Control Round 1 | `f6fc48407a143d41a1b7d51089c9a9d8649b16ef` | `a099350ce8ea1c0ddba59ef61f332586b17d6113` | `9a2bbacc2aa0c532b3a05425ef77245f8d8ed7bb` |
| Будущий trigger | Формируется после GO | `a099350ce8ea1c0ddba59ef61f332586b17d6113` | `467af9cb8dba0e3be78a8d7d07672a1943c4806b` |

Std overlay `c66fd4f3cb`, request и bundle не менялись, их SHA-256, roster и bindings прежние. Дифф: `git -C /root/kani-rev2-fallback-n8-native-control-w11 diff 9a2bbacc2a f6fc48407a` — 5 файлов, +134/−8.

- **Исправление.** `STD_SOURCE_AVAILABLE = os.path.isdir(STD_SOURCE)`: `os.path.isdir` на любой `OSError` возвращает `False`. Оба Std-теста пропускаются с причиной «local std worktree with the pinned overlay is absent». Регрессионный тест подменяет `os.stat` на `PermissionError` и фиксирует разницу между `os.path.isdir` и `Path.is_dir`.
- **Диагностика `selftest_groups`.** До проверки групп `discover()` ищет `_FailedTest` и отказывает строкой `test modules failed to import: <модуль>: <последняя строка ошибки импорта>`. Например: `test_supervisor: PermissionError: [Errno 13] Permission denied: '/root/x'`. Каждый отказ `run`/`union` пишется в `DIR/scale-S-group-G.diagnostic` или `scale-S-union.diagnostic`, до 2048 байт. Упавшие тесты группы перечисляются по ID, не больше восьми.
- **Нит 4.** Новая команда `selftest_groups.py record-failure SCALE DIR CODE` пишет `$REV2_FALLBACK_STATE/error.json` со стадией `selftest` и сообщением `SELFTEST_FAILED at monotonic scale S, exit N: <диагностики шкалы>`. Код `124` записывается как `timeout`. Уже существующий `error.json` более ранней стадии не перезаписывается. В pins-шаге каждый `run` и `union` идёт через `|| selftest_failed "$scale" "$?"`: функция вызывает `record-failure` и завершает шаг с кодом 1. Finish берёт это сообщение причиной для всех `NOT_STARTED` receipts, а `request_error` остаётся `null`, потому что request валиден.

### Проверка Round 1

- Локально от root: 178 тестов прошли. PyYAML и `bash -n` прошли для всех `run`-шагов, `py_compile` и `git diff --check` прошли.
- Pins-шаг повторён дословно (блок `run` из workflow под `bash -e`) от `nobody`. Checkout — свежий клон, принадлежащий `nobody`. Trigger — синтетический `commit-tree a099350ce8 -p 467af9cb8d`. Gate принял tree из переменной окружения. Выход: `trigger_admitted=true`, `std=791b83df97…`, `tool=87c87010ed…`. На шкалах `native/1/5/60` группы дали 107 + 71 = 178 = discovery, оба Std-теста пропущены, шаг занял 248 с.
- Путь отказа проверен тем же прогоном до передачи владения: от `nobody` над checkout root git отверг локальный fetch (`dubious ownership`). Шаг завершился кодом 1 и напечатал `SELFTEST_FAILED at monotonic scale native, exit 1: group-2: group 2 failed tests: [...]` с ID шести тестов. Это артефакт имитации, а не раннера: на GitHub checkout и тесты принадлежат одному пользователю `runner`. Отдельный тест покрывает finish с `error.json` стадии `selftest`.
- Cargo, rustc, Kani, CBMC, push и Actions variables не запускались и не менялись. Нужна новая переменная tree, см. ниже.

## Следующий шаг

Ревью Round 1 (`9a2bbacc2a..f6fc48407a`). После GO координатор ставит `CH8_REV2_FALLBACK_N8_NATIVE_TRIGGER_TREE=a099350ce8ea1c0ddba59ef61f332586b17d6113`, создаёт trigger `git commit-tree a099350ce8ea1c0ddba59ef61f332586b17d6113 -p 467af9cb8dba0e3be78a8d7d07672a1943c4806b` и пушит его в `uninit-ci/ch8-q-pilot-v1` форка `Tiramisu-Cake/kani`. Прежнее значение `362d291ce4` после этого отклоняется gate. Bundle уже содержит объекты overlay, отдельный push Std не нужен.

## Разбор 47529438507

Run `47529438507`: trigger `24546b5685`, tree `a099350ce8` над `467af9cb8d`, Kani `87c87010ed`, профиль OB12/unwind36/CaDiCaL, cap группы 4 GiB. Setup прошёл, prepare занял 921 с. Все три слота остановлены по `RSS_LIMIT` в фазе `cbmc`, `SIGTERM`, reap подтверждён, оставшихся процессов нет. Нативного вердикта, regular `RESULTS` и stock export нет: export в состоянии `INCOMPLETE`. Поэтому `proof_credit=NONE` без изменений и результата по N8 нет. Новый CI не запускался, артефакт читался через `python3 -I` как данные. [SUMMARY](/root/ch8-artifacts/run-47529438507/ch8-rev2-fallback-n8-native-Linux-X64-47529438507-1/SUMMARY.json)

| Слот | Wall, с | Пик группы / CBMC, GiB | Стадия CBMC к остановке | Symex | Шаги / VCC (после упрощения) | Первая CNF |
| --- | ---: | ---: | --- | ---: | ---: | --- |
| [INSERT-TAIL-CHECK](/root/ch8-artifacts/run-47529438507/ch8-rev2-fallback-n8-native-Linux-X64-47529438507-1/slots/n8_insert_tail_check/receipt.json) | 74,8 | 4,23 / 4,22 | после генерации VCC, до `converting SSA` | 26,6 с | 855 571 / 87 402 (35 710) | нет |
| [FALLBACK-CHECK](/root/ch8-artifacts/run-47529438507/ch8-rev2-fallback-n8-native-Linux-X64-47529438507-1/slots/n8_fallback_check/receipt.json) | 98,4 | 4,02 / 4,02 | после генерации VCC, до `converting SSA` | 46,1 с | 649 516 / 28 125 (6 148) | нет |
| [CORRUPT-LOW-BIT](/root/ch8-artifacts/run-47529438507/ch8-rev2-fallback-n8-native-Linux-X64-47529438507-1/slots/n8_fallback_corrupt_low_bit/receipt.json) | 140,9 | 4,15 / 1,55 (пик CBMC 1,83) | инкрементальный SAT, 12 решений | 29,5 с | 492 166 / 21 749 (4 493) | 1 998 636 / 6 181 596 |

Для сравнения: batch4 `u64_n08_counts_typed` — фактический fallback N8 с телом `insert_tail`, произвольный вход — дал первую CNF 146 967 / 221 337 при 1,95 GiB группы. [Batch4](REV2-FALLBACK-BATCH4-ANALYSIS.md#замеры-batch4)

### 1. Память контроля — драйвер `kani`, не CBMC

Census группы на пике контроля содержит ровно два процесса: `kani` 2 725 988 KiB и `cbmc` 1 623 160 KiB, сумма 4 349 148 KiB. Атрибуция полная, пропусков и опущенных строк нет. Инспектор не запускался: `inspect_write_set=false`, в `observed_process_images` его нет. `goto-instrument` завершился до фазы `cbmc` (по timeline: 32,1 → 33,3 с). Второго CBMC не было: `max_verifier_children=1`, один PID в `cbmc_pid_transitions`.

Это не ошибка учёта. Процессы разные, CBMC запущен через exec, поэтому общих COW-страниц нет. PSS CBMC рядом с пиком группы равен 1 619 625 KiB при RSS 1 623 160 KiB. PSS драйвера probe не снимает: `pss_scope` — только PID CBMC. Ход пика: CBMC достиг 1,83 GiB через 79 с при группе 1,84 GiB. Затем, пока шли 12 последовательных SAT-решений (первое 0,25 с, CNF растёт на одну переменную за решение), CBMC опустился до 1,55 GiB, а группа выросла до 4,15 GiB за счёт драйвера.

Объяснение по исходникам пина. С `--json-ui` CBMC отдаёт трассу на каждое нарушенное свойство, и драйвер разбирает этот JSON в памяти. Комментарий `kani-driver/src/call_cbmc.rs` на `87c87010ed` прямо пишет, что на contract-heavy harness такая трасса доходит до 427 MB JSON (`--compact-trace` включается только при concrete playback). В контроле «нарушаются» сама порча, cover возврата и reachability-проверки Kani. Каждое такое свойство — отдельное SAT-решение с полной трассой программы из 492 тыс. шагов, где 7 havoc-заполнений среза дают много шагов присваиваний. Сколько трасс успело прийти и каков их размер, артефакт не показывает: stdout драйвера содержит только маркеры. Вывод: лимит в контроле сработал на разборе трасс после успешного SAT, а не на решателе.

### 2. Почему лист и fallback раздуваются ещё до SSA

Оба Check-слота закончили symex (`Runtime Symex` напечатан) и остановились на построении формулы: `converting SSA` не появился. Общий для всех трёх слотов узел — контракт `insert_tail`. В Check он исполняется под DFCC, в Replace — как подстановка. Порядок причин по исходникам:

- **Лист: символьный `r` и unwind 36.** Внутренний `loop` `insert_tail` завершается только по `sift == begin`. При `tail = begin + r` с символьным `r` symex не использует предпосылку `r ≤ 7` для отсечения и разворачивает цикл до 36 итераций вместо 7. Каждая итерация — вызов `is_less`, `copy_nonoverlapping`, перенос `gap_guard.dst` и DFCC-проверка записи по write set. Отсюда 87 тыс. VCC на одну вставку. В batch4 тот же цикл при конкретном `tail` сворачивался константами.
- **Fallback и контроль: havoc `modifies` с неконстантной длиной (гипотеза, не проверена на GOTO).** Replace заполняет `slice_from_raw_parts_mut(begin, insert_tail_contract_len(begin, tail))` через `write_any_slice`. На пине это `(*slice).fill_with(T::any)` — цикл по длине. Базовый `insert_tail_contract_len` считает длину через `tail as usize`, `checked_sub` и деление. Упрощатель CBMC, по моей оценке, не сводит разность целочисленных образов двух указателей к константе, поэтому `fill_with` и проверки `can_dereference`/`can_write` идут с символьной длиной. Тогда каждый из 7 вызовов разворачивается до 36. Это согласуется с тем, что контроль без DFCC на литеральном входе уже даёт 492 тыс. шагов и CNF в 13 раз больше batch4 с реальным телом. Моя модель `tail_len` использует `offset_from`, но длину havoc задаёт базовый `modifies`, а не модель.
- **DFCC и `--nondet-static` (только Check).** Write-set-инструментация всего дерева вызовов, включая функции клауз, плюс произвольные статики. Это добавочный множитель Check-слотов к контролю: fallback 649 тыс. шагов против 492 тыс. у Original на тех же 7 подстановках. Cell N8 batch4 под DFCC тоже был тяжёлым: 636 тыс. переменных и 19 млн дизъюнктов.
- **Малый вклад:** `old`-снимок `{active, framed, count}` — один проход из 8 шагов. Счётчик `u8` и упорядоченность без циклов. `tail_geometry` вычисляется в pre и в post. Специализация `N8Model` разрешается статически при мономорфизации и в symex не видна.

Непроверенная часть — символьность длины havoc и вклад `fill_with`. Подтвердить её может GOTO-выдача или `--show-vcc` одного вызова. Локально Kani не запускался.

### 3. Почему `call_edge :761` не привязан

По построению: у инструкции вызова `insert_tail(v_base, tail, is_less)` нет собственного свойства в regular/export, поэтому проекция всегда публикует `call_site.state=UNKNOWN` с источниками ручной сверки (подготовленный GOTO, `goto-cc --function`, координата CBMC). В этом прогоне связывать было не с чем и косвенно: свойств `RESULTS` нет, якоря unwind цикла и заменённых `requires` не наблюдались. У Check-слотов gap `no unique goto-instrument --dfcc …` — следствие отсутствия stock export: соединение требует `contracted_function_name` из export. Root и CBMC-команда при этом привязаны по stdout (строки 2705 и 3059 у листа).

### 4. Один узкий диагностический вариант

Предлагаю ровно запасной вариант из задания: **rel7 на упорядоченном префиксе N7 через фактический вызов**. Корень `#[kani::proof_for_contract(insert_tail)]` с V10 и тем же probe, без `stub_verified`. Он вызывает `insertion_sort_shift_left(&mut v[1..9], 7, &mut cmp)`. Цикл делает одну итерацию и вызывает проверяемый `insert_tail(begin, begin + 7)` из фактической точки `:761`. Упорядоченность `v[1..8]` даёт `requires` контракта, она предполагается в Check. Std-изменение — только новый корень под тем же cfg, контракты и тела прежние. Профиль прежний: OB12, unwind36, 4 GiB, один слот.

Ожидаемый эффект. `tail` конкретен, поэтому цикл `insert_tail` разворачивается ровно 7 раз вместо 36. Длина write set и `modifies` — от конкретных указателей. Havoc в Check не участвует. По пропорции к листу ожидаю на порядок меньше шагов и VCC и CBMC заметно ниже 4 GiB, ориентир 1–2 GiB. Это оценка, не измерение. Опасность трасс драйвера низкая: при ожидаемом `VERIFIED` трассы бывают только у covers и reachability-проверок, а программа короткая.

Вариант изолирует один фактор — символьный `r` в Check листа — и даёт Check последней вставки на фактическом call site. Если он уложится, следующий узкий шаг — замер Replace-стороны, то есть проверка гипотезы о `fill_with` с символьной длиной на одном вызове. Целый fallback N8 через `stub_verified` при текущем `insert_tail_contract_len`, по этим данным, не уложится в 4 GiB без изменения формы длины в `modifies`. Это изменение затрагивает опубликованный контракт и требует отдельного решения. Новый пакет не готовился.
