# REV2 · закрытие general Wide и stable u64 на N31

**READY_FOR_REVIEW · Item 2 · `go=NOT_GRANTED` · `proof_credit=NONE`.**

Подготовлена одна Ubuntu job из пяти последовательных singleton на штатном pipe (`STOCK_PIPE`). Первые три — exact stock Check для `u64` в геометрии `15+16`: фактический `merge_down`, фактический `merge_up` и локальная транскрипция нечётного центра `smallsort.rs:1027–1036`. Затем идут два литеральных plain Proof через фактические trait-входы N31: stable `u64` с внешним D48 и unstable Wide с внутренним D48. Relay выключен на всех стадиях. Три Wide Check пилота `46186078621/1` используются как опоры без повтора. Оба S8 переносятся офлайн из N32. Неприменимой посылки переноса не найдено, поэтому новых S8 нет и слотов остаётся пять. Исполнитель стадии — Claude Code, pane 11. Нативные результаты ждут независимого ревью и отдельного GO координатора. [Задание](REV2-GEN-STABLE-N31-CLOSURE-TASK.md) · [Итоги пилота](REV2-GEN-STABLE-N31-PILOT-RESULTS-ANALYSIS.md) · [Допуск N32](REV2-GEN-STABLE-N32-ADMISSION.md) · [Форма пилота N31](REV2-GEN-STABLE-N31-HANDOFF.md)

## Пины пакета

| Роль | Commit | Tree | Единственный parent |
| --- | --- | --- | --- |
| [Std N31 closure](/root/verify-rust-std-rev2-gen-stable-n31-closure-w11) | `7fa6113ff553c0f4ddfd486d4659cee193734593` | `7df22833f50c23f29a0e2f862ed62c1fd6624b6b` | `0b3f4a90430743e52bde13c977ecfd0ee24a266b` (пилот N31) |
| [Control N31 closure](/root/kani-rev2-gen-stable-n31-closure-control-w11) | `0c9e93adf1535a3e4baa347f0f15c025571d0feb` | `25f0d0277d8846ce8e93b791a3083cba96afb180` | `df868551b9aeb076666c89ebdfb81b748d30305a` (пилот N31) |
| [Review-trigger, detached](/root/kani-rev2-gen-stable-n31-closure-trigger-w11/control) | `232e185b626dec56bb7d7f6087e31e10c819bfd9` | `25f0d0277d8846ce8e93b791a3083cba96afb180` | `467af9cb8dba0e3be78a8d7d07672a1943c4806b` |

| Вход | SHA-256 |
| --- | --- |
| [CI-REQUEST.json](/root/kani-rev2-gen-stable-n31-closure-control-w11/ch8-cal1/CI-REQUEST.json) | `752db147a2ef6d2f6895315a0e1b279f36ed620c27d07a4f17d1b085c2f1b949` |
| Exact roster из пяти строк, канонический JSON | `16c81e2310e3f69e6119daf59e406720b3db3637f45f37f4e86b11c0b162e6b7` |
| Source bindings, канонический JSON | `eeb15557e93e6e68b42d8954316beabbd19e61c6ed959326345ca80f6fa9535d` |
| [Std bundle](/root/kani-rev2-gen-stable-n31-closure-control-w11/ch8-cal1/std-overlay.bundle), 105 493 байта | `55f7f9c854aeea4afb9f063cac1189d7010fb3a72664dbb7785b4b43ba75e09c` |
| `ch8-cal1/cbmc_relay.py`, байты не менялись | `c8b4c070dbd12a8acafa4b23df0b74833b600333f539b66fc9d27eccee3613b7` |

Tree variable — `CH8_REV2_GEN_STABLE_N31_CLOSURE_TRIGGER_TREE=25f0d0277d8846ce8e93b791a3083cba96afb180`. Control — fast-forward поверх пилота `df868551b9`. Сохранены fork `Tiramisu-Cake/kani`, push и ref `refs/heads/uninit-ci/ch8-q-pilot-v1`, attempt 1 и payload guards. Bundle объявляет один `HEAD` `7fa6113ff5` и связывает 41 последовательный overlay-коммит поверх CI-base `dab03cf510df5c35141cde49f1368b1242f5035e`. Пилот N31 `0b3f4a9043` — предпоследнее звено. Upload-gate сверяет индекс `smallsort-rev2-gen-stable-n31-closure-artifact-v1` с четырьмя хэшами, хэшем relay и инвентарём. Worktree прошлых пакетов не изменялись.

## Std: модуль `n31_closure`

Модуль дописан в конец `rev2_gen_stable_n16_pilot.rs` под `#[cfg(kani_smallsort_rev2_gen_stable_n31_closure)]` на `:3148` и закрывает файл. Check-cfg добавлен на `core/Cargo.toml:85`. Дельта Std от `0b3f4a9043` — только эти два места (+456 строк). Файл пилота N31 (blob `5fb0d46a…`) — побайтный префикс нового. Префиксами остаются и файлы N16 `14a5a7322a`, `e8e8af6d3b`, N32 `88d05a138c` и `87cc0db517`. `n31_pilot`, `n32_*` и все прежние корни не изменены. Runtime, контракты и blob `smallsort.rs` `0b77c3dbb3b767ba35281a2a686aa477ff1344c5` не изменены, как и `ptr/mod.rs` `9220ac5ab6…` и `rev2_u64_n13.rs` `47c129a11d…` на всех шести ревизиях. Blob модуля `a750a6ce2680442198c4e08985852e957d84f05e`, `core/Cargo.toml` `d89a8870bed292066ff28915419df0edaf5f8cc4`. [Модуль](/root/verify-rust-std-rev2-gen-stable-n31-closure-w11/library/core/src/slice/sort/shared/smallsort/verify/rev2_gen_stable_n16_pilot.rs:3148)

