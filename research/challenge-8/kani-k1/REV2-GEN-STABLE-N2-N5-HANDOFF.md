# REV2 · пакет 2: stable u64 и general Wide на N2–N5

**READY_FOR_REVIEW · Item 2 · `go=NOT_GRANTED` · `proof_credit=NONE`.**

Подготовлена одна Ubuntu job из восьми последовательных литеральных plain Proof на штатном pipe (`STOCK_PIPE`). Это собственные контроли N2, N3, N4 и N5, по одному на тип: stable `u64` через actual stable trait с внешним D48 и general Wide через actual unstable trait с внутренним D48. На этих длинах оба типа идут через две одноэлементные seed-копии `smallsort.rs:315/:316`. Check target и Replace пусты. У всех ожидается exit 1 и `FAILED/MATCHED` с одной назначенной меткой. Relay выключен на всех стадиях. Форма корней, профиль, часы и машинерия — как у пакета N0/N1 (ревью R2 GO_WITH_NITS) и литерального пакета D. Меняются длины, литералы, новый модуль и гейт copy sites. Nit 1 ревью N0/N1 закрыт в этом же коммите. **Контроли N2–N5 на этапе `READY_FOR_REVIEW` ещё не измерены.** Run N0/N1 `46235267786` на момент сдачи идёт, замечаний по нему для пакета 2 в сессию не поступало, его результат в пакет не входит. Исполнитель стадии — Claude Code, pane 11. [Задание](REV2-GEN-STABLE-N2-N5-TASK.md) · [Условия переноса](REV2-GEN-STABLE-N2-N15-OFFLINE-TRANSFER-REVIEW.md#условия) · [Перенос N2–N15](REV2-GEN-STABLE-N2-N15-OFFLINE-TRANSFER.md) · [Handoff N0/N1](REV2-GEN-STABLE-N0-N1-HANDOFF.md) · [Ревью N0/N1](REV2-GEN-STABLE-N0-N1-REVIEW.md) · [Handoff D](REV2-GEN-STABLE-N27-N28-HANDOFF.md)

## Пины пакета

| Роль | Commit | Tree | Единственный parent |
| --- | --- | --- | --- |
| [Std N0–N1](/root/verify-rust-std-rev2-gen-stable-n0-n1-w11), база | `91f79c40f426324193b460036c209c8b896309c4` | `3c706e8a06c6c10515e312551001596a75b66ed8` | `65ba601cc3934e5bb5a8bcbf59193b1c08dd903c` (Std D) |
| [Control N0–N1](/root/kani-rev2-gen-stable-n0-n1-control-w11), база | `8381f136c987521f30cb62225ae97d575eb53e08` | `ba5f993842f689b70160f62f3bd3b94036b14768` | `e084889928f052b4d707a87b3190e024f6106496` (self-test) |
| [Std N2–N5](/root/verify-rust-std-rev2-gen-stable-n2-n5-w11) | `a8e7677d44e74c3e4d273c9050d45431ce227591` | `3b68a3913d76f4653fe7244e40534bc600c453b7` | `91f79c40f426324193b460036c209c8b896309c4` (Std N0–N1) |
| [Control N2–N5](/root/kani-rev2-gen-stable-n2-n5-control-w11) | `3c0a770eb7cf444ed0e9ee941363f1bae95fd5f9` | `d25d80f4678b6a66e6d20de904ffe51a1480572d` | `8381f136c987521f30cb62225ae97d575eb53e08` (Control N0–N1) |
| [Review-trigger, detached](/root/kani-rev2-gen-stable-n2-n5-trigger-w11/control) | `11ba80e55fcd4d6950bf9714659ba61bf4d9fe64` | `d25d80f4678b6a66e6d20de904ffe51a1480572d` | `467af9cb8dba0e3be78a8d7d07672a1943c4806b` |

| Вход | SHA-256 |
| --- | --- |
| [CI-REQUEST.json](/root/kani-rev2-gen-stable-n2-n5-control-w11/ch8-cal1/CI-REQUEST.json), 2 425 709 байт | `31a27dc07dd3bae2f037caf1124ea6c6bf4eb9f6b34b4a28834ba963c520cd2c` |
| Exact roster из восьми строк, канонический JSON | `aff6d63d7fcc90f7c6e337cd64687ae6397acc817dcd23cd6aaa3b569771c955` |
| Source bindings, канонический JSON | `08f12cf1fae5e06b496bbb7832fb0bdbbf17e190de11d81271d0eff4e7a69221` |
| [Std bundle](/root/kani-rev2-gen-stable-n2-n5-control-w11/ch8-cal1/std-overlay.bundle), 119 938 байт | `501be8076f33070e3b00a019ad1f7ed21d29014d79fa23f2acc72992e3332309` |
| `ch8-cal1/cbmc_relay.py`, байты не менялись | `c8b4c070dbd12a8acafa4b23df0b74833b600333f539b66fc9d27eccee3613b7` |

Tree variable — `CH8_REV2_GEN_STABLE_N2_N5_TRIGGER_TREE=d25d80f4678b6a66e6d20de904ffe51a1480572d`. Control — один коммит fast-forward поверх Control N0–N1 `8381f136c9`. Сохранены fork `Tiramisu-Cake/kani`, push и ref `refs/heads/uninit-ci/ch8-q-pilot-v1`, attempt 1 и payload guards. Bundle объявляет один `HEAD` `a8e7677d44`, prerequisite — CI-base `dab03cf510df5c35141cde49f1368b1242f5035e`. Он связывает 47 последовательных overlay-коммитов без слияний, Std N0–N1 `91f79c40f4` — предпоследнее звено. Upload-gate сверяет индекс `smallsort-rev2-gen-stable-n2-n5-artifact-v1` с четырьмя хэшами, хэшем relay и инвентарём. Базовые worktree (Std N0–N1, Control N0–N1, прошлые пакеты) не изменялись. Author и committer всех трёх новых коммитов — `Tiramisu-Cake <igkharin@gmail.com>`. Сообщения начинаются с `[skip ci]`, знака решётки перед цифрой нет.

## Std: модуль `n2_n5`

Модуль дописан в конец `rev2_gen_stable_n16_pilot.rs` под `#[cfg(kani_smallsort_rev2_gen_stable_n2_n5)]` на `:6485` и закрывает файл. Check-cfg добавлен на `core/Cargo.toml:91`, сразу после флага N0–N1. Дельта Std от `91f79c40f4` — только эти два места (+488 строк). Файл N0–N1 (blob `261ddc49…`, 246 310 байт) — побайтный префикс нового (blob `8df581c6ce11f038280cd1ad799e1e2b2efbee7e`, 265 535 байт). Модули N0–N1, D, C, B, A и все прежние корни не изменены. Runtime, контракты, `smallsort.rs` `0b77c3dbb3`, `ptr/mod.rs` `9220ac5ab6` и `rev2_u64_n13.rs` `47c129a11d` совпадают с N0–N1. `core/Cargo.toml` — blob `b4b6269d3c738aef9957a4e1c0b0a85e92e7e7c4`. [Модуль](/root/verify-rust-std-rev2-gen-stable-n2-n5-w11/library/core/src/slice/sort/shared/smallsort/verify/rev2_gen_stable_n16_pilot.rs:6485)

**Видимость.** Модуль импортирует `super::super::super::{StableSmallSortTypeImpl, UnstableSmallSortTypeImpl}` и `super::*`, так же как D, C, B, A (скомпилированы в своих run) и N0–N1. Оба трейта `pub(crate)` в `smallsort.rs:20` и `:87`. Из родителя приходят приватные `Wide` (`repr(C)`, Copy, `:15–21`), `wide_less` (`:34`), `same_wide` (`:43`), импорт `u64_less` (`:7`), `MaybeUninit` и `kani` (`:8–13`). `any_wide`, `merge_up`, `merge_down`, `ptr` и `ub_checks` модулю не нужны. Дочерний модуль видит приватные элементы родителя. Свои канарейки `U64_LEFT`/`U64_RIGHT` объявлены внутри модуля. Остальные новые имена несут суффикс длины: `U64_INPUT_N2`, `stable_u64_mask_n2`, `LEFT_N2`, `RIGHT_N2`, `input_record_n2`, `INPUT_N2`, `EXPECTED_N2`, `CORRUPTED_N2`, `observe_n2`, так же для N3–N5. Каждое такое имя и каждое имя корня объявлено в файле один раз, суффиксы `_N2`…`_N5` и `_n2`…`_n5` до модуля не встречаются. Рендер прошёл rustfmt без изменений. Видимость проверена статически по исходнику, нативной компиляции модуля на этой стадии не было.

Все selectors начинаются с `slice::sort::shared::smallsort::verify::rev2_gen_stable_n16_pilot::n2_n5::`. Roster заморожен в порядке задания: на каждой длине сначала `u64`, затем Wide.

| Слот / суффикс selector | Корень | Единственный отказ | Latest start |
| --- | --- | --- | --- |
| `GEN-N2-STABLE-U64-WITNESS-CORRUPT` / `gen_n2_stable_u64_witness_literal_corrupt` | `:6512` | `GEN_N2_STABLE_U64_MULTIPLICITY` на `:6539:9` | 71:00 |
| `GEN-N2-WIDE-WITNESS-CORRUPT` / `gen_n2_wide_witness_literal_corrupt` | `:6572` | `GEN_N2_WIDE_STABLE_EQUAL_KEYS` на `:6605:9` | 74:25 |
| `GEN-N3-STABLE-U64-WITNESS-CORRUPT` / `gen_n3_stable_u64_witness_literal_corrupt` | `:6627` | `GEN_N3_STABLE_U64_MULTIPLICITY` на `:6654:9` | 77:50 |
| `GEN-N3-WIDE-WITNESS-CORRUPT` / `gen_n3_wide_witness_literal_corrupt` | `:6688` | `GEN_N3_WIDE_STABLE_EQUAL_KEYS` на `:6721:9` | 81:15 |
| `GEN-N4-STABLE-U64-WITNESS-CORRUPT` / `gen_n4_stable_u64_witness_literal_corrupt` | `:6743` | `GEN_N4_STABLE_U64_MULTIPLICITY` на `:6770:9` | 84:40 |
| `GEN-N4-WIDE-WITNESS-CORRUPT` / `gen_n4_wide_witness_literal_corrupt` | `:6810` | `GEN_N4_WIDE_STABLE_EQUAL_KEYS` на `:6843:9` | 88:05 |
| `GEN-N5-STABLE-U64-WITNESS-CORRUPT` / `gen_n5_stable_u64_witness_literal_corrupt` | `:6865` | `GEN_N5_STABLE_U64_MULTIPLICITY` на `:6892:9` | 91:30 |
| `GEN-N5-WIDE-WITNESS-CORRUPT` / `gen_n5_wide_witness_literal_corrupt` | `:6935` | `GEN_N5_WIDE_STABLE_EQUAL_KEYS` на `:6968:9` | 94:55 |

### Литеральные входы и точные посты

В каждом корне `m=⌊N/2⌋`, `r=N−m`, активный срез `S=v[1..N+1]` в V(N+2), канарейки `v[0]` и `v[N+1]`. Вход полностью литеральный. Нет `kani::any`, `kani::assume`, stubs, Replace, подмен merge, `unsafe`, `ptr::` и изменений runtime. Компараторы те же fn items, что в опорах: `u64_less` (`rev2_u64_n13.rs:8`) с полным числовым `<` и `wide_less` (`pilot:34`) только по ключу. Обе половины начинаются ключом 0, остальные ключи 1. Все сравнения скалярные, самый длинный проход — пять итераций при unwind36, сравнений массивов нет.

| N, m+r | `u64`: единиц, маска до → после | Wide: метки до → после обмена | Fill L / R | Центр |
| --- | --- | --- | --- | --- |
| 2, 1+1 | 0, `0x0→0x2` | `[0,1]→[1,0]` | ∅ / ∅ | нет |
| 3, 1+2 | 1, `0x4→0x6` | `[0,1,2]→[1,0,2]` | ∅ / rel1 | ранг 1 → `S[1]` |
| 4, 2+2 | 2, `0xc→0xe` | `[0,2,1,3]→[2,0,1,3]` | rel1 / rel1 | нет |
| 5, 2+3 | 3, `0x1c→0x1e` | `[0,2,1,3,4]→[2,0,1,3,4]` | rel1 / rel1, rel2 | ранг 2 → `S[2]` |

- **Stable u64.** `<u64 as StableSmallSortTypeImpl>::small_sort(&mut v[1..N+1], &mut scratch, &mut less)` с внешним `[MaybeUninit::<u64>::uninit(); 48]`. Guard `:286` требует `48 ≥ N+16`. До порчи успешны каноничность `{0,1}`, порядок, кратность (`ones == N−2` и `mask.count_ones() == ones`), точная маска и frame `v[0] == U64_LEFT && v[N+1] == U64_RIGHT`. Бит i относится к `S[i]`. После возврата `v[2] ^= 1u64` меняет последний ноль `S[1]`. Каноничность, порядок и канарейки сохраняются, проходит изменённая точная маска. Единственный отказ — `GEN_N{N}_STABLE_U64_MULTIPLICITY`. Covers 2/2: `REV2_U64_N13_COMPARATOR_CALLED` на `rev2_u64_n13.rs:9:5` и `AFTER_STABLE_N{N}_RETURN`.
- **General Wide.** `<Wide as UnstableSmallSortTypeImpl>::small_sort(&mut v[1..N+1], &mut less)`. 24 байта выбирают general с внутренним D48 (`:213–224`, `:261–273`). Метка t — исходная позиция `0..N−1` в S, payload `0x8000_0000_0000_0100 + t` у всех различен и сравнивается целиком. Канарейки `LEFT_N = {2, N, 0x1111_2222_3333_4444}` и `RIGHT_N = {3, N+1, 0xaaaa_bbbb_cccc_dddd}` отличимы от всех записей. `EXPECTED_N` — устойчивый выход с нулевыми метками `0, m` первыми. `CORRUPTED_N` фиксирует точный выход после обмена полных `v[1]` и `v[2]` (`S[0]`, `S[1]`) — равные нулевые записи с метками 0 и m из разных половин. До порчи успешны порядок, точные записи, устойчивость, `BEFORE_SWAP_PAIR` и frame. После порчи успешны порядок, точные записи согласно `CORRUPTED_N` (тем самым сохранность кратностей полных записей) и frame. Единственный отказ — `GEN_N{N}_WIDE_STABLE_EQUAL_KEYS`. Covers 3/3: `GEN_N16_WIDE_COMPARATOR_CALLED` на `pilot:35:5`, `AFTER_WIDE_N{N}_RETURN` и `GEN_N{N}_WIDE_WITNESS_CROSS_HALF_TIE` (`tag < m` и `tag ≥ m`).
- **Литеральный гейт.** `check_n2_n5_source` требует побайтного равенства хвоста файла рендеру `n2_n5_module_text`. Затем он заново выводит из текста каждой секции вход, обе перестановки, маски и число единиц и сверяет их с замороженной таблицей задания (`N2_N5_EXPECTED_TAGS`, `N2_N5_CORRUPTED_TAGS`, `N2_N5_U64_MASKS`). Проверяются точный trait-вызов и диапазон, вход своей длины, scratch 48, компаратор своего типа, отсутствие элементов другого типа, одна порча после cover возврата и предпроверок, точный порядок меток и целевой отказ последним.
- **Независимая сверка.** Отдельный скрипт разбирает исходник Std без рендера Control. Он прогоняет каждый литеральный вход через индексную модель фактического маршрута `smallsort.rs` (seed `:315/:316`, fill `:329` с `insert_tail`, `bidirectional_merge` с `:885/:918` и центр `:1034`) и вычисляет в Python истинность каждого поста. У всех восьми ложен ровно целевой пост, covers достижимы. Модель записывает в V только S и в D только `D[0..N)`. Копии по строкам: `:315`, `:316` по одной, `:329` — `N−2` раз, `:885` и `:918` — по m, `:1034` — только у N3 и N5. Компаратор вызывается `(N−2) + 2m` раз. Результат `INDEPENDENT_LITERALS_OK`. [Скрипт](rev2-n2-n5-20261129/harness/independent_literals.py) · [Модель](rev2-n2-n5-20261129/harness/smallsort_model.py) · [Вывод](rev2-n2-n5-20261129/independent-literals.txt)
- **Fill на литералах — вывод о трассе.** После seed во входе на позициях fill только ключи 1. Каждая вставка возвращается на первом сравнении `:706`, цикл сдвигов `:722` не исполняется. Это вывод о трассе литерального входа, независимая модель его подтверждает, нативного замера отдельной ветки нет. Путь со сдвигом покрывает перенос rel15.

### Нативная привязка

- В roster для каждой длины заморожены пять предпроверок `BEFORE_*` и остальные обязательные посты (9 у `u64`, 8 у Wide), covers и единственный `assertion` failure. Отказ задан меткой, файлом, строкой, колонкой и функцией после rustfmt. Функция отказа и всех постов — сам корень.
- **Copy sites.** У каждой строки по pinned file, строке, колонке и токену: seed `smallsort.rs:315:13` `ptr::copy_nonoverlapping(v_base, scratch_base, 1);` и `:316:13` `ptr::copy_nonoverlapping(v_base.add(len_div_2), scratch_base.add(len_div_2), 1);`, fill `:329:17` только у N3–N5, Up `:885:9`, Down `:918:9`, центр `:1034:13` только у N3 и N5. `n2_n5_native_sites` дополнительно сверяет ветку одноэлементного seed: `:297` (S8 при `len ≥ 16`), `:308` (S4 при `len ≥ 8`), `:314` `} else {` и `:318` `1`. Гейт `check_n2_n5_copy_sites` (аналог `check_n17_n30_copy_sites`) требует точного списка своей длины. Второй уровень отклоняет любую строку S8/S4 `:297–313` и копии S4 `:832–835`, отсутствие `:315` или `:316` или merge, fill у N2 или его отсутствие у N3–N5 и неверную чётность центра. **Исполнение call sites выводится из исходника и литеральной геометрии**, отдельного замера исполнения каждого call site нет.
- **Маршрут и компаратор.** `dispatch_sites` своего типа (у `u64` `:60/:76/:81`, у Wide `:119/:139/:189/:217/:221/:222/:261/:262/:273`) и `comparator` маршрута — fn item, файл, строка определения, cover и `called=REQUIRED_COVER`. `load()` требует, чтобы компаратор, его coordinate cover и шесть typed-copy совпадали с контролем D того же типа, а cover компаратора входил в covers строки и опоры. Гейт copy sites отклоняет cover компаратора другого типа вместо своего и вместе со своим.
- **Typed-copy.** Шесть grouped свойств `ptr::copy_nonoverlapping::<u64>` или `<…::Wide>` на `ptr/mod.rs:587:14`, те же, что у контролей D того же типа, проверяют мономорфизацию. Это группы по ID мономорфизации, а не замер отдельного call site.
- **`results`.** Требует `FAILED`, exit 1 и единственный failure в regular и stock по ID, Location и function. Остальные обязательства — посты, safety и typed-copy — должны иметь `SUCCESS`, covers — `SATISFIED`. Unwinding включён: все выведенные `unwind` должны иметь `SUCCESS`, их отсутствие допустимо (тест подтверждает `MATCHED` без unwind-свойств). Слот открывают второй отказ, отказ safety или unwind, `UNDETERMINED` по обязательству, `failure_kind=ERROR`, `VERIFIED` exit и расхождение regular/stock.

## Привязка принятого переноса к N2–N5

Каждая будущая строка допуска N2–N5 — составное свидетельство по §1–§2 правила композиции. Нативные опоры перечислены ниже, остальные шаги — помеченные внешние доводы. Перенос принят R1 (ACCEPT для seed N2–N7, fill с `R=1`, merge и центра), здесь он привязан к четырём длинам без изменения довода. Условие 1 R1 (нативный S4 FULL `u64`) к N2–N5 не относится: на этих длинах S4 не исполняется. [Ревью R1](REV2-GEN-STABLE-N2-N15-OFFLINE-TRANSFER-REVIEW.md) · [Правило композиции](REV2-COMPOSITION-RULE.md)

### Геометрия по длинам

Индексы в записях. D — отдельная D48, V — V(N+2), `S=v+1`. Шаг указателя 8 байт у `u64`, 24 у Wide.

| N | Seed `:315` / `:316` | Fill: база B, R, сдвиг к rel15 | Up: правый сдвиг `16−m` | Down: сдвиги `16−m` / `32−N` | Центр N31: сдвиг `30−2m` |
| --- | --- | --- | --- | --- | --- |
| 2 | `S[0]→D[0]` / `S[1]→D[1]` | — | 15 | 15 / 30 | — |
| 3 | `S[0]→D[0]` / `S[1]→D[1]` | B=1, R=1: 29 | 15 | 15 / 29 | 28, `S[1]↔S_ref[15]` |
| 4 | `S[0]→D[0]` / `S[2]→D[2]` | B=0, R=1: 30; B=2, R=1: 28 | 14 | 14 / 28 | — |
| 5 | `S[0]→D[0]` / `S[2]→D[2]` | B=0, R=1: 30; B=2, R=1: 28; B=2, R=2: 27 | 14 | 14 / 27 | 26, `S[2]↔S_ref[15]` |

Сдвиг fill — `31−R−B` записей между `D[B+j]` и `D_ref[16+h+j]`, `h=15−R`: 240/232/224/216 байт у `u64` и 720/696/672/648 у Wide для 30/29/28/27 записей.

**Рамки записи.** Seed и fill пишут ровно `D[0..N)`, V до merge не меняется. Merge читает только `D[0..N)` и в D не пишет. Up пишет `S[0..m)`, Down — `S[N−m..N)`, центр N3/N5 — `S[m]`. Объединение — весь S. Канарейки `v[0]` и `v[N+1]` не пишет ни один шаг. Guard `:286` выполнен с запасом (`N+16 ≤ 21 ≤ 48`).

### Таблица рёбер и координаты ролей

| Ребро | Источник / exact selector | Роли: факт ↔ эталон | Pre → post, frame | Тип |
| --- | --- | --- | --- | --- |
| Диспетчеризация `u64` | `smallsort.rs:60/:76/:81`, `:281–288`, `:297/:308/:314` | внешний D48, `48 ≥ N+16`, `len < 8` | → две seed-копии | чтение исходника |
| Диспетчеризация Wide | `:119/:139/:189/:217/:221/:222`, `:261–273`, `:297/:308/:314` | внутренний D48, `size_of > 16` | → две seed-копии | чтение исходника |
| Две seed-копии | `:315:13`, `:316:13` | полные `S[0]`, `S[m]` → разные `D[0]`, `D[m]`, `1 ≤ m < N` | два одноэлементных упорядоченных префикса, V и остальной D сохранены | внешний шаг R1 §1, нативной опоры не нужно |
| rel1 и rel2 | `46146034746/1`, `n32_pilot::gen_n32_{u64,wide}_fill_r48_rel15` | `D[B+j] ↔ D_ref[16+h+j]`, `h=15−R` (14 или 13), `0≤j≤R`, хвост `D_ref[31]`; копия `:329:17` транскрибирована в эталоне, actual `insert_tail` | sorted prefix → exact устойчивая вставка в `D[B..=B+R]`, чтений ниже B нет | дополнение ключом 0, R1 §2 |
| m пар Up | `46146034746/1`, Check `n32_pilot::gen_n32_{u64,wide}_merge_up` | `D[a], D[m+b] → S[k]` ↔ `D_ref[a], D_ref[16+b] → S_ref[k]`; левый 0, правый `16−m`, цель 0 | `a+b=k<m` → `S[k]` и курсоры; V вне цели и весь D | сдвиг ролей с N32, R1 §3 |
| m пар Down | `46146034746/1`, Check `n32_pilot::gen_n32_{u64,wide}_merge_down` | `D[m−1−c], D[N−1−e] → S[N−1−k]` ↔ `D_ref[15−c], D_ref[31−e] → S_ref[31−k]`; левый `16−m`, правый и цель `32−N` | `c+e=k<m` → `S[N−1−k]` и курсоры; то же | сдвиг ролей с N32 |
| Центр `u64`, N3/N5 | `46195499341/1`, Check `n31_closure::gen_n31_u64_odd_center` | левые курсоры и `left_end` со смещением 0; правые фактически на `30−2m` ниже эталона, `D[2m−a] ↔ D_ref[30−a]`; цель `S[m] ↔ S_ref[15]` | остаток ранга m → `S[m]`, оба конца `:1042`; V кроме `S[m]`, весь D | транскрипция `:1027–1036`, R1 §4 |
| Центр Wide, N3/N5 | `46186078621/1`, Check `n31_pilot::gen_n31_wide_odd_center` | то же | то же | то же |
| Конец пар, N2/N4 | `:1031`, `:1042` | `a+c=m`, `b+e=r` | оба равенства сразу после m пар | внешний вывод |
| Ранги | §1 правила композиции | порядок `(key, исходная позиция)`, tie Up влево `:883`, Down вправо `:916` | ранги `0..m−1`, `N−m..N−1`, у N3/N5 ранг m | внешний составной шаг |
| Инициализация `D[0..N)` | seed и fill выше | объединение окон записи | все N записей записаны до `:342` | внешний вывод при uninit OFF |
| Нормальный возврат | `:1042`, `:342–347` | — | нет panic, `mem::forget` на `:347`, канарейки целы | внешний вывод |
| Контроль своей длины | эта job, `gen_n{N}_{stable_u64,wide}_witness_literal_corrupt` | — | литеральный вход → точный пост, один назначенный отказ | нативный различающий, **ещё не измерен** |

- **Seed.** При `m ≥ 1` обе цели `D[0]` и `D[m]` различны, внутри живой выровненной D48 и доступны на одну запись. Чтения `S[0]`, `S[m]` внутри V, аллокации разные. Это закрывает предусловия `ptr::copy_nonoverlapping::<T>` с count 1. Пост seed — посылка первого шага fill той же половины. У половины без fill (обе у N2, левая у N3) seed покрывает её целиком. Grouped typed-copy других точек не выдаются за исполнение `:315/:316`.
- **Fill.** Шаги: N3 справа `R=1` на `B=1`; N4 `R=1` на `B=0` и `B=2`; N5 слева `R=1` на `B=0`, справа `R=1` и `R=2` на `B=2`. Посылка первого шага — пост seed, следующего — exact пост предыдущего шага той же половины. При `R=1` по R1 §2.3: `x.key ≥ P[0].key` даёт ранний возврат, иначе ровно один сдвиг `D[B]→D[B+1]` с выходом по `sift==begin`. Эталон делает одно лишнее чистое сравнение с последним pad. Каждый шаг инициализирует ровно `D[B+R]`. Своего rel1/rel2 нет, нативная опора — rel15 своего типа.
- **Up/Down, домен и границы.** Для всех `k<m ≤ 2` и `a,c ≤ k` левые чтения лежат в `D[0..m)`, правые в `D[m..N)` — поддомен `k<16` Check N32. При `m=1` есть только `k=0`, обратные источники `D[0]` и `D[N−1]`. Цели Up `S[0..m)` и Down `S[N−m..N)` не пересекаются, у N3/N5 между ними остаётся `S[m]`. У Down `dst.sub(1)` не опускается ниже S: `N−2−k ≥ N−m−1 ≥ 0`.
- **Крайние курсоры.** После последней пары прямые курсоры могут стоять на `D+m` и `D+N` (конец читаемого префикса внутри D48), обратный левый — на `D−1` через `wrapping_sub` (`:920`), обратный правый — на `D+m−1`. Код сравнивает только `left` с `left_end` и `right` с `right_end` (`:1031–1042`), `D−1` не разыменовывается.
- **N2.** Пусть в D стоят A, B. При `A ≤ B` Up пишет A, Down — B, итог `(1,1)`, оба конца `D+1`. При `A > B` Up пишет B, Down — A, итог `(0,2)`, левый обратный `D−1`, левый конец `D+0`. Обе проверки `:1042` проходят.
- **N3 и N5, центр.** Левый остаток: `c=m−1−a`, `e=1+a`, источник `D[a]`, `0 ≤ a ≤ m−1`. Правый остаток: `c=m−a`, `e=a`, источник `D[2m−a]`, `0 ≤ a ≤ m`. Оба внутри предусловий `transcribed_odd_center_{u64,wide}_n31` (`a ≤ 14` или `a ≤ 15`). Эталон берётся с теми же a и стороной, правые индексы переносятся `D[j] ↔ D_ref[j+30−2m]` (28 у N3, 26 у N5), левый sentinel сохраняет роль. N3 выполняет ровно одну копию центра в `S[1]`, N5 — в `S[2]`. Применение транскрипции к фактическому телу — внешний довод. Гейт транскрипции N31 по-прежнему идёт на своих ревизиях `0b3f4a9043` и `7fa6113ff5`.
- **N4.** Ветка `:1031` не исполняется. После двух пар Up записал ранги 0, 1, Down — 2, 3, отсюда `a+c=2`, `b+e=2` и `:1042` проходит сразу.
- **Внешние шаги.** Инициализация scratch и читаемого `D[0..N)` при uninit/validity OFF, ранговая композиция, перенос с меток и литералов опор на произвольные `tag/payload` и применение транскрипции центра — помеченные внешние шаги (условие 4 R1). Нативными опорами или контролями они не измеряются.

### Воспроизводимая сверка формул (условие 5 R1)

Скрипт `transfer_enumeration.py` на той же индексной модели перебирает ключи 0…2 с различимыми позициями. **357 вставок**: каждое `R=1…7`, каждый упорядоченный префикс и каждый ключ x. Короткий actual `insert_tail` исполняется на всех базах `B=0…7` и сравнивается с эталоном rel15 с дополнением `h=15−R`. Окно совпадает с суффиксом эталона, дополнение не меняется, обращений вне `[B,B+R]` нет, x встаёт после всех равных. **6 650 слияний** N2–N15 (9, 18, 36, 60 для N2–N5): фактический `bidirectional_merge` пишет устойчивое слияние по `(key, позиция)`, оба конца сходятся на `:1042`, каждое состояние пары в домене N32 (`a+b=c+e=k<m≤16`), центр принимает одну из двух форм состояния с `D[2m−a] ↔ D_ref[30−a]`. Результат `TRANSFER_ENUMERATION_OK`. Это проверка формул на конечном алфавите. Довод для полных ключей и указателей — принятый документ переноса. [Скрипт](rev2-n2-n5-20261129/harness/transfer_enumeration.py) · [Вывод](rev2-n2-n5-20261129/transfer-enumeration.txt)

### Сверка §2

- **Исходник.** У Std N2–N5 `a8e7677d44` и у всех исходных Std опор (`88d05a138c`, `0b3f4a9043`, `7fa6113ff5`) совпадают `smallsort.rs` `0b77c3dbb3`, `ptr/mod.rs` `9220ac5ab6` и `rev2_u64_n13.rs` `47c129a11d`. Файл каждой ревизии — побайтный префикс целевого, `check_overlay_layout` проверяет это по цепочке до N0–N1 → N2–N5.
- **Мономорфизации.** Опоры и контроли используют те же `u64_less` и `wide_less` и те же `copy_nonoverlapping::<u64>` и `<…::Wide>`. Stable опирается на свои rel15/Up/Down/центр `u64`, Wide — на свои.
- **Cfg.** Набор вырос с 34 флагов пилота N32 и 37 флагов N31 closure до 43 только добавлением гейтов `kani_smallsort_rev2_gen_stable_*`. `smallsort.rs` ни один из них не использует.
- **Пины и профиль.** У опор и пакета одинаковы Kani `9834c96ce9`, CBMC 6.11.0/CaDiCaL, OB12, unwind36, jobs=1, `--no-assert-contracts`, regular и stock export, uninit/validity OFF.
- **Receipts опор.** Набор, run/attempt и члены receipts те же, что сверены в handoff B, C, D и ревью переноса R1 (там из `index.json` прочитаны `VERIFIED/MATCHED`). Заново на этой стадии они не перекачивались. У корней N32 и N31 `stdout_delivery=STOCK_PIPE`.

| Опора | Run/attempt, Std | Exact суффикс в `rev2_gen_stable_n16_pilot::` | VT, с |
| --- | --- | --- | ---: |
| rel15 `u64` / Wide | `46146034746/1`, `88d05a138c` | `n32_pilot::gen_n32_{u64,wide}_fill_r48_rel15` | 14,3 / 46,3 |
| Up/Down `u64` | `46146034746/1` | Check `n32_pilot::gen_n32_u64_merge_{up,down}` → `actual_merge_{up,down}_u64_n32` | 40,3 / 36,3 |
| Up/Down Wide | `46146034746/1` | Check `n32_pilot::gen_n32_wide_merge_{up,down}` → `actual_merge_{up,down}_wide_n32` | 98,3 / 102,2 |
| Центр Wide | `46186078621/1`, `0b3f4a9043` | Check `n31_pilot::gen_n31_wide_odd_center` → `transcribed_odd_center_wide_n31` | 48,9 |
| Центр `u64` | `46195499341/1`, `7fa6113ff5` | Check `n31_closure::gen_n31_u64_odd_center` → `transcribed_odd_center_u64_n31` | 30,2 |

Новых Check перенос не требует. Если ревью отклонит привязку роли к N2–N5, следующий шаг по R1 — exact опора этой роли (rel1 или seed соответствующей мономорфизации) до dispatch.

## Профиль, argv и часы

Одна Ubuntu 24.04 X64 job до 120 мин. Stock Kani `9834c96ce90ff57d8495416530b080dc3d52ce25` / tree `938e9932cb2127239afb4f093f6302652c053398`, CBMC 6.11.0/CaDiCaL 3.0.0, OB12, unwind36, `--exact --jobs=1 --no-assert-contracts`, прежние `-Z`, regular и stock export. Uninit и validity выключены. На корень **120 с VT, 180 с cold wall, 4 GiB group RSS**, резерв ОС 2 GiB. Все восемь строк используют 43 флага cfg, cfg-off опускает последний.

```bash
"$tool/scripts/kani" verify-std -Z unstable-options -Z function-contracts \
  -Z mem-predicates -Z float-lib -Z c-ffi -Z loop-contracts -Z quantifiers -Z stubbing \
  --no-assert-contracts --harness "$selector" --exact --jobs=1 --output-format=regular \
  -Z export-json --export-json "$slot/export.json" --verbose \
  --target-dir "$slot/kani-target" "$std/library" --cbmc-args --object-bits 12
```

Тест сверяет argv всех восьми строк с argv exact Check `GEN-N32-WIDE-MERGE-DOWN` пилота N32 `46146034746/1` с точностью до selector и каталога слота. `RUSTFLAGS` — 34 флага пилота N32 плюс гейты N32 closure, N31 pilot, N31 closure, `…n17_n30_first`, `…n19_n22`, `…n23_n26`, `…n27_n28`, `…n0_n1` и `kani_smallsort_rev2_gen_stable_n2_n5`. PATH всех стадий штатный. Каждая строка несёт `stdout_delivery=STOCK_PIPE`, `STDOUT_RELAY.slot=None`, блок relay и байты `cbmc_relay.py` заморожены. Машинерия relay по-прежнему тестируется на исторической строке Wide closure N32.

| Стадия | Дедлайн от начала job | Лимит |
| --- | --- | --- |
| Prepare: ранний cfg-on compile preflight, первые rustc diagnostics, два последовательных discovery list (cap 10 GiB) | 70:00 | Внешний timeout 72 мин |
| Identity gate и latest start `GEN-N2-STABLE-U64-WITNESS-CORRUPT` | 71:00 | До 60 с с начала measure |
| Latest starts остальных семи | 74:25, 77:50, 81:15, 84:40, 88:05, 91:30, 94:55 | Окна по 205 с |
| Конец окон | 98:20 | `slots_seconds=1640` |
| Финальная аттестация | 100:20 | Measure 30:25 с журналом, внешний 33 мин |
| Finish и upload-gate | 105:15 | 5 с запаса на запуск upload |
| Upload | 112:20 | Внешние 7 мин |
| План с резервом | 118:20 | Job 120 мин |

Часы — те же, что у N0/N1: восемь окон, `LIMITS` побайтно равны N0/N1 (`planned_job_seconds=7100`, `slots_seconds=1640`), latest starts `4260/4465/4670/4875/5080/5285/5490/5695`, `run.MEASURE_SECONDS=1825`. Timeouts workflow: job 120, pins 10, prepare 72, measure 33 мин. Тесты сверяют абсолютные границы от эпохи 60 с: latest starts 4320…5755, окна до 5960, аттестация 6080, публикация receipts 6375, finish/upload 6800, резерв 7160, job 7260. Сохранены caps публикации 4/96 MiB, раздельные cold targets, запись исхода до проекции, дедлайн receipt, checkpoint, подтверждённый reap и финальная сверка индекса. `slot_diagnoses` оценивает каждый слот. `type_diagnoses` оценивает `STABLE_U64` и `GENERAL_WIDE` по четырём слотам, `length_diagnoses` — N2…N5 по двум. Итог `GEN_STABLE_N2_N5_WITHIN_PROFILE` требует восемь ожидаемых `MATCHED`, полные своевременные receipts и аттестацию `COMPLETE`, иначе `GEN_STABLE_N2_N5_OPEN`. Пригодные слоты сохраняют свои исходы и измерения при `OPEN` другой длины или типа.

## Discovery

Cfg-off содержит 240 исторических записей, в том числе восемь корней N0–N1 и четыре контроля D. Cfg-on добавляет ровно восемь plain Proof с пустыми targets, всего 248. Активны только восемь строк в порядке таблицы. Discovery отклоняет на месте строки N2–N5 корни N0–N1, контроли D, C, B, A, N31 и N32, Check N31 closure и Check на месте plain. Отклоняются также selector модуля N0–N1 или D, другой длины или типа, перестановки длин и типов, неполный или удвоенный roster, весь roster N0–N1 или D и потеря любого исторического корня, включая восемь корней N0–N1. Roster N0–N1 закреплён digest `4b887fbf…` и сверяется на своей ревизии `91f79c40f4` вместе с рендером, литералами и ранним возвратом. Roster D, C, B, A и прежние сохраняют свои digest.

## Численный риск

Литеральные корни малы: до семи `u64` или семи Wide, наибольший проход — пять итераций, до семи сравнений. Ориентир — литеральные контроли D (максимум A 25,6 с VT, 59,7 с cold, 2 761 420 KiB групповой RSS) и Wide N10 `46089608921/1` (13,6 с VT, 45,3 с cold). Ожидается, что VT и RSS будут ниже, а cold-время определит компиляция. Измерений этих корней нет, и оценка не задаёт верхней границы. Раздельные слоты локализуют превышение. Повтор и изменение состава — только по новому решению координатора.

## Валидация

- **Std.** Rustfmt `nightly-2026-11-19` (`1.12.0-nightly 65ce8611fe`, `style_edition=2024`, `use_small_heuristics=Max`, `skip_children`) оставил целевой файл без изменений (`--check`, rc 0). Файл N0–N1 тем же вызовом тоже rc 0, контрольная порча раскладки короткого массива отклоняется (rc 1). `Cargo.toml` разобран как TOML, `git diff --check` пройден. Кроме модуля и одной строки check-cfg, Std не менялся. Фикстура `n2_n5_module.fixture` равна хвосту файла с `:6485`.
- **Рендер.** `n2_n5_module_text` выводит модуль из семени `(0,)`, порчи `S[1]`, обмена `(0,1)` и замороженной таблицы задания. Секция `u64` — неизменённый общий `stable_u64_witness_text`, как у A–D. Секция Wide — новый `n2_n5_wide_witness_text` с той же формой корня, что у D. Короткие массивы он раскладывает, как rustfmt: в одну строку, на следующую строку или по элементу (`rust_const_array`), поэтому прежний `check_literal_witness_source` не переиспользуется. Его роль играет `check_n2_n5_wide_section`, разбирающий массивы в любой из трёх раскладок. Рендеры, фикстуры и гейты A–D, N0–N1, N10/N12/N14/N16/N31/N32 не менялись и проходят на своих ревизиях.
- **Production-diff к `8381f136c9`** — только данные и гейты пакета. `request.py`: пины и digest N2–N5, `seed_control_geometry`, рендер и `check_n2_n5_*`, сайты и компаратор, layout N0–N1 → N2–N5, `historical_close` += N0–N1, сверка компаратора и typed-copy с опорами D в `load()`, исторический digest N0–N1, nit 1. `run.py`: state, звено цепочки, roster N0–N1 на своей ревизии, префикс, discovery. `results.py`: `_validate_seed_literal_properties`, N2–N5 в наборах unwind и классов, delivery N0–N1 из своей таблицы. `report.py` и YAML — имена, тексты и диагноз. `LIMITS`, argv, caps и `cbmc_relay.py` не менялись.
- **Source gate на реальном Std.** `request.load(verify_bundle=True)` прошёл. `check_overlay_layout` проверил цепочку append-only слоёв до N0–N1 → N2–N5. Новый слой меняет только `Cargo.toml` и модуль, ровно одно объявление, файл заканчивается модулем. `check_source_bindings` прошёл на 2 629 координатах, из них 247 новых: строки модуля, check-cfg, ветка одноэлементного seed, все copy sites и маршруты. `run.check_native_source` прошёл для всех исторических пакетов на их ревизиях, для N0–N1 на `91f79c40f4` (с расширенным `N0_N1_FORBIDDEN_LINES`), для N2–N5 на `a8e7677d44`. `results._validate_rows` принял roster N2–N5, N0–N1, D и C. Генератор roster/bindings запускался повторно и ничего не изменил. [Генератор](rev2-n2-n5-20261129/harness/build_request.py)
- **Синтетика, источник.** 32 мутации модуля, каждую отклоняет побайтный рендер. 31 из них при рендере, подменённом на ту же мутацию, ловит и структурный гейт с ожидаемым сообщением. Мутации:
  - длина и тип: срез `v[1..3]` у `u64` N3, `v[0..6]` у Wide N5, `UnstableSmallSortTypeImpl` у `u64` N2, `StableSmallSortTypeImpl` у Wide N4, вход другой длины в корнях `u64` N3 и Wide N4;
  - scratch и компаратор: scratch 20 при guard 21 у N5, замыкание вместо `wide_less` (N3) и вместо `u64_less` (N5);
  - литералы: ключ записи Wide N4, слова `u64` N5, канарейка Wide N3, порядок `EXPECTED_N4`, `CORRUPTED_N2` без обмена;
  - порча и посты: flip `S[2]` вместо `S[1]`, маска `BEFORE_MASK` N5, число единиц N3, пара обмена N4, обмен `v[2]`/`v[3]` у N5, условие tie-cover N5, frame без правой канарейки;
  - лишний второй отказ после целевого, целевой не последним, потерянная предпроверка, потерянные cover возврата и cross-half tie, лишняя строка перед отказом (Location);
  - `kani::assume`, `any_wide()` в контроле, `unwind(16)`, `proof_for_contract`, цикл длиннее unwind36.

  Отклоняются также хвост после модуля, удвоенный модуль, файл N0–N1 без модуля и обмен секций N2/N3 (побайтно и как нарушение порядка roster). Изменение таблицы задания, семени, порчи или обмена отклоняется самим рендером.
- **Синтетика, координаты, copy sites и компаратор.** У каждой из восьми строк отклоняются: отсутствующая seed-копия `:315` или `:316`, ветка S4 `:832–835` вместо seed или вместе с ним, неверная чётность центра, fill у N2 или его отсутствие у N3–N5, лишняя копия, dispatch другого типа или неполный, компаратор другого типа или без `REQUIRED_COVER`, `copy_back`, cover компаратора другого типа вместо своего и вместе со своим. Через полный гейт на двух представительных строках (`u64` N2 и Wide N3) отклоняются ветка S4 и сдвиг каждого поста. Если сама таблица сайтов называет копию S4 или теряет `:316`, второй уровень гейта всё равно отклоняет строку. В stand-in `smallsort.rs` отклоняются сдвиг колонки `:315`, токен `:316`, изменённые `:314` и `:318`, токен `:329`, колонка `:1034` и определение `u64_less`. Отклоняются сдвиг строки, колонки и функции отказа, метка отказа другой длины, неполный roster, selector другого типа или длины и несуществующий корень, посты другой длины того же типа, строки N0–N1 и D на месте N2–N5 и лишний labelled call в модуле. `load()` с пересчитанными digest отклоняет компаратор другого типа, сдвинутый cover, `called` без вызова, cover вне covers строки, typed-copy другого типа и сдвинутую координату cover.
- **Синтетика, проекция.** Для всех восьми строк `MATCHED` получается и без unwind-свойств. `MISMATCHED` дают потеря typed-copy, каждого поста и cover, unwind `UNREACHABLE`/`UNDETERMINED`, второй отказ, отказ safety или unwind, `failure_kind=ERROR`, `VERIFIED` exit. Отклоняются расхождение regular/stock по описанию, строке и ID и метка отказа другого типа той же длины. Валидатор отклоняет чужой selector, Check, Replace, `STDOUT_RELAY`, все искажения copy sites и маршрута, чужой компаратор и его cover, typed-copy другого типа, `copy_back` и неверный якорь отказа. Отказ, selector, тип копии и sites строк N2–N5, контролей N0–N1, D, C, N31 и N32 не принимаются.
- **Профиль.** Relay, названный для любого слота N2–N5, N0–N1, D, C, B, A, N31 closure или пилота, даёт отказ load. Смена delivery в строках 0–3, 6 и 7 отклоняется и по digest, и с пересчитанными digest. Изменённый исторический roster N0–N1 (selector, delivery, cfg или компаратор) отклоняется и как `frozen source bindings mismatch`, и с пересчитанным digest bindings как `historical N0-N1 roster mismatch`. Roster N0–N1 на месте активного тоже отклоняется. Отдельный `OPEN` слот не снимает `WITHIN_PROFILE` семи других, другого типа и другой длины. Подмена записей корнями N0–N1, контролями D, C, B, A, N31/N32, слотом другой длины или типа даёт `GEN_STABLE_N2_N5_OPEN`.
- **Nit 1 ревью N0/N1 закрыт.** `N0_N1_FORBIDDEN_LINES` доведён до `285..=349` ∪ {832–835, 885, 918, 1034}: весь остаток `small_sort_general_with_scratch` после раннего возврата (`:285` пустая, `:349` закрывающая скобка), копии S4, обе копии merge и центр. Ни одна строка N0–N1 эти линии не связывает. Гейт N0–N1 на своей ревизии и его тесты проходят без изменения roster и digest.
- **Trigger.** На точном detached trigger `11ba80e55f` прошли `pins`, `sources`, `finish`, `upload-gate` и `upload-check`. Workspace свежий: depth-2 control из trigger (boundary `467af9cb8d`), depth-2 Std из `dab03cf510` (boundary `1d2706e31f`, refs нет), depth-2 Kani `9834c96ce9` (boundary `70d7da0ae1`). `sources` выполнил bundle verify, один `HEAD`, unbundle, цепочку из 47 звеньев, layout, bindings и coordinates. `finish` дал восемь `NOT_STARTED` и `GEN_STABLE_N2_N5_OPEN` по обоим типам и всем четырём длинам. Индекс несёт те же digest roster, bindings, bundle, relay и `frozen_request_sha256=31a27dc0…`. Pins отклонил tree N0–N1 `ba5f993842`, tree D `976c7f5270`, tree self-test `cb8c60ed05` и нулевой pin (`trigger tree mismatch`), а также короткий и пустой pin (`missing or malformed`). Как и в прошлых пакетах, локально submodules не инициализированы, поэтому в `sources` identity Std и Kani вызывалась без списка submodules. YAML разобран с проверкой уникальных ключей: job 120, pins 10, prepare 72, measure 33 мин. Блоки `run` прошли `bash -n`, `git diff --check` пройден.
- **Suite и запас времени.** Шаг pins эмулирован дословно на свежем depth-2 clone trigger `11ba80e55f`: `run.py pins` и 254 теста на четырёх шкалах с лимитом 150 с на запуск. Обычная шкала 254/254 за 129,2 с, старт с 1 с — 126,1 с, с 5 с — 123,8 с, с 60 с — 119,9 с, все OK. Весь шаг — 507 с при лимите 10 мин, 2 CPU, load average 1,4–2,5 от других процессов. Запас до 150 с на самом медленном запуске — около 20 с (у N0/N1 28 с, у D 19 с). Тестов стало на 7 больше (247 → 254). Самый тяжёлый новый тест сначала занимал 5,0 с: разбор labelled calls неизменного stand-in кэширован внутри теста, мутации копируют только свою строку, тест стал 1,1 с. Все новые тесты вместе — около 8 с. На CI шаг pins у прошлых пакетов шёл около 34–37 с на запуск, запас там многократный. Боевые caps 4/96 MiB не менялись. Тесты дедлайнов используют подставные часы. [Журналы](rev2-n2-n5-20261129/selftest/)
- **Evidence.** [Каталог](rev2-n2-n5-20261129/): генератор roster/bindings, индексная модель маршрута, независимая сверка литералов и перебор формул переноса с выводами, harness workspace/CLI/pins-шага и журналы замера suite (conditions, xtrace, load, stderr).

NOT_RUN на стадии: Cargo, rustc, Kani, CBMC, Miri; CI, push, изменения Actions variables; receipts опор не перекачивались. Независимое ревью пакета не запускалось — это следующий шаг.

Стоп после handoff. Далее — независимое ревью и отдельный GO.
