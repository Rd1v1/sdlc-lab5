# Лабораторная № 5 — статический анализ и параметризованный SQL

Учебный каталог принимает числовой идентификатор, передаёт его в SQLite как параметр и открывает соединение поиска только для чтения.

[Отчёт, результаты анализа и команды Semgrep](labs4-8/lab5/README.md)

## Подготовка и тесты

Выполните команды PowerShell из корня репозитория.

```powershell
python -m venv labs4-8/.venv
labs4-8/.venv/Scripts/python.exe -m pip install -r labs4-8/requirements.txt
labs4-8/.venv/Scripts/python.exe -m unittest discover -s labs4-8/lab5 -v
```

## Запуск локального сервиса

```powershell
labs4-8/.venv/Scripts/python.exe labs4-8/lab5/main.py
```