**Видимость.** Модуль импортирует `super::super::super::{StableSmallSortTypeImpl, UnstableSmallSortTypeImpl}` и `super::*` (`:3150–3151`), как скомпилированный `n32_closure`. Оба трейта `pub(crate)` в `smallsort.rs:20` и `:87`. Из родителя приходят приватный `Wide`, `same_wide`, `wide_less` (`:17–45`), приватные импорты `merge_up`, `merge_down`, `u64_less` (`:3–7`), а также `MaybeUninit`, `ptr`, `ub_checks` и `kani` (`:8–13`). Новые имена объявлены внутри модуля: `u64_scratch48`, `u64_scratch48_frame`, три обёртки и пять корней, константы `U64_LEFT`, `U64_RIGHT`, `U64_INPUT`, `LEFT`, `RIGHT`, `INPUT`, `EXPECTED`, `CORRUPTED`, функции `stable_u64_mask`, `input_record`, `observe`. На верхнем уровне файла таких имён нет. Одноимённые константы `n32_closure` приватны в своём модуле. Каждое имя обёртки и корня встречается в файле один раз. После rustfmt рендер не изменился.

Все selectors и Check targets начинаются с `slice::sort::shared::smallsort::verify::rev2_gen_stable_n16_pilot::n31_closure::`. Roster заморожен в порядке задания.

| Слот / selector | Роль, target | Scoped `modifies` | Исход | Latest start |
| --- | --- | --- | --- | --- |
| `GEN-N31-U64-MERGE-DOWN` / `gen_n31_u64_merge_down` | Check `actual_merge_down_u64_n31`, `cfg_attr :3180:5`, корень `:3220` | `s.wrapping_add(30 - k)` | `VERIFIED/MATCHED`, exit 0 | 71:00 |
| `GEN-N31-U64-MERGE-UP` / `gen_n31_u64_merge_up` | Check `actual_merge_up_u64_n31`, `:3266:5`, корень `:3306` | `s.wrapping_add(k)` | `VERIFIED/MATCHED`, exit 0 | 74:25 |
| `GEN-N31-U64-ODD-CENTER` / `gen_n31_u64_odd_center` | Check `transcribed_odd_center_u64_n31`, `:3352:5`, корень `:3403` | `s.wrapping_add(15)` | `VERIFIED/MATCHED`, exit 0 | 77:50 |
| `GEN-N31-STABLE-U64-WITNESS-CORRUPT` / `gen_n31_stable_u64_witness_literal_corrupt` | plain Proof `:3468`, target пуст | — | `FAILED/MATCHED`, exit 1, только `GEN_N31_STABLE_U64_MULTIPLICITY` на `:3495:9` | 81:15 |
| `GEN-N31-WIDE-WITNESS-CORRUPT` / `gen_n31_wide_witness_literal_corrupt` | plain Proof `:3572`, target пуст | — | `FAILED/MATCHED`, exit 1, только `GEN_N31_WIDE_STABLE_EQUAL_KEYS` на `:3599:9` | 84:40 |

### Три локальных Check u64

Форма Wide-пилота сохранена, меняются только тип, компаратор и frame. `S = v[1..32].as_mut_ptr()` в живой V33 из произвольных полных слов (`let mut v: [u64; 33] = kani::any()`). `D` — база отдельной живой D48, все 48 слов произвольны и инициализированы (`u64_scratch48`, проходы `0..31` и `31..48`). Половины `D[0..15]` и `D[15..31]`. Контракт каждой обёртки требует `can_dereference(slice_from_raw_parts(d, 31))`, `can_write(slice_from_raw_parts_mut(s, 31))` и `!same_allocation(d, s)`. `D[31..48]` нужен только для frame, actual merge его не читает. Компаратор `u64_less` с полным числовым `<`. Сортировка половин, заранее выбранный tie и связь с другим направлением не предполагаются. Единственный `kani::assume` в каждом корне равен `requires`.

| Направление | Домен | Кандидаты → цель | Выбор | Следующий курсор |
| --- | --- | --- | --- | --- |
| Up, actual `:885:9` | `k<15`, `a≤k`, `b=k−a` | `D[a]`, `D[15+b]` → `S[k]=v[1+k]` | левый при `left ≤ right` | `S[k+1]`, курсоры через `add` |
| Down, actual `:918:9` | `k<15`, `c≤k`, `d_count=k−c` | `D[14−c]`, `D[30−d_count]` → `S[30−k]=v[31−k]` | левый при `left > right`, правый при равенстве | `S[29−k]`, курсоры через `wrapping_sub` |

