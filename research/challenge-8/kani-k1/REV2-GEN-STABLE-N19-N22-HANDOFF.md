# REV2 · пакет B для general Wide и stable u64 на N19–N22

**READY_FOR_REVIEW · Item 2 · `go=NOT_GRANTED` · `proof_credit=NONE`.**

Подготовлена одна Ubuntu job из восьми последовательных литеральных plain Proof на штатном pipe (`STOCK_PIPE`). Это собственные контроли N22, N21, N20 и N19, по одному на тип: general Wide через actual unstable trait и stable `u64` через actual stable trait. Check target и Replace пусты, у всех ожидается exit 1 и `FAILED/MATCHED` с одной назначенной меткой. Relay выключен на всех стадиях. Форма корней, профиль, часы и машинерия совпадают с пакетом A (run `46206463745/1`, `GEN_STABLE_N17_N30_FIRST_WITHIN_PROFILE`, 8/8 `MATCHED`). Меняются только длины, литералы и новый модуль. **Собственные контроли N19–N22 на этапе `READY_FOR_REVIEW` ещё не измерены.** Перенос опор на N17–N30 принят в части B ревью R1. Ниже он привязан к четырём длинам пакета, новых Check он не требует. Исполнитель стадии — Claude Code, pane 11. [Задание](REV2-GEN-STABLE-N19-N22-TASK.md) · [План N17–N30](REV2-GEN-STABLE-N17-N30-PLAN.md) · [Решение R1](REV2-GEN-STABLE-N17-N30-FIRST-REVIEW.md) · [Handoff A](REV2-GEN-STABLE-N17-N30-FIRST-HANDOFF.md)

## Пины пакета

| Роль | Commit | Tree | Единственный parent |
| --- | --- | --- | --- |
| [Std N19–N22](/root/verify-rust-std-rev2-gen-stable-n19-n22-w11) | `6403a199aa6c6bc4e9b37d60195be86aa10f854f` | `e2352943f471fa00404a7cd9b667fcc006f240f2` | `591175803bfeda1757deac7f18fbb6124624a332` (Std A) |
| [Control N19–N22](/root/kani-rev2-gen-stable-n19-n22-control-w11) | `6fa9b695776b7fa21e40d77fbe5cb450fcffd53e` | `c182b18630b51607c5a9f7e97af1b9c5f1b59157` | `ed790409f6ee34ca35f5b187d211f6bb3af74bf6` (Control A) |
| [Review-trigger, detached](/root/kani-rev2-gen-stable-n19-n22-trigger-w11/control) | `e6af6c30a7d0123b478d956b59dcf4b344ddc763` | `c182b18630b51607c5a9f7e97af1b9c5f1b59157` | `467af9cb8dba0e3be78a8d7d07672a1943c4806b` |

| Вход | SHA-256 |
| --- | --- |
| [CI-REQUEST.json](/root/kani-rev2-gen-stable-n19-n22-control-w11/ch8-cal1/CI-REQUEST.json) | `e8b99ea77551d4641aef5c70b433f5ac20418535eb54084c006dc0a3c9d1ab70` |
| Exact roster из восьми строк, канонический JSON | `aea1fc5a50310b72e8d50f84d7862e435503051a85b0149ed3264e4202fee0e5` |
| Source bindings, канонический JSON | `a8c110b4f503760c7368813dde106bd28565af55ec7facb9af33745776274d05` |
| [Std bundle](/root/kani-rev2-gen-stable-n19-n22-control-w11/ch8-cal1/std-overlay.bundle), 110 582 байта | `dbe538ba55ea7af9a7bd422f63602ac77f32831c7876b41d5f280c9e03254f26` |
| `ch8-cal1/cbmc_relay.py`, байты не менялись | `c8b4c070dbd12a8acafa4b23df0b74833b600333f539b66fc9d27eccee3613b7` |

Tree variable — `CH8_REV2_GEN_STABLE_N19_N22_TRIGGER_TREE=c182b18630b51607c5a9f7e97af1b9c5f1b59157`. Control — fast-forward поверх Control A `ed790409f6`. Сохранены fork `Tiramisu-Cake/kani`, push и ref `refs/heads/uninit-ci/ch8-q-pilot-v1`, attempt 1 и payload guards. Bundle объявляет один `HEAD` `6403a199aa` и связывает 43 последовательных overlay-коммита поверх CI-base `dab03cf510df5c35141cde49f1368b1242f5035e`. Std A `591175803b` — предпоследнее звено. Upload-gate сверяет индекс `smallsort-rev2-gen-stable-n19-n22-artifact-v1` с четырьмя хэшами, хэшем relay и инвентарём. Worktree прошлых пакетов не изменялись.

## Std: модуль `n19_n22`

Модуль дописан в конец `rev2_gen_stable_n16_pilot.rs` под `#[cfg(kani_smallsort_rev2_gen_stable_n19_n22)]` на `:4382` и закрывает файл. Check-cfg добавлен на `core/Cargo.toml:87`, сразу после флага A. Дельта Std от `591175803b` — только эти два места (+740 строк). Файл A (blob `30804713…`) — побайтный префикс нового, как и файлы `14a5a7322a`, `e8e8af6d3b`, `88d05a138c`, `87cc0db517`, `0b3f4a9043` и `7fa6113ff5`. Модуль `n17_n30_first` и все прежние корни не изменены. Runtime, контракты, `smallsort.rs` `0b77c3dbb3b767ba35281a2a686aa477ff1344c5`, `ptr/mod.rs` `9220ac5ab6…` и `rev2_u64_n13.rs` `47c129a11d…` совпадают на всех восьми ревизиях. Blob модуля `c2eff4db06dd1efba8b9bd606023ec7eddae21ef`, `core/Cargo.toml` `092a74e895e55c7b30c85814aa98fa2eaa905d3a`. [Модуль](/root/verify-rust-std-rev2-gen-stable-n19-n22-w11/library/core/src/slice/sort/shared/smallsort/verify/rev2_gen_stable_n16_pilot.rs:4382)

