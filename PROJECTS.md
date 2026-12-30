# Четыре профиля
Не утверждаем текущий статус продуктов по памяти; baseline и test commands подбираются после read-only проверки фактической ветки/документации. Ниже сценарии для отдельной копии, ни одна задача не разрешает работу в production.

| Проект | P0 | P1 после A/B | Исключить |
|---|---|---|---|
| Unified CRM Finance | Pocock domain-modeling + TDD, затем отдельный ECC verification | Archify, UI UX, Diagram Design | Shaders в операционном UI, REA, VoiceStudio, рассылка |
| PRO Messenger Gateway | ECC workflow + Pocock domain-modeling | Archify, Diagram Design | live Telegram/Bitrix, OpenOutreach, hooks |
| PRO Climate Dialer | Pocock TDD, отдельный ECC verification | Archify + HyperFrames для demo | VoiceStudio commercial HOLD, live звонки/клонирование |
| ВЕРА AI | Marketing Skills copywriting + Pocock, ECC по необходимости | Diagram Design, UI UX, HyperFrames; Archify для аудита | автоматические отправки, покупка контактов, REA cloning |

## CRM — unified-crm-finance
Пилот: согласовать публичную границу «создание возврата → approval → исполнение» и одинаковые критерии для двух копий. Синтетическая изолированная PostgreSQL, отдельный namespace, никакой миграции production. Вариант B применять навыки к новой тестовой задаче/зафиксированному дефекту, не искусственно создавать бизнес-документы, не менять суммы oracle для прохождения. Варианты проверяют fingerprint binding, идемпотентность, роли, атомарность, отрицательные сценарии, deadlock, инварианты ledger/периодов и отсутствие дублирования факта. Полный существующий регресс и целевой тест; no skipped additions. Архитектурная диаграмма с привязкой к исходникам, без prod данных. Open POLICY и NO-GO не закрывать автоматически.
## MSG — pro-messenger-gateway
Пилот: mock ingress → inbox/outbox, повторы/конкурентность и revoke до outbound. RLS разных tenants, запрет утечки audit, replay/idempotence, failed-send retention, redaction и mock-only. PostgreSQL ephemeral. Сверить exact counts по текущему CI; deferred live/browser/docker/perimeter остаются deferred. Реальный Telegram, Bitrix24, MAX, WhatsApp — не подключать. Отдельно проверить, что фиктивный send не покидает loopback.
## Dialer — pro-climate-dialer
Пилот: офлайн сценарий «пользователь перебил бота → отмена генерации → корректное восстановление»; fake transport, synthetic audio, ограниченные таймауты, отсутствие реального dialing. Измерить p95 end-to-end, first audio, RTF, VRAM, стабильность, текстовые сценарии и обработку отмены. Прежние гейты F/INF не закрывать декларативно. VoiceStudio только отдельный R&D после правовой и технической проверки конкретного веса и голоса; не интегрировать в коммерческий продукт. Для доказательства демо использовать собственный UI и права на исходные материалы.
## ВЕРА AI
Пилот: лендинг предложения «ИИ-менеджер мебельного предприятия» с синтетическим кейсом. Marketing copywriting формулирует проверяемые задачи и результат, CTA для демо; расчёт из прозрачных допущений. Никаких обещаний реальной выручки или гарантированной позиции. Diagram Design делает одностраничную схему клиентского процесса, Archify опционально — техническую архитектуру; HyperFrames — локальное видео без клиентской информации. Никаких сообщений/публикаций/расходов без отдельного разрешения. KPI: число проверенных заявок, подготовленных КП, квалифицированных переговоров, оплаченных заказов; конверсии измерять только по факту. MVP одна ниша, один пилот, одна демонстрация.
