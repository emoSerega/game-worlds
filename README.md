# Каталог игровых миров

Лабораторная работа № 6. Серверное приложение с CI/CD на Python 3.12.
Каталог хранит описания вымышленных миров. Для каждого мира задаются название, жанр, описание и лимит игроков.
Регистрации нет. Запускайте учебный сервер локально.

## 1. Первый запуск на Windows

1. Установите [Python 3.12](https://www.python.org/downloads/windows/) с Python Launcher, [Git](https://git-scm.com/download/win) и [Docker Desktop](https://www.docker.com/products/docker-desktop/). Для публикации нужен аккаунт GitHub. Для тестов достаточно Python.
2. Распакуйте ZIP через «Извлечь всё». Откройте папку, где видны main.py и Dockerfile. В адресной строке Проводника введите powershell и нажмите Enter. Команды ниже выполняйте по одной.
3. Проверьте версию Python, создайте отдельное окружение, установите зависимости и запустите тесты.

~~~powershell
py -3.12 --version
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-test.txt
.\.venv\Scripts\python.exe -m unittest -v
.\.venv\Scripts\python.exe -m uvicorn main:app --reload
~~~

Ожидаемый результат тестов — Ran 11 tests и OK. Возможно предупреждение об устаревании httpx в TestClient. Оно не означает падение тестов.
main:app означает «возьми объект app из main.py». Параметр --reload перезапускает сервер при правках кода.
Пока сервер работает, окно занято. Остановить его можно сочетанием Ctrl+C.
Если команда py не найдена, проверьте python --version и при наличии версии 3.12 замените py -3.12 на python.
На Linux/macOS используйте python3.12 и .venv/bin/python вместо Windows-путей.

## 2. Демонстрация API в браузере

Откройте [проверку сервера](http://127.0.0.1:8000/health), затем [Swagger UI](http://127.0.0.1:8000/docs). Для загрузки интерфейса нужен интернет.
API — способ взаимодействия программ. Клиент отправляет HTTP-запрос, сервер читает данные из SQLite или изменяет их и отвечает кодом состояния и, как правило, JSON.
Адрес 127.0.0.1 обозначает ваш компьютер, 8000 — порт сервера. По адресу / маршрута нет, используйте /docs.

1. Раскройте POST /worlds → Try it out. В Request body вставьте объект ниже и нажмите Execute.

~~~json
{
  "name": "Аркадия",
  "genre": "Фэнтези",
  "description": "Город над облаками",
  "max_players": 32
}
~~~

2. В Server response увидите 201 и id. Его создаёт база. Дальше подставляйте полученное число в world_id.
3. Повторите POST. Ответ 409 означает, что название уже занято. Попробуйте другое название и max_players равное 0. Ответ 422 означает ошибку данных.
4. GET /worlds → Try it out → Execute вернёт список. Введите в q часть названия «арк», а в genre — «фэнтези». Оба фильтра действуют одновременно. При отсутствии совпадений вернётся [].
5. GET /worlds/{world_id} вернёт одну карточку с кодом 200. В PUT /worlds/{world_id} отправьте все четыре поля из примера, изменив 32 на 64. Проверьте результат через GET.
6. DELETE /worlds/{world_id} вернёт 204 с пустым телом. Повторный GET этой карточки вернёт 404.

## 3. Устройство проекта

| Файл | Назначение |
|---|---|
| main.py | Модели Pydantic проверяют данные. Функции под @app обрабатывают запросы. SQL работает с таблицей worlds. |
| requirements.txt и requirements-test.txt | Библиотеки для сервера и дополнительные зависимости тестирования |
| test_api.py | unittest запускает запросы TestClient в отдельной временной базе для каждого теста |
| Dockerfile | Инструкция сборки образа с Python и приложением |
| .dockerignore и .gitignore | Исключают локальные файлы, окружение и базу из сборки или Git |
| docs/openapi.json | Машиночитаемое описание методов, полей и кодов ответа |
| docs/index.html | Страница Swagger UI для GitHub Pages |
| export.py | Пересоздаёт JSON из описания API в коде |
| .github/workflows/ci.yml | Автоматическая проверка |
| .github/workflows/publish.yml | Проверка основной ветки и две публикации |

При первом запуске создаётся worlds.db. Название сравнивается через casefold(), поэтому «Лес» и «лес» считаются одинаковыми. Ограничение UNIQUE в базе защищает от дублей. Параметры передаются в SQL через знаки вопроса. Поиск выполняется в Python и подходит для небольшого каталога.

После изменения API обновите схему и повторите тесты. Если схему забыть, test_schema остановит публикацию.

~~~powershell
.\.venv\Scripts\python.exe export.py
.\.venv\Scripts\python.exe -m unittest -v
~~~

## 4. Docker

Остановите Uvicorn через Ctrl+C. Запустите Docker Desktop, дождитесь готовности движка Linux и выполните в папке проекта следующие команды.

~~~powershell
docker version
docker build -t game-worlds:local .
docker run --name worlds-demo -d -p 127.0.0.1:8000:8000 -v worlds-data:/data game-worlds:local
docker ps
docker logs worlds-demo
Invoke-RestMethod http://127.0.0.1:8000/health
~~~

Точка задаёт папку сборки. Образ — упакованное приложение, контейнер — запущенный экземпляр. Параметр -d запускает его в фоне, -p связывает порты, -v сохраняет базу в отдельном томе. У контейнера своя база, поэтому локально созданных записей в нём сначала нет. Проверьте /docs и создайте мир. Для остановки и удаления контейнера выполните команды ниже. Том сохранится.

~~~powershell
docker stop worlds-demo
docker rm worlds-demo
~~~

Повторите docker run с тем же томом и проверьте GET /worlds. Если порт занят, остановите другой сервер или замените 127.0.0.1:8000:8000 на 127.0.0.1:8001:8000 и откройте /docs на порту 8001.

## 5. Публикация в GitHub

1. Войдите в [GitHub](https://github.com/new). Создайте репозиторий game-worlds, выберите Public. Оставьте README, .gitignore и лицензию выключенными, чтобы репозиторий был пустым.
2. В Settings → Pages → Build and deployment → Source выберите GitHub Actions. Если раздел ещё недоступен, вернитесь к нему сразу после первого push. В Settings → Actions → General проверьте, что разрешён запуск используемых actions.
3. В PowerShell из папки с Dockerfile выполните команды ниже. Замените YOUR_LOGIN на свой логин. Если Git впервые спрашивает имя и почту, выполните git config user.name "Ваш логин" и git config user.email "Ваш адрес из GitHub Settings → Emails" после git init. Для публичных коммитов можно взять адрес noreply из настроек GitHub.

~~~powershell
git init -b main
git add .
git status
git commit -m "Добавлен каталог игровых миров с тестами и CI/CD"
git remote add origin https://github.com/YOUR_LOGIN/game-worlds.git
git push -u origin main
~~~

git add подготавливает изменения, commit сохраняет снимок, remote привязывает удалённый репозиторий, push отправляет коммит. При первой отправке пройдите вход через браузер. Не добавляйте токены в файлы. В git status до коммита должны быть оба файла .github/workflows, без .venv и worlds.db. Отправляйте распакованный проект, а не ZIP.

4. В Actions → Publish откройте запуск. Сначала выполняется check, затем параллельно docs и image. Если Pages включены позже, откройте Publish → Run workflow → main либо Re-run failed jobs. При ошибке откройте красный шаг и прочитайте его журнал.
5. Скопируйте URL из результата docs или Settings → Pages. Обычно это https://YOUR_LOGIN.github.io/game-worlds/ . На главной странице репозитория справа у About нажмите шестерёнку, вставьте адрес в Website и сохраните. Откройте ссылку в приватном окне. GitHub Pages раздаёт HTML и JSON. Выполнять запросы следует через /docs запущенного сервера.
6. После первого успешного image откройте профиль GitHub → Packages → game-worlds → Package settings → Danger Zone → Change visibility → Public. Подтвердите по подсказке GitHub. Публичность пакета настраивается отдельно. Публикуйте только учебные данные. Для публичного пакета обратное изменение видимости может быть недоступно.
7. Проверьте скачивание без входа. Укажите логин строчными буквами. Следующие команды создают пустую папку настроек клиента Docker и не меняют вашу обычную авторизацию.

~~~powershell
$anon = Join-Path $env:TEMP ([guid]::NewGuid().ToString())
New-Item -ItemType Directory -Path $anon
docker --config "$anon" pull ghcr.io/your_login/game-worlds:latest
~~~

Если Docker Desktop использует отдельный контекст и команда не видит движок, проверьте скачивание на другом компьютере без входа в GHCR. При denied проверьте видимость пакета и адрес. Чтобы запустить скачанное приложение, в команде docker run из раздела 4 замените game-worlds:local на ghcr.io/your_login/game-worlds:latest. Старый контейнер с тем же именем предварительно остановите и удалите.

## 6. Как показать преподавателю работу CI/CD

CI — автоматическая проверка изменений. CD в этой работе — автоматическая публикация документации и образа после проверки main. Ветка — отдельная линия изменений. Pull Request (PR) — предложение объединить ветку с основной.

~~~powershell
git switch -c demo-pr
Add-Content -Path README.md -Value "API version 1.0.0" -Encoding utf8
git add README.md
git commit -m "Проверка запуска CI на Pull Request"
git push -u origin demo-pr
~~~

На GitHub выберите Compare & pull request → base main → compare demo-pr → Create pull request. В Checks откройте API tests и дождитесь OK. Нажмите Merge pull request → Confirm merge. В Actions появится новый Publish. Для синхронизации выполните git switch main и git pull.

В ci.yml событие pull_request запускает тесты, workflow_call позволяет повторно вызвать их из publish.yml. Условие needs: check защищает от публикации при ошибке. Для Pages используются pages: write и id-token: write. Для GHCR используется packages: write и встроенный GITHUB_TOKEN. Образ получает теги latest и SHA коммита для воспроизводимости. Сам сервер в облаке этот процесс не запускает.

## 7. Что приложить к отчёту

Сохраните ссылки на репозиторий, PR, успешный запуск Publish, Pages и пакет. Сделайте скриншоты тестов, ответа 201, docker ps с /health, зелёных Checks, двух публикаций и анонимного docker pull. Заполните отчёт фактическими результатами.

Код, сценарии тестов, OpenAPI и шаблон Swagger UI разработаны с помощью ChatGPT. Схема экспортируется из FastAPI.

Справка: [Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages) · [GHCR](https://docs.github.com/en/packages/working-with-a-github-packages-registry/working-with-the-container-registry) · [Видимость пакета](https://docs.github.com/en/packages/learn-github-packages/configuring-a-packages-access-control-and-visibility).