**Видимость.** Модуль импортирует `super::super::super::{StableSmallSortTypeImpl, UnstableSmallSortTypeImpl}` и `super::*` (`:4384–4385`), так же как скомпилированные в A `n17_n30_first` и в N31 `n31_closure`. Оба трейта `pub(crate)` в `smallsort.rs:20` и `:87`. Из родителя приходят приватные `Wide`, `same_wide`, `wide_less` (`:17–45`), импорт `u64_less` (`:3–7`), `MaybeUninit` и `kani` (`:8–13`). Дочерний модуль видит приватные элементы родителя. `merge_up`, `merge_down`, `ptr` и `ub_checks` модулю не нужны. Свои канарейки `U64_LEFT`/`U64_RIGHT` и элементы с суффиксом длины объявлены внутри модуля: `LEFT_N22`, `RIGHT_N22`, `input_record_n22`, `INPUT_N22`, `EXPECTED_N22`, `CORRUPTED_N22`, `observe_n22`, `U64_INPUT_N22`, `stable_u64_mask_n22`, так же для N21, N20 и N19. Одноимённые элементы A приватны в `n17_n30_first`, суффиксы N19–N22 там не встречаются. Каждое имя корня встречается в файле один раз. Рендер прошёл rustfmt без изменений. Видимость проверена статически по исходнику. Нативной компиляции модуля на этой стадии не было.

Все selectors начинаются с `slice::sort::shared::smallsort::verify::rev2_gen_stable_n16_pilot::n19_n22::`. Roster заморожен в порядке задания.

| Слот / суффикс selector | Корень | Единственный отказ | Latest start |
| --- | --- | --- | --- |
| `GEN-N22-WIDE-WITNESS-CORRUPT` / `gen_n22_wide_witness_literal_corrupt` | `:4491` | `GEN_N22_WIDE_STABLE_EQUAL_KEYS` на `:4524:9` | 71:00 |
| `GEN-N22-STABLE-U64-WITNESS-CORRUPT` / `gen_n22_stable_u64_witness_literal_corrupt` | `:4547` | `GEN_N22_STABLE_U64_MULTIPLICITY` на `:4574:9` | 74:25 |
| `GEN-N21-WIDE-WITNESS-CORRUPT` / `gen_n21_wide_witness_literal_corrupt` | `:4675` | `GEN_N21_WIDE_STABLE_EQUAL_KEYS` на `:4708:9` | 77:50 |
| `GEN-N21-STABLE-U64-WITNESS-CORRUPT` / `gen_n21_stable_u64_witness_literal_corrupt` | `:4731` | `GEN_N21_STABLE_U64_MULTIPLICITY` на `:4758:9` | 81:15 |
| `GEN-N20-WIDE-WITNESS-CORRUPT` / `gen_n20_wide_witness_literal_corrupt` | `:4856` | `GEN_N20_WIDE_STABLE_EQUAL_KEYS` на `:4889:9` | 84:40 |
| `GEN-N20-STABLE-U64-WITNESS-CORRUPT` / `gen_n20_stable_u64_witness_literal_corrupt` | `:4912` | `GEN_N20_STABLE_U64_MULTIPLICITY` на `:4939:9` | 88:05 |
| `GEN-N19-WIDE-WITNESS-CORRUPT` / `gen_n19_wide_witness_literal_corrupt` | `:5034` | `GEN_N19_WIDE_STABLE_EQUAL_KEYS` на `:5067:9` | 91:30 |
| `GEN-N19-STABLE-U64-WITNESS-CORRUPT` / `gen_n19_stable_u64_witness_literal_corrupt` | `:5090` | `GEN_N19_STABLE_U64_MULTIPLICITY` на `:5117:9` | 94:55 |

### Литеральные входы и точные посты

В каждом корне `m=⌊N/2⌋`, `r=N−m`, активный срез `S=v[1..N+1]` в V(N+2), канарейки `v[0]` и `v[N+1]`. Вход полностью литеральный. Нет `kani::any`, `kani::assume`, stubs, Replace, подмен merge, `unsafe`, `ptr::` и изменений runtime. Компараторы те же, что в A: `u64_less` с полным числовым `<` и `wide_less` только по ключу. Каждая проверка после порчи следует за фактическим возвратом.

| N, m+r | Stable u64: единиц, маска до → после | Wide: нулевые метки, обмен | Fill u64 L/R | Fill Wide L/R | Центр |
| --- | --- | --- | --- | --- | --- |
| 22, 11+11 | 14, `0x003f_ff00` → `0x003f_ff80` | `[1,3,12,14]`, метки 3 и 12 | 3 / 3 | 7 / 7 | нет |
| 21, 10+11 | 13, `0x001f_ff00` → `0x001f_ff80` | `[1,3,11,13]`, метки 3 и 11 | 2 / 3 | 6 / 7 | ранг 10 → `S[10]` |
| 20, 10+10 | 12, `0x000f_ff00` → `0x000f_ff80` | `[1,3,11,13]`, метки 3 и 11 | 2 / 2 | 6 / 6 | нет |
| 19, 9+10 | 11, `0x0007_ff00` → `0x0007_ff80` | `[1,3,10,12]`, метки 3 и 10 | 1 / 2 | 5 / 6 | ранг 9 → `S[9]` |

