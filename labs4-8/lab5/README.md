# LAB 5 — статический анализ и параметризованный SQL

В исходнике задания значение `id` поступает из HTTP-запроса и вставляется в строку SQL до обращения к MySQL. Изменение самой структуры запроса пользовательским вводом — [CWE-89](https://cwe.mitre.org/data/definitions/89.html). Подавление ошибок СУБД оставляет различия в ответе сервера и не исправляет формирование SQL. [Задание](https://sdlc.yonote.ru/share/SDLC_Lab_5)

В [main.py](main.py) приложение принимает один числовой идентификатор и передаёт его в драйвер отдельным аргументом. Текст `SELECT id, name FROM objects WHERE id = ?` остаётся фиксированным. Соединение поиска открывается в режиме только для чтения.

```powershell
# Запустить локальный каталог
labs4-8/.venv/Scripts/python.exe labs4-8/lab5/main.py
```

Адрес примера — `http://127.0.0.1:8045/vulnerabilities/sqli_blind/?id=1&Submit=Submit`. Результаты тестов проверяют известный объект, HTTP 404 для отсутствующего объекта и HTTP 400 для некорректного идентификатора.

Эталон для статического анализа — [исходник DVWA на зафиксированном коммите](https://github.com/digininja/DVWA/blob/502ac150ce37c20ca6e04cab7c5ca959f315f2d0/vulnerabilities/sqli_blind/source/low.php). Он читается анализатором как исходный текст. Динамическая эксплуатация через sqlmap и Burp остаётся за рамками этой реализации.

## Результат Semgrep

Локальное [правило анализа](php-sql-taint.yml) отслеживает поток данных от `$_GET[…]` к аргументу SQL в `mysqli_query()` или `query()`. Semgrep 1.188.0 разобрал один PHP-файл и вернул **две находки CWE-89**. Строка 13 относится к ветке MySQL, строка 34 — к ветке SQLite. В обеих ветках значение `id` попадает в строящийся SQL. [Отчёт JSON](artifacts/semgrep-dvwa.json)

Для повторной проверки сохрани указанный выше PHP-файл в `.tmp/sdlc-assignments/lab5-source/dvwa-blind-low.php`. Команды выполняются из корня репозитория.

```powershell
python -m venv labs4-8/lab5/.venv
labs4-8/lab5/.venv/Scripts/python.exe -m pip install -r labs4-8/lab5/requirements-analysis.txt
New-Item -ItemType Directory -Force labs4-8/lab5/artifacts | Out-Null
labs4-8/lab5/.venv/Scripts/semgrep.exe scan --metrics=off --disable-version-check --no-git-ignore --config labs4-8/lab5/php-sql-taint.yml --json --output labs4-8/lab5/artifacts/semgrep-dvwa.json .tmp/sdlc-assignments/lab5-source/dvwa-blind-low.php
```

## Результат SonarQube

SonarQube Community Build 26.12 и SonarScanner CLI 8.5 успешно обработали тот же PHP-файл. В отдельном профиле `SDLC LAB 5 PHP` включено правило `php:S2077` для динамически сформированных SQL-запросов. В этом прогоне SonarQube вернул **0 замечаний и 0 hotspots**. PHP-правило `S3649` для анализа потоков данных отсутствовало в установленном сервере. Код-ревью и две находки Semgrep объясняют, почему пустой отчёт SonarQube здесь недостаточен. [Лог SonarScanner](artifacts/sonar-scanner.log) · [Замечания](artifacts/sonarqube-issues.json) · [Hotspots](artifacts/sonarqube-hotspots.json)

Локальный проект SonarQube называется `sdlc-lab5-dvwa`. Сервер опубликован только на `127.0.0.1:19005`. [Панель проекта](http://127.0.0.1:19005/dashboard?id=sdlc-lab5-dvwa)
