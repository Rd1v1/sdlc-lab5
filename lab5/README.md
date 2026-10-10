# LAB 5 — SQL injection и анализаторы

## Стек

Python 3.13 standard library; DVWA PHP/MariaDB; собственное Semgrep 1.99.0
taint-правило; локальный SonarQube Community 26.9 и SonarScanner; portable sqlmap
с закреплённым commit; Burp Community 2026.1 на Java25 в контейнере. Собственный
исправленный lookup использует SQLite placeholders в LAB4. Все инструменты
остаются в .tools/Docker, секреты — в игнорируемой .state.

## Инструкция

Команды — из корня, с запущенным Docker Desktop:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/setup-lab-tools.ps1
powershell -ExecutionPolicy Bypass -File scripts/run-labs.ps1 start
.venv/Scripts/python.exe -m lab5.scan_sqlmap
.venv/Scripts/python.exe -m lab5.scan_sqlmap --fixed
.venv/Scripts/python.exe scripts/test.py --lab 5
```

Первый sqlmap должен подтвердить boolean-based blind injection параметра id
в собственном DVWA; второй — явный negative verdict исправленного сайта.
Wrapper теперь возвращает ненулевой код при ошибке сканера, пустом выводе или
неожиданном результате. Журналы и verdict.json: artifacts/labs4-8/sqlmap-*.

Полная цепочка Semgrep/sqlmap/Trivy/runtime: `scripts/scan-labs.ps1`.
Для Sonar и Burp:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/start-analyzers.ps1
.venv/Scripts/python.exe lab5/sonar.py
.venv/Scripts/python.exe -m lab5.burp_probe
```

Перед Sonar дождитесь `status=UP` на http://127.0.0.1:9000/api/system/status.
Входящий Burp proxy — 127.0.0.1:18081; порт 8080 оставлен другим приложениям.
Можно выбрать `start-analyzers.ps1 -BurpPort 18082`, тогда probe запускать с
`--proxy-port 18082`. Внутри контейнера Burp listener всегда 8080.
На первом запуске требуется самостоятельное принятие EULA; для существующего
проектного профиля лицензия ранее принята с разрешения пользователя.

## Как устроен код

1. `semgrep.yaml`: источник — `$_GET[$KEY]`; sinks — mysqli_query и DB->query.
   Taint проходит через SQL-строку с интерполяцией id. Это локальное правило
   для двух веток DVWA, а не универсальная гарантия обнаружения SQLi.
2. `scan_sqlmap.py`: Client получает локальную сессию; sqlmap выполняет только
   boolean technique B, level1/risk1, один поток. `verify_verdict` проверяет
   подтверждённую секцию finding либо отрицательный итог, не лишь exit0.
   Cookie в сохранённом выводе заменён маркером. Dump/OS commands не выполняются.
3. `sonar.py`: настраивает отдельный localhost-проект, создаёт временный token,
   запускает scanner на PHP-фикстуре и читает ceTaskId именно этого сканирования.
   Ждёт SUCCESS этой задачи, экспортирует issues/hotspots/status, отзывает token.
   Случайный административный пароль хранится только в .state/sonar.json.
4. `burp_probe.py`: прямое подключение к proxy socket Burp отправляет абсолютные
   URL host.docker.internal:4280/4281. Пара true/false отличается SQL-условием.
   Проверяются ответы 200/404 для DVWA и 404/404 для fixed; cookie headers удалены
   из экспортированного журнала. Это реальная проверка через Community Proxy,
   не платный автоматический Burp Scanner.
5. `lab4.protected.Store.lookup`: ASCII decimal-проверка и `WHERE id=?`; данные
   передаются отдельно от SQL, HTML экранируется. Валидация дополняет binding.

## Результаты и ограничения

Исторический Sonar профиль нашёл code smells, но не SQLi: это явно раскрыто,
а обнаружение подтверждено Semgrep/sqlmap/Burp. Новый запуск проверяется отдельно
в [аудите](../docs/audit-2026-10-10.md). [Ревью исходника](../docs/lab5-report.md).
Отрицательный sqlmap с ограниченным профилем не доказывает отсутствие всех SQLi;
здесь он дополнен ревью SQL-вызова и регрессиями. Страница условия смешивает
`sqli/`, blind и login-поля: fixed поддерживает оба маршрута, id и legacy username.
Объекты публичные учебные; проверка пароля не является системой личных кабинетов.
