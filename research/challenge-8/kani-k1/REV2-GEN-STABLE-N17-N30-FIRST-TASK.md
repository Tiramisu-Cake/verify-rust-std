# REV2 · первый пакет general Wide и stable u64 на N17–N30

**Pane 11 (Claude Code), новая стадия (`/new`).** Подготовь один Ubuntu-пакет до `READY_FOR_REVIEW`. Восемь singleton на штатном pipe — собственные контроли N30, N29, N17 и N18, по два на длину. Это крайние чётная и нечётная геометрии. Одновременно сдай офлайн-привязку опор для этих четырёх длин и общий довод для интервала. До независимого ревью новый перенос остаётся предложением. Item 2, `proof_credit=NONE`, `go=NOT_GRANTED`. [План N17–N30](REV2-GEN-STABLE-N17-N30-PLAN.md) · [Прецедент N31](REV2-GEN-STABLE-N31-ADMISSION.md)

| База | Commit | Tree |
| --- | --- | --- |
| [Std N31 closure](/root/verify-rust-std-rev2-gen-stable-n31-closure-w11) | `7fa6113ff553c0f4ddfd486d4659cee193734593` | `7df22833f50c23f29a0e2f862ed62c1fd6624b6b` |
| [Control N31 closure](/root/kani-rev2-gen-stable-n31-closure-control-w11) | `0c9e93adf1535a3e4baa347f0f15c025571d0feb` | `25f0d0277d8846ce8e93b791a3083cba96afb180` |

Отдельные worktrees. Дополни `rev2_gen_stable_n16_pilot.rs` модулем `n17_n30_first` под `kani_smallsort_rev2_gen_stable_n17_n30_first` с соответствующим check-cfg. Сохрани runtime, старый модуль побайтным префиксом, прежние корни и пины среды. Префикс exact selector `slice::sort::shared::smallsort::verify::rev2_gen_stable_n16_pilot::n17_n30_first::`. Проверь видимость всех используемых имён. Control расширяет штатный профиль N31 closure. [Handoff базы](REV2-GEN-STABLE-N31-CLOSURE-HANDOFF.md)

| Слот | Суффикс selector | Latest start |
| --- | --- | --- |
| `GEN-N30-WIDE-WITNESS-CORRUPT` | `gen_n30_wide_witness_literal_corrupt` | 71:00 |
| `GEN-N30-STABLE-U64-WITNESS-CORRUPT` | `gen_n30_stable_u64_witness_literal_corrupt` | 74:25 |
| `GEN-N29-WIDE-WITNESS-CORRUPT` | `gen_n29_wide_witness_literal_corrupt` | 77:50 |
| `GEN-N29-STABLE-U64-WITNESS-CORRUPT` | `gen_n29_stable_u64_witness_literal_corrupt` | 81:15 |
| `GEN-N17-WIDE-WITNESS-CORRUPT` | `gen_n17_wide_witness_literal_corrupt` | 84:40 |
| `GEN-N17-STABLE-U64-WITNESS-CORRUPT` | `gen_n17_stable_u64_witness_literal_corrupt` | 88:05 |
| `GEN-N18-WIDE-WITNESS-CORRUPT` | `gen_n18_wide_witness_literal_corrupt` | 91:30 |
| `GEN-N18-STABLE-U64-WITNESS-CORRUPT` | `gen_n18_stable_u64_witness_literal_corrupt` | 94:55 |

Все слоты plain Proof, Check target пуст, Replace пуст, ожидаются exit 1 и `FAILED/MATCHED` с одной назначенной меткой. Длины и половины литеральны, каждый selector вызывает фактический trait на своей длине. Никаких символических входов, `kani::assume`, stub или подмен merge.

## Литеральные входы и точные посты

В каждом корне `m=N/2`, `r=N−m`, активный срез `v[1..N+1]` в V(N+2), две отличимые литеральные канарейки `v[0]` и `v[N+1]`. Сохрани компараторы из N31. В stable `u64` внешний `[MaybeUninit::<u64>::uninit(); 48]` удовлетворяет guard `48≥N+16`. У Wide actual unstable trait выбирает general с внутренним D48. После seed идут только ключи 1, чтобы fill возвращался на первом сравнении.

| N и половины | Stable u64, маски до и после порчи | Wide, нулевые метки в exact выходе |
| --- | --- | --- |
| 17, 8+9 | `0x0001_ff00→0x0001_ff80`, исходно 9 единиц | `[1,3,9,11]` |
| 18, 9+9 | `0x0003_ff00→0x0003_ff80`, исходно 10 единиц | `[1,3,10,12]` |
| 29, 14+15 | `0x1fff_ff00→0x1fff_ff80`, исходно 21 единица | `[1,3,15,17]` |
| 30, 15+15 | `0x3fff_ff00→0x3fff_ff80`, исходно 22 единицы | `[1,3,16,18]` |