- **Stable u64.** `<u64 as StableSmallSortTypeImpl>::small_sort(&mut v[1..N+1], &mut scratch, &mut less)` с внешним `[MaybeUninit::<u64>::uninit(); 48]`. Guard `smallsort.rs:286` требует `48 ≥ N+16`, это 38, 37, 36 и 35. Обе половины начинаются `[1,0,1,0,1,0,1,0]` и дополняются единицами до m и r. Всего 8 нулей и `N−8` единиц. До порчи успешны каноничность `{0,1}`, порядок, кратность (`ones == N−8` и `mask.count_ones() == ones`), точная маска и frame `v[0] == U64_LEFT && v[N+1] == U64_RIGHT`. Бит i относится к `S[i]`, наблюдатель читает ровно N позиций. После возврата `v[8] ^= 1u64` (`S[7]`, последний ноль) сохраняет каноничность, порядок и канарейки и даёт новую точную маску `…80`. Единственный отказ — `GEN_N{N}_STABLE_U64_MULTIPLICITY`. Covers 2/2: `REV2_U64_N13_COMPARATOR_CALLED` на `rev2_u64_n13.rs:9:5` и `AFTER_STABLE_N{N}_RETURN`. Гейт `n19_n22_u64_witness_masks` заново выводит число единиц и обе маски из литеральных слов и сверяет их с таблицей пакета.
- **General Wide.** `<Wide as UnstableSmallSortTypeImpl>::small_sort(&mut v[1..N+1], &mut less)`. 24 байта выбирают general с внутренним D48 (`:261–273`, `:308–313`). Обе половины начинаются `[1,0,1,0]` и дополняются единицами. Метка t равна исходной позиции `0..N−1`, payload `0x8000_0000_0000_0100 + t` у всех различен и сравнивается целиком. Канарейки `LEFT_N = {2, N, 0x1111_2222_3333_4444}` и `RIGHT_N = {3, N+1, 0xaaaa_bbbb_cccc_dddd}` отличимы от всех записей. `EXPECTED_N` ставит нулевые метки `[1,3,m+1,m+3]` первыми, остальные по возрастанию. `CORRUPTED_N` фиксирует точный выход после обмена полных `v[2]` и `v[3]` (`S[1]`, `S[2]`): равные нулевые записи с метками 3 и m+1 из разных половин. До порчи успешны порядок, точные записи, устойчивость, `BEFORE_SWAP_PAIR` и frame. После порчи успешны порядок, точные записи согласно `CORRUPTED_N` и frame. Единственный отказ — `GEN_N{N}_WIDE_STABLE_EQUAL_KEYS`. Covers 3/3: `GEN_N16_WIDE_COMPARATOR_CALLED` на `:35:5`, `AFTER_WIDE_N{N}_RETURN` и `GEN_N{N}_WIDE_WITNESS_CROSS_HALF_TIE`. Литеральный гейт заново выводит обе перестановки из `INPUT_N` своей секции. Он проверяет, что обмен сохраняет порядок ключей и создаёт ровно одну инверсию меток среди равных.
- **Ранние возвраты fill — вывод о трассе.** После seed во входе только ключи 1, поэтому по исходнику каждая поздняя вставка возвращается на первом сравнении `:706`, цикл сдвигов `:722` не исполняется. Это вывод о трассе литерального входа, а не нативный замер отдельной ветки. Путь со сдвигом покрывают нативные опоры fill.

### Нативная привязка

- В roster для каждой длины заморожены пять предпроверок `BEFORE_*` и остальные обязательные посты (9 у `u64`, 8 у Wide), covers и единственный `assertion` failure по метке, файлу, строке, колонке и функции. Функция отказа и всех постов — сам корень. Гейт отклоняет selector, пост или отказ другого типа той же длины, другой длины, корней A, N31 и N32.
- Typed-copy нужной мономорфизации: шесть grouped свойств `ptr::copy_nonoverlapping::<u64>` или `<…::Wide>` на `ptr/mod.rs:587:14`. Они взяты из контролей A и совпадают с контролями N31 closure и N32.
- **Source bindings.** Copy sites: actual S8/S4 `smallsort.rs:832–835`, fill `:329:17`, Up `:885:9`, Down `:918:9`. Для N19 и N21 добавлен copy site `:1034:13`, для N20 и N22 нечётная ветка пропускается. По потоку управления при литеральных нечётных длинах фактический маршрут выполняет копию центра на `:1034`. Нативные typed-copy свойства на `ptr/mod.rs:587:14` имеют общий ID и подтверждают обязательства копирования данной мономорфизации. Они не дают замера исполнения отдельного call site. Гейт отклоняет нечётную длину без `:1034` и чётную с ним.
- `results` требует `FAILED`, exit 1 и единственный failure в regular и stock по ID, location и function. Остальные обязательные проверки, включая safety и выведенные unwind, должны иметь `SUCCESS`. Слот открывают второй отказ, отказ safety или unwind, `UNDETERMINED` по обязательству, `failure_kind=ERROR` и `VERIFIED` exit.
- Самые длинные скалярные проходы — 22 итерации при unwind36, сравнений массивов нет, `memcmp` не вводится.

## Привязка принятого переноса к N19–N22

