# Пилот — шаблон приёмки
Проект / baseline SHA / test fixture / model & version / reviewer:
Инструмент / upstream SHA / reviewed files / dependency digest:
Дата / среда / ограничения / network allowlist:
## Контроль
- [ ] Лицензии + NOTICE + SBOM + third-party rights; security scan evidence
- [ ] Полный review выбранного skill и всех зависимостей/скриптов, hooks отключены
- [ ] Секреты отсутствуют; no production/main/remote changes; ни отправки, ни расходов
- [ ] Baseline A и вариант B на одинаковых условиях; минимум 3 повтора
- [ ] RED, GREEN, полный regression (с точными командами, counts, logs)
- [ ] 0 новых critical/high; 0 новых дефектов при приёмке, 0 неподтверждённых skip
- [ ] 0 неожиданных сетевых запросов и изменений за пределами sandbox
- [ ] Сравнение медиан времени/токенов и затрат
- [ ] Rollback проверен; ограничения/deferred явно перечислены
| Run | Variant | Exact SHA | Tokens in/out or N/A | Min | Iterations | Tests pass/fail/skip | Findings | Network | Evidence |
|---|---|---|---|---|---|---|---|---|---|
|1|A|||||||||
|2|A|||||||||
|3|A|||||||||
|1|B|||||||||
|2|B|||||||||
|3|B|||||||||
Итог: GO / HOLD / NO-GO. Причина:
Разрешение владельца на следующий шаг:
