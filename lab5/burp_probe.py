"""Send two boolean tests through real Burp, never bypassing its proxy socket."""
import http.client
import argparse
import json
import re
import time
from pathlib import Path
from urllib.parse import urlencode
from lab4.client import Client

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--proxy-port', type=int, default=18081)
args = parser.parse_args()
if not 1024 <= args.proxy_port <= 65535:
    parser.error('Proxy port must be 1024..65535')
client = Client('http://127.0.0.1:4280')
client.dvwa_login()
cookie = '; '.join(f'{c.name}={c.value}' for c in client.cookies)
report = []
for port in (4280, 4281):
    for value in ("1' AND '1'='1", "1' AND '1'='2"):
        target = f'http://host.docker.internal:{port}/vulnerabilities/sqli_blind/?' + urlencode({'id': value, 'Submit': 'Submit'})
        connection = http.client.HTTPConnection('127.0.0.1', args.proxy_port, timeout=15)
        try:
            connection.request('GET', target, headers={'Cookie': cookie if port == 4280 else '', 'Connection': 'close'})
            response = connection.getresponse()
            body = response.read().decode(errors='replace')
            report.append({'target': target, 'status': response.status, 'exists': 'User ID exists in the database.' in body, 'missing': 'MISSING' in body})
        finally:
            connection.close()
assert [r['exists'] for r in report] == [True, False, False, False], report
assert [r['status'] for r in report] == [200, 404, 404, 404], report
Path('artifacts/labs4-8/burp-probe.json').write_text(json.dumps({'proxy': f'127.0.0.1:{args.proxy_port}', 'requests': report}, indent=2))
log = Path('.state/burp/http.log')
time.sleep(1)  # allow Burp's file logger to flush the captured responses
if log.exists():
    text = log.read_text(errors='replace')
    text = re.sub(r'(?im)^(Cookie|Set-Cookie):.*$', r'\1: <redacted>', text)
    Path('artifacts/labs4-8/burp-http-redacted.log').write_text(text, encoding='utf-8')
print(json.dumps(report, indent=2))
