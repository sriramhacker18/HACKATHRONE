

import sqlite3
import hashlib
import re
import dns.resolver
import socket
import os
import urllib.request
import urllib.parse
import json

DB_PATH = "predictions.db"

def validate_email(email):
    
    if not email or '@' not in email:
        return False, "Email is required and must contain @"
    
    pattern = r'^[a-zA-Z0-9][a-zA-Z0-9._%+-]*@[a-zA-Z0-9][a-zA-Z0-9.-]*\.[a-zA-Z]{2,}$'
    if not re.match(pattern, email):
        return False, "Invalid email format"
    
    parts = email.split('@')
    if len(parts) != 2:
        return False, "Invalid email format"
    
    local_part, domain = parts
    
    if len(local_part) == 0 or len(local_part) > 64:
        return False, "Email username part is invalid"
    
    if len(domain) == 0 or len(domain) > 255:
        return False, "Email domain is invalid"
    
    if domain.startswith('.') or domain.endswith('.'):
        return False, "Invalid domain format"
    
    if '..' in email:
        return False, "Invalid email format"
    
    invalid_domains = [
        'test.com', 'example.com', 'temp.com', 'fake.com', 
        'dummy.com', 'sample.com', 'invalid.com', 'localhost',
        'test.test', 'fake.fake', 'example.example'
    ]
    if domain.lower() in invalid_domains:
        return False, "Please use a real email address"
    
    try:
        dns.resolver.resolve(domain, 'MX')
        return True, "Valid email"
    except dns.resolver.NXDOMAIN:
        return False, f"Domain '{domain}' does not exist"
    except dns.resolver.NoAnswer:
        return False, f"Domain '{domain}' has no mail server"
    except dns.resolver.Timeout:
        return False, "Email verification timeout. Please try again"
    except Exception as e:
        try:
            socket.gethostbyname(domain)
            return True, "Valid email"
        except socket.gaierror:
            return False, f"Domain '{domain}' cannot be verified"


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

def migrate_database():
    
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    try:
        c.execute("PRAGMA table_info(logs)")
        columns = [col[1] for col in c.fetchall()]
        
        if 'user_id' not in columns:
            print("Adding user_id column to logs table...")
            c.execute("ALTER TABLE logs ADD COLUMN user_id INTEGER")
            conn.commit()
            print("[OK] Migration successful: user_id column added.")
        else:
            print("[OK] Database already up to date. user_id column exists.")
    except Exception as e:
        print(f"[ERROR] Migration failed: {e}")
    finally:
        conn.close()

def init_auth_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()
    migrate_database()

def hash_password(password):
    
    return hashlib.sha256(password.encode()).hexdigest()

def register_user(email, password):
    
    is_valid, message = validate_email(email)
    if not is_valid:
        return False, message

    # run ZeroBounce verification when configured
    zb_ok, zb_msg = zerobounce_verify(email)
    if not zb_ok:
        return False, zb_msg
    
    if len(password) < 6:
        return False, "Password must be at least 6 characters"
    
    try:
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        password_hash = hash_password(password)
        c.execute("INSERT INTO users (email, password_hash) VALUES (?, ?)", 
                 (email.lower(), password_hash))
        conn.commit()
        conn.close()
        return True, "Registration successful"
    except sqlite3.IntegrityError:
        return False, "Email already registered"
    except Exception as e:
        return False, f"Registration failed: {str(e)}"

def login_user(email, password):
    
    is_valid, message = validate_email(email)
    if not is_valid:
        return False, None, message
    
    try:
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        password_hash = hash_password(password)
        c.execute("SELECT id, email FROM users WHERE email = ? AND password_hash = ?", 
                 (email.lower(), password_hash))
        user = c.fetchone()
        conn.close()
        
        if user:
            return True, user[0], user[1]  
        else:
            return False, None, "Invalid email or password"
    except Exception as e:
        return False, None, f"Login failed: {str(e)}"

def get_user_by_id(user_id):
    
    try:
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute("SELECT email FROM users WHERE id = ?", (user_id,))
        user = c.fetchone()
        conn.close()
        return user[0] if user else None
    except:
        return None
