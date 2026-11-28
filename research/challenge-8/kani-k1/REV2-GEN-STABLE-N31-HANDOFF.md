# REV2 · пилот нечётного слияния general Wide на N31

**READY_FOR_REVIEW · Item 2 · `go=NOT_GRANTED` · `proof_credit=NONE`.**

Подготовлена одна Ubuntu job из трёх последовательных singleton на штатном pipe (`STOCK_PIPE`). Это три exact stock Check для Wide в геометрии `15+16`: фактический `merge_down`, фактический `merge_up` и локальная транскрипция нечётного центра `smallsort.rs:1027–1036`. Relay выключен на всех стадиях. Stable `u64` и оба сквозных контроля N31 сюда не входят, они идут следующим пакетом по результатам. Исполнитель стадии — Claude Code, pane 11. Нативная компиляция и результаты ждут независимого ревью и отдельного GO координатора. [Задание](REV2-GEN-STABLE-N31-TASK.md) · [Допуск N32 и план N31](REV2-GEN-STABLE-N32-ADMISSION.md#план-n31) · [Форма Check N32](REV2-GEN-STABLE-N32-PILOT-HANDOFF.md#четыре-exact-check-merge)

## Пины пакета

| Роль | Commit | Tree | Единственный parent |
| --- | --- | --- | --- |
| [Std N31 pilot](/root/verify-rust-std-rev2-gen-stable-n31-pilot-w11) | `0b3f4a90430743e52bde13c977ecfd0ee24a266b` | `14ec6b19fb632b4d7558ca821f3ae08ab6a9f943` | `87cc0db517d545dc4ee101b01bdb1ee13a7381a8` (closure FIX1) |
| [Control N31 pilot](/root/kani-rev2-gen-stable-n31-pilot-control-w11) | `df868551b9aeb076666c89ebdfb81b748d30305a` | `9b64e7b30a5dc0460d8fef4a6976785e9ff3cb37` | `b0dee57b9659994c1f95886038c9df5a9b233895` (closure FIX1) |
| [Review-trigger, detached](/root/kani-rev2-gen-stable-n31-pilot-trigger-w11/control) | `932b5dde3710b0426eb1f0bd7a854750f95ba8ed` | `9b64e7b30a5dc0460d8fef4a6976785e9ff3cb37` | `467af9cb8dba0e3be78a8d7d07672a1943c4806b` |

| Вход | SHA-256 |
| --- | --- |
| [CI-REQUEST.json](/root/kani-rev2-gen-stable-n31-pilot-control-w11/ch8-cal1/CI-REQUEST.json) | `2e485b59561fa41b433494d60ac3697866d3ebf2ff6b0b1bda81ab1bc35848ca` |
| Exact roster из трёх строк, канонический JSON | `f11967252f7a0569319a71a0ca6c17f8d67fd96e0c79825c7b6db187fa702483` |
| Source bindings, канонический JSON | `89a272372e6b3918bc2f5ce86f060815bf0f724e070378ba8aa3cc4014b830da` |
| [Std bundle](/root/kani-rev2-gen-stable-n31-pilot-control-w11/ch8-cal1/std-overlay.bundle), 103 174 байта | `bb63afa1f594379d12969689274e4674531edaeb2ccfbba3a938890c6c03979f` |
| `ch8-cal1/cbmc_relay.py`, байты не менялись | `c8b4c070dbd12a8acafa4b23df0b74833b600333f539b66fc9d27eccee3613b7` |

Tree variable — `CH8_REV2_GEN_STABLE_N31_PILOT_TRIGGER_TREE=9b64e7b30a5dc0460d8fef4a6976785e9ff3cb37`. Control — fast-forward поверх closure FIX1 `b0dee57b96`. Сохранены fork `Tiramisu-Cake/kani`, push и ref `refs/heads/uninit-ci/ch8-q-pilot-v1`, attempt 1 и payload guards. Bundle объявляет один `HEAD` `0b3f4a9043` и связывает 40 последовательных overlay-коммитов поверх CI-base `dab03cf510df5c35141cde49f1368b1242f5035e`. Closure FIX1 `87cc0db517` — предпоследнее звено. Upload-gate сверяет индекс `smallsort-rev2-gen-stable-n31-pilot-artifact-v1` с четырьмя хэшами, хэшем relay и инвентарём. Worktree прошлых пакетов не изменялись.

## Std: модуль `n31_pilot`

Модуль дописан в конец `rev2_gen_stable_n16_pilot.rs` под `#[cfg(kani_smallsort_rev2_gen_stable_n31_pilot)]` на `:2833` и закрывает файл. Check-cfg добавлен на `core/Cargo.toml:84`. Дельта Std от `87cc0db517` — только эти два места (+316 строк). Файл closure FIX1 (blob `f1490446…`) — побайтный префикс нового. `n32_pilot`, `n32_closure` и все прежние корни не изменены. Runtime, контракты и blob `smallsort.rs` `0b77c3dbb3b767ba35281a2a686aa477ff1344c5` не изменены. Blob модуля `5fb0d46abdc448ad5e22d075cd444743062768ad`, `core/Cargo.toml` `f19cf0f60c6903c8f4c7a5127dfadaf7823dddca`. [Модуль](/root/verify-rust-std-rev2-gen-stable-n31-pilot-w11/library/core/src/slice/sort/shared/smallsort/verify/rev2_gen_stable_n16_pilot.rs:2833)

**Видимость.** Модуль импортирует только `use super::*` (`:2835`), как скомпилированный `n32_pilot`. Из родителя приходят приватный `Wide` с приватными полями (`:17–21`), `any_wide`, `same_wide`, `wide_less` (`:34–45`), приватные импорты `merge_up`, `merge_down` (`:3–6`), `MaybeUninit`, `ptr`, `ub_checks` и `kani` (`:8–13`). Трейты не нужны. Новые имена `wide_v33`, `wide_scratch48`, `wide_scratch48_frame` объявлены внутри модуля. В родителе на верхнем уровне таких имён нет, а одноимённые помощники `n32_pilot` приватны в своём модуле. Имена обёрток и корней уникальны в файле. После rustfmt рендер не изменился.

Все selectors и Check targets начинаются с `slice::sort::shared::smallsort::verify::rev2_gen_stable_n16_pilot::n31_pilot::`. Roster заморожен в порядке задания, все три строки — `ProofForContract` на `STOCK_PIPE`, ожидание `VERIFIED/MATCHED`, exit 0.

| Слот / selector | Check target, `cfg_attr` | Scoped `modifies` | Copy site | Latest start |
| --- | --- | --- | --- | --- |
| `GEN-N31-WIDE-MERGE-DOWN` / `gen_n31_wide_merge_down` | `actual_merge_down_wide_n31`, `:2875:5` | `s.wrapping_add(30 - k)` | actual `smallsort.rs:918:9` | 71:00 |
| `GEN-N31-WIDE-MERGE-UP` / `gen_n31_wide_merge_up` | `actual_merge_up_wide_n31`, `:2964:5` | `s.wrapping_add(k)` | actual `smallsort.rs:885:9` | 74:25 |
| `GEN-N31-WIDE-ODD-CENTER` / `gen_n31_wide_odd_center` | `transcribed_odd_center_wide_n31`, `:3053:5` | `s.wrapping_add(15)` | локальная `:3091:13`, `transcribes: smallsort.rs:1034:13` | 77:50 |

Общая геометрия. `S = v[1..32].as_mut_ptr()` в живой V33 из произвольных полных Wide (`wide_v33`, проходы `0..17` и `17..33`). `D` — база отдельной живой D48, все 48 записей произвольны и инициализированы (`wide_scratch48`, проходы `0..31` и `31..48`). Половины `D[0..15]` и `D[15..31]`. Контракт каждой обёртки требует `can_dereference(slice_from_raw_parts(d, 31))`, `can_write(slice_from_raw_parts_mut(s, 31))` и `!same_allocation(d, s)`. `D[31..48]` нужен только для frame, actual merge его не читает. Frame V33 проверяется двумя проходами без целевой позиции, включая `v[0]` и `v[32]`. Frame D48 — проходами `0..31` и `31..48`. Самый длинный цикл модуля — 31 итерация при unwind 36. Сравнений массивов и срезов нет, `memcmp` не вводится.

### Up и Down

Форма Check N32 сохранена, отличаются только константы `m=15`, `n=31` и V33.

| Направление | Домен | Кандидаты → цель | Выбор | Следующий курсор |
| --- | --- | --- | --- | --- |
| Up, actual `:885:9` | `k<15`, `a≤k`, `b=k−a` | `D[a]`, `D[15+b]` → `S[k]=v[1+k]` | левый при `left.key ≤ right.key` | `S[k+1]`, курсоры через `add` |
| Down, actual `:918:9` | `k<15`, `c≤k`, `d_count=k−c` | `D[14−c]`, `D[30−d_count]` → `S[30−k]=v[31−k]` | левый при `left.key > right.key`, правый при равенстве | `S[29−k]`, курсоры через `wrapping_sub` |

- **Обёртка.** `_READ`, `_WRITE`, `_DISJOINT` проверяют typed read обоих кандидатов, запись цели и раздельность аллокаций. `_CURSORS` сверяет обе исходные позиции после выбора и следующий курсор записи. Sentinel `D−1` после исчерпания левой половины у Down только сравнивается. На `k=14` цели различны (`S[14]` и `S[16]`), оба следующих курсора равны `S[15]`. Тело вызывает ровно один `merge_*` своего направления и само не копирует.
- **Корень.** Независимые символические `u8` для `k` и `a` или `c`, расширенные до `usize`. Единственный `kani::assume` равен `requires`. Сортировка, исход сравнения и связь с другим направлением не предполагаются. `_VALUE` сверяет все три поля выбранной записи в `v[1+k]` или `v[31−k]`. `_V_FRAME` — V33 вне цели, `_SCRATCH_FRAME` — весь D48.
- **Covers 7/7.** `TAKES_LEFT`, `TAKES_RIGHT`, `TIE` (равные ключи, разные метки), `K_ZERO`, `K_LAST` (`k == 14`), `RETURNED`, компаратор `GEN_N16_WIDE_COMPARATOR_CALLED` на `:35:5`.

Статическая проверка `n31_merge_states` перебирает все допустимые пары: 120 на направление (`Σ_{k<15}(k+1)`). Для каждой пары сверяются индексы и байтовые окна. Up читает `D[a]` в `[24a, 24a+24)` и `D[15+b]` в `[360, 720)`, пишет `v[1+k]` в `[24, 384)` байт V33. Down читает `D[14−c]` в `[0, 360)` и `D[30−d_count]` в `[384, 744)`, пишет `v[31−k]` в `[408, 768)`. Все чтения лежат в `[0, 744)` = `D[0..31]`. Цели Up и Down покрывают `S[0..15]` и `S[16..31]`, `S[15]` остаётся центру. На `k=14` оба следующих курсора равны `S[15]`.

### Нечётный центр

Обёртка `transcribed_odd_center_wide_n31(d, s, a, left_remains)` — нативный Check фрагмента по точной геометрии. Место применения в actual цикле обосновывает внешний довод ниже.

- **Домен.** `requires(if left_remains { a <= 14 } else { a <= 15 })`, `b=15−a`. Левый остаток: `c=14−a`, `d=1+a`, источник `D[a]`. Правый: `c=15−a`, `d=a`, источник `D[30−a]`.
- **Указатели.** Передние `left = d.add(a)`, `right = d.add(15 + b)`, задние `d.add(14).wrapping_sub(c)` и `d.add(30).wrapping_sub(d_count)`. Затем дословно `:1027–1036`: `left_end`, `right_end` через `wrapping_add(1)`, `left_nonempty = left < left_end`, выбор `last_src`, typed copy `ptr::copy_nonoverlapping(last_src, dst, 1)` (комментарий `// transcribes: smallsort.rs:1034:13` на предыдущей строке) и продвижение `left`/`right` через `add`. При правом остатке и `a=0` задний левый указатель равен `D−1`. Он не читается, `wrapping_add(1)` возвращает `D`, и копируется `D[30]`.
- **Посты обёртки.** `_SOURCE` — точный выбранный адрес `d.add(remaining)`. `_READ` — readable именно выбранной ячейки. `_WRITE` — `S[15]`. `_DISJOINT` — выбранная ячейка и цель в разных аллокациях. `_CURSORS` — оба равенства `:1042` (`left == left_end`, `right == right_end`) и точные концы `d.add(a + left_remains)`, `d.add(30 − a + !left_remains)`.
- **Корень.** Символические `u8` для `a` и `bool` для стороны, assume равен `requires`. Ни сортировка D, ни равенство курсоров заранее не предполагаются. `_VALUE` сверяет все поля `v[16]` с `scratch_before[remaining]`. `_V_FRAME` — V33 кроме `v[16]`, `_SCRATCH_FRAME` — весь D48.
- **Covers 4/4.** `LEFT_REMAINDER`, `RIGHT_REMAINDER`, `LEFT_REVERSE_SENTINEL` (`!left_remains && a == 0`), `RETURNED`. Компаратор центр не вызывает.

`n31_center_states` перебирает все `(a, c)` при `a+b=c+d=15` и оставляет пары с остатками `(15−a−c, 16−b−d) ∈ {(1,0), (0,1)}`. Получается ровно 31 сочетание: 15 левых и 16 правых, они совпадают с таблицей задания. В целочисленных смещениях от D для каждого сочетания повторяется транскрибированное сравнение указателей. Выбранный источник равен ожидаемому, обе позиции доходят до своих концов, sentinel `D−1` возникает ровно в одном случае (правый, `a=0`, источник `D[30]`). Выбранные источники покрывают каждую ячейку `D[0..31]` один раз.

### Привязка нативных ролей

У всех трёх строк заморожены exact target на строке `cfg_attr`, колонка 5, `single_top_level_call`, `no_recursive_call`, scoped `memcpy.assigns.1/.2` и шесть grouped typed-copy свойств `ptr::copy_nonoverlapping::<…::Wide>` на `ptr/mod.rs:587:14`. Выведенные unwind должны иметь `SUCCESS`. У Up/Down `checked_assertions` — четыре поста обёртки, у центра — пять (`_SOURCE`, `_READ`, `_WRITE`, `_DISJOINT`, `_CURSORS`). Copy site Up/Down — одна actual строка своего направления. Copy site центра — локальная `:3091:13` с полем `transcribes` = `smallsort.rs:1034:13`, токен `ptr::copy_nonoverlapping(last_src, dst, 1);`. В regular и stock export сверяются требуемые свойства, covers и терминальный результат. Нативные координаты постов и covers закреплены после rustfmt: Down `:2892–2904` и `:2936–2961`, Up `:2981–2993` и `:3025–3050`, центр `:3083–3095` и `:3124–3144`.

### Источник: гейт по геометрии

`request.check_n31_pilot_source` рендерит модуль от объявления до конца файла (`n31_module_text`) и требует побайтного совпадения. Затем гейт заново выполняет `n31_merge_states` для обоих направлений и `n31_center_states`, проверяет все циклы короче unwind 36 и отсутствие `memcmp`, stub и plain `#[kani::proof]`. `check_n31_copy_sites` сверяет единственный направленный `merge_*` в теле Up/Down. У центра он требует отсутствия actual merge, ровно одной локальной копии с маркером `transcribes` на предыдущей строке и actual токена на `smallsort.rs:1034:13`. `check_provider_definition` привязывает `proof_for_contract`, unwind36, строку и колонку `cfg_attr` и scoped `modifies` (`N31_MODIFIES`). Фикстура `n31_pilot_module.fixture` равна срезу blob `5fb0d46a…` от `:2833` до конца файла. В bindings добавлены 82 литеральные координаты модуля и check-cfg, всего 1 612.

## Применение по рангу (внешний довод)

Порядок — `(key, исходная позиция)`, левые позиции `0..15` меньше правых `15..31`. Перед парой `k<15` прямой и обратный обходы удовлетворяют `a+b=c+d=k`. Ни один отдельный обход не исчерпал меньшую левую половину (15 записей): `a ≤ k ≤ 14` и `c ≤ k ≤ 14`. Это ровно домены Check Up/Down. Up читает `D[a]`, `D[15+b]` и пишет `S[k]`, Down читает `D[14−c]`, `D[30−d]` и пишет `S[30−k]`. Оба оставляют D неизменным (`_SCRATCH_FRAME`), назначения раздельны (`S[0..15]` и `S[16..31]`), Check Down допускает произвольную V после Up. Up при равенстве берёт левый, то есть меньший ранг, и заполняет ранг k. Down при равенстве берёт правый, то есть больший ранг, и заполняет ранг `30−k`. Диапазоны рангов `0..k` и `30−k..30` не пересекаются при `k<15`. После пары k заполнены `S[k]` и `S[30−k]` соответствующими рангами, `_CURSORS` даёт счётчики следующей пары.

После 15 пар прочитаны ранги `0..14` и `16..30`, ровно одна позиция ранга 15 непрочитана, и `a+c` равно 14 или 15. Это ровно 31 сочетание Check центра. Центр копирует запись ранга 15 в `S[15]` и доводит оба курсора до концов, поэтому проверка `:1042` проходит и `panic_on_ord_violation` не вызывается. Merge пишет сразу в S (`:342–346`). На нормальном выходе `mem::forget` на `:347` исключает восстановительную копию `CopyOnDrop`. Привязка начальных префиксов (отсортированные инициализированные `D[0..15]` и `D[15..31]` после seed и fill) — отдельное обязательство следующего этапа. Пока это внешняя предпосылка при uninit OFF, первые 31 запись D появляются из записей seed и fill.

Независимая Python-модель `bidirectional_merge` (`:997–1045`) при `len=31` проверила 40 000 пар отсортированных половин с позиционными метками. Половина входов — со смещением ключей левой половины. Выход совпал с сортировкой по `(key, позиция)`, инварианты `a+b=c+d=k`, цели `S[k]`/`S[30−k]` и концы курсоров выполнены. Достигнуты все 31 сочетание центра, sentinel `D−1` — в 1 251 случае. Модель помогает проверить довод, но доказательством не является.

## Профиль, argv и часы

Одна Ubuntu 24.04 X64 job до 120 мин. Stock Kani `9834c96ce90ff57d8495416530b080dc3d52ce25` / tree `938e9932cb2127239afb4f093f6302652c053398`, CBMC 6.11.0/CaDiCaL 3.0.0, OB12, unwind36, `--exact --jobs=1 --no-assert-contracts`, прежние `-Z`, regular и stock export. Safety, overflow, unwinding, undefined-function и assertion-reach включены, uninit и validity выключены. На корень **120 с VT, 180 с cold wall, 4 GiB group RSS**, резерв ОС 2 GiB. Все три строки используют 36 флагов cfg, cfg-off опускает последний.

```bash
"$tool/scripts/kani" verify-std -Z unstable-options -Z function-contracts \
  -Z mem-predicates -Z float-lib -Z c-ffi -Z loop-contracts -Z quantifiers -Z stubbing \
  --no-assert-contracts --harness "$selector" --exact --jobs=1 --output-format=regular \
  -Z export-json --export-json "$slot/export.json" --verbose \
  --target-dir "$slot/kani-target" "$std/library" --cbmc-args --object-bits 12
```

Тест сверяет argv всех трёх строк с argv exact Check `GEN-N32-WIDE-MERGE-DOWN` пилота N32 `46146034746/1` с точностью до selector и каталога слота. `RUSTFLAGS` сверяется с 34 флагами пилота N32 плюс `kani_smallsort_rev2_gen_stable_n32_closure` и `kani_smallsort_rev2_gen_stable_n31_pilot`. PATH всех стадий штатный. Ранний cfg-on compile preflight идёт до двух последовательных discovery list (cap 10 GiB), первые rustc diagnostics сохраняются.

**Stdout delivery.** Каждая строка несёт `stdout_delivery=STOCK_PIPE`, `STDOUT_RELAY.slot=None`. `load()` требует этого у всех трёх строк. Блок relay, режим `SPILL_THEN_REPLAY` и байты `cbmc_relay.py` заморожены без изменений. `measure_slot` отказывает слоту `STOCK_PIPE`, если relay назовёт его (`NOT_STARTED/STDOUT_DELIVERY_CONFLICT`, relay не ставится, child не запускается). Профиль слота требует `STOCK_PIPE` в корне и в receipt и отсутствия записи relay, иначе колонка `NOT_STOCK_PIPE`. Машинерия relay тестируется на исторической строке Wide closure N32, замороженной там как `STDOUT_RELAY`. Используется тестовая конфигурация, которая называет этот слот, и синтетический cap 24 MiB из FIX1.

| Стадия | Дедлайн от начала job | Лимит |
| --- | --- | --- |
| Prepare: preflight и два discovery list | 70:00 | Внешний timeout 72 мин |
| Identity gate и latest start `GEN-N31-WIDE-MERGE-DOWN` | 71:00 | До 60 с с начала measure |
| Latest start `GEN-N31-WIDE-MERGE-UP` | 74:25 | Окна по 205 с |
| Latest start `GEN-N31-WIDE-ODD-CENTER` | 77:50 | |
| Конец окон | 81:15 | `slots_seconds=615` |
| Финальная аттестация | 83:15 | Measure 13:20 с журналом, внешний 16 мин |
| Finish и upload-gate | 88:10 | 5 с запаса на запуск upload |
| Upload | 95:15 | Внешние 7 мин |
| План с резервом | 101:15 | Job 120 мин |

Часы — те же, что в closure FIX1, и закреплены в тех же местах. Это `LIMITS` request (`setup_seconds=4200`, `job_seconds=7200`, `planned_job_seconds=6075`, `slots_seconds=615`), latest starts `4260/4465/4670`, `run.MEASURE_SECONDS=800` с receipt-дедлайнами и timeouts workflow (job 120, pins 10, prepare 72, measure 16 мин). Причина двух последовательных сборок std прежняя: cfg-off и cfg-on различаются `RUSTFLAGS`, и общий target dir их не объединяет. [Часы FIX1](REV2-GEN-STABLE-N32-CLOSURE-HANDOFF.md#fix1) Сохранены caps публикации 4/96 MiB, раздельные cold targets, фиксация исхода до проекции, дедлайн receipt, checkpoint, подтверждённый reap до следующего слота и финальная сверка индекса. При cutoff receipt сохраняет исход, census по PID и фазам, первую CNF, фазу, VT/cold, групповой и CBMC RSS и PSS с оговоркой Linux TID. `slot_diagnoses` оценивает каждый слот, `type_diagnoses` даёт `GENERAL_WIDE`. Итог `GEN_STABLE_N31_PILOT_WITHIN_PROFILE` требует три `VERIFIED/MATCHED`, полные своевременные receipts и аттестацию `COMPLETE`. Иначе итог `GEN_STABLE_N31_PILOT_OPEN`, и пригодные слоты сохраняют свои исходы и измерения.

## Discovery

Cfg-off содержит 196 исторических записей, включая три корня closure N32. Cfg-on добавляет ровно три `ProofForContract` с exact targets `n31_pilot::{actual_merge_down_wide_n31, actual_merge_up_wide_n31, transcribed_odd_center_wide_n31}`, всего 199. Активны только три строки в порядке таблицы. Discovery отклоняет Wide Check N32 или контроль closure на месте строки N31, plain на месте Check и подмену selector. Отклоняются также объект контракта N32 у селектора N31, перестановку, неполный или удвоенный roster, contract target у standard harness и потерю любого исторического корня, включая три корня closure. Roster closure закреплён digest `e09400ca…`, сверяется на своей ревизии `87cc0db517` вместе с рендером и литеральным гейтом `n32_closure`. Прежние roster сохраняют свои digest.

## Численный риск

| Слот | Ориентир N32 `46146034746/1`, stock | Оценка N31 | Риск |
| --- | --- | --- | --- |
| `GEN-N31-WIDE-MERGE-DOWN` | Down Wide 16+16: VT 102,209 с, cold 145,573 с, группа 2 740 844 KiB | порядок N32: домен 120 вместо 136 пар, V33 вместо V34, чтение 31 записи вместо 32 | **высокий по VT**: запас N32 — 17,8 с, меньшая длина экономии не гарантирует |
| `GEN-N31-WIDE-MERGE-UP` | Up Wide 16+16: VT 98,337 с, cold 141,674 с, группа 2 647 228 KiB | то же | высокий по VT: запас N32 — 21,7 с |
| `GEN-N31-WIDE-ODD-CENTER` | прямого ориентира нет | одна копия без компаратора и без merge, тот же frame | низкий |

Стоимость N31 не измерялась. CNF Check в N12/N14/N32 росла с длиной, а часть стоимости дают frame V33/D48 и произвольные полные записи. Это сохраняется. Поэтому Up и Down могут выйти за 120 с VT или 180 с cold. Раздельные слоты локализуют превышение и сохраняют пригодные опоры. Повтор и изменение состава — только по новому решению координатора. Варианты на случай превышения — в разделе ниже.

## Валидация

- **Std.** Rustfmt `nightly-2026-11-19` (`style_edition=2024`, `use_small_heuristics=Max`, `skip_children`) оставил новый файл без изменений и воспроизвёл прежний blob closure FIX1. Прежний файл — побайтный префикс. TOML разобран, `git diff --check` пройден.
- **Source gate на реальном Std.** `check_overlay_layout` проверил 40 commit/tree/parent и append-only слои до closure FIX1 и N31. Слой N31 меняет только `Cargo.toml` и модуль, ровно одно объявление, файл заканчивается модулем. `check_source_bindings` прошёл на 1 612 координатах (82 новые). Все `check_native_coordinates` прошли на рабочем Std: исторические roster на своих ревизиях, closure на `87cc0db517`, N31 на `0b3f4a9043` с рендером, доменами и copy sites. `results._validate_rows` принял roster. На точном trigger то же прошло на свежем depth-2 Std из bundle.
- **Синтетика, источник.** Гейт рендера отклонил 39 мутаций модуля. Среди них N32-геометрия вместо N31 (`15−c`, `31−d_count`, `31−k`, `k<16` в контракте и в assume, `K_LAST=15`, `v[32−k]`, длина 32), сдвиг правой базы `16+b`, подмена tie у Up (`<`) и у Down (`>=`) в обёртке и в корне. Отклонены также `sub` вместо `wrapping_sub`, `merge_up` в Down, лишний assume, снятый `same_allocation` и срез `v[1..33]`. В центре отклонены sentinel dereference (`left_rev` вместо `right`), `<=` вместо `<`, пропуск продвижения `left`, подмена продвижения `right`, `sub` вместо `wrapping_sub`, сдвиг `right_rev`, ослабленный домен, `modifies(s+16)` и потерянный пост конца курсора. Ещё отклонены подмена маркера `transcribes` на actual, actual `merge_up` вместо копии, цель `v[15]`, frame без `v[15]` вместо `v[16]`, потерянный `V_FRAME`, сдвиг cover sentinel, чужой target у `proof_for_contract` и сдвиг колонки `cfg_attr`. В помощниках — инициализация `D[0..32]`, проход V `17..32` и frame `32..48`. Отклоняются потерянное объявление, модуль N32 на месте N31 и хвост после модуля. Домены отклоняют `m=16`, `n=32` и `m=14`.
- **Синтетика, координаты и copy sites.** Гейт отклоняет `modifies` N32 у Down, `modifies(k)` у центра, сдвиг строки и колонки `cfg_attr`, чужой target (в том числе N32) и copy site другого направления. Отклоняются также actual `:1034` без `transcribes` на месте локальной копии, сдвиг локальной копии, `transcribes` на `:885` и сдвинутую actual строку `:1034`. Плюс сдвиг координаты `_SOURCE`, чужую функцию поста, сдвиг компаратора, потерянную строку или cover, чужой selector и лишний labelled call. Гейт layout отклоняет изменённый исторический байт, второй модуль, потерянный или удвоенный check-cfg и лишний путь.
- **Синтетика, проекция.** `results` для Up/Down отклоняет target, definition, selector и Check N32, scope Down N32, колонку 1, потерю typed-copy свойства и `memcpy.assigns.2`, неверный тип копии, чужой copy site, неполный набор постов обёртки, неуспешный unwind и `STDOUT_RELAY`. Для центра отклоняются actual site вместо локального, site или `transcribes` Up, удвоенный site, scope/target/selector Up, колонка 1, четыре поста обёртки вместо пяти, неполные typed-copy свойства, `FAILED` и `STDOUT_RELAY`. Отклоняется и потеря каждого поста, cover и assigns и неуспешный unwind.
- **Профиль.** Relay-запись или receipt не `STOCK_PIPE` снимают только свой слот. Смена delivery в корне меняет digest roster и открывает все слоты, с пересчитанными digest её отклоняет `load()`. Relay, названный для любого слота N31, даёт `STDOUT_DELIVERY_CONFLICT` без install и child. Просроченный или отложенный receipt, превышение VT, cold или RSS, неверный exit, неполная проекция, неподтверждённый reap, поздняя аттестация и поздний upload оставляют слот `OPEN`. Отдельный `OPEN` слот не снимает `WITHIN_PROFILE` двух других. Исторические Check N32 и контроль closure не заменяют строку N31 в итоге.
- **Trigger.** На точном detached trigger `932b5dde37` прошли `pins`, `sources` (свежий depth-2 Std из `dab03cf510`: bundle verify, один `HEAD`, unbundle, цепочка, layout, bindings, coordinates), `finish` с тремя `NOT_STARTED` и диагнозом `GEN_STABLE_N31_PILOT_OPEN`, `upload-gate` и `upload-check`. Локально у Std и Kani submodules не инициализированы (в CI их инициализирует checkout), поэтому только в `sources` identity этих двух checkout вызывалась без списка submodules. Pins отклонил tree closure FIX1 `32f74afacf`, tree пилота N32 `c1bbb6dbe4`, нулевой и пустой pin. Std сохранил HEAD `dab03cf510`, shallow boundary `1d2706e31f` и отсутствие refs. YAML разобран с проверкой уникальных ключей (job 120, prepare 72, measure 16 мин), восемь блоков `run` прошли `bash -n`, `git diff --check` пройден.
- **Suite.** 195 тестов, последовательно на свежем depth-2 clone trigger `932b5dde37` с лимитом 150 с на запуск. Обычная шкала — 195/195 за 88,9 с, старт с 1 с — за 89,9 с, с 5 с — за 88,3 с, с 60 с — за 87,3 с. Вместе около 6,0 мин из 10 мин шага pins. В рабочем Control — 195/195 за 92,2 с. В closure FIX1 было 189. Новые тесты: рендер и оба домена, 39 мутаций источника, координаты и copy sites N31, layout N31, Check Up/Down и центр в `results`. Тесты дедлайнов используют подставные часы и не зависят от аптайма.
- Локальная стадия обошлась без Cargo, rustc, Kani, CBMC, CI, push в Kani и изменений Actions variables. Коммиты Std, Control и trigger имеют `[skip ci]` и author/committer `Tiramisu-Cake <igkharin@gmail.com>`, без Co-Authored-By, в сообщениях нет решётки перед цифрой. Временные клоны suite удалены. Std и Kani checkout trigger-теста удалены после проверки, остался только detached `control`.

## Если Wide выйдет из профиля

Открытым остаётся только конкретное направление или центр. Фиксируются фаза, первая CNF, VT/cold и распределение RSS по PID и фазам. При тяжёлом решении Up или Down рассматривается разбиение только проблемного направления по полным непересекающимся диапазонам k с сохранением обоих вариантов выбора, например `k<8` и `8≤k<15` при тех же 120 парах. При тяжёлом центре рассматриваются два случая остатка отдельно, правый — с sentinel. Пределы прежние. Повтор и изменение состава требуют отдельного решения, допуск N31 остаётся следующим этапом. [Правило композиции](REV2-COMPOSITION-RULE.md)

## Следующий этап: карта адресов и открытые обязательства

При трёх `MATCHED` следующий пакет из пяти слотов: exact Up, Down и центр для `u64` в той же геометрии и два actual контроля N31. Если перенос левого или правого S8 из N32 отклонят, добавляется точный корень этой стороны, и пакет занимает до семи слотов. Ниже только карта адресов, ничего из этого здесь не измеряется.

| Тип, шаг | Чтение V33 | Запись D48 | Перенос от опоры |
| --- | --- | --- | --- |
| u64 лев. S8 (`:299`, `len=31`) | `S[0..8]=v[1..9]`, [8, 72) | `D[0..8]` [0, 64), tmp `D[31..39]` [248, 312) | от левого S8 N32: выход 0, tmp −1 запись (−8 байт), V34→V33 |
| u64 прав. S8 (`:300–305`) | `S[15..23]=v[16..24]`, [128, 192) | `D[15..23]` [120, 184), tmp `D[39..47]` [312, 376) | от правого S8 N32: источник и выход −1 запись, tmp −1 запись |
| u64 вне записей | — | `D[47]` [376, 384) | вне всех областей seed/fill/merge, нужен frame |
| Wide лев. S4 | `v[1..5]`, [24, 120) | `D[0..4]` [0, 96) | N16 `close::gen_n16_wide_s4_l48`, база 0 |
| Wide прав. S4 | `v[16..20]`, [384, 480) | `D[15..19]` [360, 456) | N16 `gen_n16_wide_s4_r48` с базы 8: +7 записей, +168 байт |
| Wide rel4–7, `B=0` | `v[1+R]` | `D[R]`, окно `D[0..=R]` | правые N16 с базы 8: −8 записей, −192 байта |
| Wide rel4–7, `B=15` | `v[16+R]` | `D[15+R]`, окно `D[15..=15+R]` | +7 записей, +168 байт |
| rel8–14 обоих типов, обе базы | `v[1+B+R]` | `D[B+R]` | дополнение `h=15−R` ключами 0 до измеренного rel15 N32, `D[B+j] ↔ D_ref[16+h+j]` |
| rel15, только `B=15` | `v[31]` | `D[30]`, окно `D[15..31]` | правый rel15 N32 (`D[31]`, окно `D[16..32]`): −1 запись (−8 / −24 байта) |

- Слева последняя вставка — rel14 (`D[14]` из `v[15]`), справа — rel15. У stable внешний D48 обязателен: `:286` проверяет `48 ≥ 31+16 = 47`, используются 47 записей. Сдвиги V, выхода и tmp каждого S8 проверяются по отдельности. У Wide D48 внутренний (`:262`).
- Открытые обязательства. Это перенос seed/fill на V33/D48 для обоих типов с инициализацией и frame `v[0]`, `v[32]` и `D[47]`, а также довод дополнения для обеих баз. Сюда же входят ранговая композиция 15 пар и центра (раздел выше) с привязкой начальных префиксов и опоры `u64` Up/Down/центр. Нужны и два actual контроля, сначала на `STOCK_PIPE`.
- Контроль stable идёт через фактический trait с внешним uninit D48, seed `[1,0,1,0,1,0,1,0]` и хвосты из единиц. Маска меняется `0x7fff_ff00 → 0x7fff_ff80` после `v[8] ^= 1`, отказ только по кратностям. Контроль Wide идёт через фактический unstable trait с внутренним D48, seed `[1,0,1,0]` и хвосты из единиц. Нулевые метки `[1,3,16,18]`, обмен `v[2]` и `v[3]` нарушает только устойчивость. Relay допустим только для отдельного явно помеченного повтора при установленном stock-превышении из-за перекрытия RSS при выводе, с запасом внутри CBMC и доставкой `COMPLETE`. Измерения N32 с relay stock-замер N31 не заменяют.

## Дальше

Независимое ревью пакета, затем отдельный GO координатора: установка tree variable `CH8_REV2_GEN_STABLE_N31_PILOT_TRIGGER_TREE=9b64e7b30a5dc0460d8fef4a6976785e9ff3cb37` и новый trigger с этим tree и sole parent `467af9cb8d`.
