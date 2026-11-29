# REV2 · пакет C для general Wide и stable u64 на N23–N26

**Pane 11 (Claude Code), новая стадия (`/new`).** Подготовь один Ubuntu-пакет до `READY_FOR_REVIEW`. Восемь singleton на штатном pipe, по одному фактическому контролю stable `u64` и general Wide на каждой из длин N23–N26. Перенос опор принят в части B ревью R1 A. Для каждой новой строки нужны внешняя ранговая композиция по §1, привязка по §2 и собственный нативный `MATCHED` контроль. Item 2, `proof_credit=NONE`, `go=NOT_GRANTED`. [План](REV2-GEN-STABLE-N17-N30-PLAN.md) · [Принятые переносы](REV2-GEN-STABLE-N17-N30-FIRST-REVIEW.md)

**База — принятые Std и Control пакета B.** Их точные commit/tree возьми из проверенного handoff B и укажи в handoff C. Заготовки литералов и проверок можно подготовить заранее по форме B. Пины, bundle и исторический roster замораживаются после выбора финальных B-коммитов. После результата B учти замечания, относящиеся к C. [Задание B](REV2-GEN-STABLE-N19-N22-TASK.md)

Отдельные worktrees поверх B. Дополни `rev2_gen_stable_n16_pilot.rs` модулем `n23_n26` под `kani_smallsort_rev2_gen_stable_n23_n26` с соответствующим check-cfg. Сохрани runtime и весь старый модуль побайтным префиксом. Префикс exact selectors `slice::sort::shared::smallsort::verify::rev2_gen_stable_n16_pilot::n23_n26::`. Проверь видимость импортов.

| Слот | Суффикс selector | Latest start |
| --- | --- | --- |
| `GEN-N26-WIDE-WITNESS-CORRUPT` | `gen_n26_wide_witness_literal_corrupt` | 71:00 |
| `GEN-N26-STABLE-U64-WITNESS-CORRUPT` | `gen_n26_stable_u64_witness_literal_corrupt` | 74:25 |
| `GEN-N25-WIDE-WITNESS-CORRUPT` | `gen_n25_wide_witness_literal_corrupt` | 77:50 |
| `GEN-N25-STABLE-U64-WITNESS-CORRUPT` | `gen_n25_stable_u64_witness_literal_corrupt` | 81:15 |
| `GEN-N24-WIDE-WITNESS-CORRUPT` | `gen_n24_wide_witness_literal_corrupt` | 84:40 |
| `GEN-N24-STABLE-U64-WITNESS-CORRUPT` | `gen_n24_stable_u64_witness_literal_corrupt` | 88:05 |
| `GEN-N23-WIDE-WITNESS-CORRUPT` | `gen_n23_wide_witness_literal_corrupt` | 91:30 |
| `GEN-N23-STABLE-U64-WITNESS-CORRUPT` | `gen_n23_stable_u64_witness_literal_corrupt` | 94:55 |

Восемь plain Proof с пустыми target и Replace. Ожидание `FAILED/MATCHED`, exit 1 и единственный `assertion` failure `GEN_N{N}_STABLE_U64_MULTIPLICITY` или `GEN_N{N}_WIDE_STABLE_EQUAL_KEYS`. Собственный литеральный вход на каждую пару длина/тип. Срез `S=v[1..N+1]` в V(N+2), канарейки `v[0]` и `v[N+1]`, половины m и r. Используй те же actual trait-входы и компараторы. У stable внешний uninit D48, Wide выбирает general с внутренним D48.

| N и половины | Stable u64, маски до и после порчи | Wide, нулевые метки в EXPECTED |
| --- | --- | --- |
| 23, 11+12 | `0x007f_ff00→0x007f_ff80`, исходно 15 единиц | `[1,3,12,14]` |
| 24, 12+12 | `0x00ff_ff00→0x00ff_ff80`, исходно 16 единиц | `[1,3,13,15]` |
| 25, 12+13 | `0x01ff_ff00→0x01ff_ff80`, исходно 17 единиц | `[1,3,13,15]` |
| 26, 13+13 | `0x03ff_ff00→0x03ff_ff80`, исходно 18 единиц | `[1,3,14,16]` |

- **Stable u64.** Seed в обеих половинах `[1,0,1,0,1,0,1,0]`, хвосты из единиц. До порчи проверь каноничность, маску, число единиц, порядок и frame. После фактического возврата `v[8] ^= 1u64` (`S[7]`) меняет только кратности полных слов при сохранении каноничности, порядка и frame. Проверь новую маску и нужный отказ. Covers 2/2, компаратор и возврат.
- **General Wide.** Seed `[1,0,1,0]` в обеих половинах, хвосты из единиц. Метки — исходные позиции, payload различимы. Задай точные литеральные EXPECTED и CORRUPTED и проверяй все поля скалярно. После фактического возврата меняются полные `v[2]` и `v[3]`, нулевые метки 3 и `m+1` из разных половин. До порчи проверяются порядок, точные записи, устойчивость, факт пары и frame. После обмена порядок, точные записи по CORRUPTED и frame остаются успешны. Covers 3/3, компаратор, возврат и cross-half tie.
- **Исходник и нативные свойства.** Сверь исходные операции S8/S4, fill и Up/Down, parity и длину. Вывод по потоку управления ставит `smallsort.rs:1034:13` в маршрут N23/N25, у N24/N26 нечётная ветка пропускается. Typed-copy на `ptr/mod.rs:587:14` проверяет группы по ID мономорфизации, без отдельного замера исполнения каждой строки. То же различие соблюдай для раннего возврата fill. Зафиксируй `SUCCESS` обязательных предпроверок и постов, кроме одного отказа, точный ID/Location/function, выведенные unwind и покрытие в regular/stock. Отсутствие extra failure и `failure_kind=ERROR` обязательно. Все скалярные проходы укладываются в unwind36. [Замечание R1 A](REV2-GEN-STABLE-N17-N30-FIRST-REVIEW.md)