- **Up и Down.** Посты обёртки `_READ`, `_WRITE`, `_DISJOINT`, `_CURSORS` (типизированное чтение обоих кандидатов, запись цели, раздельность, обе исходные позиции и следующий курсор). В корне `_VALUE` сверяет полное выбранное слово, `_V_FRAME` — V33 вне цели, включая `v[0]` и `v[32]`, `_SCRATCH_FRAME` — весь D48. Covers 7/7: `TAKES_LEFT`, `TAKES_RIGHT`, `TIE` (равные полные слова), `K_ZERO`, `K_LAST` (`k == 14`), `RETURNED` и компаратор `REV2_U64_N13_COMPARATOR_CALLED` на `rev2_u64_n13.rs:9:5`. При `k=14` оба следующих курсора равны `S[15]`. `n31_merge_states(direction, 8)` перебирает по 120 состояний на направление: чтения в `[0, 248)` байт D48, цели Up `v[1..16]` и Down `v[17..32]`, `S[15]` остаётся центру.
- **Центр.** `requires(if left_remains { a <= 14 } else { a <= 15 })`, `b=15−a`. Левый остаток: `c=14−a`, `d=1+a`, источник `D[a]`. Правый: `c=15−a`, `d=a`, источник `D[30−a]`. Передние указатели `D+a`, `D+15+b`, задние `D+14` и `D+30` через `wrapping_sub(c)` и `wrapping_sub(d)`. Затем дословно `:1027–1036`. Посты `_SOURCE` (выбранный адрес `D+remaining`), `_READ`, `_WRITE` (`S[15]`), `_DISJOINT`, `_CURSORS` (оба равенства `:1042` и точные концы). При правом остатке и `a=0` sentinel `D−1` участвует только в `wrapping_add(1)` и сравнении, копируется `D[30]`. `_VALUE` сверяет `v[16]` с `scratch_before[remaining]`. Covers 4/4: `LEFT_REMAINDER`, `RIGHT_REMAINDER`, `LEFT_REVERSE_SENTINEL`, `RETURNED`. Копия `:3387:13` помечена `// transcribes: smallsort.rs:1034:13`. `n31_center_states` даёт 31 сочетание (15 левых, 16 правых, один sentinel).
- **Нативные роли.** У трёх строк заморожены exact target на строке `cfg_attr` колонки 5, пустой Replace, `single_top_level_call`, `no_recursive_call`, scoped `memcpy.assigns.1/.2` и шесть grouped typed-copy `ptr::copy_nonoverlapping::<u64>` на `ptr/mod.rs:587:14`. Выведенные unwind должны иметь `SUCCESS`. `checked_assertions` — четыре поста обёртки у Up/Down и пять у центра. Assertions и covers сверяются в regular и stock export. Координаты постов после rustfmt: Down `:3197–3263`, Up `:3283–3349`, центр `:3382–3440`. Самый длинный цикл — 31 итерация при unwind 36. Сравнений массивов и срезов нет, `memcmp` не вводится. [Правило grouped properties](item2-audit-response-20261120/GROUPED-PROPERTY-DECISION.md)

### Два actual контроля N31

В обоих корнях фактический срез `v[1..32]` внутри V33, канарейки `v[0]` и `v[32]`, половины 15 и 16. Вход полностью литеральный. Нет `kani::any`, `kani::assume`, Replace, stubs и изменений runtime. Длина 31 активирует нечётный центр. Copy sites обоих корней — фактические S4 `:832–835`, fill `:329:17`, merge `:885:9` и `:918:9` и центр `:1034:13`. У `u64` S4 вызываются внутри S8, у Wide — прямо. Каждая проверка после порчи следует за фактическим возвратом.

- **Stable u64** (`:3443–3496`). `<u64 as StableSmallSortTypeImpl>::small_sort(&mut v[1..32], &mut scratch, &mut less)` с внешним `[MaybeUninit::<u64>::uninit(); 48]` и `u64_less`. Guard `smallsort.rs:286` требует `48 ≥ 31+16 = 47`. В каждой половине seed `[1,0,1,0,1,0,1,0]`, затем семь единиц слева и восемь справа, всего 8 нулей и 23 единицы. Скалярно проверяются каноничность, порядок, кратность 23 единиц, точная маска `0x7fff_ff00` (бит i соответствует `S[i]`) и frame `v[0] == U64_LEFT && v[32] == U64_RIGHT`. После `v[8] ^= 1u64` (`S[7]`) ожидается маска `0x7fff_ff80`. Каноничность, порядок, факт порчи и frame проходят, единственный отказ — `GEN_N31_STABLE_U64_MULTIPLICITY`. Covers: компаратор и `AFTER_STABLE_N31_RETURN`. `n31_u64_witness_masks` заново выводит 23, обе маски и то, что порча сохраняет порядок.
- **General Wide** (`:3498–3600`). `<Wide as UnstableSmallSortTypeImpl>::small_sort(&mut v[1..32], &mut less)` с `wide_less` и внутренним D48 (`:261–273`). В каждой половине seed `[1,0,1,0]`, затем 11 единиц слева и 12 справа. Метки `0..30` позиционные, payload `0x8000_0000_0000_0100 + tag` у всех различен. Канарейки `LEFT = {2, 31, 0x1111_2222_3333_4444}` и `RIGHT = {3, 32, 0xaaaa_bbbb_cccc_dddd}` отличимы от всех записей. Литеральный `EXPECTED` задаёт отсортированные метки `[1,3,16,18,0,2,4,…,15,17,19,…,30]`. В `CORRUPTED` переставлены `S[1]` и `S[2]`, то есть равные нулевые записи с метками 3 и 16 из разных половин. До порчи успешны точный выход, порядок, устойчивость, `BEFORE_SWAP_PAIR` и frame. После порчи успешны точный изменённый выход, порядок и frame. Единственный отказ — `GEN_N31_WIDE_STABLE_EQUAL_KEYS`. Covers: компаратор, `AFTER_WIDE_N31_RETURN`, `GEN_N31_WIDE_WITNESS_CROSS_HALF_TIE`. Литеральный гейт заново выводит обе перестановки из `INPUT` и сверяет метки с замороженным порядком.
- **Привязка.** Target пуст. В roster заморожены полные предпроверки (9 у `u64`, 8 у Wide), covers и единственный `assertion` failure по метке, файлу, строке, колонке и функции. Шесть typed-copy своей мономорфизации взяты из closure N32. `results` требует `FAILED`, exit 1 и единственный failure в regular и stock по ID, location и function. Остальные обязательные проверки, включая safety и выведенные unwind, должны иметь `SUCCESS`. Слот открывают второй отказ, `UNDETERMINED` по обязательству и `failure_kind=ERROR`.
- **Stdout.** Оба контроля впервые меряются на штатном pipe. У Wide N32 был только замер с relay (пик группы 2 706 468 KiB после replay, неизмеренная оценка stock 3,23 GiB). Отдельный явный `STDOUT_RELAY` допустим только после доказанного stock-превышения на том же корне из-за перекрытия вывода с CBMC, при запасе внутри CBMC и delivery `COMPLETE`. Автоматического переключения и повтора нет.

