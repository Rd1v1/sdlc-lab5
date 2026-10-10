# LAB 5 — SQL injection: SAST, sqlmap, Burp

Автор: Ермилов, БСБО-01-23. Условие: https://sdlc.yonote.ru/share/SDLC_Lab_5.

## Код и исправление

DVWA `vulnerabilities/sqli_blind/source/low.php` берёт `$_GET['id']`, вставляет
его между кавычками в SELECT, передаёт строку в mysqli_query / SQLite query.
Это CWE-89: данные становятся синтаксисом SQL. Boolean blind означает, что
результат наблюдаем по существованию записи (200 / 404), даже без вывода полей.

Исправление — `Store.lookup` в `lab4/protected.py`: `WHERE id=?`, значение
передаётся отдельно, только ASCII decimal до 9 цифр. Параметризация — основная
граница SQL/данные; валидация — дополнительное ограничение предметной области.
HTML поля объекта экранируются, ошибки БД не раскрываются.

Страница условия смешивает Blind SQLi, `/sqli/` и поля username/password.
Реализованы `/sqli/`, `/sqli_blind/`, основной селектор `id` и совместимый
`username` как селектор; password/user_token/Login допускаются и не влияют на SQL.
Это поиск публичных учебных объектов, не обход авторизации к приватным данным.

## Фактические результаты

| Инструмент | DVWA low | Исправленный обработчик |
| --- | --- | --- |
| Semgrep 1.99.0, собственное taint-правило | 2 SQL sinks: mysqli и SQLite | параметризованный Python проверен тестами/ревью |
| SonarQube Community 26.9.0 | анализ успешен; 4 code smells, 0 hotspots | не заявляется обнаружение SQLi SonarQube |
| sqlmap, commit c36d0564814ba4c2c92ab1d470596d36f090b3c7 | id: AND boolean-based blind, MariaDB | инъекция не обнаружена ограниченным профилем |
| Burp Community 2026.1-44429, реальный proxy | true:200/exists; false:404/missing | оба payload:404/missing |

Semgrep `lab5/semgrep.yaml` явно задаёт GET как source и SQL-вызов как sink.
Это локальное специализированное правило, не заявление об универсальном анализаторе.
SonarQube запускался локально; отсутствие его находки не отменяет подтверждённую SQLi.
Burp Community использован как прокси для сравнения запросов/ответов, не как
платный автоматический Scanner. Его лицензия принята с разрешения пользователя.

Два запроса: `id=1' AND '1'='1` и `id=1' AND '1'='2`.
`lab5/burp_probe.py` подключается напрямую к сокету Burp на 127.0.0.1:8080;
абсолютный URL host.docker.internal маршрутизирует контейнер Burp к собственному
стенду на Windows. Прямое соединение в этом сравнении не подменяет Burp.
Сессия DVWA создаётся отдельно; Cookie в сохранённом журнале удалён.

## Повторение

```
powershell -ExecutionPolicy Bypass -File scripts/setup-lab-tools.ps1
powershell -ExecutionPolicy Bypass -File scripts/run-labs.ps1 start
.venv/Scripts/python.exe -m lab5.scan_sqlmap
.venv/Scripts/python.exe -m lab5.scan_sqlmap --fixed
```

Полный SAST/Trivy запуск: `scripts/scan-labs.ps1`.
SonarQube/Burp запускаются отдельным `scripts/start-analyzers.ps1`, затем:

```
.venv/Scripts/python.exe lab5/sonar.py
.venv/Scripts/python.exe -m lab5.burp_probe
```

Отчёты: `docs/evidence/labs4-8/semgrep.json`, `sonar-*.json`, `sonar-scan.log`,
`sqlmap-*-console.txt`, `burp-probe.json`, `burp-http-redacted.log`.
Не использованы dump, получение файлов ОС или команды на стороне БД.
Отрицательный результат ограниченного sqlmap не является доказательством отсутствия
любых уязвимостей; здесь он дополнен проверкой точного SQL-вызова и регрессиями.
