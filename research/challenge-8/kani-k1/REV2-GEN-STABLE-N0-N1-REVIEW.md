# REV2 пакет 1 (N0/N1, ранний возврат) stable u64 и general Wide · ревью

## R2

Независимое ревью (Claude, `smallsort-reviewer`) 2026-11-29. Пины проверены по git: Std `91f79c40f426324193b460036c209c8b896309c4` / tree `3c706e8a06c6c10515e312551001596a75b66ed8`, sole parent `65ba601cc3` (Std D); Control `8381f136c987521f30cb62225ae97d575eb53e08` / tree `ba5f993842f689b70160f62f3bd3b94036b14768`, sole parent `e084889928` (принятая правка self-test); review-trigger `03dd53bd0a58add08fc21ea4b739b2ceb5675566`, тот же tree, sole parent `467af9cb8dba0e3be78a8d7d07672a1943c4806b`, detached. Пересчитаны и совпали: request `49c8f7ba…`, roster `4b887fbf…` (канонический JSON, `roster == source_bindings.n0_n1_roster`), bindings `fe6b6a7d…`, bundle `dbcaaaed…` (115 499 байт, `git bundle verify` rc 0, один HEAD `91f79c40f4`, prerequisite `dab03cf510`, 46 коммитов без слияний), relay `c8b4c070…`. Задание g0 `d1f4dc9717` + [решение](REV2-GEN-STABLE-N0-N1-TASK-DECISION.md), handoff `508588af9d`.

### (A) CI-пакет: GO_WITH_NITS

Блокеров и should-fix нет.

1. **Append-only.** Файл D (blob `e5e24a24`, 239 694 байта) — побайтный префикс нового (blob `261ddc49`, 246 310 байт); кроме него только check-cfg `Cargo.toml:90`, +153 строки; `smallsort.rs` `0b77c3dbb3` не изменился. rustfmt `nightly-2026-11-19` rc 0 (испорченная копия rc 1). Фикстура `n0_n1_module.fixture` равна хвосту с `:6333` и рендеру; `check_n0_n1_source` проходит.
2. **Маршрут** (по исходнику). u64: `:60` → `:76` → `:81` → `:276`. Wide: `:119` → `:139` → `:189` → `:217`/`:221` (24·48 ≤ 4096) → `:222` → `:261`; на `:262–273` создаются только `MaybeUninit` D48 и raw-срез над ним, V не затрагивается. `:281–284` возвращают при len < 2 до guard `:286`, seed `:297–316`, fill, merge и любого `is_less`.
3. **Положительные корни** (`:6344/:6375/:6412/:6447`): только `kani::any::<u64>()` / `any_wide()`, без `assume`; V2 при `v[1..1]`, V3 при `v[1..2]`; значения сняты до вызова, frame по обеим канарейкам, на N1 identity, Wide через `same_wide` по трём полям; cover возврата сразу после вызова. Гейт «cover компаратора `SATISFIED` открывает слот» (`results.py:891–898`) только добавляет условие и корректен; `UNREACHABLE`/`UNSATISFIABLE`/отсутствие допустимы (`test_results.py:1303–1314`).
4. **Контроли.** Литеральные входы, предпроверки до порчи, одна порча после cover возврата, целевой пост последний. Модель `n0_n1_literal_posts` даёт ложным только целевой пост: `:6366`, `:6404`, `:6437`, `:6481`, колонка 9, совпадает с `expected_failure`; на N1 frame после порчи SUCCESS. Пустая порча (`^= 0`) дала бы `MISMATCHED` (`AFTER_FLIP` упал бы) и ловится побайтным рендером.
5. **Привязка.** У всех строк early `[276, 281–284]`, dispatch своего типа, `copy_sites=[]`, `required_properties=[]`, `copy_back=false`; токены из pinned blob; компаратор (`u64_less` `rev2_u64_n13.rs:8/9:5`, `wide_less` `:34/:35:5`) сверяется в `load()` с опорами N27–N28 того же типа; шести typed-copy не требуется; unwind-свойства необязательны, при наличии — SUCCESS.
6. **Roster.** 8 plain, `check=None`, `replace=[]`, OB12, unwind36, `STOCK_PIPE`, 42 cfg (cfg-off — первые 41 флаг D); ожидания VERIFIED ×4 и FAILED ×4; discovery 232/240 (`test_run.py:3842, 3942`).
7. **Часы.** Старты 4260…5695 (71:00…94:55), шаг 205; конец окон 5900 (98:20), аттестация 6020, публикация 6315 (105:15), upload 6740 (112:20), резерв 7100 (118:20) ≤ 7200. `MEASURE_SECONDS` 1825 против шага measure 33 мин (запас 155 с). Job 120, prepare 72, setup 70; caps 4/96 MiB; 120 с VT / 180 с cold / 4 GiB / резерв 2 GiB. В `LIMITS` изменились только `slots_seconds` и `planned_job_seconds`, argv CBMC прежний.
8. **Production-diff к `e084889928`** — только данные и гейты пакета: `request.py` (константы и digest N0–N1, early/dispatch/comparator, `check_n0_n1_*`, layout D→N0–N1, `historical_close` += D, исключение cover компаратора из module calls при n0_n1); `run.py` (state, звено цепочки, roster D на своей ревизии, префикс, discovery); `results.py` (`_validate_early_return_properties`, гейт cover); `report.py` и YAML — имена, тексты, timeout measure. Синтетика ревьюера в свежем depth-2 клоне trigger: 247/247 OK за 107,4 с (load 1,5).
9. **Nit 1 self-test закрыт:** `restore_in_place` возвращает содержимое в прежние объекты, тест проверяет идентичность `N16_ROW`/`RELAY_SLOT`.
10. **Гигиена.** Author/committer `Tiramisu-Cake <igkharin@gmail.com>`, `[skip ci]`, нет `#` перед цифрой, нет Co-Authored-By.

### Замечания (nit)

1. `N0_N1_FORBIDDEN_LINES` неполон (`request.py:3418`): нет `:288`, `:290–295`, `:348–349`. Ложного допуска нет — `check_n0_n1_early_return` и `results.py` требуют точного равенства списков сайтов. Довести до `285..=349` ∪ {832–835, 885, 918, 1034} или назвать дополнительной защитой.
2. Контроль N0 портит только левую канарейку (`:6364`, `:6396`); правая закреплена рендером и структурой, отдельной порчей не различается. **Координатор:** остаточный риск принят — положительные корни N0 доказывают frame обеих канареек для произвольных значений, контроль служит различению.
3. Если тест перепривязал ключ на новый объект, `restore_in_place` восстанавливает новый объект, старый алиас отрывается; содержимое pristine, ложного зелёного нет. Сравнение через `!=` осталось.

Остаточные риски: нативной компиляции и прогона не было — VERIFIED/MATCHED, discovery, статусы cover компаратора и отсутствие unwind-свойств пока ожидания; «компаратор не вызывается, копий нет» — вывод по потоку управления; локальный запас suite ≈ 28 с.

NOT_RUN у ревьюера: Kani, CBMC, rustc, Cargo, Miri; `run.py pins/sources/finish/upload-gate`, `check_source_bindings`/`check_overlay_layout` на реальном Std; шкалы 1/5/60 с; `independent_literals.py`; CI.
