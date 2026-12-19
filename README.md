# ЛР 5. Безопасный поиск объекта по GET

[Отчёт с матрицей](REPORT.md) · [Вопросы к защите](ANSWERS.md) · [Протокол тестов](evidence/tests.txt)

Актуальный код находится в [labs4-8/lab5](labs4-8/lab5). Приложение ищет объект в SQLite. Для анализа PHP используется отдельный файл из официального репозитория DVWA. Старые каталоги верхнего уровня и вспомогательные скрипты из предыдущих версий не участвуют в сборке.

## Подготовка и проверка

Команды выполняются в PowerShell 7 из корня этого репозитория. Проверено на Windows x64 с Python 3.14.5. Пакеты устанавливаются в локальную `.venv`. Версии прямых и транзитивных зависимостей зафиксированы в [requirements-win.lock](requirements-win.lock).

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -B -m unittest discover -s labs4-8/lab5 -v
```

Все шесть тестов должны пройти. Для ручной проверки выполните следующую команду.

```powershell
.\.venv\Scripts\python.exe labs4-8/lab5/main.py
```

Откройте [объект 1](http://127.0.0.1:8045/vulnerabilities/sqli_blind/?id=1&Submit=Submit). Ожидается HTTP 200 с названием «Архив». Для `id=99` ожидается 404. Остановите процесс сочетанием Ctrl+C.

## Повтор статического анализа

```powershell
.\verify-static.ps1
```

При первом запуске скрипт скачивает [закреплённый учебный исходник](https://github.com/digininja/DVWA/blob/502ac150ce37c20ca6e04cab7c5ca959f315f2d0/vulnerabilities/sqli_blind/source/low.php) в исключённый из Git каталог `.state/php`. Допустима передача локальной копии через `-Source`. Скрипт проверяет SHA-256 и передаёт файл анализатору как текст. Результат проверяется по двум ожидаемым строкам и отсутствию ошибок разбора.

### SonarQube

На проверяемой машине используется Docker Desktop с Linux Engine. Установленный сервер `sonarqube:community` версии 26.12.0.136340 находится в контейнере `sdlc-lab5-sonar`. На другой машине новый локальный сервер можно создать однократно следующей командой.

```powershell
docker run -d --name sdlc-lab5-sonar -p 127.0.0.1:19005:9000 sonarqube@sha256:94ee8e7807f7eabc591eb00000a71d6d4e13327e631a3af0cd9b8abe2d3d6be6
```

Если сервер уже существует, достаточно `docker start sdlc-lab5-sonar`. После готовности [сервера](http://127.0.0.1:19005/) создайте локальный проект `sdlc-lab5-dvwa`, скопируйте стандартный PHP-профиль в `SDLC LAB 5 PHP`, включите в копии `php:S2077` и назначьте её проекту. Для запуска нужен пользовательский токен с доступом к профилю, результатам и запуску анализа. Сканер работает в сетевом пространстве локального сервера.

```powershell
$env:SONAR_TOKEN = Read-Host 'Временный токен локального SonarQube' -MaskInput
try { .\verify-static.ps1 -Sonar } finally { Remove-Item Env:\SONAR_TOKEN }
```

Отзовите временный токен на сервере после проверки. [Скрипт](verify-static.ps1) ждёт выполнения серверной задачи, затем выгружает открытые замечания и hotspots. Повторный запуск обновляет журналы и метки времени в [каталоге результатов](labs4-8/lab5/artifacts).
