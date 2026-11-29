# REV2 · стоимость self-test general/stable · handoff

**READY_FOR_REVIEW · Item 2 · `go=NOT_GRANTED` · `proof_credit=NONE`.**

Снята лишняя стоимость `unittest` в шаге `Validate control and frozen request` пакета D. Правка затрагивает только два тестовых файла: `test_run.py` и `test_relay.py`. Workflow, `run.py`, supervisor, request/roster/bindings/bundle, Std/overlay, gates, флаги и лимиты не менялись. Suite не разбивался. Набор из 237 тестов совпадает с discovery на каждой из четырёх шкал. На одной машине, последовательно, при близкой нагрузке худший запуск снизился с 127,4 до 101,6 с, шаг pins — с 501,5 до 399,9 с. База D дважды из трёх штатных замеров упала по `timeout 150s`, кандидат прошёл все три. Изменение предлагается для следующего пакета после отдельного diff-ревью. CI, push и Actions variables не использовались. Исполнитель — Claude Code, pane 11. [Задание](REV2-GEN-STABLE-SELFTEST-COST-TASK.md) · [Ревью D](REV2-GEN-STABLE-N27-N28-REVIEW.md) · [Доказательства](rev2-selftest-cost-20261129/)

## Пины

| Роль | Commit | Tree | Parent |
| --- | --- | --- | --- |
| Control D, база | `d31d024d8a74e9fcc5f548342569e4d0c8524ad8` | `976c7f5270c5fa49a5f87a98c13290be4e617b75` | `32d86a3491cd5b75b3b0c3c0a0bae315b58dadb0` |
| [Кандидат](/root/kani-rev2-gen-stable-selftest-cost-w11), ветка `work/rev2-gen-stable-selftest-cost-w11` | `e084889928f052b4d707a87b3190e024f6106496` | `cb8c60ed056e01db424807a225c73e6ddc03d7e0` | `d31d024d8a74e9fcc5f548342569e4d0c8524ad8` |
| Review-trigger D, вход замеров базы | `1b4b1dca26717bab0b175c86c0377c2bbebb9c53` | `976c7f5270c5fa49a5f87a98c13290be4e617b75` | `467af9cb8dba0e3be78a8d7d07672a1943c4806b` |
| Локальный синтетический trigger кандидата, только для эмуляции `run.py pins` | `651e32ae46ac49bd93ff469930403fc35dd7dd3a` | `cb8c60ed056e01db424807a225c73e6ddc03d7e0` | `467af9cb8dba0e3be78a8d7d07672a1943c4806b` |

Синтетический trigger — объект без ссылки, не для CI. Он нужен, потому что `check_trigger` требует sole parent `TRIGGER_PARENT`. Author и committer обоих новых коммитов — `Tiramisu-Cake <igkharin@gmail.com>`. Сообщения содержат `[skip ci]`, знака решётки перед цифрой нет. Worktree D `/root/kani-rev2-gen-stable-n27-n28-control-w11` не изменялся: HEAD `d31d024d8a`, tracked-файлы чисты. Каталог `__pycache__` был там до этой стадии.

Diff `d31d024d8a..e084889928`: `M ch8-cal1/test_relay.py`, `M ch8-cal1/test_run.py`, +117/−70. `git diff -- .github` пуст. Shell и YAML не менялись, поэтому их статические проверки не требуются. `git diff --check` проходит, оба файла разбираются `ast.parse`. Без Cargo, rustc, Kani, CBMC, Miri и CI.

## Где была стоимость

Профиль базы получен cProfile одного прохода и `--durations 0` по четырём шкалам. Под профилем 283 с, без профиля около 135 с. Основные потери:

| Источник | Под cProfile | Где |
| --- | ---: | --- |
| `run.dump` полного запроса 2,1 МБ: `indent=2`, python-энкодер, около 158 мс на вызов | 79 с | `test_frozen_pin_limits_and_roster_mutations` 38,9 с; четыре `test_historical_*` 17,6 с; `test_relay_source_stays_frozen…` 6,9 с |
| `deepcopy` полного FROZEN, около 120 мс на вызов | 36 с | те же тесты и семь тестов `RelayRunnerTests` |
| `spec.load()` в `ControlTests.setUp`, 85 раз по 106 мс | 9,3 с | повторная проверка одного неизменного файла |
| `results.project` | 86 с | боевой код, мутации различны, не тронуто |
| `report.finish` | 12 с | боевой путь финализации, не тронуто |

Микрозамеры на этой машине: `spec.load()` 106 мс, `run.dump` 158 мс, compact `json.dumps` 42 мс, `deepcopy` 120 мс, сравнение `FROZEN == PRISTINE` 1,6 мс.

## Правка

1. **Общий разбор запроса.** `test_run` и `test_relay` один раз проверяют запрос через `spec.load()` при импорте и делят этот объект. Отдельная глубокая копия `_PRISTINE`/`PRISTINE` тестам не выдаётся. Cleanup каждого `ControlTests`, `RelayFixture` и `RelayRequestTests` сравнивает общий объект с ней. При изменении на месте тест падает с `the test changed the shared frozen request in place`, а объект восстанавливается. Негативный контроль [guardcheck](rev2-selftest-cost-20261129/guardcheck.txt): мутация вложенного roster и блока relay даёт ровно два FAIL, следующие тесты видят восстановленный запрос. Ни в одном полном прогоне кандидата guard не сработал.
2. **Compact-запись запроса.** `write_request` пишет `CI-REQUEST.json` через `json.dumps(..., allow_nan=False, ensure_ascii=False)` без отступов. `spec.read` — это `json.loads`, поэтому вход `load()` тот же, меняются только пробелы. `run.dump` остался там, где проверяется он сам или боевой путь записи.
3. **Лёгкая фикстура там, где ветка это сохраняет.** `load()` сначала сравнивает все замороженные ключи верхнего уровня, затем digest bundle, и только потом roster и bindings. Поэтому 20 мутаций ключей и мутация bundle используют копию без `roster` и `source_bindings`. Тот же приём уже был в relay-тесте. Немутированная лёгкая копия с настоящим bundle проходит все ключи и digest и останавливается на `frozen source bindings mismatch`. Это успешный контроль ветки.
4. **Полный вход там, где он важен.** Мутации roster, `pilot_close_roster`, исторических roster и relay-доставки идут с полными bindings. Копируется только мутируемая часть. Канонические digest, связь `roster == source_bindings.n27_n28_roster` и проверка доставки остаются. Добавлен успешный контроль: полный запрос в compact-записи загружается и равен FROZEN.
5. **Точные причины отказа.** Общие regex `"mismatch"`, `"frozen request mismatch"`, `"bundle digest mismatch"` заменены точными наблюдаемыми сообщениями: `^frozen request mismatch for <key>$`, `^frozen roster mismatch$`, `^frozen source bindings mismatch$`, `^overlay bundle digest mismatch$`. Добавлены `subTest(row=…)` и `subTest(rows=…)` в двух циклах без них. Состав мутаций не изменился.

## Мутации: прежняя фикстура → новая → точный отказ

Probe [probe.py](rev2-selftest-cost-20261129/harness/probe.py) строит каждую мутацию двумя способами: прежним (`deepcopy` + `run.dump` полного запроса) и новым. Затем он вызывает `spec.load()` и сравнивает сообщения. Все 72 мутации дали одинаковый отказ. 73-я строка — новый лёгкий контроль, у которого нет прежнего аналога. Полная таблица — в [probe-old-vs-new-fixture.txt](rev2-selftest-cost-20261129/probe-old-vs-new-fixture.txt).