Каждая будущая строка допуска N19–N22 — составное свидетельство. Нативные опоры перечислены ниже, остальные шаги — помеченные внешние доводы. Перенос принят R1 для N17–N30, здесь он привязан к четырём длинам без изменения довода. Source gate вызывает `request.n17_n30_offline_transfer_map(N)` для N22, N21, N20 и N19. Функция перебирает конечные наборы указательных состояний: окна S8 и fill, шаги fill с источником посылки, отображение дополнения, все `m(m+1)/2` состояний Up и Down (66, 55, 55, 45), все N состояний центра (21, 19) и экстремальные курсоры. **Эта карта проверяет только адресную арифметику.** Корректность переноса держится на доводах по actual телу функций из handoff A, принятых R1. [Перенос A](REV2-GEN-STABLE-N17-N30-FIRST-HANDOFF.md#офлайн-перенос-и-таблица-рёбер) · [Правило композиции](REV2-COMPOSITION-RULE.md)

### Геометрия по длинам

Индексы в записях. D — отдельная D48, V — V(N+2), `S=v+1`.

| N | m+r | u64: S8 dst L/R; tmp L/R | u64: fill L/R; нетронуто | Wide: S4 L/R; fill L/R | Пары, центр |
| --- | --- | --- | --- | --- | --- |
| 22 | 11+11 | `D[0..8)`, `D[11..19)`; `D[22..30)`, `D[30..38)` | `D[8..11)`, `D[19..22)`; `D[38..48)` | `D[0..4)`, `D[11..15)`; `D[4..11)`, `D[15..22)` | 11, нет |
| 21 | 10+11 | `D[0..8)`, `D[10..18)`; `D[21..29)`, `D[29..37)` | `D[8..10)`, `D[18..21)`; `D[37..48)` | `D[0..4)`, `D[10..14)`; `D[4..10)`, `D[14..21)` | 10, ранг 10 |
| 20 | 10+10 | `D[0..8)`, `D[10..18)`; `D[20..28)`, `D[28..36)` | `D[8..10)`, `D[18..20)`; `D[36..48)` | `D[0..4)`, `D[10..14)`; `D[4..10)`, `D[14..20)` | 10, нет |
| 19 | 9+10 | `D[0..8)`, `D[9..17)`; `D[19..27)`, `D[27..35)` | `D[8..9)`, `D[17..19)`; `D[35..48)` | `D[0..4)`, `D[9..13)`; `D[4..9)`, `D[13..19)` | 9, ранг 9 |

Объединение записей seed и fill: у `u64` ровно `D[0..N+16)`, у Wide ровно `D[0..N)`. Merge читает только `D[0..N)`. Up пишет `v[1..m+1)`, Down — `v[N−m+1..N+1)`, центр — `v[m+1]`. Канарейки `v[0]` и `v[N+1]` не пишет ни один шаг.

### Таблица рёбер и координаты ролей

| Ребро | Источник / exact selector | Роли: факт ↔ эталон, сдвиг в записях | Pre → post, frame | Тип |
| --- | --- | --- | --- | --- |
| Диспетчеризация u64 | `smallsort.rs:76–81`, `:286–288`, `:297–307` | внешний D48, `48 ≥ N+16` | → два S8 | чтение исходника |
| Диспетчеризация Wide | `:134–139`, `:213–224`, `:261–273`, `:308–313` | внутренний D48 | → два S4 | чтение исходника |
| S8 слева | `46165159029/1`, `n32_closure::gen_n32_u64_s8_l48_full` | src `S[0..8)` / dst `D[0..8)` / tmp `D[N..N+8)` ↔ `S_ref[0..8)` / `D_ref[0..8)` / `D_ref[32..40)`; tmp `N−32` = −10, −11, −12, −13 | V → `D[0..8)` SORTED с кратностью; пишет только dst и tmp | сдвиг баз, тело `sort8_stable` |
| S8 справа | `46146034746/1`, `n32_pilot::gen_n32_u64_s8_r48_full` | src `S[m..m+8)` / dst `D[m..m+8)` / tmp `D[N+8..N+16)` ↔ `S_ref[16..24)` / `D_ref[16..24)` / `D_ref[40..48)`; src/dst `m−16` = −5, −6, −6, −7, tmp `N−32` | → `D[m..m+8)`; dst не задевает левый выход | то же |
| Wide S4 L/R | `46073528434/1` `close::gen_n16_wide_s4_l48` / `46054351048/1` `gen_n16_wide_s4_r48` | база 0 → 0; база 8 → m, `24(m−8)` байт: +72, +48, +48, +24 | `v[B+1..B+5) → D[B..B+4)`, полные записи и устойчивость | сдвиг базы |
| Wide rel4–7, `B∈{0,m}` | `46054351048/1` rel4, `46073528434/1` `close::…rel{5,6,7}` | правые корни N16 с базы 8: −192 байта к `B=0`, `24(m−8)` к `B=m` | sorted prefix → exact вставка после равных, окно `D[B..=B+R]` | сдвиг, тело `insert_tail` |
| rel8–14 обоих типов | `46146034746/1`, `n32_pilot::gen_n32_{u64,wide}_fill_r48_rel15` | `D[B+j] ↔ D_ref[16+h+j]`, `h=15−R ≥ 5`, `0≤j≤R`, хвост `D_ref[31]` | то же | дополнение ключом 0 |
| m пар Up | `46146034746/1`, `n32_pilot::gen_n32_{u64,wide}_merge_up` | `D[a], D[m+b] → S[k]` ↔ `D_ref[a], D_ref[16+b] → S_ref[k]`; левый 0, правый `m−16`, цель 0 | `a+b=k<m` → `S[k]` и курсоры; V вне цели и весь D | сдвиг ролей с N32 |
| m пар Down | `46146034746/1`, `n32_pilot::gen_n32_{u64,wide}_merge_down` | `D[m−1−c], D[N−1−d] → S[N−1−k]` ↔ `D_ref[15−c], D_ref[31−d] → S_ref[31−k]`; левый `m−16`, правый и цель `N−32` | `c+d=k<m` → `S[N−1−k]` и курсоры; то же | сдвиг ролей с N32 |
| Центр u64, N19/N21 | `46195499341/1`, `n31_closure::gen_n31_u64_odd_center` | левые курсоры и `left_end` со смещением 0; правые курсоры фактически на `30−2m` записей ниже эталона: 12 у N19, 10 у N21; цель `S[m] ↔ S_ref[15]` | остаток ранга m → `S[m]`, оба конца `:1042`; V кроме `v[m+1]`, весь D | транскрипция `:1027–1036` |
| Центр Wide, N19/N21 | `46186078621/1`, `n31_pilot::gen_n31_wide_odd_center` | то же | то же | то же |
| Конец пар, N20/N22 | `:1031`, `:1042` | `a+c=m`, `b+d=r=m` | оба равенства сразу после m пар | внешний вывод |
| Ранги | §1 правила композиции | порядок `(key, исходная позиция)`, tie Up влево `:883`, Down вправо `:916` | ранги `0..m−1` и `N−m..N−1`, при нечётном N ранг m | внешний составной шаг |
| Инициализация `D[0..N)` | seed и fill выше | объединение окон записи | все N записей записаны до `:342` | внешний вывод при uninit OFF |
| Нормальный возврат | `:1042`, `:342–347` | — | нет panic, `mem::forget` на `:347`, канарейки целы | внешний вывод |
| Контроль своей длины | эта job, восемь `*_witness_literal_corrupt` | — | литеральный вход → точный пост, один назначенный отказ | нативный различающий, **ещё не измерен** |

- **Fill по шагам.** Слева до `R=m−1`, справа до `R=r−1`, максимум 10. Своего rel15 нет ни на одной длине, у каждого шага `h ≥ 5`. Списки шагов: u64 слева 8–10, 8–9, 8–9, 8; справа 8–10, 8–10, 8–9, 8–9. Wide слева 4–10, 4–9, 4–9, 4–8; справа 4–10, 4–10, 4–9, 4–9. Sorted для первого шага даёт `SORTED` S8 или exact пост S4, далее — пост предыдущего шага. Переход rel7→rel8 у Wide берёт exact пост rel7 N16 на той же базе. Каждый шаг инициализирует ровно `D[B+R]`.
- **Up/Down, домен и границы.** Для всех `k<m` и `a,c ≤ k` левые чтения лежат в `D[0..m)`, правые в `D[m..N)`, так как `a,b,c,d ≤ k ≤ m−1 ≤ r−1`. `k<m ≤ 11` — поддомен `k<16` Check N32. Цели Up `S[0..m)` и Down `S[N−m..N)` не пересекаются, у N19/N21 между ними остаётся `S[m]`. Результаты `add` у Up не выходят за `D+2m ≤ D+N ≤ D+22`, `dst.sub(1)` у Down не опускается ниже `S+r−1 ≥ S+9`.
- **Крайние курсоры после последней пары.** Up левый достигает `D+m`, это база правой половины. Up правый достигает `D+2m`: у N20/N22 это one-past `D[0..N)`, у N19/N21 — последняя правая запись `D[N−1]`. Down левый достигает `D−1` через `wrapping_sub`. Down правый опускается до `D+N−1−m`: у N20/N22 это `D+m−1`, у N19/N21 это `D+m`. Как принято в R1, код сравнивает только `left` с `left_end` и `right` с `right_end` (`:1031–1042`). Совпадение адресов разных ролей ни в одном сравнении не участвует, `D−1` не разыменовывается.
- **Центр N19/N21.** Левый остаток: `c=m−1−a`, `d=1+a`, источник `D[a]`, домен `0≤a<m` ⊂ `a≤14`. Правый остаток: `c=m−a`, `d=a`, источник `D[2m−a]` в `D[m..N)`, домен `0≤a≤m` ⊂ `a≤15`. Эталон N31 берётся с теми же a и стороной остатка. `:1032` сравнивает только `left < left_end`, у обоих смещение в факте и эталоне одно. `:1042` сравнивает внутри ролей, поэтому общий сдвиг правых курсоров равенства не меняет. Применение транскрипции в фактическом цикле — внешний довод. Гейт транскрипции N31 по-прежнему идёт на своих ревизиях `0b3f4a9043` и `7fa6113ff5`.
- **Чётные N20/N22.** Ветка `:1031` не исполняется. По ранговому доводу после m пар Up записал ранги `0..m−1`, Down — `m..N−1`. Отсюда `a+c=m`, `b+d=r=m`, `left=left_end`, `right=right_end`, и `:1042` проходит сразу.
- **Индукция по рангам и инициализация.** Ранговая композиция остаётся внешним составным шагом по §1 правила композиции. Инициализация читаемого `D[0..N)` перед merge — внешний вывод из окон seed и fill при uninit/validity OFF. Ни то, ни другое не измеряется нативными опорами или контролями.

### Сверка §2

- **Исходник.** На всех восьми Std (`14a5a7322a`, `e8e8af6d3b`, `88d05a138c`, `87cc0db517`, `0b3f4a9043`, `7fa6113ff5`, `591175803b`, `6403a199aa`) совпадают `smallsort.rs` `0b77c3dbb3`, `ptr/mod.rs` `9220ac5ab6` и `rev2_u64_n13.rs` `47c129a11d`. Файл каждой ревизии — побайтный префикс целевого.
- **Мономорфизации.** Опоры и контроли используют те же `u64_less` и `wide_less` и те же `copy_nonoverlapping::<u64>` и `<…::Wide>`. Stable опирается на свои Up/Down/центр `u64`, Wide — на свои.
- **Cfg.** Набор вырос с 27 флагов N16 до 39 только добавлением гейтов `kani_smallsort_rev2_gen_stable_*`. `smallsort.rs` ни один из них не использует.
- **Пины и профиль.** У опор и пакета одинаковы Kani `9834c96ce9`, CBMC 6.11.0/CaDiCaL, OB12, unwind36, jobs=1, `--no-assert-contracts`, regular и stock export, uninit/validity OFF.
- **Receipts опор.** Все 16 receipts заново сверены по своим индексам. Размеры и SHA-256 всех членов совпали (26, 29, 29, 17, 17 и 23). У каждого `VERIFIED/MATCHED`, exit 0, OB12, unwind36, пустой Replace, проекция `COMPLETE`, receipt вовремя. У корней N32 и N31 `stdout_delivery=STOCK_PIPE`, прогоны N16 шли до relay.

| Опора | Run/attempt, Std | Exact суффикс в `rev2_gen_stable_n16_pilot::` | VT, с |
| --- | --- | --- | ---: |
| u64 S8 L FULL | `46165159029/1`, `87cc0db517` | `n32_closure::gen_n32_u64_s8_l48_full` | 58,2 |
| u64 S8 R FULL | `46146034746/1`, `88d05a138c` | `n32_pilot::gen_n32_u64_s8_r48_full` | 77,2 |
| Wide S4 L / R | `46073528434/1`, `e8e8af6d3b` / `46054351048/1`, `14a5a7322a` | `close::gen_n16_wide_s4_l48` / `gen_n16_wide_s4_r48` | 26,6 / 34,1 |
| Wide rel4 / rel5–7 | `46054351048/1` / `46073528434/1` | `gen_n16_wide_fill_r48_rel4` / `close::gen_n16_wide_fill_r48_rel{5,6,7}` | 20,0 / 13,8–17,9 |
| rel15 u64 / Wide | `46146034746/1` | `n32_pilot::gen_n32_{u64,wide}_fill_r48_rel15` | 14,3 / 46,3 |
| Up/Down u64 | `46146034746/1` | Check `n32_pilot::gen_n32_u64_merge_{up,down}` → `actual_merge_{up,down}_u64_n32` | 40,3 / 36,3 |
| Up/Down Wide | `46146034746/1` | Check `n32_pilot::gen_n32_wide_merge_{up,down}` → `actual_merge_{up,down}_wide_n32` | 98,3 / 102,2 |
| Центр Wide | `46186078621/1`, `0b3f4a9043` | Check `n31_pilot::gen_n31_wide_odd_center` → `transcribed_odd_center_wide_n31` | 48,9 |
| Центр u64 | `46195499341/1`, `7fa6113ff5` | Check `n31_closure::gen_n31_u64_odd_center` → `transcribed_odd_center_u64_n31` | 30,2 |

Новых Check принятый перенос не требует. Если ревью отклонит привязку какой-либо роли к N19–N22, следующий шаг по плану — точный Check этой роли на своей длине. Решение о нём принимается до dispatch.

## Профиль, argv и часы

Одна Ubuntu 24.04 X64 job до 120 мин. Stock Kani `9834c96ce90ff57d8495416530b080dc3d52ce25` / tree `938e9932cb2127239afb4f093f6302652c053398`, CBMC 6.11.0/CaDiCaL 3.0.0, OB12, unwind36, `--exact --jobs=1 --no-assert-contracts`, прежние `-Z`, regular и stock export. Uninit и validity выключены. На корень **120 с VT, 180 с cold wall, 4 GiB group RSS**, резерв ОС 2 GiB. Все восемь строк используют 39 флагов cfg, cfg-off опускает последний.

```bash
"$tool/scripts/kani" verify-std -Z unstable-options -Z function-contracts \
  -Z mem-predicates -Z float-lib -Z c-ffi -Z loop-contracts -Z quantifiers -Z stubbing \
  --no-assert-contracts --harness "$selector" --exact --jobs=1 --output-format=regular \
  -Z export-json --export-json "$slot/export.json" --verbose \
  --target-dir "$slot/kani-target" "$std/library" --cbmc-args --object-bits 12
```

Тест сверяет argv всех восьми строк с argv exact Check `GEN-N32-WIDE-MERGE-DOWN` пилота N32 `46146034746/1` с точностью до selector и каталога слота. `RUSTFLAGS` — 34 флага пилота N32 плюс гейты N32 closure, N31 pilot, N31 closure, `kani_smallsort_rev2_gen_stable_n17_n30_first` и `kani_smallsort_rev2_gen_stable_n19_n22`. PATH всех стадий штатный. Каждая строка несёт `stdout_delivery=STOCK_PIPE`, `STDOUT_RELAY.slot=None`. Блок relay и байты `cbmc_relay.py` заморожены. `measure_slot` отказывает слоту `STOCK_PIPE`, если relay назовёт его (`NOT_STARTED/STDOUT_DELIVERY_CONFLICT`). Машинерия relay тестируется на исторической строке Wide closure N32. Relay возможен только отдельным решением по измеренному на том же корне превышению из-за перекрытия вывода, с запасом у CBMC и явной меткой доставки.

| Стадия | Дедлайн от начала job | Лимит |
| --- | --- | --- |
| Prepare: ранний cfg-on compile preflight, первые rustc diagnostics, два последовательных discovery list (cap 10 GiB) | 70:00 | Внешний timeout 72 мин |
| Identity gate и latest start `GEN-N22-WIDE-WITNESS-CORRUPT` | 71:00 | До 60 с с начала measure |
| Latest starts остальных семи | 74:25, 77:50, 81:15, 84:40, 88:05, 91:30, 94:55 | Окна по 205 с |
| Конец окон | 98:20 | `slots_seconds=1640` |
| Финальная аттестация | 100:20 | Measure 30:25 с журналом, внешний 33 мин |
| Finish и upload-gate | 105:15 | 5 с запаса на запуск upload |
| Upload | 112:20 | Внешние 7 мин |
| План с резервом | 118:20 | Job 120 мин |

Часы не изменены относительно A: `LIMITS` request (`setup_seconds=4200`, `job_seconds=7200`, `planned_job_seconds=7100`, `slots_seconds=1640`), latest starts `4260/4465/4670/4875/5080/5285/5490/5695`, `run.MEASURE_SECONDS=1825` и timeouts workflow (job 120, pins 10, prepare 72, measure 33 мин). Тесты сверяют абсолютные границы от эпохи 60 с: окна до 5960, аттестация 6080, finish 6800, публикация receipts 6375, резерв 7160, job 7260. Сохранены caps публикации 4/96 MiB, раздельные cold targets, запись исхода до проекции, дедлайн receipt, checkpoint, подтверждённый reap до следующего слота и финальная сверка индекса. При cutoff receipt сохраняет фазу, первую доступную CNF, VT/cold, групповой и CBMC RSS, census по PID и PSS с оговоркой Linux TID, а также исходы пригодных слотов. `slot_diagnoses` оценивает каждый слот, `type_diagnoses` — `STABLE_U64` и `GENERAL_WIDE` по четырём слотам, `length_diagnoses` — каждую из N22, N21, N20 и N19 по её двум слотам. Итог `GEN_STABLE_N19_N22_WITHIN_PROFILE` требует восемь ожидаемых `MATCHED`, полные своевременные receipts и аттестацию `COMPLETE`, иначе `GEN_STABLE_N19_N22_OPEN`. Пригодные слоты, пары и длины сохраняют свои исходы и измерения при `OPEN` другой длины или типа.

## Discovery

Cfg-off содержит 212 исторических записей, в том числе восемь корней A. Cfg-on добавляет ровно восемь plain Proof с пустыми targets, всего 220. Активны только восемь строк в порядке таблицы. Discovery отклоняет на месте строки N19–N22:

- контроли A, N31 и N32 и Check N31 closure;
- Check на месте plain;
- selector другой длины или модулей `n17_n30_first`, `n31_closure`, `n32_closure`;
- перестановку длин или типов, неполный или удвоенный roster;
- потерю любого исторического корня, включая восемь корней A.

Roster A закреплён digest `e90c7e44…` и сверяется на своей ревизии `591175803b` вместе с рендером, литералами четырёх длин A, transfer map и copy sites. Прежние roster сохраняют свои digest.

## Численный риск

| Слоты | Ориентир A, `46206463745/1` | Риск |
| --- | --- | --- |
| Wide N22, N21, N20, N19 | Wide N18 15,6 с VT / 50,4 с cold, N29 25,0 / 59,4 | низкий: длины лежат между измеренными N18 и N29 |
| Stable u64 N22, N21, N20, N19 | u64 N18 16,0 / 50,1, N29 23,2 / 57,3 | низкий |

Максимум A — 25,6 с VT, 59,7 с cold и 2 761 420 KiB группового RSS. Эти числа не задают верхней границы для другой длины. Раздельные слоты локализуют превышение. Повтор, relay и изменение состава — только по новому решению координатора.

## Валидация

- **Std.** Rustfmt `nightly-2026-11-19` (`1.12.0-nightly 65ce8611fe`, `style_edition=2024`, `use_small_heuristics=Max`, `skip_children`) оставил blob `c2eff4db` без изменений. Тот же запуск оставил без изменений и файл A. Контрольная порча форматирования тем же rustfmt исправляется. `Cargo.toml` разобран как TOML, `git diff --check` пройден. Кроме модуля и одной строки check-cfg, Std не менялся.
- **Рендер.** Функции A обобщены по пакету (`literal_package_module_text`, `check_literal_package_source`, `check_literal_package_copy_sites`), обёртки `n17_n30_*` сохранены. Рендер A побайтно прежний, его гейт проходит на `591175803b`. Рендеры N10/N12/N14/N16/N31/N32 и их фикстуры не менялись.
- **Source gate на реальном Std.** `request.load(verify_bundle=True)` прошёл. `check_overlay_layout` проверил 43 commit/tree/parent и append-only слои до A → N19–N22. Новый слой меняет только `Cargo.toml` и модуль, ровно одно объявление, файл заканчивается модулем. `check_source_bindings` прошёл на 2 046 координатах (151 новая). Прошли все `check_native_coordinates`: A на `591175803b`, новый модуль на `6403a199aa` с рендером, литеральными гейтами четырёх длин, масками, transfer map и copy sites. `results._validate_rows` принял оба roster.
- **Синтетика, источник.** Гейт рендера отклонил 22 мутации модуля, потерянное объявление, хвост после модуля и обмен N20/N19 местами. Среди мутаций:
  - длина и тип: срез `v[1..24]` у u64 N22, `UnstableSmallSortTypeImpl` у u64 N19, `StableSmallSortTypeImpl` у Wide N20, срез `v[1..22]` у Wide N22, длина `U64_INPUT_N20`, вход N20 в корне N21;
  - scratch 37 при guard 38 у N22;
  - порча и посты: flip `v[9]`, маска, число единиц, пара обмена, обмен `v[3]`/`v[4]`, frame канарейки;
  - пропуски: `BEFORE_MASK`, `AFTER_FRAME`, cover cross-half tie и cover возврата; метка отказа другой длины (N21 в секции N22, N30 в секции N22), второй assertion после отказа, `kani::assume`, unwind16.

  Литеральный гейт отдельно отклоняет перенос нулевой записи, сдвинутую канарейку, обмен `v[3]`/`v[4]` и потерю конца секции. Маски отклоняют flip `S[8]`, чужой seed, длину другого пакета и испорченную таблицу. Файл A без модуля B отклоняется как потерянное объявление, файл B — гейтом A как не закрывающий файл.
- **Синтетика, координаты и проекция.** Координатный гейт отклоняет нечётную длину без `:1034`, чётную с `:1034`, неполные sites и sites контролей N31. Отклоняются сдвиг строки отказа, колонка, функция и метка отказа, сдвиг u64-компаратора, потерянная строка, selector корня A или другого типа той же длины, чужие посты и весь roster A на месте B. `results` для всех восьми строк отклоняет потерю typed-copy, каждого поста и cover, `UNREACHABLE` и `UNDETERMINED` у unwind, второй отказ, отказ safety или unwind, `failure_kind=ERROR`, расхождение regular/stock по описанию, строке или ID, VERIFIED exit, `STDOUT_RELAY`, `copy_back`. Отказ, selector, тип копии и sites любой другой строки пакета, строк A, контролей N31 и N32 не принимаются.
- **Профиль.** Relay-запись или receipt не `STOCK_PIPE` снимают только свой слот. Смена delivery в корне меняет digest roster, с пересчитанными digest её отклоняет `load()`. Relay, названный для любого слота пакета, A, N31 closure или пилота, даёт отказ load или `STDOUT_DELIVERY_CONFLICT`. Изменённый исторический roster A (selector, delivery, cfg или строка отказа) и roster A на месте активного отклоняются. Просроченный receipt, превышение VT, cold или RSS, неверный exit, неполная проекция, неподтверждённый reap, поздняя аттестация и поздний upload оставляют слот `OPEN`. Отдельный `OPEN` слот не снимает `WITHIN_PROFILE` семи других слотов, другого типа и трёх других длин. Контроли A, N31/N32 и слот другой длины не заменяют строку пакета в итоге.
- **Trigger.** На точном detached trigger `e6af6c30a7` прошли `pins`, `sources`, `finish`, `upload-gate` и `upload-check`. `sources` шёл на свежем depth-2 Std из `dab03cf510` (shallow boundary `1d2706e31f`, refs нет) и depth-2 Kani `9834c96ce9`: bundle verify, один `HEAD`, unbundle, цепочка из 43 звеньев, layout, bindings и coordinates. `finish` дал восемь `NOT_STARTED` и диагноз `GEN_STABLE_N19_N22_OPEN` по обоим типам и всем длинам. Pins отклонил tree A `08465fa196`, нулевой и некорректный pin. Как и в прошлых пакетах, локально submodules не инициализированы, поэтому только в `sources` identity Std и Kani вызывалась без списка submodules. YAML разобран с проверкой уникальных ключей (job 120, pins 10, prepare 72, measure 33 мин), блоки `run` прошли `bash -n`, `git diff --check` пройден.
- **Suite.** 221 тест последовательно на свежем depth-2 clone trigger `e6af6c30a7` с лимитом 150 с на запуск. Обычная шкала — 221/221 за 116,3 с, старт с 1 с — за 116,9 с, с 5 с — за 117,3 с, с 60 с — за 117,3 с, вместе около 7,9 мин на этой машине. В A было 213. Запас до 150 с — 32 с на самом медленном запуске этой машины. На CI шаг pins с suite из 205 тестов на четырёх шкалах занял 112 с (run `46195499341`). Новые тесты: фикстура и литералы B, transfer map четырёх длин, мутации источника, координаты и copy sites, layout поверх A, исторический roster A, контроли B в `results`. Тест частичного receipt использует cap 4 MiB вместо 3 MiB, потому что копия request выросла до 1,9 MiB; боевые caps 4/96 MiB не менялись. Тесты дедлайнов используют подставные часы и не зависят от аптайма.
- Локальная стадия обошлась без Cargo, rustc, Kani, CBMC, Miri, CI, push и изменений Actions variables. Коммиты Std, Control и trigger имеют `[skip ci]` и author/committer `Tiramisu-Cake <igkharin@gmail.com>`, без Co-Authored-By, в сообщениях нет решётки перед цифрой. Временные клоны suite и checkout Std/Kani trigger-теста удалены, остался только detached `control`.

NOT_RUN: rustc/Kani/CBMC и нативная компиляция модуля; собственные контроли N19–N22.

## Дальше

Независимое ревью пакета (`smallsort-reviewer`): литералы и посты четырёх длин, видимость модуля, привязка принятого переноса к N19–N22. Затем отдельный GO координатора: установка tree variable `CH8_REV2_GEN_STABLE_N19_N22_TRIGGER_TREE=c182b18630b51607c5a9f7e97af1b9c5f1b59157` и новый trigger с этим tree и sole parent `467af9cb8d`.
