"""Configure a disposable loopback SonarQube and scan only the DVWA fixture."""
import base64
import json
from pathlib import Path
import secrets
import subprocess
import time
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
state = ROOT / '.state/sonar.json'
credentials = json.loads(state.read_text()) if state.exists() else {'password': 'admin'}

def api(route, fields=None):
    token = base64.b64encode(('admin:' + credentials['password']).encode()).decode()
    req = Request('http://127.0.0.1:9000/api/' + route, data=urlencode(fields).encode() if fields is not None else None, headers={'Authorization': 'Basic ' + token})
    with urlopen(req, timeout=20) as response:
        body = response.read()
        return json.loads(body) if body else {}

if credentials['password'] == 'admin':
    password = secrets.token_urlsafe(30) + 'Aa1!'
    api('users/change_password', {'login': 'admin', 'previousPassword': 'admin', 'password': password})
    credentials['password'] = password
    state.write_text(json.dumps(credentials))
try:
    api('projects/create', {'project': 'sdlc-lab5', 'name': 'LAB5 local DVWA review'})
except Exception as err:
    if 'already' not in str(err) and not api('components/show?component=sdlc-lab5'):
        raise
for old in api('user_tokens/search').get('userTokens', []):
    if old['name'].startswith('lab5-'):
        api('user_tokens/revoke', {'name': old['name']})
token_name = 'lab5-' + secrets.token_hex(4)
token = api('user_tokens/generate', {'name': token_name})['token']
envfile = ROOT / '.state/sonar.env'
envfile.write_text('SONAR_TOKEN=' + token + '\n')
try:
    command = ['docker', 'run', '--rm', '--env-file', str(envfile), '-v', str(ROOT / '.tmp/sast-input') + ':/usr/src', 'sonarsource/sonar-scanner-cli@sha256:a3f4215076706c95a17a68c19322ee916e40a3acd081a8c1a1e839e0194afa57', '-Dsonar.host.url=http://host.docker.internal:9000', '-Dsonar.projectKey=sdlc-lab5', '-Dsonar.sources=.', '-Dsonar.scm.disabled=true', '-Dsonar.scanner.metadataFilePath=/usr/src/report-task.txt']
    result = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=300)
    (ROOT/'artifacts/labs4-8/sonar-scan.log').write_text(result.stdout.replace(token, '<redacted>'), encoding='utf-8')
    if result.returncode:
        raise RuntimeError(result.stdout[-3000:])
    properties = dict(line.split('=', 1) for line in (ROOT / '.tmp/sast-input/report-task.txt').read_text().splitlines() if '=' in line)
    task_id = properties['ceTaskId']
    for _ in range(30):
        activity = api('ce/task?id=' + task_id)
        task = activity.get('task', {})
        if task.get('id') != task_id:
            raise RuntimeError('Sonar returned another analysis task')
        if task.get('status') in ('FAILED', 'CANCELED'):
            raise RuntimeError('Sonar analysis failed: ' + task.get('errorMessage', task['status']))
        if task.get('status') == 'SUCCESS':
            break
        time.sleep(2)
    else:
        raise RuntimeError('Sonar analysis did not complete')
    for name, route in [('issues', 'issues/search?componentKeys=sdlc-lab5'), ('hotspots', 'hotspots/search?projectKey=sdlc-lab5'), ('status', 'ce/task?id=' + task_id)]:
        (ROOT/f'artifacts/labs4-8/sonar-{name}.json').write_text(json.dumps(api(route), indent=2), encoding='utf-8')
    print('Sonar analysis completed; local issues/hotspots exported.')
finally:
    try:
        api('user_tokens/revoke', {'name': token_name})
    finally:
        envfile.unlink(missing_ok=True)
