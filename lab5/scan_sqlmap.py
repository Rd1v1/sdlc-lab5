"""Detection only on owned local DVWA and protected application; no data dump."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
from lab4.client import Client

def verify_verdict(returncode, output, fixed):
    """Exit 0 alone is not proof that the expected scanner test passed."""
    if returncode != 0:
        raise RuntimeError(f'sqlmap failed with exit {returncode}')
    finding = 'Parameter: id (GET)' in output and 'Type: boolean-based blind' in output
    negative = 'all tested parameters do not appear to be injectable' in output
    if fixed and (finding or not negative):
        raise RuntimeError('Fixed target: expected explicit negative SQLi verdict')
    if not fixed and not finding:
        raise RuntimeError('DVWA: expected confirmed boolean-based blind finding for id')
    return {'detected': finding, 'expected_result_verified': True}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fixed', action='store_true')
    args = parser.parse_args(argv)
    base = 'http://127.0.0.1:' + ('4281' if args.fixed else '4280')
    client = Client(base)
    if not args.fixed:
        client.dvwa_login()
    cookie = '; '.join(f'{c.name}={c.value}' for c in client.cookies)
    out = Path('artifacts/labs4-8/sqlmap-fixed' if args.fixed else 'artifacts/labs4-8/sqlmap-dvwa')
    out.mkdir(parents=True, exist_ok=True)
    command = [sys.executable, '.tools/sqlmap/sqlmap.py', '-u', base + '/vulnerabilities/sqli_blind/?id=1&Submit=Submit', '-p', 'id', '--batch', '--technique=B', '--level=1', '--risk=1', '--threads=1', '--timeout=5', '--retries=0', '--ignore-code=404', '--flush-session', '--output-dir=' + str(out)]
    if cookie:
        command += ['--cookie=' + cookie, '--string=User ID exists in the database.']
    result = subprocess.run(command, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=240)
    output = result.stdout
    for c in client.cookies:
        if c.name != 'security':
            output = output.replace(c.value, '<redacted>')
    (out / 'console.txt').write_text(output, encoding='utf-8')
    print(output)
    verdict = verify_verdict(result.returncode, output, args.fixed)
    report = {'exit': result.returncode, 'target': base, 'detection_only': True, **verdict}
    (out / 'verdict.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps(report))
    return 0


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (RuntimeError, OSError, subprocess.TimeoutExpired) as error:
        print(f'Validation failed: {error}', file=sys.stderr)
        raise SystemExit(1)
