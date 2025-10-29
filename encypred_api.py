import os
import urllib.request
import urllib.parse
import json


def zerobounce_verify(email):
    """Verify an email using ZeroBounce API if ZEROBOUNCE_API_KEY is set.

    Returns (True, message) when verification OK or skipped.
    Returns (False, message) when ZeroBounce indicates an invalid/disposable/spam address.
    """
    api_key = os.environ.get('ZEROBOUNCE_API_KEY')
    if not api_key:
        # No API key configured — skip external verification
        return True, "ZeroBounce not configured; skipped external check"

    try:
        base = 'https://api.zerobounce.net/v2/validate'
        params = {
            'api_key': api_key,
            'email': email
        }
        url = base + '?' + urllib.parse.urlencode(params)
        req = urllib.request.Request(url, headers={'User-Agent': 'HealthPredictor/1.0'})
        with urllib.request.urlopen(req, timeout=6) as resp:
            raw = resp.read().decode('utf-8')
            data = json.loads(raw)

        # Example ZeroBounce fields: status, sub_status, domain_age_days, free_email, did_you_mean
        status = data.get('status', '').lower()
        sub_status = (data.get('sub_status') or '').lower()

        # Allow only clear valid addresses or catch-all addresses for now
        if status in ('valid', 'catch_all'):
            # additional check: reject known disposable sub_status
            if 'disposable' in sub_status or 'spamtrap' in sub_status:
                return False, f"Email rejected by ZeroBounce (sub_status={sub_status})"
            return True, f"ZeroBounce status: {status}"

        # Treat everything else as risky/invalid for registration
        return False, f"Email rejected by ZeroBounce (status={status}, sub_status={sub_status})"

    except urllib.error.HTTPError as e:
        return False, f"ZeroBounce HTTP error: {e.code}"
    except urllib.error.URLError as e:
        return False, f"ZeroBounce connectivity error: {e.reason}"
    except Exception as e:
        return False, f"ZeroBounce verification failed: {str(e)}"
