# REV2 fallback · форма длины `modifies` на шаге N7→N8

**READY_FOR_REVIEW** · `go=NOT_GRANTED` · `proof_credit=NONE` · ledger Item 2. Подготовлен один Ubuntu-пакет из четырёх последовательных слотов на шаге rel7: `insertion_sort_shift_left(&mut v[1..9], 7, cmp)` с `stub_verified(insert_tail)`. B и C — повтор слотов run `47534722252` на прежнем overlay. Изменено только сравнение Replace в control. B′ и C′ — те же корни под новым opt-in cfg, который меняет только форму длины в `modifies` у `insert_tail`. Слот A не повторяется. Следующий этап — независимое ревью Std-коммита и control, затем отдельный GO. [Задание](REV2-FALLBACK-N8-LENFORM-TASK.md) · [Разбор rel7](REV2-FALLBACK-N8-REL7-HANDOFF.md#разбор-47534722252)

## Коммиты и замороженные входы

| Объект | Commit | Tree | Единственный parent |
| --- | --- | --- | --- |
| Std база (голова pr752) | `791b83df97499363218aac418cc6055f3856a812` | `ee5ae2e4d5d2166943cb3b50957faad7e2b4a7b6` | merge: `7c81693d8c…`, `f94155ef29…` |
| Std overlay N8 (без изменений) | `c66fd4f3cbc1c570f74511e78ec0e4e842ce7777` | `59041df53b22eaea23ba85ed148dd179e1efdf2f` | `791b83df97…` |
| Std overlay rel7 (без изменений, B и C) | `1bf4ab1e439f9cc08eb4a2381205a1f5ca0d5abf` | `c70116fffe6d691cada81889f893db1f1b51b272` | `c66fd4f3cb…` |
| Std overlay lenform (B′ и C′) | `7268a1a0ed0274fa0607a342c93c874c9fd3c438` | `1664bd88eab73ef5b8d0ce74b428b1a06dab11b6` | `1bf4ab1e43…` |
| Control | `b36407b1ecf3575a7ef73d6f2e34e61e2ff79ab3` | `fffd23f32a03f6eabdf1f8371c272ee64ab3d882` | `e6f49f104598ab17f747cb5b8bde6d364e1a4523` |
| Будущий trigger | Формируется после GO | `fffd23f32a03f6eabdf1f8371c272ee64ab3d882` | `467af9cb8dba0e3be78a8d7d07672a1943c4806b` |
| Stock Kani | `87c87010eda7797d7fa14033ca68bcbe17184a63` | `dc193aee93e8b6f2764ae49705337d62e5611540` | — |

Std — worktree `/root/verify-rust-std-rev2-fallback-n8-lenform-w11`, ветка `work/rev2-fallback-n8-lenform-w11`. Control — worktree `/root/kani-rev2-fallback-n8-lenform-control-w11`, ветка `work/rev2-fallback-n8-lenform-control-w11`. Прежние worktree rel7 и N8 не тронуты. [Длина lenform](/root/verify-rust-std-rev2-fallback-n8-lenform-w11/library/core/src/slice/sort/shared/smallsort.rs:659) · [Корни lenform](/root/verify-rust-std-rev2-fallback-n8-lenform-w11/library/core/src/slice/sort/shared/smallsort/verify/fallback_n8.rs:489) · [Request](/root/kani-rev2-fallback-n8-lenform-control-w11/ch8-cal1/fallback_request.py:141)

```bash
git -C /root/verify-rust-std-rev2-fallback-n8-lenform-w11 diff 1bf4ab1e43 7268a1a0ed
git -C /root/kani-rev2-fallback-n8-lenform-control-w11 diff e6f49f1045 b36407b1ec
git -C /root/kani-rev2-fallback-n8-lenform-control-w11 diff 467af9cb8d fffd23f32a
```

| Вход | SHA-256 |
| --- | --- |
| `ch8-cal1/FALLBACK-REQUEST.json` | `3078a5010f1550e2de7513afb35388c4698fabc29b64e5e7cb0d9e9df664351f` |
| `ch8-cal1/fallback-overlay.bundle` | `ee59221b4944dada3f9eb9c2d098179c2aa5cefb062b9beaf8e622d7ba80c8a0` |
| Roster, канонический JSON `roster` | `8f147468ead1e3cb962e1aa0fa331eebc0783bb2b951831b5aa05dd07dc08213` |
| Bindings: `id`, `check`, `replace`, `anchors`, `call_site` по слотам | `e6c44123784ac57ce4ac377b0fcafe61fb6e36c2f85cfa14e18b4ff82e522a27` |

Канонический JSON — как раньше: `sort_keys`, разделители `,`/`:`. Bundle рекламирует только `7268a1a0ed` как `HEAD` с предпосылкой `791b83df97` и несёт все три коммита overlay. Импорт в shallow checkout базы проверен: refs и HEAD не меняются. Gate прежний: push attempt 1 в `refs/heads/uninit-ci/ch8-q-pilot-v1` форка `Tiramisu-Cake/kani`, единственный parent `467af9cb8d`. Tree берётся из **новой Actions variable `CH8_REV2_FALLBACK_N8_LENFORM_TRIGGER_TREE`**.

## Std: cfg `kani_smallsort_insert_tail_lenform`

Один коммит поверх rel7: три файла, +134/−1.

- **`Cargo.toml`.** Объявление `check-cfg` для нового cfg рядом с N8.
- **`smallsort.rs`.** Две добавки и одна правка предиката.
  - Новая функция `insert_tail_modifies_len` под `#[cfg(all(kani, kani_smallsort_insert_tail_lenform))]` сразу после `insert_tail_contract_len`.
  - Опубликованный атрибут `modifies` сужен с `cfg_attr(kani, …)` до `cfg_attr(all(kani, not(kani_smallsort_insert_tail_lenform)), …)`. Тело клаузы не менялось.
  - Добавлен парный блок `cfg_attr(all(kani, kani_smallsort_insert_tail_lenform), modifies(slice_from_raw_parts_mut(begin, insert_tail_modifies_len(begin, tail))))`.

  Предикаты дополняют друг друга: при любом наборе cfg у `insert_tail` ровно одна клауза `modifies`. `requires` (`insert_tail_contract_len(begin, tail) > 1`, `can_dereference`, `can_write`) и `ensures` не менялись. Тела функций не менялись.
- **`fallback_n8.rs`.** К модулю rel7 дописаны три функции под `#[cfg(kani_smallsort_insert_tail_lenform)]`: `rel7_region_lens` и корни `n8_rel7_replace_lenform`, `n8_rel7_replace_lenform_corrupt_low_bit`. Опубликованный текст модуля — префикс нового.

**Форма длины.** Старая форма считает `(tail as usize) - (begin as usize)` и требует `same_allocation`, а значит `is_allocated`. Обе части symex не сворачивает: целочисленный образ указателя и предикат выделения остаются символьными. Поэтому длина havoc — `ite(…)`, а не константа, и `fill_with` доходил до 36. Новая форма берёт `crate::kani::mem::pointer_object` и `pointer_offset`: это hook Kani на `POINTER_OBJECT`/`POINTER_OFFSET` CBMC, в core они видны как `pub(crate)` модуля `kani`. Длина — `(offset(tail) − offset(begin)) / size_of::<T>() + 1`. Условия: тот же объект, `offset(tail) > offset(begin)`, кратность размеру, не больше `isize::MAX`. Проверки выделения нет. Для `tail = begin + k` в одном объекте все части — константы. Что CBMC их свернёт, — гипотеза пакета.

**Та же область.** В модели объектов Kani адрес — база объекта плюс смещение. Поэтому, где старая длина ненулевая, новая с ней совпадает, а `requires` требует старую длину больше 1. Отличие возможно только на трассах, где `requires` уже нарушен: тот же объект, но без выделения. В Replace такие трассы падают на заменённом `requires` раньше havoc. В Check `requires` предполагается. Для шага rel7 это проверяется и в самом корне. Перед вызовом каждый lenform-корень утверждает на тех же указателях `begin = v[1..9].as_mut_ptr()`, `tail = begin.add(7)`, что `(insert_tail_modifies_len, insert_tail_contract_len) == (8, 8)`. Это ровно 8 слов `begin..=tail`. Метки: `REV2_N8_REL7_LENFORM_REGION_EIGHT_WORDS` у B′ и `REV2_N8 rel7 lenform control region eight words` у C′. Кадр `assert_frame` (канарейки `v[0]`, `v[9]`) остаётся, он ловит область длиннее.

**B′ и C′ — это B и C.** Валидатор control это проверяет. Удаляется одно region-утверждение, которое обязано стоять прямо перед вызовом шага. Метки lenform переименовываются обратно в rel7. После этого тело `n8_rel7_replace_lenform` побайтово равно `n8_rel7_replace`, а тело `…_lenform_corrupt_low_bit` — `n8_rel7_replace_corrupt_low_bit`. Вход `rel7_input()`, литерал контроля, порча младшего бита и covers общие.

**Cfg выключен — код прежний.** Валидатор делает обратное преобразование `smallsort.rs`: убирает два замороженных побайтово блока (функцию и парный `modifies`) и возвращает предикат `kani`. Результат обязан совпасть с rel7 байт в байт. Цепочка `7268a1a0ed → 1bf4ab1e43 → c66fd4f3cb → 791b83df97` проверяется прежним валидатором rel7. При обоих cfg выключенных код совпадает с базой `791b83df97`. **Ограничение для ревью:** текстуально одна опубликованная строка всё же изменена — предикат `cfg_attr` у `modifies`. Чисто аддитивного способа нет: вторая клауза `modifies` под новым cfg объединилась бы со старой, и havoc старой длины остался бы. Подмена внутри `insert_tail_contract_len` задела бы и `requires`, а задание ограничивает изменение длиной области `modifies`.

Новые регистрации видны только при обоих cfg: 3 contract + 5 standard в `fallback_n8.rs`. Под одним N8-cfg их по-прежнему 3 + 3.

## Control

База — control rel7 `e6f49f1045`. Дифф `e6f49f1045..b36407b1ec`: 12 файлов, +1281/−290.

- **Сравнение Replace** (`fallback_binding.replace_paths_match`). Roster замораживает полный путь `core::slice::sort::shared::smallsort::insert_tail`. Сравнение точное, игнорируются только пробелы stringify, длина списка обязана совпасть. То же правило теперь в `results.py` для fallback-строк. Там Replace сравнивался по последнему сегменту пути, поэтому вердикт rel7 и не расходился с проекцией. Тесты: положительный на фикстуре с полным путём экспорта, в том числе с пробелами вокруг `::`. Отрицательные: литерал rel7 `insert_tail`, одноимённые `core::slice::sort::shared::pivot::insert_tail` и `alloc::slice::insert_tail`, удлинённый путь, два элемента, пустой список, не-список.
- **Request** (`fallback_request.py`, `FALLBACK-REQUEST.json`). Схема `smallsort-rev2-fallback-n8-lenform-v1`. У каждой строки свои `overlay` и `cfg`. B и C отличаются от строк rel7 только полем `replace` и новым полем `overlay` (сверено с `e6f49f1045`). У B′ и C′ свои якоря и `call_site` `:791` (база `:724`, цикл `:788–794`). `CONTROL_LABELS` — два ожидания FAILED, по одному на overlay. Профили `rel7`/`lenform`: overlay, cfg, ожидаемые регистрации. Расписание: 4 × 205 с + 4 × 10 с, остаток 12:40.
- **Валидатор lenform** (`check_lenform_layout`). Проверяются:
  - единственный parent и дерево;
  - ровно три `M`-файла;
  - вставка в `Cargo.toml`;
  - обратное преобразование `smallsort.rs`;
  - только дописывание к модулю;
  - ровно три новые функции, каждая под cfg; без `any_where`, `assume`, `stub`;
  - пины `:788`/`:791`, якоря, 8 регистраций;
  - B′/C′ = B/C плюс region-утверждение.

  Мутационные тесты на shallow-клоне отклоняют:
  - правку тела `insert_tail`;
  - несуженный опубликованный `modifies`;
  - другую формулу длины;
  - новую длину в `requires`;
  - корень без cfg;
  - корень, отличный от B;
  - region-утверждение не перед шагом;
  - правку опубликованной строки модуля;
  - другой cfg в манифесте;
  - лишний файл;
  - чужой tree.
- **Setup** (`fallback_run.prepare`). Для каждого overlay свой checkout, compile preflight и cfg-on discovery под cfg его слотов. Rel7: 3 + 3 регистрации. Lenform: 3 + 5. **Отказ lenform-профиля изолирован.** `setup.status=READY`, `discovery.status=PARTIAL`, причина в `setup.json#/lenform_failure`, B′ и C′ получают `NOT_STARTED` с `PROFILE_SETUP_FAILED`, B и C идут. Отказ rel7-профиля или неподтверждённая уборка процессов в любом профиле остаются фатальными. Scratch каждого профиля удаляется после его discovery.
- **Слоты** (`fallback_run.measure`). Перед запуском слот делает checkout своего overlay и проверяет identity. `RUSTFLAGS` берутся из строки. В финальной аттестации HEAD обязан быть одним из двух overlay.
- **Свидетель havoc.** `unwind_observations.havoc_fill` — число unwind-свойств цикла `…::fill_with::<…>.unwind.N`. В `SUMMARY.json` у слота поле `havoc_unwind`: `PRESENT` при наличии, `ABSENT` только при `projection_complete` и `binding.projection_state=COMPLETE`, иначе `UNKNOWN`. Поле неблокирующее. В `SUMMARY` по слоту добавлены `overlay` и `cfg`, в `index.json` — оба overlay, оба cfg и `replace_target`.
- **Workflow.** Новые имя, `concurrency`, каталог состояния, артефакт `ch8-rev2-fallback-n8-lenform-…`, env `REV2_FALLBACK_N8_LENFORM_TRIGGER_TREE` из новой переменной. Таймаут шага measure 15 → 20 мин (4 × 215 с + 120 с post-аттестации = 980 с). Остальные шаги, таймауты и argv прежние.
- Тесты переведены на четыре строки. Check-путь binding и инспектора проверяется на фикстуре прежней строки A, которой нет в roster. 187 тестов вместо 180.

## Ожидания до прогона

Профиль у всех слотов прежний. Stock Kani `87c87010ed`, `--exact --jobs=1 --no-assert-contracts`, `--cbmc-args --object-bits 12`, unwind 36 (атрибут корней), CaDiCaL. Uninit и validity выключены, `-Z` прежние. Лимиты: 120 с VT, 180 с cold wall, окно слота 205 с, группа 4 GiB с резервом 2 GiB. Засчитывается только слот с `projection_state=COMPLETE`. У всех четырёх `binding.state=UNKNOWN` из-за ребра `call_edge` — `:761` у B/C, `:791` у B′/C′.

Argv слота (пример B′; у остальных меняется только `--harness`):

```text
<tool>/scripts/kani verify-std -Z unstable-options -Z function-contracts -Z mem-predicates -Z float-lib
  -Z c-ffi -Z loop-contracts -Z quantifiers -Z stubbing --no-assert-contracts
  --harness slice::sort::shared::smallsort::verify::fallback_n8::n8_rel7_replace_lenform --exact --jobs=1
  --output-format=regular -Z export-json --export-json <work>/export.json --verbose
  --target-dir <work>/kani-target <std>/library --cbmc-args --object-bits 12
```

`KANI_JOBS=1`. `RUSTFLAGS`: у B и C `--cfg=kani_smallsort_fallback_n8` на checkout `1bf4ab1e43`. У B′ и C′ `--cfg=kani_smallsort_fallback_n8 --cfg=kani_smallsort_insert_tail_lenform` на checkout `7268a1a0ed`.

Опора — run `47534722252`: B — 111 022 шага / 6 253 VCC, VT 26,4 с, CBMC 0,49 GiB. C — 112 957 / 4 657, VT 24,3 с. По линейной оценке разбора rel7 одна итерация havoc стоит ≈1,8 тыс. шагов. 28 итераций из 36 дают ≈50 тыс.

| Слот | Вердикт | `projection_state` | `havoc_unwind` | Symex шаги / VCC | Пик CBMC | VT |
| --- | --- | --- | --- | --- | --- | --- |
| B `N8-REL7-REPLACE` | `VERIFIED/MATCHED` | `COMPLETE` | `PRESENT` (`fill_with.unwind.0`, `SUCCESS`) | 111 022 / 6 253, как в rel7 | ≈0,5 GiB | ≈26 с |
| C `N8-REL7-REPLACE-CORRUPT-LOW-BIT` | `FAILED/MATCHED`, exit 1, единственный отказ `:484` | `COMPLETE` | `PRESENT` | 112 957 / 4 657 | ≈0,55 GiB | ≈24 с |
| B′ `N8-REL7-REPLACE-LENFORM` | `VERIFIED/MATCHED`, region-утверждение `SUCCESS` | `COMPLETE` | `ABSENT` | ≈45–70 тыс., VCC ≈3–4,5 тыс. | ≤0,4 GiB | ≈15–25 с |
| C′ `N8-REL7-REPLACE-LENFORM-CORRUPT-LOW-BIT` | `FAILED/MATCHED`, exit 1, единственный отказ `REV2_N8_REL7_LENFORM_REPLACE_FULL_MULTIPLICITY` `:585–588` | `COMPLETE` | `ABSENT` | ≈45–70 тыс. | ≤0,45 GiB | ≈15–25 с |

Якоря B′: оба заменённых `requires` (`smallsort.rs:686–697`, `:714–719`), активация `fallback_n8.rs:516`, region `:517–520`, порядок `:523`, кратность `:524–527`, четыре frame `:219–226`, начало `:529`. Якоря C′: отказ `:585–588`, оба `requires`, вход `:545–548`, активация `:553`, region `:554–557`, до порчи `:560–563`, frame, единственность слова `:575`, сохранение ключа, порядка и канареек `:578–584`. Якоря B и C прежние (`:664–675`, `:684–689`, `fallback_n8.rs:422–487`). Covers: B и B′ — 4/4, C и C′ — 1/1. CBMC детерминирован, поэтому для B и C ожидаются ровно прежние шаги и VCC. Расхождение означало бы дрейф входов, а не шум.

Как результат разделяет гипотезы:

- **Форма сворачивается.** B′ `VERIFIED`, `havoc_unwind=ABSENT`, шаги заметно ниже 111 тыс. Это вывод только для шага rel7: одна подстановка с `tail = begin + 7`. На целый fallback он без замера не обобщается.
- **Форма не сворачивается.** `havoc_unwind=PRESENT` у B′ и шаги того же порядка, что у B. Тогда `POINTER_OFFSET` после индексации среза тоже не константа, и следующий шаг — разобрать, какая часть выражения остаётся символьной. Запасной вариант без смены контракта прежний — `unwind(9)` на корнях. Это решение координатора.
- **Длина свёрнута, но не та.** Region-утверждение `FAILURE` или frame/канарейка `FAILURE` у B′. Выражение длины ошибочно. Вердикт B′ тогда `FAILED` при ожидании `VERIFIED`.
- **Компиляция lenform не прошла.** Например, `pointer_object`/`pointer_offset` недоступны из core. `LENFORM_COMPILE_PREFLIGHT` с диагностикой в `setup.json#/lenform_compile`, B′ и C′ — `NOT_STARTED`. B и C всё равно дают зачётный повтор.

## Часы

Одна job `ubuntu-24.04`, cap 120 мин. Расписание:

| Этап | Граница |
| --- | --- |
| Setup | до 70:00 |
| Четыре слота: 4 × 205 с + 4 × 10 с | до 84:20 |
| Пост-аттестация | до 86:20 |
| Финализация | до 98:20 |
| Резерв | до 107:20 |
| Остаток | 12:40 |

В rel7 setup закончился на 1 246 с от начала job. Из них compile preflight — 40 с, discovery — 869 с. Второй профиль добавляет ещё ≈910 с, итого setup ≈36 мин из 70. Слоты ≈5–6 мин: ≈40 с компиляции std и ≤30 с VT на слот. Финализация ≈3 мин. **Ожидаемое фактическое время — около 45–55 минут.**

## Локальная проверка

- **Std:**
  - `rustfmt --edition 2024 --config use_small_heuristics=Max,skip_children=true --check` на `smallsort.rs` и `fallback_n8.rs`, тулчейн `nightly-2026-11-19` — без замечаний;
  - `git diff --check` — без замечаний;
  - новых строк длиннее 100 символов нет.
- `check_overlay_layout` и `check_lenform_layout` на реальном Std прошли. `check_bundle` на shallow-клоне `791b83df97` прошёл: refs и HEAD не меняются. Мутации из раздела Control отклоняются.
- `python3 -B -m unittest discover -s ch8-cal1` от root — 187 тестов прошли за ≈75 с.
- **Pins-шаг от `nobody`.** Блоки `run` шагов 0 и 2 workflow повторены под `bash -e` на свежем клоне control, принадлежащем `nobody`. Trigger — синтетический `commit-tree fffd23f32a -p 467af9cb8d` (`cd250a8b38`). Результат:
  - `trigger_admitted=true`, `std=791b83df97…`, `tool=87c87010ed…`, в `trigger.json` parent `467af9cb8d` и `approved_tree=fffd23f32a`;
  - на шкалах `native/1/5/60` группы дали 107 + 80 = 187 = discovery;
  - три Std-теста пропущены: worktree недоступен `nobody`, как и на раннере;
  - шаг занял 261 с, exit 0.
- PyYAML разбирает workflow, `bash -n` проходит для всех `run`-шагов, `py_compile` проходит, `git diff --check` от `467af9cb8d` до tree trigger чистый.
- Cargo, rustc, Kani, CBMC, push, CI и Actions variables не запускались и не менялись.

## Узкие места для ревью

1. **Компиляция lenform не проверена локально.** Впервые в std используются `crate::kani::mem::pointer_object`/`pointer_offset`. Это `pub(crate)` из макроса `kani_core::kani_mem!(core)`, развёрнутого в core, — по разбору исходников `87c87010ed` они доступны. Отказ изолирован, см. выше.
2. **Сворачивание `POINTER_OFFSET`** — гипотеза. Косвенная опора: сравнения указателей одного объекта в A и в цикле шага свернулись, циклы с 7 и 1 итерацией не дали unwind-свойств. Но это не то же выражение.
3. **Сужение опубликованного предиката** `modifies` — единственная текстуальная правка опубликованной строки. Эквивалентность при выключенном cfg доказывается обратным преобразованием в валидаторе, но формально это не append-only.
4. **Совпадение длин вне `requires`.** Новая форма не проверяет выделение. Поэтому совпадение со старой формой доказано только там, где `requires` выполнен. Region-утверждение проверяет это для rel7, не в общем случае.
5. **Ребро `:724 → :761/:791`** по-прежнему без нативного свойства, у всех слотов `binding.state=UNKNOWN`.

## Следующий шаг

Ревью: `1bf4ab1e43..7268a1a0ed` и `e6f49f1045..b36407b1ec`. После GO координатор:

1. ставит `CH8_REV2_FALLBACK_N8_LENFORM_TRIGGER_TREE=fffd23f32a03f6eabdf1f8371c272ee64ab3d882`;
2. создаёт trigger `git commit-tree fffd23f32a03f6eabdf1f8371c272ee64ab3d882 -p 467af9cb8dba0e3be78a8d7d07672a1943c4806b`;
3. пушит его в `uninit-ci/ch8-q-pilot-v1` форка `Tiramisu-Cake/kani`.

Workflow этого tree читает только новую переменную. Bundle содержит все коммиты overlay, отдельный push Std не нужен.

## Разбор 47541859728

Run `47541859728`: trigger `ed500ffc3d`, tree `fffd23f32a` над `467af9cb8d`, Kani `87c87010ed`, профиль прежний. Новый CI не запускался. Артефакт читался через `python3 -I` как данные: `SUMMARY.json`, `setup.json`, четыре `receipt.json` и `projection.json`. `proof_credit=NONE` без изменений. [SUMMARY](/root/ch8-artifacts/run-47541859728/ch8-rev2-fallback-n8-lenform-Linux-X64-47541859728-1/SUMMARY.json)

| Слот | Вердикт · `expectation_matches` | `projection_state` | `havoc_unwind` | Шаги symex / VCC (после упр.) | Первая CNF, перем. / дизъюнкты | Symex, с | VT, с | Пик CBMC, GiB |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| [B](/root/ch8-artifacts/run-47541859728/ch8-rev2-fallback-n8-lenform-Linux-X64-47541859728-1/slots/n8_rel7_replace/receipt.json) | `VERIFIED` · true | `COMPLETE` | `PRESENT` | 111 022 / 6 253 (1 171) | 404 032 / 831 796 | 1,93 | 19,0 | 0,49 |
| [C](/root/ch8-artifacts/run-47541859728/ch8-rev2-fallback-n8-lenform-Linux-X64-47541859728-1/slots/n8_rel7_replace_corrupt_low_bit/receipt.json) | `FAILED` · true, exit 1 | `COMPLETE` | `PRESENT` | 112 957 / 4 657 (972) | 412 144 / 832 640 | 1,88 | 17,0 | 0,55 |
| [B′](/root/ch8-artifacts/run-47541859728/ch8-rev2-fallback-n8-lenform-Linux-X64-47541859728-1/slots/n8_rel7_replace_lenform/receipt.json) | `VERIFIED` · true | `COMPLETE` | `ABSENT` | 75 932 / 4 874 (833) | 230 967 / 286 825 | 1,13 | 13,8 | 0,37 |
| [C′](/root/ch8-artifacts/run-47541859728/ch8-rev2-fallback-n8-lenform-Linux-X64-47541859728-1/slots/n8_rel7_replace_lenform_corrupt_low_bit/receipt.json) | `FAILED` · true, exit 1 | `COMPLETE` | `ABSENT` | 77 705 / 3 278 (634) | 239 242 / 283 264 | 1,12 | 12,4 | 0,38 |

Все якоря четырёх слотов `OBSERVED` с ожидаемым статусом. Covers 4/4 и 1/1. Единственные отказы — на замороженных метках: C на `:484`, C′ на `:585`. Оба профиля прошли compile preflight (по 26 с) и discovery (759 и 700 с). Setup закончился на 1 780 с, измерения — на 1 954 с от начала job. Job заняла ≈35 мин, а не 45–55 по оценке: discovery оказались быстрее, чем в rel7.

B и C дали ровно те же шаги, VCC и CNF, что в run `47534722252`. Входы, cfg и argv воспроизвелись, дрейфа нет. VT B — 19,0 с против 26,4 с в rel7 при той же программе. **Разброс VT между раннерами ≈30 %**, это нужно учитывать во всех оценках VT ниже. Повтор даёт B и C `projection_state=COMPLETE` с полным путём Replace, то есть условие зачёта по правилу ledger выполнено.

### 1. B против B′ и сверка с оценкой

| | B | B′ | Разница |
| --- | ---: | ---: | ---: |
| Шаги symex | 111 022 | 75 932 | −35 090 (−32 %) |
| VCC / после упрощения | 6 253 / 1 171 | 4 874 / 833 | −22 % / −29 % |
| Первая CNF, дизъюнкты | 831 796 | 286 825 | −66 % |
| Symex + SSA + решатель, с | 3,85 | 1,63 | −58 % |
| VT, с | 19,0 | 13,8 | −27 % |
| Пик CBMC, GiB | 0,49 | 0,37 | −25 % |
| Unwind-свойства | 1 (`fill_with.unwind.0`) | 0 | — |

У C/C′ разница почти та же: −35 252 шагов.

**Оценка 45–70 тыс. не подтвердилась: B′ на 8 % выше верхней границы.** VCC 4,9 тыс. тоже выше оценки 3–4,5 тыс. CBMC 0,37 GiB и VT 13,8 с в пределах или ниже оценки. Причина в цене итерации havoc. Я взял ≈1,8 тыс. шагов на итерацию из разбора rel7, а там эта цифра получена из двух разных корней (B и контроль N8). Прямой замер на одном корне: 35 090 / 28 убранных итераций = **≈1,25 тыс. шагов на итерацию** (у C — 1,26 тыс.). Неhavoc-часть B′ — ≈66 тыс. шагов, а не ≈50. Сильнее всего упал размер CNF: havoc давал много дизъюнктов на свежие `u64::any()` с проверками.

VT почти не зависит от symex. На собственно symex, SSA и решатель приходится 1,6 с из 13,8 у B′ и 3,9 из 19,0 у B. Остальные ≈12–15 с — постоянная часть процесса CBMC для Original-корня этого размера. Receipt её не атрибутирует.

### 2. Якорь 8 слов

Подтверждён у обоих lenform-слотов. Это нативное свойство, не рассуждение:

- `n8_rel7_replace_lenform.assertion.2` (`fallback_n8.rs:517`, метка `REV2_N8_REL7_LENFORM_REGION_EIGHT_WORDS`) — `SUCCESS`;
- `n8_rel7_replace_lenform_corrupt_low_bit.assertion.3` (`:554`) — `SUCCESS`.

Утверждение стоит перед вызовом на тех же указателях `begin = v[1..9].as_mut_ptr()`, `tail = begin.add(7)` и говорит: `insert_tail_modifies_len == insert_tail_contract_len == 8`. Значит, havoc новой формы пишет ровно `begin..=tail`. Остальные свидетели:

- длиннее 8 слов область не стала: оба frame-якоря канареек (`:219`, `:225`) и остаток после хвоста (`:224`) — `SUCCESS`;
- короче тоже нет: тот же assert;
- havoc реально выполняется: в B′ есть свойства `kani::internal::write_any_slice::<u64>` и `fill_with` (разыменования, `unreachable`) со статусом `SUCCESS`, но нет unwind-свойства.

Вывод: при `tail = begin + 7` в одной allocation symex свернул `POINTER_OFFSET`-форму в константу 8, а цикл заполнения развернулся ровно 8 раз. Это относится только к шагу rel7.

### 3. Пересчёт для целого fallback N8 и N16 под lenform

Опоры:

| Опора | Источник |
| --- | --- |
| Итерация havoc в Original — ≈1,25 тыс. шагов | B/B′ |
| Память Original — 4,6–5,1 KiB на шаг | B, B′ |
| Память Original длинной программы — 3,9 KiB на шаг | контроль N8 |
| Память DFCC Check — 6,5 KiB на шаг до SSA | Check fallback N8 |
| Память DFCC Check — ≈10 KiB на шаг с SSA | A rel7 |
| Check fallback N8, старая форма — 649 516 шагов, RSS_LIMIT | `47529438507` |
| Контроль N8, старая форма — 492 166 шагов, CBMC 1,83 GiB | `47529438507` |

Длины havoc под lenform при `r = 1…7` — 2…8, всего 35 итераций вместо 7 × 36 = 252. VT по двум точкам B/B′: ≈2,6 с + 0,15 с на тысячу шагов. Это грубая линейная подгонка, и у неё есть разброс раннера 30 %. Для DFCC Check опора одна: A — 64 тыс. шагов и VT 66 с, из них ≈55 с неатрибутированы. Как это время масштабируется, не измерено.

| Корень под lenform | Шаги symex | Пик CBMC | VT | 4 GiB / 120 с |
| --- | ---: | ---: | ---: | --- |
| Лист N8, Check `insert_tail`, `r = 7` (как A) | ≤64 тыс. | ≤0,65 GiB | ≈50–70 с | укладывается; A уже уложился и без lenform |
| Лист N8, Check, `r = 1…6` | меньше `r = 7` | ≤0,6 GiB | ≤66 с | укладывается |
| Контроль N8, Original + 7 Replace | ≈220 тыс. (492 тыс. − 217 × 1,25 тыс.) | ≈0,85–1,1 GiB | ≈30–45 с | укладывается по CBMC. Риск — память драйвера: прежний контроль с 15 утверждениями дал 2,7 GB трасс. Нужен «тощий» контроль в стиле rel7 C |
| Целый fallback N8, DFCC Check + 7 Replace | ≈230–380 тыс. Нижняя граница — если итерация havoc под DFCC дороже 1,25 тыс. | ≈1,5–3,8 GiB | ≈80–200 с, не измерено | **не гарантировано**: память на границе, VT, вероятно, выше 120 с |
| Целый fallback N8, Original-корень с `fallback_post` в корне | ≈220 тыс. | ≈1 GiB | ≈35–45 с | укладывается, но это не `proof_for_contract(small_sort_fallback)` |
| N16, Original + 15 Replace, unwind 36 (нужно ≥17) | ≈0,6–0,9 млн: havoc 135 итераций ≈170 тыс., 15 подстановок с N16-моделью по ≈30–40 тыс., корень ≈90 тыс. | ≈2,3–3,5 GiB | ≈90–135 с | на границе по обоим лимитам |
| N16, DFCC Check целого fallback | ≈1–1,5 млн | >4 GiB | >120 с | не укладывается |
| Лист N16, Check, `r = 1…15` | при `r = 15` порядка 120–160 тыс. | ≈1,2–1,6 GiB | ≈90–150 с | `r ≥ 12` на границе VT |

Цену подстановки без havoc (≈18 тыс. шагов на `tail_pre`, снимок и `tail_post` с восьмиэлементной моделью) и корень ≈48 тыс. я вывел из двух уравнений: B′ (1 подстановка) и контроль N8 (7 подстановок). Для N16 модель вдвое длиннее, отсюда 30–40 тыс. на подстановку. Модели N16 в коде нет.

Итог по 16.12:

- **Lenform снимает главный множитель.** У контроля N8 расчётно уходит ≈55 % шагов, у B — 32 %.
- **N8 Original-композиция становится дешёвой.**
- **Целый fallback N8 как DFCC Check остаётся под вопросом.** Его нужно мерить, не считать.
- **N16 к 16.12 нереалистичен.** Нет модели и 15 листов. Original-композиция на границе 4 GiB и 120 с, DFCC Check вне лимитов.

### 4. Следующий пакет к 16.12 (предложение, пакет не готовился)

Требование ревью — Check `insert_tail` под lenform до любой композиции. Lenform меняет `modifies`, то есть контракт, по которому проверяется тело. Прежний A (`r = 7`, старая форма) для lenform-композиции не годится.

**Минимальный состав — один Ubuntu-job на одном overlay lenform.** Std-коммит поверх `7268a1a0ed` под тем же cfg, только дописывание корней.

1. **Семь листов `N8-LEAF-R{r}-CHECK-LENFORM`, `r = 7, 1, 2, …, 6`.**
   - Атрибуты: `proof_for_contract(insert_tail)`, `unwind(36)`.
   - Корень как A, через фактический цикл: `insertion_sort_shift_left(&mut v[1..2 + r], r, cmp)` даёт одну итерацию с `tail = begin + r`. Вход — `any_where` упорядоченного префикса длины `r`. Утверждения: frame после `r + 1`, начало, covers.
   - Первым идёт `r = 7`: это самый дорогой и решающий лист.
   - Ожидание: `VERIFIED/MATCHED`, все `assigns` `SUCCESS`, ≤0,65 GiB, VT ≤70 с.
   - Попутно будет видно, сворачивает ли lenform и встроенные циклы write set DFCC: у A было 4 таких unwind-свойства.
   - Вместе семь листов покрывают активную область N8-контракта (`begin` зарегистрирован, `1 ≤ r ≤ 7`).
2. **`N8-FALLBACK-CHECK-LENFORM`.** Существующий `n8_fallback_check` (`proof_for_contract(small_sort_fallback)`, `stub_verified(insert_tail)`) под обоими cfg.
   - **Gate в раннере:** слот стартует, только если все 7 листов `VERIFIED` с `projection_state=COMPLETE`. Иначе — `NOT_STARTED` с причиной. Так требование «Check до композиции» соблюдается машинно в одном job.
   - Ожидание `VERIFIED`. Это первый замер: засчитывается только `COMPLETE` в пределах 4 GiB и 120 с.
3. **`N8-FALLBACK-LENFORM-CORRUPT-LOW-BIT`.** Новый тощий контроль в стиле rel7 C: литеральный вход, ≤10 утверждений, Original + 7 Replace, ожидание `FAILED` на одной метке, тот же gate. Прежний `n8_fallback_corrupt_low_bit` с 15 утверждениями не повторять: он упирался в память драйвера.
4. **Необязательный диагностический слот `N8-FALLBACK-ORIGINAL-LENFORM`.**
   - Original-корень, который вызывает фактический `small_sort_fallback` с `stub_verified(insert_tail)` и утверждает `fallback_post` в корне.
   - Ожидание: ≈220 тыс. шагов, ≈1 GiB, ≈40 с.
   - Если слот 2 упрётся в лимиты, этот слот отделит цену DFCC от цены композиции и даст семантический результат N8. Как Replace для `small_sort_fallback` выше по стеку он не годится. Рекомендую включить: стоимость ≈1 мин wall.

Порядок: листы (`r = 7` первым) → gate → слот 4 → слот 2 → слот 3. Слот 4 идёт раньше слота 2, чтобы дешёвый замер не потерялся, если слот 2 сорвёт окно. Окна прежние по 205 с, слотов 10.

Часы при одном профиле и одном discovery: setup ≈20 мин, слоты ≤10 × 215 с ≈ 36 мин по окнам, фактически ≈15–20 мин, всего ≈40–50 мин. Расписание на cap 120 мин:

| Этап | Длительность |
| --- | --- |
| Setup | сократить до 50 мин (в этом run хватило 30 мин на два discovery) |
| Слоты | 35:50 |
| Пост-аттестация | 2 мин |
| Финализация | 12 мин |
| Резерв | 9 мин |
| Остаток | ≈11 мин |

Альтернатива без gate в раннере — два job: сначала листы, затем композиция. Это плюс ≈30 мин setup и ещё один цикл ревью и GO. К 16.12 укладывается, но запас меньше.

**N16 в этот пакет не включать.** Решение по N16 — после замера слотов 2 и 4. Если Original-композиция N8 стоит ≈220 тыс. шагов, N16 Original — порядка 0,6–0,9 млн. Это граница 4 GiB и 120 с при модели, которой ещё нет. DFCC Check fallback N16 под текущими лимитами не реалистичен.

**Вопрос координатору вне пакета.** Перенос lenform-формы из экспериментального cfg в опубликованный контракт `insert_tail` (pr752) потребует повторить опубликованные `proof_for_contract(insert_tail)` и регрессионную матрицу. Пока зачёт идёт только под cfg.
