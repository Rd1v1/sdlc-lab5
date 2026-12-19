# ЛР 5. Безопасный поиск объекта по GET

[Отчёт с матрицей](REPORT.md) · [Вопросы к защите](ANSWERS.md) · [Протокол тестов](evidence/tests.txt)

Полный цикл по методичке: статический анализ (Semgrep/Sonar), динамическая проверка инъекции (sqlmap) и переход трафика через Burp Suite. Результаты прогонов приложены в [каталоге артефактов](labs4-8/lab5/artifacts) и описаны в [отчёте](REPORT.md).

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

Аннотированная копия этого исходника с разбором каждой уязвимости (в стиле код-ревью ЛР4) находится в [labs4-8/lab5/review/dvwa-blind-low-annotated.php](labs4-8/lab5/review/dvwa-blind-low-annotated.php). Исправления в защищённом приложении прокомментированы в [lab4/protected.py](lab4/protected.py).

### Динамическая проверка sqlmap

Сканер и его ревизия закрепляются скриптом подготовки инструментов. DVWA и защищённый сайт должны быть запущены (`run-labs.ps1 -Action start`).

```powershell
.\scripts\setup-lab-tools.ps1   # клонирует sqlmap c36d056 в .tools/sqlmap, скачивает burp.jar с проверкой SHA-256
$env:PYTHONUTF8 = '1'
.\.venv\Scripts\python.exe lab5\scan_sqlmap.py          # уязвимый DVWA  (порт 4280)
.\.venv\Scripts\python.exe lab5\scan_sqlmap.py --fixed  # защищённый сайт (порт 4281)
```

Первый запуск пишет `artifacts/labs4-8/sqlmap-dvwa/verdict.json` с `"detected": true`, второй — `artifacts/labs4-8/sqlmap-fixed/verdict.json` с `"detected": false`. Скрипт сам сравнивает вердикт sqlmap с ожидаемым и падает при расхождении.

### Перехват трафика через Burp Suite

Burp стартует контейнером `eclipse-temurin` в сети DVWA, прокси слушает `127.0.0.1:18081`.

```powershell
.\scripts\start-analyzers.ps1   # поднимает SonarQube (:9000) и Burp (:18081)
# Только при первом запуске: согласите EULA в консоли Burp:
docker attach sdlc-lab5-burp    # дождаться вопроса, ввести y, отключиться Ctrl+P, Ctrl+Q
$env:PYTHONUTF8 = '1'
.\.venv\Scripts\python.exe -m lab5.burp_probe --proxy-port 18081
```

Проба отправляет через прокси четыре запроса с булевыми payload (`'1'='1` и `'1'='2`) на оба сайта. Ожидаемый вердикт: DVWA различает условия (`exists: true/false`, статусы `200/404`), защищённый сайт на инъекции не реагирует (всегда `404`). Итог фиксируется в `artifacts/labs4-8/burp-probe.json` и в очищенном журнале прокси `artifacts/labs4-8/burp-http-redacted.log`.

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