| Тест · мутации | Прежняя фикстура | Новая фикстура | Наблюдаемый отказ, одинаковый в обеих |
| --- | --- | --- | --- |
| `test_frozen_pin…` · 20 ключей верхнего уровня (`tool` … `solver`) | полный запрос, `run.dump` | лёгкая копия, compact | `frozen request mismatch for <key>` |
| `test_frozen_pin…` · 12 полей `roster[-1]`, `check` в 4 строках, roster `[]` и ×2 | полный `deepcopy` | копия `roster`, общие bindings | `frozen roster mismatch` |
| `test_frozen_pin…` · `pilot_close_roster[0].id` | полный `deepcopy` | копия одного roster bindings | `frozen source bindings mismatch` |
| `test_frozen_pin…` · bundle `other bundle` | полный запрос | лёгкая копия; контроль с настоящим bundle → `frozen source bindings mismatch` | `overlay bundle digest mismatch` |
| `test_frozen_pin…` · новый контроль: полный запрос | — | полный, compact | загружается, равен FROZEN |
| `test_historical_n17_n30_first…`, `n19_n22…`, `n23_n26…` · `selector`, `stdout_delivery`, `cfg`, `expected_failure` строки 2 | полный `deepcopy` | копия своего исторического roster | `frozen source bindings mismatch` |
| те же · исторический roster (N23–N26 также `[:4]`) как активный | полный `deepcopy` | общие объекты, без копии | `frozen source bindings mismatch` |
| `test_historical_n31_closure…` · `check`, `stdout_delivery`, `cfg` строки 3 | полный `deepcopy` | копия `n31_closure_roster` | `frozen source bindings mismatch` |
| `test_relay_source_stays_frozen…` · доставка 6 строк (`STDOUT_RELAY` ×4, `COMPLETE`, `None`) | полный `deepcopy` | копия `roster`, bindings с ней | `frozen source bindings mismatch`; с пересчитанными digest — `N27-N28 slots must all use the stock CBMC pipe` |
| `test_relay_source…` · 44 обновления `stdout_relay` (39 слотов и 5 полей) | лёгкая копия (было) | лёгкая копия, compact | `frozen request mismatch for stdout_relay` (regex прежний) |
| семь `RelayRunnerTests` | `deepcopy(FROZEN)` + присваивание ключей | `FROZEN \| {…}` с теми же ключами | ветки и assertions прежние, запрос равен по построению |
| `test_runtime_source_gate_requires_historical_blobs` | `deepcopy` + `del` | словарь bindings без ключа | `missing historical_blobs in source bindings` (прежний) |

Списка ID недостаточно для `subTest` в этих циклах. Состав мутаций в них подтверждает probe и diff, а не список ID. Пройденные `subTest` в выводе `-v` не видны. Исторические проверки неизменности профилей A, B, C и N31 сохранены: те же поля, строки и ожидаемый отказ, теперь точный. `results._validate_rows` для исторических roster не менялся. Переименований, параметризаций, новых и удалённых тестов нет.

## Замеры

Машина: 2 vCPU Intel Xeon Skylake, 3,9 GiB RAM, около 2,4–2,7 GiB в swap со swap-in. Фоновые агенты Claude и Codex создают всплески нагрузки. Python 3.12.3, как на ubuntu-24.04. Harness [measure.sh](rev2-selftest-cost-20261129/harness/measure.sh) делает следующее:

- клонирует trigger с depth 2;
- достаёт `run:` шага `pins` из workflow этого checkout без изменений;
- выставляет синтетические `GITHUB_*`, `RUNNER_TEMP`, `REV2_STATE` и epoch, как шаг job clock;
- запускает шаг через `bash --noprofile --norc -eo pipefail` с xtrace-таймстемпами.

Каждый замер выполняет `run.py pins` и четыре `timeout --kill-after=5s 150s` в штатном порядке. После каждого замера checkout остаётся чистым (`git status --ignored` пуст). Профильный вариант (`PROFILE=1`) отличается только `timeout 900s` и `--durations 0`. Запуски строго последовательные, параллельно других моих процессов не было.

