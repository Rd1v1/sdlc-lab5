# LAB 5 — запуск

Команды выполняются в PowerShell из корня репозитория. Требуется Python 3.13+.
Для контейнеров нужен запущенный Docker Desktop с Linux engine.

```powershell
powershell -ExecutionPolicy Bypass -File scripts/setup.ps1
powershell -ExecutionPolicy Bypass -File scripts/setup-lab-tools.ps1
powershell -ExecutionPolicy Bypass -File scripts/run-labs.ps1 start
powershell -ExecutionPolicy Bypass -File scripts/scan-labs.ps1
powershell -ExecutionPolicy Bypass -File scripts/start-analyzers.ps1
```

DVWA: http://127.0.0.1:4280; защищённый сайт: http://127.0.0.1:4281. Учебный вход: `admin` / `password`. Стенды LAB 4, 5 и 8 запускайте по одному.

Дождитесь `UP` на http://127.0.0.1:9000/api/system/status. При первом запуске Burp выполните `docker attach sdlc-lab5-burp`, прочитайте и примите лицензию в его консоли, затем отсоединитесь сочетанием Ctrl+P, Ctrl+Q. Proxy: `127.0.0.1:18081`.

```powershell
.venv/Scripts/python.exe lab5/sonar.py
.venv/Scripts/python.exe -m lab5.burp_probe
.venv/Scripts/python.exe scripts/test.py
```

Результаты сканирования появятся в `artifacts/labs4-8`. Остановка:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/run-labs.ps1 stop
```
