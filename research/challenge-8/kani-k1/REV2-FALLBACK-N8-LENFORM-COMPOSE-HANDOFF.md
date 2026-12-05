# REV2 fallback N8 под lenform · листы, gate, композиция

**READY_FOR_REVIEW** · `go=NOT_GRANTED` · `proof_credit=NONE` · ledger Item 2. Подготовлен один Ubuntu-пакет из десяти последовательных слотов на одном overlay. Сначала семь листов `N8-LEAF-R{r}-CHECK-LENFORM` проверяют фактический `insert_tail` по lenform-контракту при `r = 7, 1, …, 6`. Затем gate в раннере. Он открывается, только если все семь листов `VERIFIED` с `projection_state=COMPLETE` и проверили тот же контракт, который композиция подставляет. За gate идут Original-композиция `N8-FALLBACK-ORIGINAL-LENFORM`, DFCC Check целого fallback `N8-FALLBACK-CHECK-LENFORM` и тощий контроль `N8-FALLBACK-LENFORM-CORRUPT-LOW-BIT`. Профиль и argv прежние. Следующий этап — независимое ревью Std-коммита и control, затем отдельный GO. [Задание](REV2-FALLBACK-N8-LENFORM-COMPOSE-TASK.md) · [Разбор lenform](REV2-FALLBACK-N8-LENFORM-HANDOFF.md#разбор-47541859728)

## Коммиты и замороженные входы

| Объект | Commit | Tree | Единственный parent |
| --- | --- | --- | --- |
| Std база (голова pr752) | `791b83df97499363218aac418cc6055f3856a812` | `ee5ae2e4d5d2166943cb3b50957faad7e2b4a7b6` | merge: `7c81693d8c…`, `f94155ef29…` |
| Std overlay N8, rel7, lenform (без изменений) | `c66fd4f3cb…`, `1bf4ab1e43…`, `7268a1a0ed…` | `59041df53b…`, `c70116fffe…`, `1664bd88ea…` | цепочка от `791b83df97` |
| **Std overlay compose** | `1c20bfe6b012b554f347e8eaacc6971e3de0def8` | `874d72877eb5a109c0a0163d32af6955cca49c64` | `7268a1a0ed0274fa0607a342c93c874c9fd3c438` |
| **Control** | `574ec7d2df5e610ff60734227b6af36a6d19d629` | `b3cd0d0537c3b8aa0b6eaf3405cbe35c5c285f54` | `b36407b1ecf3575a7ef73d6f2e34e61e2ff79ab3` |
| Будущий trigger | Формируется после GO | `b3cd0d0537c3b8aa0b6eaf3405cbe35c5c285f54` | `467af9cb8dba0e3be78a8d7d07672a1943c4806b` |
| Stock Kani | `87c87010eda7797d7fa14033ca68bcbe17184a63` | `dc193aee93e8b6f2764ae49705337d62e5611540` | — |

Std — worktree `/root/verify-rust-std-rev2-fallback-n8-compose-w11`, ветка `work/rev2-fallback-n8-compose-w11`. Control — worktree `/root/kani-rev2-fallback-n8-compose-control-w11`, ветка `work/rev2-fallback-n8-compose-control-w11`. Прежние worktree lenform, rel7 и N8 не тронуты. [Корни compose](/root/verify-rust-std-rev2-fallback-n8-compose-w11/library/core/src/slice/sort/shared/smallsort/verify/fallback_n8.rs:591) · [Request](/root/kani-rev2-fallback-n8-compose-control-w11/ch8-cal1/fallback_request.py:269) · [Контракт](/root/kani-rev2-fallback-n8-compose-control-w11/ch8-cal1/fallback_request.py:161) · [Gate](/root/kani-rev2-fallback-n8-compose-control-w11/ch8-cal1/fallback_run.py:518)

```bash
git -C /root/verify-rust-std-rev2-fallback-n8-compose-w11 diff 7268a1a0ed 1c20bfe6b0
git -C /root/kani-rev2-fallback-n8-compose-control-w11 diff b36407b1ec 574ec7d2df
git -C /root/kani-rev2-fallback-n8-compose-control-w11 diff 467af9cb8d b3cd0d0537
```

| Вход | SHA-256 |
| --- | --- |
| `ch8-cal1/FALLBACK-REQUEST.json` | `afbbc762cc9f32cd7d4043f266d661c901e975cefa90b10f1743503f9e516f52` |
| `ch8-cal1/fallback-overlay.bundle` | `037d12d532f2ed603ea07eb0527ae1e6af1882a20a453f6cea99fbb03a3c3383` |
| Roster, канонический JSON `roster` | `59f4ab0dca6e16b6f02a7e14a99eeb002a96fb8536af1dd746c2fffbf2473dcb` |
| Bindings: `id`, `check`, `replace`, `anchors`, `call_site` по слотам | `f105fc3cdc0c60686a8e085b4ba1ae621c809a6036545dfcd7333d3fdd4a7f6b` |
| `leaf_gate`, канонический JSON | `8c4296ca6f7904afa0233f05c821284502dfc8c4eef0aa69fd4af037c309cdfc` |
| Identity контракта `insert_tail` под обоими cfg | `ab46b0609867fdcfe224a0ac5ac28c4f6d99ccbb8584604221f32f12ebac174c` |

Канонический JSON — как раньше: `sort_keys`, разделители `,`/`:`. Bundle рекламирует только `1c20bfe6b0` как `HEAD` с предпосылкой `791b83df97` и несёт все четыре коммита overlay. Импорт в shallow checkout базы (depth 2) проверен: refs и HEAD не меняются. Gate trigger прежний: push attempt 1 в `refs/heads/uninit-ci/ch8-q-pilot-v1` форка `Tiramisu-Cake/kani`, единственный parent `467af9cb8d`. Tree берётся из **новой Actions variable `CH8_REV2_FALLBACK_N8_COMPOSE_TRIGGER_TREE`**.

## Std: девять корней под lenform cfg

Один коммит поверх `7268a1a0ed`: +202 строки в конец `verify/fallback_n8.rs`. Другие файлы, тела функций, контракты и cfg-off код не менялись. Строки 1–589 модуля побайтово прежние, поэтому прежние якоря (`assert_frame` `:219–226`, `n8_fallback_check` `:289–307`) и все строки `smallsort.rs` сохраняются. Каждый новый item стоит под `#[cfg(kani_smallsort_insert_tail_lenform)]`. При одном N8-cfg регистраций по-прежнему 3 + 3, при обоих — 10 contract + 7 standard.

- **`lenform_region_lens(begin, r)`** и **`lenform_regions_match(begin)`** — обе длины (`insert_tail_modifies_len`, `insert_tail_contract_len`) на указателях `begin`, `begin + r`. Обобщение `rel7_region_lens` на любой `r`.
- **`n8_leaf_lenform::<const R: usize>()`** — общий лист. Вход — `kani::any_where` над `[u64; 10]` с предикатом `n8_sorted(&v[1], R)`, то есть упорядоченность `begin..tail`, как в `tail_pre`. Затем `arm(&v[1])`, активация, region-утверждение `(R + 1, R + 1)` перед шагом и фактический `insertion_sort_shift_left(&mut v[1..2 + R], R, cmp)`. Цикл делает одну итерацию и вызывает `insert_tail(begin, begin + R)` из `smallsort.rs:791`. После шага — `assert_frame(…, 1 + R, …)`, неизменность начала и четыре cover: возврат, ранний возврат, сдвиг хвоста в начало, равные ключи с разными словами.
- **Семь корней `n8_leaf_r{r}_check_lenform`**, `r = 1…7`: `proof_for_contract(insert_tail)`, `unwind(36)`, тело — ровно `n8_leaf_lenform::<r>();`. Константный generic делает `r` константой уже в MIR, как в A.
- **`n8_fallback_original_lenform`** — `proof` + `stub_verified(insert_tail)` + `unwind(36)`. Произвольный `[u64; 10]`, фактический `small_sort_fallback(&mut v[1..9])`. Перед вызовом утверждается, что обе формы длины дают `r + 1` слов при всех `r = 1…7`. После — пост fallback в корне: порядок `v[1..9]` по ключу, кратность probe, frame и начало. Covers: возврат и четыре класса входа из `cover_fallback_inputs`.
- **`n8_fallback_lenform_corrupt_low_bit`** — тощий контроль в стиле rel7 C. Литерал прежнего N8-контроля `[_, 14, 2, 3, 4, 7, 6, 11, 16, _]`, `probe = 16`, фактический `small_sort_fallback` с `stub_verified(insert_tail)`. Десять утверждений: вход, активация, порядок и кратность до порчи, четыре frame, единственность слова, сохранение ключа, порядка и канареек, итоговая кратность. Отказать обязана только последняя, `REV2_N8_FALLBACK_LENFORM_FULL_MULTIPLICITY` `:787–790`.

`N8-FALLBACK-CHECK-LENFORM` — существующий `n8_fallback_check` без изменений, под обоими cfg.

## Контракт и gate

**Identity контракта.** Новая функция `fallback_request.insert_tail_contract(smallsort.rs, cfg)` читает атрибуты между общим Kani-комментарием и заголовком `insert_tail`. Каждый атрибут — `safety::requires` или `cfg_attr(предикат, crate::kani::requires|modifies|ensures(…))`, иначе отказ. Предикат вычисляется для `{kani} ∪ cfg` (`all`/`any`/`not`). Активные клаузы с текстом и строками хэшируются. Результат — `{target, file, cfg, header_line, clauses, sha256}`. Под обоими cfg на compose активны `requires :686–697`, `modifies :706–712` (lenform), `requires :714–719`, `ensures :720–727`. Под одним N8-cfg вместо lenform активен опубликованный `modifies :698–704`, хэш другой. Эта identity заморожена в request (`insert_tail_contract`) и в каждой строке (`contract`). Валидатор требует её равенства на compose-источнике.

**Gate** ([`fallback_run.leaf_gate`](/root/kani-rev2-fallback-n8-compose-control-w11/ch8-cal1/fallback_run.py:518)) вызывается раннером перед первым слотом за листами и пишет `gate.json`. Он читает опубликованные receipt листов и открывается, только если у каждого из семи:

- `outcome=VERIFIED`, `actual_verdict=VERIFIED`, `expectation_matches`, `projection_complete`, `binding.projection_state=COMPLETE`. Значит, VT ≤ 120 с и ни одного `RSS_LIMIT`/`TIMEOUT`;
- наблюдались активный `ensures` `:720–727` и write set, все `assigns` `SUCCESS`;
- это та строка-лист своего `r`: роль Check, `check_target=insert_tail`, `geometry.rel=[r, r]`, `gate={leaf, r}`;
- **тот же целевой путь.** `target_fn` экспорта — `insert_tail` или полный путь. `contract.contracted_function_name` по v0-разбору (`contracted_path`) — экземпляр `core::slice::sort::shared::smallsort::insert_tail` с первым аргументом `u64`. Именно этот путь composition-строки подставляют в `stub_verified` (`replace`);
- **те же клаузы и тот же cfg-набор.** Identity, которую раннер вычислил на checkout слота (`observed_contract`), равна замороженной и равна `contract` каждой composition-строки. `cfg` и overlay листа равны composition-строкам;
- тот же call site `:791`, что у composition-строк.

Ещё gate проверяет, что строки листов покрывают `r = 1…7` ровно по разу. Иначе — `NOT_STARTED` для всех трёх composition-слотов с причиной `LEAF_GATE_CLOSED: k/7 leaves; <слот>: <причина>; …`. Сам gate проверяется тестами, в том числе на зелёных листах с другим cfg (опубликованный `modifies`), с другим хэшем клаузы, с другим путём (`pivot::insert_tail`), с экземпляром не на `u64`, с другим `r`, при шести из семи листов и при подмене `replace`/`contract`/`call_site`/`cfg` у composition-строки.

## Control

База — control lenform `b36407b1ec`. Дифф: 10 файлов, +2594/−672 (из них ≈+1600 — `FALLBACK-REQUEST.json`).

- **Request** (`fallback_request.py`, `FALLBACK-REQUEST.json`). Схема `smallsort-rev2-fallback-n8-lenform-compose-v1`. Один overlay `1c20bfe6b0`, `overlay_chain` из трёх прежних. Все строки на `LENFORM_CFG` и `call_site :791`. Roster из десяти строк в порядке задания, у каждой `gate` и `contract`. `CONTROL_LABELS` — одно ожидание FAILED. `LEAF_GATE` заморожен. Регистрации — 17. `load` дополнительно требует, чтобы листы шли первыми и совпадали с `LEAF_GATE`.
- **Валидатор compose** (`check_compose_layout`). Проверяются:
  - единственный parent `7268a1a0ed` и дерево;
  - только `M fallback_n8.rs`, модуль — продолжение lenform;
  - ровно 12 новых items, все под cfg, в замороженном порядке;
  - один новый `any_where` (вход листа), без `assume` и `stub`;
  - тело каждого листа — ровно `n8_leaf_lenform::<r>();`;
  - общий лист делает ровно один шаг на `v[1..2 + R]` и не вызывает `insert_tail` напрямую;
  - композиция и контроль вызывают фактический `small_sort_fallback` один раз;
  - у контроля литерал и не больше десяти утверждений;
  - пины `:788`/`:791`, якоря, 17 регистраций, identity контракта и её отличие под одним N8-cfg.

  Цепочка `1c20bfe6b0 → 7268a1a0ed → 1bf4ab1e43 → c66fd4f3cb → 791b83df97` проверяется прежними валидаторами. Якоря прежних overlay больше не сверяются, они относились к их слотам.
- **Setup** (`fallback_run.prepare`). Один профиль `compose`: checkout, compile preflight и cfg-on discovery под обоими cfg (10 Check + 7 Original). Изоляция отказа lenform-профиля удалена: любой отказ setup фатален, как в rel7.
- **Слоты** (`fallback_run.measure`). У receipt новые поля `gate`, `contract` и `observed_contract`. Последнее — identity, вычисленная раннером на checkout слота. Gate — см. выше. Пост-аттестация требует HEAD = compose.
- **Отчёт.** Стадия `gate.json` в артефакте. В `SUMMARY.json` — `leaf_gate` (`state`, `passed`, `required`, `reasons`, `contract_sha256`, либо `NOT_EVALUATED`), по слоту — `gate`, `observed_contract_sha256`, `contract_matches`. В `index.json` — `overlay_chain`, `insert_tail_contract`, `leaf_gate`.
- **Workflow.** Новые имя, `concurrency`, каталог состояния `ch8-rev2-fallback-n8-compose`, артефакт `ch8-rev2-fallback-n8-compose-…`, env `REV2_FALLBACK_N8_COMPOSE_TRIGGER_TREE` из новой переменной. Шаг prepare — 50 мин (было 70), measure — 40 мин (было 20; 10 × 215 с + 120 с = 2 270 с). Остальные шаги и argv прежние.
- **Тесты.** Переведены на десять строк. Check-путь binding — на листе `r = 7`, Replace — на Original-композиции, добавлен Check `small_sort_fallback`. Новые тесты: identity контракта (cfg, правка активной и неактивной клаузы, чужой атрибут, неподдержанный предикат), мутации compose-коммита, разбор v0-символа, gate и интеграция gate в `measure`. Всего 189 тестов.

## Ожидания до прогона

Профиль у всех слотов прежний: stock Kani `87c87010ed`, `--exact --jobs=1 --no-assert-contracts`, `--cbmc-args --object-bits 12`, unwind 36 (атрибут корней), CaDiCaL. Uninit и validity выключены, `-Z` прежние. Лимиты: 120 с VT, 180 с cold wall, окно слота 205 с, группа 4 GiB с резервом 2 GiB. Засчитывается только `projection_state=COMPLETE`, VT ≤ 120 с. `havoc_unwind=ABSENT` читается только у завершённого слота. У всех десяти `binding.state=UNKNOWN` из-за ребра `call_edge :791`, как раньше.

Argv слота (пример листа `r = 7`; у остальных меняется только `--harness`):

```text
<tool>/scripts/kani verify-std -Z unstable-options -Z function-contracts -Z mem-predicates -Z float-lib
  -Z c-ffi -Z loop-contracts -Z quantifiers -Z stubbing --no-assert-contracts
  --harness slice::sort::shared::smallsort::verify::fallback_n8::n8_leaf_r7_check_lenform --exact --jobs=1
  --output-format=regular -Z export-json --export-json <work>/export.json --verbose
  --target-dir <work>/kani-target <std>/library --cbmc-args --object-bits 12
```

`KANI_JOBS=1`, `RUSTFLAGS=--cfg=kani_smallsort_fallback_n8 --cfg=kani_smallsort_insert_tail_lenform` у всех слотов, checkout `1c20bfe6b0`.

Опоры: A (rel7 Check, старая форма) — 64 262 шага / 4 530 VCC, VT 65,8 с, CBMC 0,63 GiB; B′ (Original + 1 Replace, lenform) — 75 932 шага, VT 13,8 с, CBMC 0,37 GiB; итерация havoc ≈1,25 тыс. шагов; разброс VT между раннерами ≈30 %. Оценки ниже — порядки, не измерения.

| # | Слот | Вердикт | Symex шаги | Пик CBMC | VT | Прочее |
| --- | --- | --- | ---: | ---: | ---: | --- |
| 1 | `N8-LEAF-R7-CHECK-LENFORM` | `VERIFIED/MATCHED` | ≤64 тыс. | ≤0,65 GiB | 45–85 с | 4/4 covers, все `assigns` `SUCCESS`, region `SUCCESS` |
| 2–7 | `N8-LEAF-R{1…6}-CHECK-LENFORM` | `VERIFIED/MATCHED` | ≈35–60 тыс., растут с `r` | ≤0,6 GiB | 40–80 с | как у `r = 7`; при `r = 1` внутренний цикл — одна итерация |
| — | gate | `OPEN`, 7/7 | — | — | — | `gate.json`, `contract_sha256=ab46b060…` |
| 8 | `N8-FALLBACK-ORIGINAL-LENFORM` | `VERIFIED/MATCHED` | ≈200–250 тыс. | ≈0,8–1,2 GiB | 30–60 с | `havoc_unwind=ABSENT`, regions `SUCCESS`, 5/5 covers |
| 9 | `N8-FALLBACK-CHECK-LENFORM` | первый замер, ожидание `VERIFIED` | ≈230–380 тыс. | ≈1,5–3,8 GiB | 80–200 с | исход открыт: `RSS_LIMIT`, `TIMEOUT` (cold wall 180 с) или VT > 120 с дадут незачёт |
| 10 | `N8-FALLBACK-LENFORM-CORRUPT-LOW-BIT` | `FAILED/MATCHED`, exit 1, единственный отказ `:787–790` | ≈190–240 тыс. | ≈0,8–1,1 GiB | 30–60 с | 1/1 cover, `havoc_unwind=ABSENT` |

Порядок памяти внутри слота прежний: пик группы ≈2,1 GiB приходится на `kani-compiler` (≈40 с компиляции std), в фазе `cbmc` группа — это CBMC плюс драйвер. У листов трассы есть только у covers и reachability-проверок короткой программы. У композиций трасс больше (≈12 утверждений + 5 covers у Original, 10 + 1 у контроля), но 2,7 GB драйвера прежнего N8-контроля давали 7 × 36 итераций havoc. Под lenform их 35. Ожидаю драйвер ≤0,3 GB, но это не измерено.

Порядок шагов. Листы — по возрастанию цены после `r = 7`, который самый дорогой и решающий. Original идёт перед Check, чтобы дешёвый семантический замер не потерялся, если Check сорвёт окно. Контроль — последним: он не нужен для gate и при `RSS_LIMIT` Check с подтверждённой уборкой всё равно стартует.

**Что означает каждый исход для 16.12:**

- **Все 10 по ожиданию, Check `VERIFIED` ≤ 120 с.** N8 закрыт под cfg lenform. Семь листов дают Check `insert_tail` на всех вызовах цикла, `proof_for_contract(small_sort_fallback)` с подстановкой проверенного контракта укладывается в 4 GiB и 120 с. Контроль подтверждает, что композиция ловит порчу. Цель к 16.12 достигнута для N8. Следующий вопрос координатору — перенос lenform в опубликованный контракт: потребует повторить опубликованные `proof_for_contract(insert_tail)` и регрессионную матрицу.
- **Листы, gate, Original и контроль по ожиданию, Check — `RSS_LIMIT`/`TIMEOUT`/VT > 120 с.** Семантический результат N8 есть как Original-корень: пост fallback утверждён в корне поверх семи проверенных листов, контроль matched. Это не `proof_for_contract(small_sort_fallback)` и как Replace выше по стеку не годится. Receipt Check покажет стадию и пик. Решение координатора — засчитывать ли N8 к 16.12 в Original-форме или искать, что раздувает DFCC Check (стадия, шаги, память на шаг относительно Original).
- **Лист `FAILED`** (`assigns`, `ensures` или frame). Lenform-контракт или лист ошибочен при этом `r`. Gate закрыт, композиции `NOT_STARTED`. Нужен разбор отказа до любого повтора.
- **Лист `RSS_LIMIT`/`TIMEOUT`/VT > 120 с.** Для `r = 7` это неожиданно, A укладывался. Значит, lenform-форма дорожает именно под DFCC Check, например через write set из `pointer_object`/`pointer_offset`. Gate закрыт. Это решение по форме контракта, не по argv.
- **Лист `VERIFIED`, но `projection_state=UNKNOWN`.** Ошибка привязки (якорь общего листа, имя const-generic функции, формат экспорта). Вердикт есть, gate закрыт. Исправление — в control, Std не меняется, нужен повтор.
- **Original не `VERIFIED` или контроль не `FAILED/MATCHED`.** Композиция ненадёжна, N8 к 16.12 не засчитывается в любой форме, нужен разбор.
- **Компиляция не прошла** (setup фатален, все слоты `NOT_STARTED`). Новые формы — функция с `const R: usize` и `kani::any_where` в ней. Lenform-часть уже компилировалась в `47541859728`.

## Часы

Одна job `ubuntu-24.04`, cap 120 мин.

| Этап | Граница |
| --- | --- |
| Setup (pins + self-test, checkout, deps, build, preflight, discovery) | до 50:00 |
| Десять слотов: 10 × 205 с + 10 × 10 с | до 85:50 |
| Пост-аттестация | до 87:50 |
| Финализация (finish ≤ 5 мин + upload ≤ 7 мин) | до 99:50 |
| Резерв | до 108:50 |
| Остаток | 11:10 |

В `47541859728` setup закончился на 1 780 с при двух профилях: preflight 26 с и discovery 759/700 с на профиль. Один профиль даёт ≈1 050 с, то есть setup ≈18–22 мин из 50. Слоты: листы ≈7 × 110 с, Original и контроль ≈2 × 100 с, Check до 205 с — итого ≈19–20 мин. Финализация ≈3 мин. **Ожидаемое фактическое время — около 42–48 минут.** При закрытом gate job короче на ≈6–7 мин.

## Локальная проверка

- **Std:**
  - `rustfmt --edition 2024 --config use_small_heuristics=Max,skip_children=true --check` на `fallback_n8.rs`, тулчейн `nightly-2026-11-19` — без замечаний;
  - `git diff --check 7268a1a0ed 1c20bfe6b0` — без замечаний;
  - новых строк длиннее 100 символов нет.
- `check_overlay_layout`, `check_lenform_layout` и `check_compose_layout` на реальном Std прошли, `check_bundle` на shallow-клоне `791b83df97` (depth 2) прошёл: refs и HEAD не меняются. Мутации compose-коммита отклоняются: другой `r` в корне листа, лист без cfg, прямой вызов `insert_tail` вместо шага, другой срез, лишний `any_where`, одиннадцатое утверждение в контроле, другой unwind листа, сдвинутый якорь, правка опубликованной строки модуля, правка `smallsort.rs`, чужой tree, lenform-коммит вместо compose.
- `python3 -B -m unittest discover -s ch8-cal1` от root — 189 тестов прошли за ≈100 с.
- **Pins-шаг от `nobody`.** Блоки `run` шагов 0 и 2 закоммиченного workflow повторены под `bash -e` на свежем клоне control, принадлежащем `nobody`. Trigger — синтетический `commit-tree b3cd0d0537 -p 467af9cb8d` (`009a8d7ff5`). Результат:
  - `trigger_admitted=true`, `std=791b83df97…`, `tool=87c87010ed…`, в `trigger.json` parent `467af9cb8d` и `approved_tree=b3cd0d0537`;
  - на шкалах `native/1/5/60` группы дали 107 + 82 = 189 = discovery;
  - четыре Std-теста пропущены: worktree недоступен `nobody`, как и на раннере;
  - шаг занял 373 с (лимит шага 12 мин), exit 0.
- PyYAML разбирает workflow, `bash -n` проходит для всех `run`-шагов, `py_compile` проходит, `git diff --check 467af9cb8d b3cd0d0537` чистый.
- Cargo, rustc, Kani, CBMC, push, CI и Actions variables не запускались и не менялись.

## Узкие места для ревью

1. **Компиляция не проверена локально.** Новое — `fn n8_leaf_lenform<const R: usize>()` с `kani::any_where` и `&mut v[1..2 + R]`, вызываемая из семи `proof_for_contract`-корней. Kani оборачивает каждый вызов цели, достижимый из корня. Лишний уровень вызова не отличается от A, где цель вызывалась из `insertion_sort_shift_left`.
2. **Привязка общего листа.** Якоря листов стоят в `n8_leaf_lenform` и ищутся по подстроке имени функции. Для const generic экспорт, вероятно, пишет `n8_leaf_lenform::<7>`, точный формат не наблюдался. Подстрока совпадёт в любом случае. Но `r` листа gate берёт из строки roster, `gate` и `geometry` receipt, а не из имени свойства. Связь `r` с корнем держит валидатор (тело корня — ровно `n8_leaf_lenform::<r>();`) и region-утверждение `(r + 1, r + 1)` в самом прогоне.
3. **Identity контракта — текстовая.** Раннер вычисляет активные клаузы из источника и cfg, а не из экспорта Kani. Нативно у листа привязаны `ensures :720–727` и все `assigns`, у композиции — оба заменённых `requires`. У `modifies :706–712` собственного свойства нет ни в Check, ни в Replace. Его действие видно косвенно: `assigns SUCCESS` у листов, `havoc_unwind=ABSENT` и region-утверждения у композиций.
4. **Разбор v0-символа** `contracted_function_name` написан вручную и проверен на одном реальном символе из A (`…9smallsort11insert_tailyFG0_…`) и синтетических мутациях. Если Kani поменяет форму имени, gate закроется — отказ в сторону осторожности.
5. **Check целого fallback — первый замер** с открытым исходом. Unwind-якорь прежнего N8 (`:758`) не заморожен: цикл на константных смещениях свойства не даёт (разбор rel7, раздел 2).
6. **Пост fallback в Original-корне** утверждён явными `n8_sorted`/`n8_count`/frame — теми же функциями, что в `fallback_post`, но не вызовом самой модели.
7. **Gate читает receipt той же job.** Его вход — опубликованные раннером receipt, а не отдельная аттестация. Подделка receipt требует подмены control, которая отсекается tree trigger.

## Следующий шаг

Ревью: `7268a1a0ed..1c20bfe6b0` и `b36407b1ec..574ec7d2df`. После GO координатор:

1. ставит `CH8_REV2_FALLBACK_N8_COMPOSE_TRIGGER_TREE=b3cd0d0537c3b8aa0b6eaf3405cbe35c5c285f54`;
2. создаёт trigger `git commit-tree b3cd0d0537c3b8aa0b6eaf3405cbe35c5c285f54 -p 467af9cb8dba0e3be78a8d7d07672a1943c4806b`;
3. пушит его в `uninit-ci/ch8-q-pilot-v1` форка `Tiramisu-Cake/kani`.

Workflow этого tree читает только новую переменную. Bundle содержит все коммиты overlay, отдельный push Std не нужен.

## Разбор 47549465227

Run `47549465227`: trigger `78b23d684d`, tree `b3cd0d0537` над `467af9cb8d`, Kani `87c87010ed`, профиль прежний. Новый CI не запускался. Артефакт читался через `python3 -I` как данные: `SUMMARY.json`, `gate.json`, десять `receipt.json` и `projection.json`. Raw-логов CBMC в артефакте нет. Исходники драйвера читались из git-объектов пина `87c87010ed`: `kani-driver/src/call_cbmc.rs`, `cbmc_output_parser.rs`, `call_single_file.rs`, `args/mod.rs`, `kani-compiler/…/assert.rs`, `statement.rs`, `hooks.rs`. `proof_credit=NONE` без изменений. [SUMMARY](/root/ch8-artifacts/run-47549465227/ch8-rev2-fallback-n8-compose-Linux-X64-47549465227-1/SUMMARY.json)

### Листы и gate

Все семь листов `VERIFIED`, `expectation_matches=true`, `projection_state=COMPLETE`. У каждого все 10 `assigns` `SUCCESS`, 4/4 covers, `havoc_unwind=ABSENT`. Unwind-свойства — только четыре встроенных цикла write set DFCC, как у A. Gate `OPEN`, 7/7, `contract_sha256=ab46b060…`.

| Лист | Шаги symex | VCC (после упр.) | VT, с | Пик CBMC, GiB | Wall, с |
| --- | ---: | ---: | ---: | ---: | ---: |
| `r = 7` | 65 131 | 4 573 (754) | 28,3 | 0,64 | 66,0 |
| `r = 1` | 29 311 | 1 648 (265) | 12,8 | 0,24 | 50,4 |
| `r = 2` | 34 281 | 1 978 (324) | 11,6 | 0,33 | 48,9 |
| `r = 3` | 39 895 | 2 375 (390) | 25,4 | 0,39 | 62,7 |
| `r = 4` | 45 787 | 2 833 (466) | 20,9 | 0,47 | 57,9 |
| `r = 5` | 51 957 | 3 352 (552) | 23,3 | 0,55 | 60,0 |
| `r = 6` | 58 405 | 3 932 (648) | 19,6 | 0,57 | 56,4 |

Шаги линейны по `r`: ≈23,4 тыс. + 5,97 тыс. · `r`. Лист `r = 7` под lenform почти совпал по шагам с A на старой форме (65 131 против 64 262). Но VT втрое ниже (28,3 против 65,8 с). Пик группы у листов ≈2,12 GiB — фаза `kani-compiler`.

### 1. Original и контроль: память забирает драйвер `kani` после выхода CBMC

| | `N8-FALLBACK-ORIGINAL-LENFORM` | `N8-FALLBACK-LENFORM-CORRUPT-LOW-BIT` |
| --- | ---: | ---: |
| Шаги symex / VCC (после упр.) | 237 843 / 14 209 (2 500) | 226 223 / 10 638 (1 999) |
| Symex, с | 7,17 | 6,40 |
| Первая CNF, перем. / дизъюнкты | 748 934 / 1 012 818 | 709 201 / 917 883 |
| SAT-решений (инкрементальных) | 18 | 12 |
| Пик CBMC | 1 059 720 KiB (1,01 GiB) | 958 776 KiB (0,91 GiB) |
| Жизнь CBMC (по смене PID) | 1617,7 → 1666,9, 49,2 с | 1756,9 → 1797,7, 40,8 с |
| Драйвер, пока CBMC ещё жив | 1 488 664 KiB при 1665,73 | 1 272 916 KiB при 1796,56 |
| Группа на остановке (TERM) | 4 446 176 KiB при 1668,73 | 4 239 776 KiB при 1799,56 |
| Census на пике группы | один процесс `kani`, 4 446 176 KiB, CBMC уже нет | один процесс `kani`, 4 239 776 KiB, CBMC уже нет |

Census на пике группы полный (`attribution_complete=true`), строк не опущено. В нём ровно один процесс `kani`. CBMC к этому моменту завершился сам: его PID исчез за 1,8 с до остановки у обоих слотов. Значит, CBMC прошёл symex, SSA и все решения и выдал результат. Отказ — в драйвере, при разборе выдачи. Остановка `RSS_LIMIT`, reap подтверждён. Нативного вердикта, `RESULTS` и export нет, поэтому `projection_state=UNKNOWN`.

Стадия CBMC. Symex, SSA и решения занимают у Original ≈9 с из 49 (symex 7,2 с, SSA 0,6 с, решения доли секунды). Остальные ≈40 с — загрузка GOTO и построение и выдача трасс. Атрибутировать эти секунды по receipt нельзя: в stdout драйвера после последнего `Running propositional reduction` ничего нет. Драйвер вырос уже на 1,42 GiB, пока CBMC ещё писал. После выхода CBMC он за 1,8 с дошёл до 4,24 GiB и был остановлен.

Сколько свойств и трасс. Точное число неизвестно: вывод `RESULTS` не случился. Есть две опоры:

- **Нижняя граница — число SAT-решений.** Инкрементальный CBMC перерешивает после каждой найденной модели, нарушающей ещё не закрытые свойства. Последнее решение — UNSAT. Отсюда ≥17 моделей с трассами у Original и ≥11 у контроля. Одна модель может закрыть сразу несколько свойств.
- **Порядок — инвентарь B′** с той же корневой структурой (`47541859728`, 589 свойств). Трассу несёт каждое достижимое свойство с reachability-проверкой и каждый cover. Это 14 `assertion`, 67 `panic` (ещё 4 `UNREACHABLE`) и 4 cover. Итого ≈85–90 трасс. У Original ожидаю тот же порядок, ≈90–100.

### 2. Почему раздувается драйвер, и что с этим делать

**Механизм по исходникам `87c87010ed`.**

- `call_cbmc.rs::run_cbmc` всегда добавляет `--json-ui` при любом формате вывода, кроме `old`. `--trace`/`--compact-trace` ставятся только при concrete playback.
- CBMC с `--json-ui` пишет в конце один JSON-элемент `result`. Это массив всех свойств, у каждого FAILURE — поле `trace`.
- `cbmc_output_parser.rs`: `Parser::read_output` построчно копит этот элемент целиком в `input_so_far: String`. На закрывающей строке `parse_item` вызывает `serde_json::from_str` — сначала без разделителя, при неудаче повторно на всей строке. Результат — `Vec<Property>` с `trace: Option<Vec<TraceItem>>`. Каждый шаг трассы — свои `String` для `stepType`, `lhs`, `sourceLocation` и `value`; у массивов — `elements` с `binary` на каждое слово.

Пиковая память драйвера ≈ весь JSON результата как строка плюс его десериализованная копия. Потоковой обработки нет, это прямо сказано в комментарии к `Parser`.

**Откуда столько трасс.** Драйвер по умолчанию передаёт компилятору `--assertion-reach-checks`: `call_single_file.rs`, если не задан `--no-assertion-reach-checks`. Тогда `codegen_reachability_check` (`assert.rs`) ставит неблокирующий `assert(false)` класса `ReachabilityCheck` перед каждым:

- MIR `Assert`-терминатором: bounds, overflow, деление (`statement.rs`, класс `panic`);
- `kani::assert` и Rust `assert!` (хуки `Assert`, `PanicAssert`);
- `kani::check` (хук `Check`);
- `kani::cover` (хук `Cover`).

Каждая достижимая такая проверка — FAILURE в CBMC, то есть трасса в JSON. Трасса идёт до первого нарушенного экземпляра свойства. Поэтому свойства, впервые достижимые до или внутри первой подстановки, дают короткие трассы. Длинные, на всю программу в ≈238 тыс. шагов, дают только свойства, которые достижимы лишь после возврата `small_sort_fallback`. В Original это:

- 9 утверждений корня с проверками `assert_frame`;
- 5 covers, у каждого и cover, и reach;
- MIR-проверки в коде после вызова: индексы и срезы `v[1..]`, `pre[1..]`, циклы `assert_frame`, `cover_fallback_inputs` и `distinct_words_equal_keys` с индексацией и `i - 1`.

**Поправка к моим ожиданиям.** Я оценивал драйвер в ≤0,3 GB, опираясь на «в фазе `cbmc` драйвер добавляет 30–60 MB» из rel7. Это наблюдение снималось, пока CBMC работал. Разбор результата идёт после выхода CBMC, и у завершённых слотов его пик не наблюдался: пик группы у них — компиляция, 2,1 GiB. Оценка была неверной. По двум точкам — B′ (76 тыс. шагов, прошёл) и Original (238 тыс., >4,2 GiB) — память драйвера растёт быстрее длины программы.

**Способы без смены argv** — только Std-корни и roster control:

- **Covers входного класса — до вызова.** `cover_fallback_inputs(&pre)` зависит только от входа. Перенесённые выше `small_sort_fallback`, они дают короткие трассы: 4 cover + 4 reach.
- **Всё после вызова — одним `kani::assert` и одним cover.** Порядок, кратность, frame и неизменность начала собираются в один `bool` без MIR-проверок: чтение через `*base.add(i)` с константными `i`, без срезов, индексов и циклов. `n8_sorted`/`n8_count` почти такие: в них одна MIR-проверка, переполнение `c += 1` в `n8_count`. Их свойства общие с `tail_pre`/`tail_snapshot`/`tail_post` и впервые достигаются в первой подстановке, поэтому трассы у них короткие. `assert_frame` и `cover_fallback_inputs` после вызова не использовать. Pointer-проверки Kani (`pointer_dereference`, `pointer`) reachability-проверок не имеют.
- **Ожидаемый эффект** (гипотеза, не замер). Длинных трасс у Original ≈3 вместо ≈30–40: один assert, его reach и один cover с reach. У контроля — то же плюс сама порча: сканирование и `^ 1` после вызова, итоговый assert. Порча утверждается одним `assert` перед итоговым. Ожидаю драйвер на порядок ниже, ≤0,5 GB. Контрольная точка прогона — `memory_telemetry` после выхода CBMC.
- **Цена.** Якорей у корня меньше: вместо 4 frame + порядок + кратность — один комбинированный. Granularity по меткам теряется, отказ комбинированного assert не скажет, какое условие нарушено. Ячейка `UNREACHABLE` у комбинированного assert сохраняется, как и covers.

**Способы через argv** — решение координатора, это смена профиля:

- **`--no-assertion-reach-checks`** (флаг `kani`, передаёт компилятору отказ от `--assertion-reach-checks`). Убирает все reachability-проверки: трассы остаются только у covers и настоящих нарушений. Вердикты утверждений не меняются, но **ни одно свойство больше не получит `UNREACHABLE`**. Недостижимое утверждение будет выглядеть `SUCCESS`, и вакуумность ловят только covers. Для приёмки это значит: якоря `SUCCESS` теряют силу «достижимо и выполнено», нужны covers на каждой значимой точке. Меняется и GOTO (кодген std под слот). Листы и композиции надо гонять в одном профиле, иначе они в разных профилях.
- **`--cbmc-args --compact-trace`.** Комментарий в `call_cbmc.rs` указывает, что с `--json-ui` это действует только в CBMC с diffblue/cbmc PR 9135. Учитывает ли это пиновый CBMC 6.11.0, не проверено, исходника CBMC локально нет. Трассы сжимает, но не убирает.
- **`--output-format old`** обходит разбор JSON, но `VerificationResult` тогда — `mock_success`/`mock_failure` по коду выхода, без свойств и export. Для приёмки непригодно.

### 3. Check fallback

| | `N8-FALLBACK-CHECK-LENFORM` | Check N8 на старой форме (`47529438507`) |
| --- | ---: | ---: |
| Шаги symex / VCC (после упр.) | 289 360 / 14 314 (2 459) | 649 516 / 28 125 (6 148) |
| Symex, с | 9,80 | 46,1 |
| Последний маркер | `Generated … VCC(s)`; нет `Passing problem to propositional reduction` и `converting SSA` | после VCC, до `converting SSA` |
| CBMC на остановке | 4 288 256 KiB, драйвер 8 264 KiB | 4,02 GiB |
| Время в CBMC до остановки | 17,1 с (1708,9 → 1726,0) | — |

- **Где упёрлось.** Отказ по памяти самого CBMC. Драйвер ничтожен, трасс ещё не было. Стадия — после генерации VCC и до передачи формулы на пропозициональную редукцию, ровно как у старой формы.
- **Насколько выше лимита.** Измерима только нижняя граница: CBMC на 93 952 KiB выше номинала группы 4 194 304 KiB. PSS CBMC за 0,3 с до остановки — 4,13 GiB, память росла ≈0,5 GiB/с. Истинный пик неизвестен.
- **Сравнение.** Lenform снял 55 % шагов и 49 % VCC, но не стену памяти Check. Память на шаг на остановке ≥14,8 KiB/шаг. У Original на всём прогоне — 4,5 KiB/шаг (1,01 GiB / 237 843), у листа `r = 7` — 10,4 KiB/шаг. Множитель — DFCC Check `small_sort_fallback` с семью подстановками на стадии после symex, а не длина havoc. Что именно растёт между VCC и редукцией, по receipt не видно. Нужен лог CBMC с таймингами этой стадии или `--show-vcc` малого варианта.
- **Для 16.12.** Check целого fallback в пределах 4 GiB по текущим данным нереалистичен. Его стоит вынести из пакета 16.12.

### 4. Минимальный следующий шаг к 16.12

**Рекомендация — один Ubuntu-job без смены argv**:

- **Std:** новый коммит поверх `1c20bfe6b0`, только дописывание двух корней под lenform cfg.
  - `n8_fallback_original_lenform_lean`: вход и активация как сейчас, region-утверждение и 4 cover входа **до** вызова. После вызова — один `kani::assert` комбинированного поста (порядок, кратность, канарейки `v[0]`/`v[9]`, неизменность probe и начала) и один cover возврата. Весь пост читает через указатели, без срезов, индексов и циклов.
  - `n8_fallback_lean_corrupt_low_bit`: литерал и probe прежние. Предпосылка — до вызова. После вызова: один assert «до порчи» (комбинированный), поиск слова через указатели без цикла (8 константных сравнений), порча, один assert сохранения ключа, порядка и канареек, итоговый assert кратности. Отказать обязан только итоговый.
- **Control:** roster из 7 повторённых листов (gate в той же job, контракт и identity прежние, ≈7 мин wall), затем два lean-слота. Check не включать. Якоря lean-корней — по комбинированным меткам. Setup и расписание прежние, job ≈30–35 мин.
- **Ожидание.**

  | Слот | Вердикт | Шаги | Пик CBMC | Драйвер | VT |
  | --- | --- | --- | --- | --- | --- |
  | Original-lean | `VERIFIED` | ≈235–240 тыс. | ≈1 GiB | ≤0,5 GB (гипотеза) | ≤60 с |
  | Контроль | `FAILED/MATCHED` на итоговой метке | ≈225 тыс. | ≈1 GiB | ≤0,5 GB (гипотеза) | ≤60 с |

  Если драйвер снова выше 4 GiB, гипотеза о длинных трассах неверна. Тогда остаётся только `--no-assertion-reach-checks` с covers на значимых точках — решение координатора по профилю.
- **Что это даст к 16.12.** Нативный `VERIFIED` для N8 в Original-форме: пост fallback утверждён в корне поверх семи проверенных в той же job листов. Это не `proof_for_contract(small_sort_fallback)` и как Replace выше по стеку не годится.

**Альтернатива** — тот же текущий пакет без Check, но с `--no-assertion-reach-checks` для всех слотов. Std не меняется, правка только в argv control и в приёмке якорей (статус `SUCCESS` без различения `UNREACHABLE`). Дешевле по коду, но меняет профиль и ослабляет приёмку. Рекомендую сначала lean-корни.

Пакет не готовился.
