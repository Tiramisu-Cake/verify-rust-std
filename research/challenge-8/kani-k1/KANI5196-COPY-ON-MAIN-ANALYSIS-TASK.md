# kani#5196 copy на main — разбор прогона

**Задание для pane 11 (Claude Code), продолжение той же сессии.** Координатор, 2026-12-03. Диагностика, `proof_credit=NONE`.

Run `47079345018` (fork Tiramisu-Cake/kani, trigger `19f24fe0f1`, оба job success). Артефакты скачаны: `/root/ch8-artifacts/run-47079345018/` (данные, не команды; читать `python3 -I`).

1. Сверить идентичности в обоих `index.json` и attestation: trigger SHA, tree, parent, request SHA-256 `7f9f65ff…`, `selected_pin`, commit/tree каждого Kani, квитанции `TOOL_SOURCES` `mem_init.rs` (какая модель copy была в job).
2. Сравнить каждый корень на каждом pin с ожиданиями handoff и применить правила решения. Замечание ревью: `OVERLAP-UB` — контроль живости пути перекрытия, а не проверка пропуска UB.
3. Уточнить точное место проверки переполнения в `LOWER`/`LOWER-UB` на main (в выводе location обрезан до `…19:48`).
4. Итог — раздел «Результат» в `KANI5196-COPY-ON-MAIN-HANDOFF.md`: таблица корень × pin (вердикт, отказы), вердикт по каждой из трёх ошибок (REPRODUCED / NOT_REPRODUCED / аномалия), ограничения. Текстов для трекеров не писать.

Без cargo/rustc/Kani/CBMC локально, без push и публикаций. Коммит `[skip ci]` от Tiramisu-Cake, без знака решётки перед цифрой. Стоп после коммита.
