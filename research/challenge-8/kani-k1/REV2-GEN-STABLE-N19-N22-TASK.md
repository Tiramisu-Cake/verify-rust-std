# REV2 · пакет B для general Wide и stable u64 на N19–N22

**Pane 11 (Claude Code), новая стадия (`/new`).** Начинай после сообщения координатора по результату A (`46206463745`). Подготовь до `READY_FOR_REVIEW` один Ubuntu-пакет из восьми последовательных singleton на штатном pipe. Для N19, N20, N21 и N22 нужны собственные контроли фактического stable `u64` и general Wide. Перенос опор принят для всего N17–N30 в части B ревью R1. Ранговая композиция и инициализация `D[0..N]` остаются внешними шагами, каждый допуск требует своего `MATCHED` контроля. Item 2, `proof_credit=NONE`, `go=NOT_GRANTED`. [План и пакеты](REV2-GEN-STABLE-N17-N30-PLAN.md) · [Решение R1](REV2-GEN-STABLE-N17-N30-FIRST-REVIEW.md)

| База | Commit | Tree |
| --- | --- | --- |
| [Std A](/root/verify-rust-std-rev2-gen-stable-n17-n30-first-w11) | `591175803bfeda1757deac7f18fbb6124624a332` | `b28462d826720e21110e1c2632260aa5cd43d2c4` |
| [Control A](/root/kani-rev2-gen-stable-n17-n30-first-control-w11) | `ed790409f6ee34ca35f5b187d211f6bb3af74bf6` | `08465fa19618c78e539b0a9d215d4fd24126d690` |

Отдельные worktrees. Дополни `rev2_gen_stable_n16_pilot.rs` модулем `n19_n22` под `kani_smallsort_rev2_gen_stable_n19_n22` с соответствующим check-cfg. Сохрани runtime, старый модуль побайтным префиксом и все прежние selectors. Префикс новых exact selectors `slice::sort::shared::smallsort::verify::rev2_gen_stable_n16_pilot::n19_n22::`. Воспользуйся формой A и статически проверь видимость импортов и помощников. [Handoff A](REV2-GEN-STABLE-N17-N30-FIRST-HANDOFF.md)

| Слот | Суффикс selector | Latest start |
| --- | --- | --- |
| `GEN-N22-WIDE-WITNESS-CORRUPT` | `gen_n22_wide_witness_literal_corrupt` | 71:00 |
| `GEN-N22-STABLE-U64-WITNESS-CORRUPT` | `gen_n22_stable_u64_witness_literal_corrupt` | 74:25 |
| `GEN-N21-WIDE-WITNESS-CORRUPT` | `gen_n21_wide_witness_literal_corrupt` | 77:50 |
| `GEN-N21-STABLE-U64-WITNESS-CORRUPT` | `gen_n21_stable_u64_witness_literal_corrupt` | 81:15 |
| `GEN-N20-WIDE-WITNESS-CORRUPT` | `gen_n20_wide_witness_literal_corrupt` | 84:40 |
| `GEN-N20-STABLE-U64-WITNESS-CORRUPT` | `gen_n20_stable_u64_witness_literal_corrupt` | 88:05 |
| `GEN-N19-WIDE-WITNESS-CORRUPT` | `gen_n19_wide_witness_literal_corrupt` | 91:30 |
| `GEN-N19-STABLE-U64-WITNESS-CORRUPT` | `gen_n19_stable_u64_witness_literal_corrupt` | 94:55 |

Все восемь — plain Proof с пустыми Check target и Replace. Ожидание `FAILED/MATCHED`, exit 1 и ровно один отказ на назначенной метке. Каждый selector вызывает actual trait на своей литеральной длине, без `kani::any`, `kani::assume`, stubs или подмен merge.

## Входы, посты и привязка

Срез `S=v[1..N+1]` в V(N+2), половины `m=floor(N/2)` и `r=N−m`, две отличимые канарейки `v[0]` и `v[N+1]`. Сохрани `u64_less` и `wide_less` из A. У stable trait внешний `[MaybeUninit::<u64>::uninit(); 48]`, guard `48≥N+16`. У Wide actual unstable trait выбирает general с внутренним D48. После seed хвосты из единиц, все поздние вставки возвращаются на первом сравнении по исходнику.

| N и половины | Stable u64, маски до и после порчи | Wide, нулевые метки в EXPECTED |
| --- | --- | --- |
| 19, 9+10 | `0x0007_ff00→0x0007_ff80`, исходно 11 единиц | `[1,3,10,12]` |
| 20, 10+10 | `0x000f_ff00→0x000f_ff80`, исходно 12 единиц | `[1,3,11,13]` |
| 21, 10+11 | `0x001f_ff00→0x001f_ff80`, исходно 13 единиц | `[1,3,11,13]` |
| 22, 11+11 | `0x003f_ff00→0x003f_ff80`, исходно 14 единиц | `[1,3,12,14]` |

- **Stable u64.** Обе половины начинаются `[1,0,1,0,1,0,1,0]`. До порчи проверь каноничность, точную маску, порядок, число единиц и frame. После actual возврата `v[8] ^= 1u64` (`S[7])) меняет последний ноль. Каноничность, новый exact mask, порядок и frame остаются успешны. Единственный отказ — `GEN_N{N}_STABLE_U64_MULTIPLICITY`. Два covers — компаратор и фактический возврат.
- **General Wide.** Обе половины начинаются `[1,0,1,0]`. Метки равны исходным позициям `0..N−1`, payload отличимы и сравниваются целиком. `EXPECTED` содержит нулевые метки из таблицы и затем остальные по возрастанию. После возврата меняются полные записи `v[2]` и `v[3]` (`S[1]` и `S[2]`), метки 3 и `m+1` из разных половин. `CORRUPTED` фиксирует точный изменённый выход. До порчи успешны порядок, точные записи, устойчивость, факт пары и frame. После порчи успешны порядок, точные записи согласно CORRUPTED и frame. Единственный отказ — `GEN_N{N}_WIDE_STABLE_EQUAL_KEYS`. Три covers — компаратор, возврат и cross-half tie.
- **Source bindings.** Привяжи S8/S4, fill и Up/Down к `smallsort.rs:832–835`, `:329:17`, `:885:9` и `:918:9`. Для N19/N21 добавь copy site `:1034:13`, для N20/N22 нечётная ветка пропускается. Формулировка для handoff и разбора. По потоку управления при литеральных нечётных длинах фактический маршрут выполняет копию центра на `:1034`. Нативные typed-copy свойства на `ptr/mod.rs:587:14` имеют общий ID и подтверждают обязательства копирования данной мономорфизации. Они не дают замера исполнения отдельного call site. Покажи вывод отдельно от regular/stock evidence. Так же пометь ранние возвраты fill как вывод о трассе.
- **Вердикт.** Заморозь все обязательные предпроверки и посты, covers, точные ID/Location/function после rustfmt, шесть grouped typed-copy своего типа и выведенные unwind. В regular и stock нужен один `assertion` failure с ожидаемыми меткой и исходной координатой, при `SUCCESS` остальных обязательных свойств. Второй отказ, `UNDETERMINED` по обязательству или `failure_kind=ERROR` открывают слот. Скалярные наблюдатели и frame, все проходы короче unwind36. [Шаблон и замечание R1](REV2-GEN-STABLE-N17-N30-FIRST-REVIEW.md)

## Привязка принятого переноса на B

Приведи карту для четырёх длин по форме A. У stable S8 левый tmp `D[N..N+8]`, правый `D[N+8..N+16]`, выходы `D[0..8]` и `D[m..m+8]`. У Wide S4 и rel4–7 базы 0/m, правые сдвиги из N16 на +24 и +48 байт при m=9 и 10, +72 при m=11. Rel8–14 применяй до `m−1,r−1` с той же картой дополнения к rel15 N32. Зафиксируй pre/post, bounds, непересечение и frame. Sorted и инициализация нового префикса следуют из seed и предыдущего exact post.

Привяжи Up/Down N32 с доменом `k<m`, смещениями двух ролей, источниками/целями и крайними курсорами. У N19/N21 центр N31 переносится с теми же a и стороной остатка, сдвиг фактических правых курсоров в эталон — `30−2m`, то есть 12 или 10 записей. У N20/N22 оба конца достигаются после m пар. Раздельно запиши индукцию по рангам как внешний шаг по §1 и инициализацию `D[0..N]` как внешний вывод при uninit OFF. Нужна сверка §2 по исходнику, мономорфизациям, cfg, пинам и сохранённым receipts опор. Новых Check принятое решение не требует. В handoff явно обозначь собственный контроль как ещё не измеренный на этапе `READY_FOR_REVIEW`. [Принятый перенос A](REV2-GEN-STABLE-N17-N30-FIRST-REVIEW.md#b-офлайн-перенос) · [Правило композиции](REV2-COMPOSITION-RULE.md)

## Control и сдача

- Ubuntu 24.04 X64, stock Kani `9834c96ce90ff57d8495416530b080dc3d52ce25` / tree `938e9932cb2127239afb4f093f6302652c053398`, CBMC 6.11.0/CaDiCaL 3.0.0, OB12, unwind36, `--exact --jobs=1 --no-assert-contracts`, прежние `-Z` и проверки, regular/stock export, uninit/validity OFF. Пределы **120 с VT / 180 с cold / 4 GiB группового RSS**, резерв ОС 2 GiB. Восемь `STOCK_PIPE`, relay выключен. При cutoff сохраняй фазу, доступную первую CNF, VT/cold, RSS группы и CBMC, данные PID/PSS и исходы пригодных слотов. Relay возможен отдельным решением по измеренному на том же корне превышению из-за перекрытия вывода, с запасом у CBMC и явной меткой доставки.
- Job 120 мин. Prepare 70:00, внешний timeout 72 мин. Ранний cfg-on compile preflight и первые rustc diagnostics перед двумя последовательными discovery list с cap 10 GiB. Identity до 71:00, восемь окон по 205 с до 98:20, аттестация до 100:20. Measure 30:25 с журналом / 33 мин внешний. Finish/upload-gate до 105:15, upload до 112:20, план с резервом 118:20. Сохрани 4/96 MiB caps, раздельные cold targets, запись исхода до проекции, дедлайн receipt, checkpoint, reap перед следующим слотом и сверку индекса. [Профиль A](REV2-GEN-STABLE-N17-N30-FIRST-HANDOFF.md)
- Discovery cfg-off сохраняет 212 исторических записей. Cfg-on добавляет ровно восемь plain Proof, итого 220. Активен только exact roster B, 39 cfg с добавлением нового флага к 38 в A. Закрепи SHA-256 request, roster, source bindings и overlay bundle от `dab03cf510df5c35141cde49f1368b1242f5035e`. Независимый tree pin `CH8_REV2_GEN_STABLE_N19_N22_TRIGGER_TREE`, прежние guards fork `Tiramisu-Cake/kani`, push/ref `refs/heads/uninit-ci/ch8-q-pilot-v1`, attempt 1 и payload. Review-trigger tree равен Control, единственный parent `467af9cb8dba0e3be78a8d7d07672a1943c4806b`. `GEN_STABLE_N19_N22_WITHIN_PROFILE` требует 8 `MATCHED`, полные своевременные receipts и аттестацию `COMPLETE`. Отдельные результаты сохраняются при `OPEN` у другой длины или типа.
- Статически проверь Rust-видимость, append-only и литералы, rustfmt `nightly-2026-11-19`, TOML/YAML, `bash -n`, `git diff --check`, shallow bundle и detached trigger. Синтетика проверяет подмену длины/типа, scratch, среза и порчи, пропуск guard/frame/cover, второй отказ, неверный ID/Location и copy site по чётности, relay, неверный tree, дрейф исторического roster, поздние receipt/upload и неподтверждённый reap. Suite последовательно на штатной и свежих шкалах, 150 с на запуск, pins до 10 мин. Тесты часов без зависимости от аптайма.
- Сдай `REV2-GEN-STABLE-N19-N22-HANDOFF.md` с `READY_FOR_REVIEW`, `go=NOT_GRANTED`, `proof_credit=NONE`, таблицей рёбер и координатами ролей, exact argv, часами, проверками, commit/tree/parent Std, Control и review-trigger, четырьмя полными SHA-256 и именем tree variable. Локально без Cargo, rustc, Kani и CBMC. Без CI, push и изменений Actions variables. Стоп после handoff, затем независимое ревью и отдельный GO координатора.

Все локальные коммиты с `[skip ci]`. Для `commit` и `commit-tree` используй `git -c user.name=Tiramisu-Cake -c user.email=igkharin@gmail.com` и проверь author/committer. В сообщении любого коммита запрещён знак решётки непосредственно перед цифрой. Используй `pr752`, `kani5196`, `issue56`.
