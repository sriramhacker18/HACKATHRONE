import time
import json
import sys

BASE = 'http://127.0.0.1:5000'
models = [
    'diabetes','heart_disease','stroke','hypertension','kidney_disease','liver_disease','cancer'
]

RESULT_FILE = 'integration_test_result.txt'

def write(msg):
    with open(RESULT_FILE, 'a', encoding='utf-8') as f:
        f.write(msg + '\n')
    print(msg)


try:
    import requests
    HAS_REQUESTS = True
except Exception:
    HAS_REQUESTS = False


class SimpleSession:
    """A tiny requests-like session using urllib for environments without 'requests'.
    Supports .post(url, json=..., timeout=...) and .get(url, timeout=...)."""
    def __init__(self):
        import http.cookiejar, urllib.request
        self.cj = http.cookiejar.CookieJar()
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(self.cj))

    def post(self, url, json=None, timeout=10):
        import urllib.request
        data = None
        headers = {'Content-Type': 'application/json'}
        if json is not None:
            data = json_dumps(json).encode('utf-8')
        req = urllib.request.Request(url, data=data, headers=headers, method='POST')
        with self.opener.open(req, timeout=timeout) as res:
            body = res.read().decode('utf-8')
            return SimpleResponse(res.getcode(), body)

    def get(self, url, timeout=10):
        import urllib.request
        req = urllib.request.Request(url, method='GET')
        with self.opener.open(req, timeout=timeout) as res:
            body = res.read().decode('utf-8')
            return SimpleResponse(res.getcode(), body)


class SimpleResponse:
    def __init__(self, status_code, text):
        self.status_code = status_code
        self.text = text


def json_dumps(obj):
    return json.dumps(obj, separators=(',', ':'), ensure_ascii=False)


def run_test():
    # clear previous result
    open(RESULT_FILE, 'w', encoding='utf-8').close()

    if HAS_REQUESTS:
        s = requests.Session()
    else:
        s = SimpleSession()
        write('Note: requests not installed — using urllib fallback')

    email = f'test_user_{int(time.time())}@example.org'
    password = 'password123'

    write(f'Registering user {email}')
    try:
        if HAS_REQUESTS:
            resp = s.post(f'{BASE}/api/register', json={'email': email, 'password': password}, timeout=10)
            status = resp.status_code
            text = resp.text
        else:
            resp = s.post(f'{BASE}/api/register', json={'email': email, 'password': password}, timeout=10)
            status = resp.status_code
            text = resp.text
        write(f'Register: {status} {text}')
    except Exception as e:
        write(f'Register error: {e}')
        return

    write('Logging in')
    try:
        resp = s.post(f'{BASE}/api/login', json={'email': email, 'password': password}, timeout=10)
        status = resp.status_code
        text = resp.text
        write(f'Login: {status} {text}')
    except Exception as e:
        write(f'Login error: {e}')
        return

    if status != 200:
        write('Login failed, aborting smoke test')
        return

    # make one prediction per model
    for m in models:
        payload = {
            'age': 68,
            'bmi': 31.2,
            'glucose': 180,
            'cholesterol': 250,
            'blood_pressure': 150,
            'model': m
        }
        write(f'\nPredicting with model: {m}')
        try:
            pr = s.post(f'{BASE}/api/predict', json=payload, timeout=10)
            write(f'Predict status: {pr.status_code} {pr.text}')
        except Exception as e:
            write(f'Predict error for {m}: {e}')

    write('\nFetching history')
    try:
        hr = s.get(f'{BASE}/api/history', timeout=10)
        write(f'History status: {hr.status_code} {hr.text}')
    except Exception as e:
        write(f'History error: {e}')

    write('\nLogging out')
    try:
        lo = s.post(f'{BASE}/api/logout', timeout=10)
        write(f'Logout: {lo.status_code} {lo.text}')
    except Exception as e:
        write(f'Logout error: {e}')

    write('\nSmoke test completed')


if __name__ == '__main__':
    run_test()
