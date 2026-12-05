# REV2 fallback · шаг N7→N8: rel7 Check и Replace

**READY_FOR_REVIEW** · `go=NOT_GRANTED` · `proof_credit=NONE` · ledger Item 2. Подготовлен один Ubuntu-пакет из трёх последовательных слотов на одном шаге `insertion_sort_shift_left(&mut v[1..9], 7, cmp)` и одном входном домене. A — Check фактического `insert_tail`, вызванного из точки цикла. B — тот же шаг через `stub_verified(insert_tail)`. C — matched-контроль порчи младшего бита для B. Профиль и argv прежние. Следующий этап — независимое ревью Std-коммита и control, затем отдельный GO. [Задание](REV2-FALLBACK-N8-REL7-TASK.md) · [Разбор первой пробы](REV2-FALLBACK-N8-NATIVE-HANDOFF.md#разбор-47529438507)

## Коммиты и замороженные входы

| Объект | Commit | Tree | Единственный parent |
| --- | --- | --- | --- |
| Std база (голова pr752) | `791b83df97499363218aac418cc6055f3856a812` | `ee5ae2e4d5d2166943cb3b50957faad7e2b4a7b6` | merge: `7c81693d8c…`, `f94155ef29…` |
| Std overlay N8 (без изменений) | `c66fd4f3cbc1c570f74511e78ec0e4e842ce7777` | `59041df53b22eaea23ba85ed148dd179e1efdf2f` | `791b83df97…` |
| Std overlay rel7 | `1bf4ab1e439f9cc08eb4a2381205a1f5ca0d5abf` | `c70116fffe6d691cada81889f893db1f1b51b272` | `c66fd4f3cb…` |
| Control | `e6f49f104598ab17f747cb5b8bde6d364e1a4523` | `3d64fe1c260865b6a78b8848be3d0ac7dfdca47e` | `f6fc48407a143d41a1b7d51089c9a9d8649b16ef` |
| Будущий trigger | Формируется после GO | `3d64fe1c260865b6a78b8848be3d0ac7dfdca47e` | `467af9cb8dba0e3be78a8d7d07672a1943c4806b` |
| Stock Kani | `87c87010eda7797d7fa14033ca68bcbe17184a63` | `dc193aee93e8b6f2764ae49705337d62e5611540` | — |

Std — worktree `/root/verify-rust-std-rev2-fallback-n8-rel7-w11`, ветка `work/rev2-fallback-n8-rel7-w11`. Control — worktree `/root/kani-rev2-fallback-n8-rel7-control-w11`, ветка `work/rev2-fallback-n8-rel7-control-w11`. Прежние worktree N8 не тронуты. [Корни rel7](/root/verify-rust-std-rev2-fallback-n8-rel7-w11/library/core/src/slice/sort/shared/smallsort/verify/fallback_n8.rs:361) · [Request](/root/kani-rev2-fallback-n8-rel7-control-w11/ch8-cal1/fallback_request.py:108)

```bash
git -C /root/verify-rust-std-rev2-fallback-n8-rel7-w11 diff c66fd4f3cb 1bf4ab1e43
git -C /root/kani-rev2-fallback-n8-rel7-control-w11 diff f6fc48407a e6f49f1045
git -C /root/kani-rev2-fallback-n8-rel7-control-w11 diff 467af9cb8d 3d64fe1c26
```

| Вход | SHA-256 |
| --- | --- |
| `ch8-cal1/FALLBACK-REQUEST.json` | `e3bc8837f21164f5672effea5c148eede894450eb72ed9992c1d0854ea46d2b4` |
| `ch8-cal1/fallback-overlay.bundle` | `870f8e047cd48967fd268b162597411bfb342d84d6edd4a3966e1b0b675f2952` |
| Roster, канонический JSON `roster` | `4c89440dfab9da91a9fb573e929a2130d57e2624b0723fcc87e0cbe0c8e0a9cd` |
| Bindings: `id`, `check`, `replace`, `anchors`, `call_site` по слотам | `b63a138ce9aa2610fb31fe578af4b22db20efd9fbdb7bb6e116430b7d45d5860` |

Канонический JSON — `sort_keys`, разделители `,`/`:`. По той же конвенции прежний roster даёт `e618ad8a…`, bindings — `29af6ad6…`, как в handoff N8. Bundle рекламирует только `1bf4ab1e43` как `HEAD` с предпосылкой `791b83df97` и несёт оба коммита overlay. Импорт в shallow checkout базы (depth 2, как в workflow) проверен, refs и HEAD не меняются. Gate прежний: push attempt 1 в `refs/heads/uninit-ci/ch8-q-pilot-v1` форка `Tiramisu-Cake/kani`, единственный parent `467af9cb8d`, tree из **новой Actions variable `CH8_REV2_FALLBACK_N8_REL7_TRIGGER_TREE`**.

## Std: три корня rel7

Один коммит поверх `c66fd4f3cb`: +129 строк в конец `verify/fallback_n8.rs`, другие файлы не менялись. Строки 1–359 модуля побайтово прежние, поэтому прежние координаты якорей `assert_frame` (`:219–226`) и все строки `smallsort.rs` сохраняются. Тела функций, контракты и опубликованные N8-клаузы не менялись. Валидатор control это проверяет: цепочка `1bf4ab1e43 → c66fd4f3cb → 791b83df97`, дифф `c66..rel7` — только `M fallback_n8.rs`, новый blob модуля начинается с прежнего, полный дифф базы — те же четыре файла и два охраняемых блока.

Общий вход обоих корней — `rel7_input()`: `kani::any_where` над `[u64; 10]` с предикатом `rel7_prefix_sorted(v) = n8_sorted(&v[1], 7)`. Это та же функция, что и в `tail_pre` контракта для `begin..tail` при `r = 7`. В A предпосылка Check `requires` поэтому избыточна, а домены A и B совпадают синтаксически. `kani::assume` в модуле нет. Валидатор допускает ровно два `kani::any_where`: прежний диапазон `r` листа и этот вход.

| Слот | Корень | Атрибуты | Ожидание | Обязательные якоря |
| --- | --- | --- | --- | --- |
| `N8-REL7-CHECK` (A) | `n8_rel7_check` | `proof_for_contract(insert_tail)`, `unwind(36)` | `VERIFIED/MATCHED` | Активный `ensures` `tail_post` (`smallsort.rs:690–697`), активация `:399`, четыре frame `:219–226`, начало `:403`, все `assigns` `SUCCESS` |
| `N8-REL7-REPLACE` (B) | `n8_rel7_replace` | `proof`, `stub_verified(insert_tail)`, `unwind(36)` | `VERIFIED/MATCHED` | Оба заменённых `requires` (`:664–675`, `:684–689`), активация `:422`, порядок `v[1..9]` `:425`, кратность probe `:426–429`, frame, начало `:431` |
| `N8-REL7-REPLACE-CORRUPT-LOW-BIT` (C) | `n8_rel7_replace_corrupt_low_bit` | как B | `FAILED/MATCHED`, exit 1 | Единственный отказ `REV2_N8_REL7_REPLACE_FULL_MULTIPLICITY` `:484–487`; `SUCCESS` у входной предпосылки `:448–451`, активации `:456`, порядка и кратности до порчи `:459–462`, frame, единственности слова `:474`, сохранения ключа, порядка и канареек после порчи `:477–483`, обоих заменённых `requires` |

Covers. У A и B одинаковы три cover входного класса: ранний возврат (`!less(v[8], v[7])`), сдвиг хвоста в начало (`less(v[8], v[1])` и `v[1] == pre[8]`), равные ключи с разными словами в `v[1..9]`. Плюс у каждого свой cover возврата. У C — один cover возврата. В A хвостовой `insert_tail(begin, begin + 7)` вызывается из `:761` фактического цикла. Цикл делает одну итерацию и выходит по `tail == v_end`. Префикс селекторов — `slice::sort::shared::smallsort::verify::fallback_n8::`.

Контроль C. Литерал `v[1..9] = [2, 4, 6, 7, 11, 14, 16, 3]`, ключи `1,2,3,3,5,7,8 | 1`, `probe = 16`, канарейки `v[0]`/`v[9]` произвольны. Префикс упорядочен по ключу, есть две пары равных ключей с разными словами, хвост 3 сдвигается. После подстановки скалярный поиск находит единственное слово 16, `^1` даёт 17 с тем же ключом 8. Порядок и канарейки сохраняются, нарушается только итоговая кратность. Это тот же приём, что в N8, но утверждений 10 вместо 15: проверки «после порчи» и вход объединены. Каждый достижимый assert даёт reachability-свойство с трассой, а трассы разбирает драйвер (разбор, раздел 1).

## Control

База — runner пробы N8 `f6fc48407a`. Дифф `f6fc48407a..e6f49f1045`: 12 файлов, +402/−323.

- **Request** (`fallback_request.py`, `FALLBACK-REQUEST.json`): схема `smallsort-rev2-fallback-n8-rel7-v1`, пины overlay и bundle, `PRIOR_OVERLAY = c66fd4f3cb`, roster из трёх строк выше, `geometry = {backing 10, base 1, length 8, rel [7, 7], offset 7}`, `call_site` (`:761`, база `:724`) у всех трёх строк. `CONTROL_LABELS` — единственное разрешённое ожидание FAILED. Регистрации модуля — шесть: три N8 и три rel7. Лимиты, капы, расписание прежние.
- **Discovery** (`fallback_run.py`): cfg-on должен дать ровно 6 регистраций в `fallback_n8.rs`, 3 contract и 3 standard. Измеряется только roster rel7, три прежних корня пишутся в `unmeasured`. Имена: `STATE_NAME = ch8-rev2-fallback-n8-rel7`, env `REV2_FALLBACK_N8_REL7_TRIGGER_TREE`.
- **Приёмка FAILED** (`fallback_projection.py`): метка и селектор берутся из `CONTROL_LABELS`. Старый селектор N8 и старая метка отклоняются тестом. Требование `unwind SUCCESS` в контроле теперь действует только при замороженном unwind-якоре.
- **Наблюдение unwind** (`fallback_projection.py`, `fallback_report.py`): в receipt добавлено неблокирующее поле `properties.unwind_observations`: число, статусы и до 16 компактных свойств класса `unwind`. В `SUMMARY.json` — `unwind_observations` по слоту. См. следующий раздел.
- **Workflow**: имя, `concurrency`, каталог состояния, имя артефакта `ch8-rev2-fallback-n8-rel7-…`, env новой переменной. Шаги, таймауты и argv не менялись.
- `fallback_binding.py` — только текст причины `call_site`. Тесты переведены на rel7 строки. Добавлены мутационные тесты цепочки overlay (правка опубликованной строки модуля, лишний файл), регистраций rel7, лишнего `any_where`, unwind-наблюдений и правила unwind в контроле.

### Почему в rel7 нет unwind-якоря

У N8 был якорь `insertion_loop_unwind` на `smallsort.rs:758`. CBMC выпускает unwinding-свойство только там, где symex дошёл до границы unwind. Цикл, который выходит по константному условию раньше, свойства не даёт. Это уже наблюдалось в batch4: законченный инвентарь контроля не содержал класса `unwind` вовсе. [Batch4](REV2-FALLBACK-BATCH4-ANALYSIS.md) В rel7 цикл `insertion_sort_shift_left` делает одну итерацию по константным смещениям, а цикл `insert_tail` — ровно семь. Поэтому якорь на `:758` оставил бы проекцию в `UNKNOWN` при верном вердикте. Тот же риск, вероятно, был и у слотов N8 `FALLBACK-CHECK`/`CORRUPT-LOW-BIT` (цикл на 7 итераций по константным смещениям). Run `47529438507` до этого не дошёл.

Отсюда же следует, как ответить на вопрос задания о длине `modifies` по артефактам без локального Kani. Если длина havoc `insert_tail_contract_len(begin, tail)` в B сворачивается в константу 8, цикл заполнения (`write_any_slice` → `fill_with`) разворачивается ровно 8 раз и unwind-свойства не даёт. Если не сворачивается, symex доходит до 36, и в `unwind_observations` B появится свойство с локацией в коде havoc, предположительно `fill_with` или `write_any_slice`, со статусом `SUCCESS`. В том же поле будут видны и неожиданные unwind в `insert_tail` или в цикле. Второй, косвенный признак — шаги symex и VCC B относительно A.

## Ожидания до прогона

Профиль у всех слотов прежний: stock Kani `87c87010ed`, `--exact --jobs=1 --no-assert-contracts`, `--cbmc-args --object-bits 12`, unwind 36, CaDiCaL, uninit/validity выключены, `-Z` прежние, 120 с VT, 180 с cold wall, окно слота 205 с, группа 4 GiB с резервом 2 GiB. Слот засчитан только при `projection_state=COMPLETE`. У всех трёх `binding.state=UNKNOWN` из-за ребра `call_edge :761`, как в N8.

Argv слота (пример A, у B и C меняется только `--harness`):

```text
<tool>/scripts/kani verify-std -Z unstable-options -Z function-contracts -Z mem-predicates -Z float-lib
  -Z c-ffi -Z loop-contracts -Z quantifiers -Z stubbing --no-assert-contracts
  --harness slice::sort::shared::smallsort::verify::fallback_n8::n8_rel7_check --exact --jobs=1
  --output-format=regular -Z export-json --export-json <work>/export.json --verbose
  --target-dir <work>/kani-target <std>/library --cbmc-args --object-bits 12
```

`RUSTFLAGS=--cfg=kani_smallsort_fallback_n8`, `KANI_JOBS=1`.

Опоры для порядков — run `47529438507`. Лист с символьным `r`: 855 571 шагов / 87 402 VCC, остановлен по памяти 4,23 GiB до `converting SSA`. Контроль N8 (7 подстановок): 492 166 шагов, CBMC 1,83 GiB, группа 4,15 GiB за счёт драйвера 2,7 GB. Оценки ниже — порядки, не измерения.

| Слот | Вердикт | Symex шаги / VCC | Пик CBMC / группы | VT |
| --- | --- | --- | --- | --- |
| A | `VERIFIED/MATCHED` | 10⁵ (≈100–250 тыс.) / ≈10–20 тыс. | ≈0,5–1,5 / ≤2 GiB | ≤60 с |
| B, длина свёрнута | `VERIFIED/MATCHED` | ≈20–50 тыс. / ≈2–5 тыс., меньше A | ≤0,5 / ≤1 GiB | ≤20 с |
| B, длина не свёрнута | `VERIFIED/MATCHED` | ≈60–120 тыс. (около 1/7 контроля N8) | ≤1 / ≤1,5 GiB | ≤60 с |
| C | `FAILED/MATCHED`, exit 1 | как B | драйвер ≤0,7 GB, группа ≤2 GiB | ≤60 с |

Как результат разделяет гипотезы:

- **Символьный `r` в Check листа.** A уложился на порядок ниже листа N8 — гипотеза подтверждена. Если A снова дал `RSS_LIMIT` до SSA при шагах того же порядка, что у листа, то `r` не главный фактор. Тогда множитель — DFCC-инструментация с `--nondet-static` вокруг тела, и следующий шаг — замер того же A без лишних статик или клауз. Это уже решение по контракту или модели, не по argv.
- **Несвёрнутая длина `modifies` в Replace.** Решает `unwind_observations` B: unwind-свойство в коде havoc означает, что длина не свернулась. Тогда 7 подстановок целого fallback дают 7 × 36 итераций havoc. Это согласуется с 492 тыс. шагов контроля N8, и целый fallback N8 через `stub_verified` не уложится без другой формы длины в `modifies` опубликованного контракта. Если unwind в havoc нет, а шаги B малы, Replace одного вызова дешёв, и раздувание целого fallback идёт из другого места: DFCC Check `small_sort_fallback` на произвольном входе и 7 последовательных havoc.
- **Отношение Replace к Check на одной цели.** B ≪ A по шагам и памяти — ожидаемо. B ≈ A или B > A — Replace одного вызова уже дорог, что подтверждает символьную длину и без unwind-свидетеля.
- **Память драйвера.** Для A и B трассы есть только у covers и reachability-проверок короткой программы. Если C снова упрётся в группу при малом пике CBMC, причина — трассы драйвера. Меры без изменения argv: оставить в C только итоговое утверждение кратности, а условия до порчи перенести в `any_where`-предпосылку. Это уменьшит число reachability-трасс, но снимет matched-проверку пред-условий. Отключить reachability-проверки или трассы можно только флагом Kani, это изменение argv профиля и решение координатора.

## Часы

Одна job `ubuntu-24.04`, cap 120 мин, расписание прежнее: setup до 70:00, три слота по 205 с + 3 × 10 с до 80:45, пост-аттестация до 82:45, финализация до 94:45, резерв до 103:45, остаток 16:15. Ожидаемое фактическое время — около 35–45 мин. Prepare N8 занял 921 с, ещё ≈10 мин уходит на checkout, зависимости и pins self-test, слоты ≤ 11 мин, финализация ≈ 3 мин.

## Локальная проверка

- Std: `rustfmt --edition 2024 --config use_small_heuristics=Max,skip_children=true --check` на `fallback_n8.rs` (тулчейн `nightly-2026-11-19`) и `git diff --check` — без замечаний.
- `check_overlay_layout` на реальном Std и `check_bundle` на shallow-клоне `791b83df97` (depth 2) прошли. Мутации отклоняются: правка опубликованной строки модуля в rel7-коммите, лишний файл в rel7-коммите, чужой tree `c66fd4f3cb`, удалённый `stub_verified` у `n8_rel7_replace`, `proof` вместо `proof_for_contract` у `n8_rel7_check`, другой unwind у контроля, лишний `any_where`, `any_where` с другим предикатом, `kani::assume`.
- `python3 -B -m unittest discover -s ch8-cal1` от root — 180 тестов прошли за ~60 с.
- Pins-шаг повторён дословно (блоки `run` шагов 0 и 2 из workflow под `bash -e`) от `nobody` на свежем клоне, принадлежащем `nobody`. Trigger — синтетический `commit-tree 3d64fe1c26 -p 467af9cb8d` (`03dea362b9`). Gate принял tree из переменной окружения: `trigger_admitted=true`, `std=791b83df97…`, `tool=87c87010ed…`, в `trigger.json` parent `467af9cb8d` и `approved_tree=3d64fe1c26`. На шкалах `native/1/5/60` группы дали 107 + 73 = 180 = discovery. Оба Std-теста пропущены, потому что worktree недоступен `nobody`, как и на раннере. Шаг занял 243 с, exit 0.
- PyYAML разбирает workflow, `bash -n` проходит для всех `run`-шагов, `py_compile` и `git diff --check` (в том числе от `467af9cb8d` до tree trigger) прошли.
- Cargo, rustc, Kani, CBMC, push, CI и Actions variables не запускались и не менялись.

## Узкие места для ревью

1. **Компиляция не проверена локально.** Новых форм нет: `super::super::insertion_sort_shift_left` (функция `pub`), `kani::any_where` с замыканием над `&[u64; 10]` — оба уже используются рядом. Отказ compile/preflight сохраняет диагностику в `setup.json` и `error.json`.
2. **Достижимость цели Check через цикл.** `proof_for_contract(insert_tail)` вызывает цель не напрямую, а из `insertion_sort_shift_left`. Kani оборачивает каждый вызов цели, здесь вызов один. Если пин потребует прямого вызова, A не дойдёт до CBMC и даст ошибку сборки корня. Это отказ, а не ложный вердикт.
3. **Якоря многострочных `kani::assert`** заданы диапазоном всего вызова (`:426–429`, `:448–451`, `:459–462`, `:477–483`, `:484–487`). Если Kani поставит строку вне диапазона, якорь станет `UNKNOWN` при сохранённом нативном вердикте.
4. **Ребро `:724 → :761`** по-прежнему без нативного свойства, у всех трёх слотов `binding.state=UNKNOWN`, `projection_state` покрывает остальное.
5. **Unwind-якорь N8** (`:758`), вероятно, не наблюдаем у прежних слотов N8 — см. раздел выше. Это не влияет на пакет rel7, но важно при возврате к целому fallback.

## Следующий шаг

Ревью (`c66fd4f3cb..1bf4ab1e43` и `f6fc48407a..e6f49f1045`). После GO координатор ставит `CH8_REV2_FALLBACK_N8_REL7_TRIGGER_TREE=3d64fe1c260865b6a78b8848be3d0ac7dfdca47e`, создаёт trigger `git commit-tree 3d64fe1c260865b6a78b8848be3d0ac7dfdca47e -p 467af9cb8dba0e3be78a8d7d07672a1943c4806b` и пушит его в `uninit-ci/ch8-q-pilot-v1` форка `Tiramisu-Cake/kani`. Workflow этого tree читает только новую переменную, прежняя `CH8_REV2_FALLBACK_N8_NATIVE_TRIGGER_TREE` на него не влияет. Bundle уже содержит оба коммита overlay, отдельный push Std не нужен.
