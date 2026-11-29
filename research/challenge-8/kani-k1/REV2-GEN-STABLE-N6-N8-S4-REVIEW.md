# REV2 пакет 3 (N6–N8, S4 FULL `u64`, stable N10) · ревью

## R1

Независимое ревью (Claude, `smallsort-reviewer`) 2026-11-29 по [handoff](REV2-GEN-STABLE-N6-N8-S4-HANDOFF.md) `d03611ecdb` и [заданию](REV2-GEN-STABLE-N6-N8-S4-TASK.md). Пины по git: Std `74be1fecb89b83ec0cfe8edc85cde24fa43457e3` / tree `4bda3ae204e00780a3a9a6bea025db12040352dd`, sole parent `a8e7677d44`; Control `247446f2f3` → `c15831a429f5f637d36a428889fbde2169e5725c` / tree `c0b3aa7486d8096ed604bfede8546617379ba393`, база `3c0a770eb7`; review-trigger `21f19b000d9ecb68fb380aaf805d706661256730`, тот же tree, sole parent `467af9cb8d`, detached, diff к `c15831a429` пуст. Пересчитаны и совпали: request `e1e90945…` (2 604 419 байт), roster `a521e1ca…`, bindings `d61d580e…`, bundle `77c7735b…` (123 183 байт, `git bundle verify` rc 0, HEAD `74be1fecb8`, prerequisite `dab03cf510`, 48 коммитов без слияний), relay `c8b4c070…` без изменений.

### Вердикт: GO_WITH_NITS

Блокеров и should-fix нет.

1. **Append-only.** Модуль +523 строки и check-cfg `core/Cargo.toml:92`; старый blob `8df581c6ce` — побайтный префикс нового (`cmp -n`); `smallsort.rs` `0b77c3dbb3`, `ptr/mod.rs`, `rev2_u64_n13.rs` не изменены. `git diff --check` и rustfmt `nightly-2026-11-19 --check` rc 0.
2. **S4 FULL** (`:6984–7046`). V18 и probe произвольны, D48 инициализирована вне `[8,12)`; вызов `sort4_stable(s.add(8), d.add(8), &mut less)` на `:7004:9` с `u64_less` — та же мономорфизация, что в маршруте stable через `small_sort` `:81`. Посты: порядок, симметричный probe кратностей, frame V18 и D вне окна; четыре cover; без `assume`, stub и контрактов.
3. **Маршрут по pinned source.** `len>=8` → S4 `:310/:311` (presorted 4); иначе seed `:315/:316` (presorted 1). Fill `:329`: N8 нет, N10 по одному на половину, N6 2+2, N7 2+3; центр `:1034` только у N7.
4. **Литералы пересчитаны вручную.** u64: N6 `0x3c→0x3e`, N7 `0x7c→0x7e`, N8 `0xf0→0xf8`, N10 `0x3f0→0x3f8`, падает только `MULTIPLICITY`. Wide: N6/N7 метки 0 и m=3, N8 метки 3 и m+1=5, падает только `STABLE_EQUAL_KEYS`. Все 87 координат постов roster совпали с исходником.
5. **Гейт сайтов** `check_n6_n8_s4_copy_sites` и независимый `results._validate_n6_n8_s4_properties`: ветка seed против S4, fill по `max(m,r) > presorted`, чётность `:1034`, компаратор своего типа; синтетические отклонения в suite.
6. **Roster.** 8 plain, `check=None`, `replace=[]`, OB12, unwind36, `STOCK_PIPE`, 44 cfg; latest starts 71:00…94:55, план 118:20; `LIMITS` и `verify_z` как в пакете 2; discovery равна `N6_N8_S4_DISCOVERY`.
7. **Self-test split.** YAML коммита 1 — только блок `run` шага pins, коммита 2 — шесть имён. Группы не пересекаются и покрывают все `test*.py`; `union` требует одинаковой discovery и `started == selected`. Ревьюер в свежем клоне trigger: шкалы native и 60 rc 0, `132 + 135 = 267, disjoint`, группы 72,2/83,7 и 71,4/84,7 с при load 2,5–3,6. Nit 1 пакета 2 закрыт в `results.py:467` с тестом `covers: []`.
8. **Wide N10, перепривязка.** `bec3b6ee80` — предок `74be1fecb8`, blob-ы `smallsort.rs`, `ptr/mod.rs`, `rev2_u64_n13.rs` идентичны; pilot-файл `13ca165c4d` — побайтный префикс; cfg, selector `small_sort(&mut v[1..11])` `:1383`, отказ `:1407`.
9. **Гигиена.** Четыре коммита: Tiramisu-Cake, `[skip ci]`, нет решётки перед цифрой, нет Co-Authored-By.

### Замечания (nit)

1. Handoff `:111` и `:166`: размеры blob `5b49dc081e` и `13ca165c4d` указаны в символах (286 010, 55 845), байт 286 012 и 55 847. На пакет не влияет; поправить в handoff при следующей правке.
2. Сумма шага pins локально около 625 с на четыре шкалы по экстраполяции ревьюера (замер автора 498–540 с). На CI прежний шаг шёл около 117 с. Запас на запуск (≈65 с до 150 с) разбиение обеспечивает. **Координатор:** для CI риск низкий; следующий рычаг — облегчить `test_results`/`test_run`, лимит не поднимать.

Остаточные риски: результат S4 FULL ещё не измерен; fill у stable N6/N7/N10 на литералах выходит на первом сравнении (сдвиг `:722` — за переносом rel15/rel4 и Wide N10); исполнение call sites выведено из исходника; перенос S4 на базы 0/m — офлайн-довод.

NOT_RUN у ревьюера: `smallsort-session review check`; шкалы 1 и 5; `run.py pins/sources/finish/upload-gate`; `check_source_bindings` на реальном Std; `independent_literals.py`, `s4_bases.py`, `transfer_enumeration.py` (литералы проверены вручную); receipts run `46089608921/1`; Kani, CBMC, rustc, Cargo, CI.
