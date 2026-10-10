# LAB 5 — самостоятельный репозиторий

## Стек

Python 3.13 standard library; DVWA PHP/MariaDB; собственное Semgrep 1.99.0
taint-правило; локальный SonarQube Community 26.9 и SonarScanner; portable sqlmap
с закреплённым commit; Burp Community 2026.1 на Java25 в контейнере. Собственный
исправленный lookup использует SQLite placeholders в LAB4. Все инструменты
остаются в .tools/Docker, секреты — в игнорируемой .state.

## Запуск

Все команды из корня этого репозитория. Python3.13+, Docker Desktop/Linux engine там, где вызывается Docker. Проектные зависимости не устанавливаются глобально.

```powershell
powershell -ExecutionPolicy Bypass -File scripts/setup.ps1
.venv/Scripts/python.exe scripts/test.py
powershell -ExecutionPolicy Bypass -File scripts/setup-lab-tools.ps1
powershell -ExecutionPolicy Bypass -File scripts/run-labs.ps1 start
powershell -ExecutionPolicy Bypass -File scripts/scan-labs.ps1
powershell -ExecutionPolicy Bypass -File scripts/start-analyzers.ps1
.venv/Scripts/python.exe lab5/sonar.py
.venv/Scripts/python.exe -m lab5.burp_probe
powershell -ExecutionPolicy Bypass -File scripts/run-labs.ps1 stop
```

Включены клиент/защищённый обработчик lab4 и Docker-стенд lab8: соседние репозитории не требуются. Burp proxy: localhost18081; Sonar должен показать UP. При первом запуске принять EULA самостоятельно.

## Объяснение кода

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

## Материалы и ограничения

- [lab5-report.md](docs/lab5-report.md)

Исходный README лабораторной: [lab5/README.md](lab5/README.md). Он сохранён как историческая документация монорепозитория; актуальные самостоятельные команды приведены выше. Evidence относится к исходному аудиту 10.10.2026 и не выдаётся за новый запуск этого репозитория. Свежая проверка разделения — VALIDATION.md.

Уязвимые упражнения/сканеры используются только в собственном loopback-стенде. Не запускать несколько копий Docker-стенда одновременно: порты и имена сервисов фиксированы.