| Замер | load1 median/max | pins | Обычная | Старт 1 с | Старт 5 с | Старт 60 с | Шаг, rc |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| base1 | 2,75 / 3,69 | 0,69 | **timeout 150,07** (193 ID начаты) | не запускался | не запускался | не запускался | 150,8 с, rc 124 |
| baseprof1 (профиль) | 2,72 / 3,29 | 0,89 | 143,39 | 136,59 | 136,89 | 132,83 | 550,6 с, rc 0 |
| base2 | 3,09 / 4,57 | 1,01 | 135,95 | **timeout 150,05** (196 ID начаты) | не запускался | не запускался | 287,0 с, rc 124 |
| base3 | 1,72 / 2,28 | 1,10 | 124,88 | 124,18 | 123,89 | 127,44 | 501,5 с, rc 0 |
| cand1 | 2,24 / 3,64 | 1,04 | 116,57 | 107,24 | 107,44 | 116,72 | 449,0 с, rc 0 |
| cand2 | 3,42 / 6,72 | 0,97 | 127,34 | 125,80 | 115,89 | 108,00 | 478,0 с, rc 0 |
| candprof1 (профиль) | 1,66 / 2,61 | 0,75 | 100,08 | 97,99 | 97,86 | 96,08 | 392,8 с, rc 0 |
| cand3 | 1,46 / 1,87 | 0,68 | 101,60 | 99,16 | 99,76 | 98,64 | 399,9 с, rc 0 |

Время в секундах, wall от старта `timeout` до следующей команды или конца шага. Сравнимая пара — base3 и cand3, запущенные подряд при близкой нагрузке:

| | Худший запуск | Запас до 150 с | Шаг pins | Запас до 10 мин |
| --- | ---: | ---: | ---: | ---: |
| База D (base3) | 127,4 с | 22,6 с | 501,5 с | 98,5 с |
| Кандидат (cand3) | 101,6 с | 48,4 с | 399,9 с | 200,1 с |
| Кандидат, худший из трёх штатных (cand2, load до 6,7) | 127,3 с | 22,7 с | 478,0 с | 122,0 с |

Оба timeout базы пришлись на нагрузку с медианой 2,75–3,1. Кандидат при медиане 3,4 и пике 6,7 прошёл. Timeout с rc 124 останавливает шаг через `-e`, остальные шкалы не запускаются. Так ведёт себя и CI, отдельного поведения runner не обнаружено. В base1 и base2 последний начатый ID не завершён, поэтому завершены 192 и 195. Прерванный запуск `aborted-base3-relative-path` тестов не выполнял: harness получил относительный путь вывода и не нашёл `step.sh`. Путь исправлен, замер повторён как base3.

**По модулям**, среднее по четырём шкалам (baseprof1 → candprof1): `test_run` 59,5 → 32,2 с, `test_relay` 18,7 → 12,8 с. Нетронутые `test_results` 46,6 → 41,9 с и `test_supervisor` 10,2 → 8,6 с. Их снижение на 6,3 с — эффект более лёгкой нагрузки в candprof1, а не правки. Отделяемый выигрыш правки — около 33 с на шкалу, это согласуется с парой base3/cand3 (−23…−29 с по шкалам). Крупнейшие изменения на тест: `test_frozen_pin_limits_and_roster_mutations` 12,01 → 2,27 с, `test_relay_source_stays_frozen…` 3,79 → 1,44 с, четыре `test_historical_*` 8,34 → 2,04 с, `RelayRunnerTests` 4,65 → 2,30 с. Каждый из 85 `ControlTests` дополнительно экономит около 106 мс на setUp. [Таблица по каждому тесту](rev2-selftest-cost-20261129/durations-base-vs-candidate.md) · [Профиль базы](rev2-selftest-cost-20261129/durations-baseprof1.txt) · [Профиль кандидата](rev2-selftest-cost-20261129/durations-candprof1.txt) · [Все прогоны](rev2-selftest-cost-20261129/summary-all-runs.txt)

**Ориентир для CI.** На CI ревью D оценило около 37 с на шкалу для 237 тестов. Масштабирование по base3/cand3 даёт для кандидата около 30 с. Это оценка, CI не запускался.