### Закрытые nit R1

1. Комментарий `request.py:532` называет диапазон `:1027–1036`.
2. `check_n31_copy_sites` вызывает новый гейт `check_n31_center_transcription` для обоих центров. Семь пар `(роль, smallsort.rs line:col, токен) ↔ (модуль line:13, тот же токен)` заморожены в `N31_CENTER_TRANSCRIPTION` и `N31_CENTER_MODULE_LINES`. Это `:1027–1028` (ENDS), `:1032–1033` (SELECT), `:1034` (COPY) и `:1035–1036` (ADVANCE). У Wide пилота строки модуля `:3078–3081`, `:3091–3093`, у `u64` — `:3377–3380`, `:3387–3389`. Строка `:1031` `if !len.is_multiple_of(2) {` (BRANCH) привязана отдельно, вместе с закрытием ветки на `:1037` и условием, что при `len=31` она содержит все строки кроме ENDS. `:1042` (END_CHECK) привязана к равенствам `left == left_end` и `&& right == right_end` поста `_CURSORS` (Wide `:3096–3097`, u64 `:3392–3393`). Маркер `transcribes` у копии сохранён, а пятая пара обязана совпасть с замороженным copy site. Код Wide пилота и его receipt прежние: гейт пилота идёт по его ревизии `0b3f4a9043` с той же roster digest `f1196725…`.

## Офлайн-связи и таблица рёбер

Обе строки N31 — составное свидетельство. Нативные опоры перечислены ниже, остальные шаги — помеченные внешние доводы. Uninit/validity выключены, поэтому инициализация `D[0..31]` перед merge — внешний вывод. Source gate вызывает `request.n31_offline_transfer_map`, который сверяет границы и сдвиги S8 и объединение вычисленных окон записи seed/fill. Для rel8–14 функция вычисляет отображение на эталонный суффикс. Его крайние индексы верны по построению. Корректность переноса вставки и frame следует из внешнего довода ниже. [Правило композиции](REV2-COMPOSITION-RULE.md)

### S8 FULL: перенос из N32

`sort8_stable(src, dst, tmp)` (`:841–858`) сначала пишет `tmp[0..4]` и `tmp[4..8]` двумя S4 (`:850–851`). Затем внутренний `bidirectional_merge(tmp[0..8], dst)` (`:857`) читает только tmp и пишет только `dst[0..8]`. Все указатели строятся от трёх баз относительными смещениями. Внутренний merge сравнивает лишь указатели своего tmp, sentinel `tmp−1` при этом не читается. Поэтому жёсткий сдвиг баз внутри тех же V и D сохраняет каждый шаг измеренного корня. Посылки `:950–954` сохраняются, в том числе раздельность `merge_contract_regions_disjoint` (`:928–934`) в одной D48.

| Сторона | Опора, exact selector | N32 src / dst / tmp | N31 src / dst / tmp | Сдвиг, записи | Байты N31 (V33 / D48) |
| --- | --- | --- | --- | --- | --- |
| Левая (`:299`) | `46165159029/1`, `n32_closure::gen_n32_u64_s8_l48_full` | `S[0..8]` / `D[0..8]` / `D[32..40]` | `S[0..8]` / `D[0..8]` / `D[31..39]` | 0 / 0 / −1 | V `[8, 72)`, dst `[0, 64)`, tmp `[248, 312)` |
| Правая (`:300–305`) | `46146034746/1`, `n32_pilot::gen_n32_u64_s8_r48_full` | `S[16..24]` / `D[16..24]` / `D[40..48]` | `S[15..23]` / `D[15..23]` / `D[39..47]` | −1 / −1 / −1 | V `[128, 192)`, dst `[120, 184)`, tmp `[312, 376)` |

- **V и D по отдельности.** V сдвигается только у правой стороны (`v[17..25] → v[16..24]`), внутри V33 и без записей в V. Два диапазона одной D48 разнесены на 31 запись слева и 24 справа при длине 8, поэтому `|tmp − dst| ≥ 8`. Границы: tmp заканчиваются на `D+39` и `D+47`, оба внутри D48.
- **Курсоры и инициализация.** Курсоры внутреннего merge зависят только от базы tmp. Оба S4 полностью записывают tmp до первого чтения на `:857`. У правого tmp прежний one-past `D+48` (конец аллокации) заменяется на one-past tmp `D+47`. Это указатель внутри D48, он участвует только в сравнении `left_end`/`right_end` и не читается.
- **Пост и frame.** Полный числовой компаратор, кратность независимого probe и числовой порядок доказаны для произвольных входов и переносятся без ограничений. V-frame S8 означает, что S8 в V не пишет. Отсюда сохраняются обе канарейки N31, включая новую `v[32]`. D-frame измеренных корней ограничивает записи окнами `dst+[0,8)` и `tmp+[0,8)`. На N31 это `D[0..8) ∪ D[31..39)` и `D[15..23) ∪ D[39..47)`. Fill пишет `D[8..15)` и `D[23..31)`, merge читает `D[0..31)`. Объединение записей seed и fill равно `D[0..47)`, а `D[47]` не попадает ни в одну операцию.

