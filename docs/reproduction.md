# Воспроизведение ЕК3

## Проверка версии и стенда

Клонировать репозиторий и выполнить `git checkout --detach <полный SHA сдачи>`. Сверить `git rev-parse HEAD` с отправленным SHA. Для сопоставления с кодом из CI выполнить из корня:

~~~sh
git diff --exit-code "$(cat evidence/candidate/commit.txt)" HEAD -- app tests scripts migrations .github Dockerfile .dockerignore compose.yaml requirements.txt requirements-dev.txt constraints.txt .env.example
(cd evidence && shasum -a 256 -c SHA256SUMS)
~~~

Ожидаются пустой diff и OK по каждому файлу. В [индексе](evidence-index.md) указан ID реально проверенного образа. Сборка из изменяемых тегов и репозиториев пакетов со временем может дать другой ID. Для новой сборки проверить версии и состав заново.

## Короткий прогон с Docker Compose v2

Нужны Docker с Linux-контейнерами, Python 3.12, OpenSSL, свободные локальные порты 5432 и 8000. Использовать чистый checkout без .env, только одноразовую среду с синтетическими данными. Запустить в одном Bash из корня:

~~~sh
set -e
export COMPOSE_PROJECT_NAME="ek3demo$(openssl rand -hex 4)"
export POSTGRES_PASSWORD="$(openssl rand -hex 24)"
export BOOTSTRAP_ADMIN_PASSWORD="$(openssl rand -hex 24)"
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
docker compose up -d --build --wait
docker inspect -f '{{.Image}}' "$(docker compose ps -q api)"
docker compose exec -T api python -m app.cli create-admin --login admin
curl -fsS --retry 8 --retry-connrefused http://127.0.0.1:8000/health
ADMIN_PASSWORD="$BOOTSTRAP_ADMIN_PASSWORD" python scripts/smoke.py
docker compose exec -T db createdb -U checkbalance ek3test
export TEST_DATABASE_URL="postgresql://checkbalance:$POSTGRES_PASSWORD@127.0.0.1:5432/ek3test"
python -m pytest -vv
~~~

Health должен вернуть ok для API и БД. В smoke ожидаются SMOKE PASSED, отказ в выдаче журнала преподавателю, единственное списание и остаток 3000 у родителя. **pytest пересоздаёт public в TEST_DATABASE_URL**. Не подставлять пользовательскую базу. Для повтора на том же стенде повторить только pytest или smoke. После демонстрации остановить созданный проект командой `docker compose down` в том же сеансе.

## Фрагменты для двухминутной демонстрации

~~~sh
python -m pytest -vv tests/test_lessons.py::test_tutor_lesson_contract_and_parent_ledger
python -m pytest -vv tests/test_lessons.py::test_parallel_reports_charge_once
python -m pytest -vv tests/test_access.py::test_repeated_payment_external_id_credits_once
~~~

Первый тест сопоставить с [исходным отказом](../evidence/before.txt). Второй проверяет ответы пяти потоков, запись и баланс. Третий проверяет неизменность баланса и конфликт номера операции. Каждый должен дать PASSED.

## Полный прогон и отчёты

Исполняемая инструкция — [workflow](../.github/workflows/ek3.yml). В чистом Linux runner с Docker, Python 3.12 и доступом к реестрам повторить шаги от Isolated configuration до Dependencies, secrets, image and SBOM. В GitHub Actions прогон создаётся при отправке изменений кода в ek3. Для независимого воспроизведения в собственной копии сделать workflow доступным в основной ветке и запустить workflow_dispatch на проверяемом снимке. Не перемещать сданный тег. При ручном запуске вне Actions использовать отдельную VM, задать RUNNER_TEMP как новый временный каталог, экспортировать три случайных значения из шага конфигурации напрямую вместо GITHUB_ENV. Не применять Cleanup на общем Docker-хосте.

- Артефакт ek3 содержит commit.txt, image-id.txt, версии, tests.txt, smoke.txt и JSON. Bandit с --exit-zero и Trivy возвращают ноль при успешном анализе даже с находками. Проверить содержимое и область, затем применить [условия допуска](gate.md).
- ZAP получает только трафик smoke через локальный прокси. Дождаться пустой очереди. В zap.json сохраняются пути и метаданные сигналов без запросов, заголовков авторизации и тел. Не публиковать сессию прокси и переменные окружения.
- Сравнивать SCA по requirements с отдельным анализом установленных пакетов образа. SBOM описывает состав. В каталоге evidence сжатые JSON читаются через `gzip -dc`. Для архива CI срок запрошен 90 дней, копии отчётов в Git сохраняются вместе со снимком.