## Списки ID

Sorted полные `unittest` ID записаны для каждой шкалы каждого прогона ([ids/](rev2-selftest-cost-20261129/ids/)). На всех четырёх шкалах кандидата в cand1, cand2, cand3 и candprof1 списки побайтно совпадают с базой baseprof1 и base3: 237 ID, sha256 `ee71a44938b31ea7…`. Diff до/после пуст на каждой шкале. Discovery (`unittest.defaultTestLoader.discover('.')`) базы и кандидата равна списку обычной шкалы. Модули: `test_run` 85, `test_results` 67, `test_supervisor` 31, `test_relay` 27, `test_darwin_supervisor` 21, `test_telemetry` 6. Во всех завершённых запусках каждый тест `ok`, FAIL, ERROR и skip нет. Неполные списки base1 и base2/start1 — подмножества без лишних ID.

## Что сохранено

- Реальные process/reap-тесты `test_supervisor`, `test_darwin_supervisor`, `RelayTransportTests`, `RelaySupervisionTests`, `RelayWriteTests`, тайминги, deadline, watchdog и низкий аптайм (старты 1, 5, 60 с) не изменены. `test_pins_cli_rejects_changed_tree_with_matching_trailer_and_missing_pin` по-прежнему выполняет полный путь CLI `pins/sources/finish` с git-деревом и пинами, около 8 с.
- Ошибки roster/bindings, доставка stdout, границы receipt, публикация, upload-gate и attestation проверяются прежними тестами и, где менялись фикстуры, прежними ветками с точными отказами.
- `report.finish` и `results.project` остались боевыми вызовами. Повторы ради прохождения, импорт вместо выполнения и перезапуск упавших тестов не использовались.

## Остаток и риски

- Около 42 с на шкалу локально занимает `test_results`, почти целиком в боевом `results.project`: около 2000 различающих мутаций. Без потери различающей силы его не снять. Следующий рычаг — разбить suite на две непересекающиеся группы по модулям внутри pins, со сверкой их объединения с discovery. Худший запуск по оценке станет около 55 с, сумма не уменьшится. В этой стадии разбиение не делалось, workflow не менялся.
- Шум машины велик (±15 % между одинаковыми замерами). Выводы опираются на пару base3/cand3 и на отделение нетронутых модулей.
- Guard ловит изменение общего запроса только по завершении теста. Если боевой код изменит запрос внутри теста, это станет FAIL этого теста, а не тихим расхождением, как было при свежей копии.

## Команды

```
git worktree add -b work/rev2-gen-stable-selftest-cost-w11 /root/kani-rev2-gen-stable-selftest-cost-w11 d31d024d8a74e9fcc5f548342569e4d0c8524ad8
git -c user.name=Tiramisu-Cake -c user.email=igkharin@gmail.com commit -am "Lighten REV2 N27-N28 self-test request fixtures [skip ci] …"
git -c user.name=Tiramisu-Cake -c user.email=igkharin@gmail.com commit-tree cb8c60ed05 -p 467af9cb8d -m "Local synthetic trigger for the self-test cost measurement [skip ci]"
harness/measure.sh <repo> <trigger> <out>            # штатный шаг pins: run.py pins + 4 шкалы по 150 s
PROFILE=1 harness/measure.sh <repo> <trigger> <out>  # тот же набор, timeout 900 s, --durations 0
python3 -m cProfile -o base.prof -m unittest discover   # один проход в depth-2 checkout базы
harness/summarize.py <out> <ids-dir> · harness/durations.py · harness/compare.py · harness/probe.py · harness/guardcheck.py
git diff --check d31d024d8a e084889928 ; git diff d31d024d8a e084889928 -- .github   # пусто
```

NOT_RUN: CI, push, Actions variables, Cargo, rustc, Kani, CBMC, Miri, `run.py sources/prepare/measure/finish` на реальном Std. Шаг `pins` эмулирован синтетическим окружением, а не GitHub runner.
