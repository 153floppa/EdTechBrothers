# Индекс свидетельств ЕК3

[Код кандидата ceec066a0d0e339e8b3ed0e5de31a7c35c621512](https://github.com/153floppa/EdTechBrothers/tree/ceec066a0d0e339e8b3ed0e5de31a7c35c621512) · [Actions 49751283877](https://github.com/153floppa/EdTechBrothers/actions/runs/49751283877) · [ID образа](../evidence/candidate/image-id.txt) · [контрольные суммы](../evidence/SHA256SUMS) · [повтор](reproduction.md).

Сдаваемый снимок дополняет проверенный код документацией и результатами. Сравнение входов сборки описано в инструкции. CI выполняет checkout без локальных изменений, Docker получает только зависимости, приложение и миграции. [Конфигурация](../.github/workflows/ek3.yml) запускает Linux x86_64, [Python](../evidence/candidate/python.txt), [PostgreSQL](../evidence/candidate/postgres.txt), отдельную БД ek3test и Compose со случайными паролями. pytest выполняется на runner, сквозной HTTP-сценарий проходит через контейнер API. Точные [версии библиотек образа](../evidence/candidate/runtime.txt) и [идентификаторы инструментов](../evidence/candidate/tools.txt) сохранены отдельно.

<a id="tests"></a>
## Свойства продукта

[Протокол pytest с именами тестов](../evidence/candidate/tests.txt) · [Протокол HTTP](../evidence/candidate/smoke.txt) · [Требования](requirements.md) · [Угрозы](threat-model.md) · [Решения](design-decisions.md).

| ID и связь | Реализация и проверка | Вывод и граница |
|---|---|---|
| E1 · T-01/02/10, SR-01–04, D-01 | [Сессии](../app/auth.py), [хеширование](../app/security.py), [тесты API](../tests/test_auth_api.py), [криптографические проверки](../tests/test_security.py) | Истёкшая, отозванная и деактивированная сессии отклонены. Ошибки входа единообразны. Ответ 500 скрывает подробности. Гарантии для всех серверных журналов и ограничения частоты входа нет |
| E2 · T-03, SR-05, D-02 | [Область](../app/access.py), [роли](../tests/test_access.py), [занятия](../tests/test_lessons.py) | Чужая карточка и попытка чужого отчёта возвращают 404, запрещённое действие роли — 403. Проверены две семьи, не все возможные изменения назначений |
| E3 · T-04, SR-06, D-02 | [Ответы](../app/lessons.py), test_tutor_lesson_contract_and_parent_ledger, [F-01](findings-register.md#f-01) | Исходный отказ воспроизведён. В новом контракте цена остаётся в БД, журнал доступен родителю. Прежние клиенты должны перестать читать удалённые поля |
| E4 · T-05/06, SR-07/08, D-03 | [Транзакция](../app/lessons.py), [ограничения](../migrations/002_students_lessons_ledger.sql), [тесты](../tests/test_lessons.py) | Пять запросов к одному занятию дают один 200 и четыре 409. Одна запись, баланс 3000. UPDATE и DELETE отклонены. Уважительный пропуск не списывает деньги. Физический факт занятия API не удостоверяет |
| E5 · T-08, SR-10, D-04 | [Зачисление](../app/students.py), test_repeated_payment_external_id_credits_once в [проверках доступа](../tests/test_access.py) | Повтор номера не удваивает баланс. Несовпадение суммы или ученика даёт 409. Только ручная оплата |
| E6 · T-09, SR-11 | [Разбор](../app/input.py), [тесты](../tests/test_input.py) | Проверены типы, повторные и лишние поля, формат, кодировка и размер для представленных примеров |
| E7 · T-07, SR-09, D-04 | [Граница ядра](../PROJECT.md#8-минимальное-функциональное-ядро), [подключённые маршруты](../app/main.py) | Интеграция банка не реализована и не проверена. Подключение требует отдельного допуска |

## Автоматизированные проверки

| Цепочка | Область и исходный результат | Интерпретация |
|---|---|---|
| AVC1 | [Bandit 1.9.4](../evidence/candidate/bandit.json) по app и scripts, [Trivy secret](../evidence/candidate/secrets.json) по экспорту исходников | F-03, F-04. Сигналы SQL требуют анализа источников строк. История Git не сканировалась |
| AVC2 | [ZAP](../evidence/candidate/zap.json) на [трафике smoke](../evidence/candidate/smoke.txt), [сбор результатов](../scripts/passive.py) | F-02. Пассивный проход, без активного сканирования. Публично health и отказ без сессии. Администратор создаёт пользователей и оплату, преподаватели проверяют собственный и чужой отчёт, родитель читает журнал. Запрос после выхода отклонён. Дерево URL само по себе не доказывает права, поэтому сверяется с проверками ответов в smoke |
| AVC3 | [Trivy SCA](../evidence/candidate/sca.json), [CycloneDX](../evidence/candidate/sbom.json), [анализ образа](../evidence/candidate/image.json), [версия базы](../evidence/candidate/trivy.txt) | F-05. Манифест приложения не отражает все пакеты ОС и установщика. Ведомость подтверждает состав. Вывод о сигналах опирается на анализ сохранённого образа API. Отдельный образ PostgreSQL не анализировался |

## История повторных проверок

1. [Исходный прогон SR-06](../evidence/before.txt). Код приложения 7954cf0, дополнительный тест зафиксирован в c0b2c16.
2. [CI 49749414240](https://github.com/153floppa/EdTechBrothers/actions/runs/49749414240), [снимок](../evidence/initial/commit.txt), [образ](../evidence/initial/image-id.txt). Исправлен контракт, получены первые отчёты ZAP и Trivy.
3. [CI 49749984677](https://github.com/153floppa/EdTechBrothers/actions/runs/49749984677), [снимок](../evidence/intermediate/commit.txt), [образ](../evidence/intermediate/image-id.txt). Добавлены защитные заголовки и тесты, изменена базовая система.
4. [CI 49750451494](https://github.com/153floppa/EdTechBrothers/actions/runs/49750451494) на 20015b4 не принят. Проверка health в smoke через прокси завершилась ошибкой, отчёт ZAP не создан. Точная причина первого отказа не установлена. Добавлена проверка прохождения health через прокси после запуска, проверка сигналов ZAP перенесена в свой шаг.
5. На кандидате повторены все классы. [Реестр](findings-register.md) · [Допуск](release-decision.md) · [Личный вклад](../CONTRIBUTIONS.md) · [ИИ](../AI_USAGE.md).