- **Stable u64.** Обе половины начинаются `[1,0,1,0,1,0,1,0]` и дополняются единицами до m и r. До порчи проверь `{0,1}`, порядок, кратность, точную маску и frame. Бит i относится к `S[i]`, наблюдатель ограничен N позициями. После actual возврата `v[8] ^= 1u64` (`S[7]`, последний ноль) сохраняет каноничность, порядок и канарейки, меняет точную маску. Единственный отказ — `GEN_N{N}_STABLE_U64_MULTIPLICITY`. Covers 2/2 — компаратор и фактический возврат. У N17 в левой половине fill не исполняется, справа одна вставка без сдвига.
- **General Wide.** Обе половины начинаются `[1,0,1,0]` и дополняются единицами до m и r. Позиционная метка `t` равна исходному `S[t])-индексу, у всех полей полные литерированные записи с различимым payload как у N31. `EXPECTED` ставит нулевые метки из таблицы первыми и остальные метки по возрастанию. После возврата поменяй местами полные `v[2]` и `v[3]` (`S[1]` и `S[2]`, метки 3 и `m+1` из разных половин). `CORRUPTED` задаёт точный выход после обмена. Перед порчей SUCCESS у порядка, точных записей, устойчивости, факта выбранной пары и frame. После порчи SUCCESS у точного изменённого выхода, порядка и frame. Единственный отказ — `GEN_N{N}_WIDE_STABLE_EQUAL_KEYS`. Covers 3/3 — компаратор, возврат и cross-half tie. Скалярный наблюдатель сравнивает все три поля. [Шаблон двух контролей N31](REV2-GEN-STABLE-N31-CLOSURE-HANDOFF.md#два-actual-контроля-n31)
- **Нативная привязка.** Для каждой длины заморозь пять предпроверок и остальные обязательные посты, covers, ID/Location/function единственного `assertion` failure, typed-copy нужной мономорфизации и выведенные unwind. Привяжи фактические S8/S4 (`:832–835`), fill (`:329:17`) и Up/Down (`:885:9`, `:918:9`). У N17/N29 нечётный центр привязывается к actual `:1034:13`. У N18/N30 ветка центра не исполняется, привязка это учитывает. На этих входах цикл сдвигов `:722` не исполняется. Сверь regular и stock, exit 1, один ожидаемый отказ, SUCCESS всех остальных обязательных свойств и отсутствие `failure_kind=ERROR`. Сохрани скалярные проходы короче unwind36, чтобы наблюдатель не вводил `memcmp`.

## Что сдать по офлайн-переносу

- Для четырёх длин укажи exact геометрию, источник/мономорфизацию, прежние нативные опоры и реальные окна read/write. Stable S8 L/R из N32 переносится с отдельными сдвигами src/dst/tmp, Wide S4 и rel4–7 из N16 — на базы 0/m. Для rel8–14 запиши карту дополнения до правого rel15 N32, sorted-префикс каждого шага, frame и передачу инициализации. Последние `R=m−1,r−1`, собственного rel15 на этих длинах нет. Для N17 слева stable S8 сразу заполняет всю половину. [Карта seed/fill](REV2-GEN-STABLE-N17-N30-PLAN.md#геометрия-и-переиспользуемые-опоры)
- Для обоих типов свяжи exact N32 Up/Down с ограничением `0≤a,c≤k<m`, переносом читаемых ролей и записываемой цели, фактическими `add/wrapping_sub` и frame. Разбери выход за границу половины на последнем шаге и различие физического равенства курсоров в разных геометриях. Для N17/N29 свяжи exact центр N31 с тем же a и стороной остатка, правые курсоры со сдвигом `30−2m`, левый sentinel и конечные равенства. Нечётную ветку центра и merge-ранги привяжи к фактическому исходнику. Для чётных длин покажи достижение `:1042` прямо после пар. Сохрани токенную привязку центра из N31 closure. [Вывод по шагу и центру](REV2-GEN-STABLE-N17-N30-PLAN.md#merge-updown-и-нечётный-центр)
- В таблице рёбер отдельно укажи локальные нативные свойства и каждый внешний шаг. Сверь источник/целевой Std, blobs, cfg, OB12, tool pin и receipts/projections. Конечная инициализация `D[0..N]` перед чтением — внешний вывод при uninit OFF. Адресные проверки конечного набора состояний полезны для контроля арифметики, корректность переноса устанавливает довод по actual телу. Если найдёшь неприменимую предпосылку, зафиксируй конкретную длину и роль. Дальнейший точный Check для этой роли решается независимо до dispatch. [Разбор принятого переноса N31](REV2-GEN-STABLE-N31-CLOSURE-RESULTS-ANALYSIS.md)

## Control и сдача

- Ubuntu 24.04 X64. Stock Kani `9834c96ce90ff57d8495416530b080dc3d52ce25` / tree `938e9932cb2127239afb4f093f6302652c053398`, CBMC 6.11.0/CaDiCaL 3.0.0, OB12, unwind36, `--exact --jobs=1 --no-assert-contracts`, прежние `-Z` и проверки, regular/stock export, uninit/validity OFF. Пределы **120 с VT / 180 с cold / 4 GiB группового RSS**, резерв ОС 2 GiB. Все восемь `STOCK_PIPE`, relay выключен на всех стадиях. При cutoff сохраняй фазу, первую доступную CNF, VT/cold, RSS группы и CBMC, PID/PSS и пригодные receipts остальных слотов. Relay возможен только отдельным решением по измеренному на том же корне превышению из-за перекрытия вывода, с запасом внутри CBMC и `COMPLETE` доставкой.
- Job 120 мин, prepare 70:00 при внешнем timeout 72 мин. Ранний cfg-on compile preflight и первые rustc diagnostics перед двумя последовательными discovery list, cap list 10 GiB. Identity до 71:00. Восемь окон по 205 с до 98:20, аттестация до 100:20. Measure 30:25 с журналом / 33 мин внешний. Finish/upload-gate до 105:15, upload до 112:20, план с резервом 118:20. Проверь согласованность часов request, run/receipt и workflow. Сохрани caps 4/96 MiB, раздельные cold targets, запись исхода до проекции, receipt deadline, checkpoint, reap перед следующим слотом и финальную сверку индекса. [Часы N31](REV2-GEN-STABLE-N31-CLOSURE-HANDOFF.md#профиль-argv-и-часы)
- Discovery cfg-off сохраняет 204 прежних записи, cfg-on добавляет ровно восемь plain Proof с пустыми targets, всего 212. Активен только exact roster выше. Закрепи SHA-256 request, roster, source bindings и overlay bundle от `dab03cf510df5c35141cde49f1368b1242f5035e`. Независимый tree pin `CH8_REV2_GEN_STABLE_N17_N30_FIRST_TRIGGER_TREE`. Те же guards fork `Tiramisu-Cake/kani`, push/ref `refs/heads/uninit-ci/ch8-q-pilot-v1`, attempt 1 и payload. Review-trigger tree равен Control, sole parent `467af9cb8dba0e3be78a8d7d07672a1943c4806b`. Полный профиль требует 8 `MATCHED`, полные своевременные receipts, аттестацию `COMPLETE`. Успешные роли и пары сохраняются при `OPEN` другой длины.
- Статически проверь Rust-видимость, сохранность префикса, литералы и адреса, rustfmt `nightly-2026-11-19`, TOML/YAML, `bash -n`, `git diff --check`, shallow bundle и detached trigger. Синтетика отклоняет подмену длины/типа, scratch меньше guard, неверные срезы и порчу, потерю предпроверки или cover, чужую метку и второй отказ, подмену центра между нечётным/чётным, relay, неверный tree, дрейф исторического roster, поздний receipt/upload и неподтверждённый reap. Сохрани стабильные часы без зависимости от аптайма. Suite последовательно на штатной и свежих шкалах, 150 с на запуск, pins до 10 мин.
- Сдай `REV2-GEN-STABLE-N17-N30-FIRST-HANDOFF.md` с `READY_FOR_REVIEW`, `go=NOT_GRANTED`, `proof_credit=NONE`, exact argv, source/native anchors, офлайн-таблицей рёбер, часами, проверками, commit/tree/parent Std, Control и review-trigger, четырьмя полными SHA-256 и tree variable. Локально без Cargo, rustc, Kani и CBMC. Без CI, push и изменений Actions variables. Стоп после handoff. Затем независимое ревью и отдельный GO координатора.

Все локальные коммиты с `[skip ci]`. Для `commit` и `commit-tree` используй `git -c user.name=Tiramisu-Cake -c user.email=igkharin@gmail.com` и проверь author/committer. В сообщении любого коммита запрещён знак решётки непосредственно перед цифрой. Используй `pr752`, `kani5196`, `issue56`.