Конкретной неприменимой посылки не найдено. Новых S8 FULL нет, roster из пяти слотов.

### Wide S4/rel4–7 и rel8–15 обоих типов

| Шаг | Опора | Перенос на N31 | Посылка и пост |
| --- | --- | --- | --- |
| Wide S4 слева | `46073528434/1` `close::gen_n16_wide_s4_l48` | база 0 → 0 | `v[1..5] → D[0..4]`, SORTED, полные записи, устойчивость |
| Wide S4 справа | `46054351048/1` `gen_n16_wide_s4_r48` | база 8 → 15, +7 записей (+168 байт) | `v[16..20] → D[15..19]` |
| Wide rel4–7, `B=0` | `46054351048/1` `gen_n16_wide_fill_r48_rel4`, `46073528434/1` `close::gen_n16_wide_fill_r48_rel{5,6,7}` | правые корни N16 с базы 8: −8 записей (−192 байта) | `v[1+R] → D[R]`, окно `D[0..=R]` |
| Wide rel4–7, `B=15` | те же | +7 записей (+168 байт) | `v[16+R] → D[15+R]`, окно `D[15..=15+R]` |
| rel8–14 обоих типов, `B∈{0,15}` | `46146034746/1` `n32_pilot::gen_n32_{u64,wide}_fill_r48_rel15` | дополнение `h=15−R` ключами 0, `D[B+j] ↔ D_ref[16+h+j]`, `0≤j≤R` | копируемая `x=S[B+R]` попадает в хвост эталона `D_ref[31]` |
| rel15, только `B=15` | те же | −1 запись (`v[32]→v[31]`, `D[16..32]→D[15..31]`, −8/−24 байта) | `D[15..30]` упорядочен, копия в `D[30]` |

