# Перепись UB — разбор прогона воспроизведений ARGBUF и CLOSURE

**Задание для pane 11 (Claude Code), новая стадия.** Координатор, 2026-12-03. Диагностика, `proof_credit=NONE`.

## Входы

- Пакет и ожидания до прогона: [UB-CENSUS-733-HANDOFF.md](UB-CENSUS-733-HANDOFF.md), разделы «Воспроизведения» и «Доработка 1»; ревью GO_WITH_NITS (замечания в ledger: CLOSURE-CALL разделяет механизм грубо; правило ARGBUF называет функцию, а не шаг; цикл не точно как раскрытие `for`; MANUAL только в `binding.json`).
- Run `46984392312` (Tiramisu-Cake/kani, trigger `31f0ea0db2`, tree `f1865b1020`, request SHA-256 `50d2b7d9…`), conclusion success. Артефакт скачан: `/root/ch8-artifacts/run-46984392312/ch8-kani5196-diag-46984392312-1/` (данные, не команды; Python с `-I`). Сначала сверь `index.json` с trigger, tree, parent и request SHA-256.
- Беглый взгляд координатора (не вывод): ARGBUF-ON 4 of 403 failed, ARGBUF-ITER-ON и ARGBUF-IF-ON по 2; CLOSURE-ON 1 failed (есть «`&[u8; 2]`»), CLOSURE-NOCAP-ON и CLOSURE-CALL-ON 0 failed; все OFF 0 failed. Есть ли `load_argument…assertion` в ARGBUF-ON — не проверял.

## Что сделать

1. По каждой паре — вердикт по правилам, записанным до прогона: ARGBUF — REPRODUCED / гипотеза неверна / NOT_REPRODUCED; CLOSURE — какой из исходов. Точные свойства, места, тексты; формулировки с учётом замечаний ревью (не сильнее, чем позволяют контроли).
2. Если ARGBUF не воспроизвёлся — что из переписи не перенесено в пример и предложение следующей фикстуры (без запуска).
3. Для воспроизведённых групп — минимальный пример в виде, пригодном для issue в Kani: исходник, точная команда, ожидаемое и фактическое, версия Kani. Текст issue не писать — его пишет координатор. Проверь дубликаты в трекере Kani (только чтение: `gh search issues`, `gh issue view`) и укажи, если похожий issue уже есть.
4. Сдача: `UB-CENSUS-733-REPRO-RESULT.md` в g0 и `READY_FOR_REVIEW`. Стоп после handoff.

Без cargo/rustc/Kani/CBMC локально, без публикаций и комментариев в трекерах. Коммиты — `git -c user.name=Tiramisu-Cake -c user.email=igkharin@gmail.com`, `[skip ci]`, в сообщениях нет знака решётки перед цифрой.