Для четырёх длин приложи к handoff карту S8 src/dst/tmp и Wide S4/rel4–7 с базы 8 на 0/m (справа сдвиги +72/+96/+96/+120 байт для N23/N24/N25/N26). Rel8–14 свяжи с правым rel15 N32 через дополнение, на каждой половине заканчивай по её длине, передавая sorted prefix из предыдущего поста. Для Up/Down примени ролевые адресные сдвиги из N32 и домен `k<m`. Для N23/N25 свяжи центр N31 с теми же a и стороной остатка, правый эталонный сдвиг 8 и 6 записей соответственно. У N24/N26 обоснуй конечные курсоры после m пар. Пометь инициализацию при uninit OFF и нормальный возврат как внешние выводы. Сверь blobs, мономорфизации, cfg и receipts опор. Новых Check в принятой схеме нет. [Карта и доказательство](REV2-GEN-STABLE-N17-N30-PLAN.md)

## Control и сдача

- Ubuntu 24.04 X64, stock Kani `9834c96ce90ff57d8495416530b080dc3d52ce25` / tree `938e9932cb2127239afb4f093f6302652c053398`, CBMC 6.11.0/CaDiCaL 3.0.0, OB12, unwind36, `--exact --jobs=1 --no-assert-contracts`, прежние `-Z` и проверки, regular/stock export, uninit/validity OFF. **120 с VT / 180 с cold / 4 GiB группового RSS**, резерв ОС 2 GiB. Все восемь `STOCK_PIPE`, relay выключен. Сохраняй фазу, CNF, VT/cold, групповую память и CBMC RSS и PSS, а при cutoff пригодные исходы других слотов. Отдельное решение о relay возможно при подтверждённом превышении на том же корне из-за перекрытия памяти вывода, с запасом у CBMC и явной меткой доставки.
- Job 120 мин, prepare 70:00 / внешний 72 мин. Compile preflight и первые rustc diagnostics перед двумя последовательными discovery list с cap 10 GiB. Identity до 71:00, восемь окон по 205 с до 98:20, аттестация до 100:20. Measure 30:25 с журналом / 33 мин внешний. Finish/upload-gate до 105:15, upload до 112:20, план с резервом 118:20. Сохрани caps 4/96 MiB, отдельные cold targets, исход до проекции, дедлайн receipt, checkpoint, reap и сверку индекса.
- При принятом roster B discovery cfg-off содержит 220 исторических записей, cfg-on ровно восемь новых plain Proof, всего 228. Ожидаются 40 cfg при одном новом флаге поверх B. Сверь числа по утверждённой базе B. Заморозь SHA-256 request, roster, bindings и overlay bundle от `dab03cf510df5c35141cde49f1368b1242f5035e`. Независимый tree pin `CH8_REV2_GEN_STABLE_N23_N26_TRIGGER_TREE`, прежние guards fork `Tiramisu-Cake/kani`, push/ref `refs/heads/uninit-ci/ch8-q-pilot-v1`, attempt 1 и payload. Review-trigger tree равен Control, sole parent `467af9cb8dba0e3be78a8d7d07672a1943c4806b`. `GEN_STABLE_N23_N26_WITHIN_PROFILE` требует 8 `MATCHED`, полные своевременные receipts и аттестацию `COMPLETE`.
- Проверь Rust-видимость, литералы, bindings, append-only, rustfmt `nightly-2026-11-19`, TOML/YAML, `bash -n`, `git diff --check`, shallow bundle и detached trigger. Синтетика проверяет отказы при неверной длине, типе, scratch, parity, порче, guard/frame/cover, втором отказе, неверном ID и site, relay, чужом tree, дрейфе roster, позднем receipt/upload и неподтверждённом reap. Suite последовательно на штатной и свежих шкалах, 150 с на запуск, pins 10 мин. Сохрани тесты дедлайнов на часах без зависимости от аптайма.
- Сдай `REV2-GEN-STABLE-N23-N26-HANDOFF.md` с `READY_FOR_REVIEW`, `go=NOT_GRANTED`, `proof_credit=NONE`, exact argv, картой рёбер и координат, проверками, часами, полными commit/tree/parent базы B, Std/Control/review-trigger C, четырьмя SHA-256 и tree variable. Локально без Cargo, rustc, Kani и CBMC. Без CI, push и изменений Actions variables. Стоп после handoff, затем независимое ревью и отдельный GO.

Все локальные коммиты с `[skip ci]`. Для `commit` и `commit-tree` используй `git -c user.name=Tiramisu-Cake -c user.email=igkharin@gmail.com`, проверь author/committer. В сообщении любого коммита запрещён знак решётки непосредственно перед цифрой. Используй `pr752`, `kani5196`, `issue56`.