- Слева цепочка заканчивается rel14 (`D[14]` из `v[15]`), справа rel15. У `u64` fill начинается с rel8 после S8, у Wide — с rel4 после S4.
- Довод дополнения N32 сохраняется. Ключ 0 минимален для числового `u64`, у Wide компаратор смотрит только на `key`. При полном сдвиге (`q=0`) короткая трасса выходит по `sift==begin` (`:725`), длинная — по `!is_less(tmp, pad)` (`:730–732`), потому что `x.key<0` ложно и при равенстве. Добавленные записи не двигаются. [Развёрнутый довод](REV2-GEN-STABLE-N32-ADMISSION.md#внешние-доводы)
- **Assume sorted.** У rel15 единственная содержательная посылка — неубывание префикса. Для каждого шага её даёт предыдущий пост. У `u64` первым идёт `SORTED` своего S8, у Wide — exact пост S4 и затем rel(R−1). Переход rel14→rel15 справа берёт exact пост rel14 на базе 15.
- **Frame.** Копия и все сдвиги лежат в `D[B..=B+R]`, V не пишется. После переноса правый rel15 пишет только в `D[15..31]`. Это окно не затрагивает tmp-диапазоны S8 и `D[47]`. При сдвиге −1 записи реальный `D[47]` соответствует `D_ref[48]` за пределами измеренного frame D48, поэтому его сохранность следует из окна записи.

### Композиция и граница вывода

| Ребро | Источник / exact selector | Pre → post | Frame | Тип переноса | Обязательство ревью |
| --- | --- | --- | --- | --- | --- |
| Диспетчеризация u64 | `smallsort.rs:76–81`, `:286–288`, `:297–307` | внешний D48 длины 48 ≥ 47 → два S8 | — | чтение исходника | ветка S8 при `len=31≥16` и `size≤16` |
| Диспетчеризация Wide | `:134–139`, `:213–224`, `:261–273`, `:308–313` | general, внутренний D48 → два S4 | — | чтение исходника | 24 байта выбирают S4 |
| Seed u64 | два S8 выше | V33 → `D[0..8]`, `D[15..23]` SORTED с кратностью | `D[47]`, V | сдвиг баз −1/0 | адресный довод S8 |
| Seed Wide | два S4 N16 | → `D[0..4]`, `D[15..19]` | V, D вне окна | сдвиг баз +7/0 | метки позиций и устойчивость |
| Fill обоих типов | rel4–7 N16, rel15 N32 | sorted prefix → exact вставка после равных | окно `D[B..=B+R]` | сдвиг и дополнение | assume sorted ← предыдущий пост |
| 15 пар Up/Down u64 | эта job, `n31_closure::gen_n31_u64_merge_{up,down}` | `a+b=c+d=k<15` → `S[k]`, `S[30−k]`, курсоры следующей пары | V вне цели, весь D48 | индукция по рангу | 120 состояний на направление |
| 15 пар Up/Down Wide | `46186078621/1`, `n31_pilot::gen_n31_wide_merge_{up,down}` | то же | то же | индукция по рангу | receipts пилота сверены |
| Центр u64 | эта job, `n31_closure::gen_n31_u64_odd_center` | остаток ранга 15 → `S[15]`, концы `:1042` | V кроме `v[16]`, весь D48 | транскрипция `:1027–1036`, 7 пар токенов | применение в фактическом цикле |
| Центр Wide | `46186078621/1`, `n31_pilot::gen_n31_wide_odd_center` | то же | то же | то же | то же |
| Нормальный возврат | `:1042`, `:342–347` | оба равенства → нет panic, `mem::forget` | обе канарейки | внешний вывод | восстановительная копия не выполняется |
| Контроль своей длины | эта job, оба `*_witness_literal_corrupt` | литеральный вход → точный пост, один назначенный отказ | канарейки | нативный различающий | различает один пост на одном входе |

**Ранги.** Порядок задаётся парой `(key, исходная позиция)`, левые позиции `0..15` меньше правых `15..31`. Перед парой `k<15` прямой и обратный обходы удовлетворяют `a+b=c+d=k`, и ни один не исчерпал левую половину из 15 записей. Up при равенстве берёт левый, то есть меньший ранг, Down — правый, то есть больший. Диапазоны `0..k` и `30−k..30` не пересекаются. После 15 пар прочитаны ранги `0..14` и `16..30`, ранг 15 остаётся непрочитанным. Это ровно 31 сочетание Check центра. Центр пишет `S[15]` и доводит курсоры до концов, поэтому `:1042` проходит и `panic_on_ord_violation` не вызывается. Merge пишет сразу в V. На нормальном выходе `mem::forget` на `:347` исключает копию `CopyOnDrop`. У stable значения и копии проверяются в своей мономорфизации `u64`, поэтому нужны собственные Up/Down/центр. [Ранговая привязка пилота](REV2-GEN-STABLE-N31-HANDOFF.md#применение-по-рангу-внешний-довод)

**Сверка при подготовке.** Blob `smallsort.rs` `0b77c3dbb3`, `ptr/mod.rs` `9220ac5ab6` и `rev2_u64_n13.rs` `47c129a11d` одинаковы на `14a5a7322a`, `e8e8af6d3b`, `88d05a138c`, `87cc0db517`, `0b3f4a9043` и `7fa6113ff5`. Файл модуля на каждой из них — побайтный префикс нового. Используемые корни N16/N32 и Wide N31 поэтому не изменены. В индексе пилота `46186078621/1` все 17 членов совпали по размеру и SHA-256. Roster `f1196725…`, bindings `89a27237…`, bundle `bb63afa1…`, overlay `0b3f4a9043`, trigger tree `9b64e7b30a` и parent `467af9cb8d` совпали с handoff пилота. Три Wide receipt дали `VERIFIED/MATCHED`, exit 0 и `STOCK_PIPE`:

| Receipt | SHA-256 | VT / cold, с |
| --- | --- | ---: |
| `GEN-N31-WIDE-MERGE-DOWN` | `384c3fa5893c0612…` | 90,447 / 128,765 |
| `GEN-N31-WIDE-MERGE-UP` | `d18c55edb21ecd44…` | 80,492 / 119,164 |
| `GEN-N31-WIDE-ODD-CENTER` | `2cef9e9e4f185bc1…` | 48,928 / 85,247 |

Строки допуска оформляются отдельно после запуска по правилам составного свидетельства и контроля своей длины.

## Профиль, argv и часы

Одна Ubuntu 24.04 X64 job до 120 мин. Stock Kani `9834c96ce90ff57d8495416530b080dc3d52ce25` / tree `938e9932cb2127239afb4f093f6302652c053398`, CBMC 6.11.0/CaDiCaL 3.0.0, OB12, unwind36, `--exact --jobs=1 --no-assert-contracts`, прежние `-Z`, regular и stock export. Uninit и validity выключены. На корень **120 с VT, 180 с cold wall, 4 GiB group RSS**, резерв ОС 2 GiB. Все пять строк используют 37 флагов cfg, cfg-off опускает последний.

```bash
"$tool/scripts/kani" verify-std -Z unstable-options -Z function-contracts \
  -Z mem-predicates -Z float-lib -Z c-ffi -Z loop-contracts -Z quantifiers -Z stubbing \
  --no-assert-contracts --harness "$selector" --exact --jobs=1 --output-format=regular \
  -Z export-json --export-json "$slot/export.json" --verbose \
  --target-dir "$slot/kani-target" "$std/library" --cbmc-args --object-bits 12
```

Тест сверяет argv всех пяти строк с argv exact Check `GEN-N32-WIDE-MERGE-DOWN` пилота N32 `46146034746/1` с точностью до selector и каталога слота. `RUSTFLAGS` сверяется с 34 флагами пилота N32 плюс `kani_smallsort_rev2_gen_stable_n32_closure`, `kani_smallsort_rev2_gen_stable_n31_pilot` и `kani_smallsort_rev2_gen_stable_n31_closure`. PATH всех стадий штатный. Каждая строка несёт `stdout_delivery=STOCK_PIPE`, `STDOUT_RELAY.slot=None`. Блок relay и байты `cbmc_relay.py` заморожены. `measure_slot` отказывает слоту `STOCK_PIPE`, если relay назовёт его (`NOT_STARTED/STDOUT_DELIVERY_CONFLICT`). Машинерия relay тестируется на исторической строке Wide closure N32.

| Стадия | Дедлайн от начала job | Лимит |
| --- | --- | --- |
| Prepare: ранний cfg-on compile preflight, первые rustc diagnostics, два последовательных discovery list (cap 10 GiB) | 70:00 | Внешний timeout 72 мин |
| Identity gate и latest start `GEN-N31-U64-MERGE-DOWN` | 71:00 | До 60 с с начала measure |
| Latest start `GEN-N31-U64-MERGE-UP` | 74:25 | Окна по 205 с |
| Latest start `GEN-N31-U64-ODD-CENTER` | 77:50 | |
| Latest start `GEN-N31-STABLE-U64-WITNESS-CORRUPT` | 81:15 | |
| Latest start `GEN-N31-WIDE-WITNESS-CORRUPT` | 84:40 | |
| Конец окон | 88:05 | `slots_seconds=1025` |
| Финальная аттестация | 90:05 | Measure 20:10 с журналом, внешний 23 мин |
| Finish и upload-gate | 95:00 | 5 с запаса на запуск upload |
| Upload | 102:05 | Внешние 7 мин |
| План с резервом | 108:05 | Job 120 мин |

Часы закреплены в `LIMITS` request (`setup_seconds=4200`, `job_seconds=7200`, `planned_job_seconds=6485`, `slots_seconds=1025`), latest starts `4260/4465/4670/4875/5080`, `run.MEASURE_SECONDS=1210` и timeouts workflow (job 120, pins 10, prepare 72, measure 23 мин). Сохранены caps публикации 4/96 MiB, раздельные cold targets, фиксация исхода до проекции, дедлайн receipt, checkpoint, подтверждённый reap до следующего слота и финальная сверка индекса. При cutoff receipt сохраняет исход, census по PID и фазам, первую CNF, фазу, VT/cold, групповой и CBMC RSS и PSS с оговоркой Linux TID. `slot_diagnoses` оценивает каждый слот. `type_diagnoses` даёт `STABLE_U64` по четырём слотам `u64` и `GENERAL_WIDE` по контролю Wide. Итог `GEN_STABLE_N31_CLOSURE_WITHIN_PROFILE` требует пять ожидаемых `MATCHED`, полные своевременные receipts и аттестацию `COMPLETE`. Иначе итог `GEN_STABLE_N31_CLOSURE_OPEN`, и пригодные слоты сохраняют свои исходы и измерения. [Бюджет FIX1](REV2-GEN-STABLE-N32-CLOSURE-HANDOFF.md#fix1)

## Discovery

Cfg-off содержит 199 исторических записей, в том числе три Wide Check пилота N31. Cfg-on добавляет ровно три `ProofForContract` с exact targets `n31_closure::{actual_merge_down_u64_n31, actual_merge_up_u64_n31, transcribed_odd_center_u64_n31}` и два plain Proof с пустыми targets, всего 204. Активны только пять строк в порядке таблицы. Discovery отклоняет на месте строки N31 closure:

- u64 Check N32, Wide Check пилота N31 и контроль N32;
- plain на месте Check и Check на месте plain;
- подмену selector на `n31_pilot` или `n32_closure`;
- объект контракта N32 или Wide N31 у селектора closure;
- перестановку, неполный или удвоенный roster, contract target у standard harness;
- потерю любого исторического корня, включая три корня N31 pilot.

Roster пилота закреплён digest `f1196725…` и сверяется на своей ревизии `0b3f4a9043` вместе с рендером, доменами и новым гейтом транскрипции. Прежние roster сохраняют свои digest.

## Численный риск

| Слот | Ориентир | Риск |
| --- | --- | --- |
| `GEN-N31-U64-MERGE-DOWN`, `-UP` | `u64` Up/Down N32: 36–40 с VT | низкий: у Wide N31 VT упало на 11,8–17,8 с к N32 |
| `GEN-N31-U64-ODD-CENTER` | Wide центр N31: 48,9 с VT | низкий: одна копия без компаратора |
| `GEN-N31-STABLE-U64-WITNESS-CORRUPT` | контроль `u64` N32 на штатном pipe: 22,3 с VT | низкий, но длина 31 добавляет центр |
| `GEN-N31-WIDE-WITNESS-CORRUPT` | контроль Wide N32: 25,2 с VT, только с relay | **средний по RSS**: stock на этом корне не измерялся, оценка 3,23 GiB при лимите 4 GiB |

Числа N32 не задают верхней границы для N31. Раздельные слоты локализуют превышение и сохраняют пригодные опоры. Повтор, relay для Wide и изменение состава — только по новому решению координатора.

## Валидация

- **Std.** Rustfmt `nightly-2026-11-19` (`style_edition=2024`, `use_small_heuristics=Max`, `skip_children`) оставил новый файл без изменений. Форматирование воспроизвело blob `a750a6ce`, прежний файл пилота тоже проходит. TOML разобран, `git diff --check` пройден. Скрипт Kani `kani-fmt-check.sh` к Std неприменим: у Std нет корневого `rustfmt.toml`, и скрипт даёт `FMT_DIFF` уже на прежнем blob пилота.
- **Source gate на реальном Std.** `request.load(verify_bundle=True)` прошёл. `check_overlay_layout` проверил 41 commit/tree/parent и append-only слои: N32 closure → пилот N31 → closure N31. Слой closure меняет только `Cargo.toml` и модуль, ровно одно объявление, файл заканчивается модулем. `check_source_bindings` прошёл на 1 744 координатах (132 новые). Прошли все `check_native_coordinates`: пилот N31 на `0b3f4a9043` с гейтом транскрипции Wide, closure на `7fa6113ff5` с рендером, доменами, литеральными гейтами, transfer map, copy sites и транскрипцией u64. `results._validate_rows` принял roster.
- **Синтетика, источник.** Гейт рендера отклонил 30 мутаций модуля closure, а также потерянное объявление и хвост после модуля. Среди мутаций:
  - Up/Down: сдвиг левой базы Down и правой базы Up (`16 + b`), `k<16` в контракте и в assume, `modifies(31 − k)`, tie `>=`/`<`, курсор `s.add(30 − k)`, цель `v[32 − k]`, V34, `merge_down` вместо `merge_up` и подмена cover TIE;
  - центр: чтение sentinel (`left_rev`), `<=` вместо `<`, пропуск продвижения `right`, сдвиг `right_rev`, цель `v[15]`, чужой contract target;
  - frame: `D[0..30]`, `32..48`;
  - контроли: длина scratch 47, срез `v[1..33]`, flip `v[9]`, маска, подмена literal пары и обмена, ID отказа `…AFTER_STABLE_EQUAL_KEYS` и `GEN_N32_…`, второй assertion после отказа, `kani::assume` в литеральном корне.

  Литеральный гейт отдельно отклоняет перенос нулевой записи, сдвинутую канарейку и обмен `v[3]`/`v[4]`. Маски отклоняют другой вход и flip `S[8]`. Transfer map отклоняет `len=32` и левую половину 16.
- **Синтетика, транскрипция центра.** Для обоих центров подмена или стирание токена в `smallsort.rs` на каждой из строк `:1027–1028`, `:1031`, `:1032–1036` и `:1042` открывает свою роль (ENDS, BRANCH, SELECT, COPY, ADVANCE, END_CHECK). Отдельно проверяются потеря закрытия ветки `:1037` и подмена или закомментированная строка модуля в каждой из семи позиций. Отклоняются также дубль строки, сдвиг на одну строку (координаты rustfmt), замена маркера `transcribes`, `!=` и `||` в равенствах `:1042` и координаты одного типа для другого. Координатный гейт closure отклоняет `modifies` N32 у Down, `modifies(k)` у центра, сдвиг строки и колонки `cfg_attr` и чужой target, включая Wide N31. Отклоняются actual или Wide-site вместо локальной копии и неполные copy sites контроля (без `:1034` или N32-набор). Ещё отклоняются сдвиг координат постов и отказа, отказ с чужой строкой, колонкой или функцией, сдвиг u64-компаратора, потерянная строка и чужие selectors.
- **Синтетика, проекция.** `results` для u64 Up/Down отклоняет target, definition и selector Check N32 и Wide N31, потерю typed-copy и `memcpy.assigns.2`, Wide-тип копии, чужой copy site, неполные посты обёртки, неуспешный unwind и `STDOUT_RELAY`. Для центра u64 отклоняются actual site, site Up, удвоенный site, Wide-тип и target центра Wide, колонку 1, четыре поста вместо пяти, `FAILED` и `STDOUT_RELAY`, а также потеря каждого поста, cover и assigns. Для контролей отклоняются чужой selector или отказ (включая контроли N32 и Check), отказ с функцией N32, лишний ID в required, чужой тип копии и набор sites N32 без `:1034`. Отклоняются и второй отказ, отказ safety или unwind, `UNDETERMINED`, `failure_kind=ERROR`, расхождение regular/stock по описанию, строке или ID и VERIFIED exit.
- **Профиль.** Relay-запись или receipt не `STOCK_PIPE` снимают только свой слот. Смена delivery в корне меняет digest roster и открывает все слоты, с пересчитанными digest её отклоняет `load()`. Relay, названный для любого слота closure или пилота, даёт отказ load или `STDOUT_DELIVERY_CONFLICT` без install и child. Просроченный receipt, превышение VT, cold или RSS, неверный exit, неполная проекция, неподтверждённый reap, поздняя аттестация и поздний upload оставляют слот `OPEN`. Отдельный `OPEN` слот не снимает `WITHIN_PROFILE` четырёх других, а `OPEN` контроль Wide не снимает `STABLE_U64`. Исторические Check N32, Wide Check пилота и контроли N32 не заменяют строку closure в итоге.
- **Trigger.** На точном detached trigger `232e185b62` прошли `pins`, `sources`, `finish`, `upload-gate` и `upload-check`. `sources` шёл на свежем depth-2 Std из `dab03cf510` (shallow boundary `1d2706e31f`, refs нет) и depth-2 Kani `9834c96ce9`: bundle verify, один `HEAD`, unbundle, цепочка из 41 звена, layout, bindings и coordinates. `finish` дал пять `NOT_STARTED` и диагноз `GEN_STABLE_N31_CLOSURE_OPEN`. Pins отклонил tree пилота `9b64e7b30a`, нулевой и некорректный pin. Как и в прошлых пакетах, локально submodules не инициализированы, поэтому только в `sources` identity Std и Kani вызывалась без списка submodules. YAML разобран с проверкой уникальных ключей (job 120, prepare 72, measure 23 мин), восемь блоков `run` прошли `bash -n`, `git diff --check` пройден.
- **Suite.** 205 тестов последовательно на свежем depth-2 clone trigger `232e185b62` с лимитом 150 с на запуск. Обычная шкала — 205/205 за 101,6 с, старт с 1 с — за 99,9 с, с 5 с — за 105,0 с, с 60 с — за 95,7 с. Вместе около 6,8 мин из 10 мин шага pins. В рабочем Control — 205/205 за 91,3 с. В пилоте было 195. Новые тесты: рендер, домены u64 и литералы, 30 мутаций источника, transfer map, координаты closure, транскрипция центра, layout closure, u64 Check и центр, оба контроля и их единственный отказ в `results`. Тесты дедлайнов используют подставные часы и не зависят от аптайма. Запас до 150 с — 45 с на самом медленном запуске этой машины.
- Локальная стадия обошлась без Cargo, rustc, Kani, CBMC, CI, push в Kani и изменений Actions variables. Коммиты Std, Control и trigger имеют `[skip ci]` и author/committer `Tiramisu-Cake <igkharin@gmail.com>`, без Co-Authored-By, в сообщениях нет решётки перед цифрой. Временные клоны suite и checkout Std/Kani trigger-теста удалены, остался только detached `control`.

NOT_RUN: rustc/Kani/CBMC и нативная компиляция модуля.

## Дальше

Независимое ревью пакета (`smallsort-reviewer`), затем отдельный GO координатора: установка tree variable `CH8_REV2_GEN_STABLE_N31_CLOSURE_TRIGGER_TREE=25f0d0277d8846ce8e93b791a3083cba96afb180` и новый trigger с этим tree и sole parent `467af9cb8d`.
