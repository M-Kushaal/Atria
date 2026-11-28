"""Local practitioner sign-in. This prototype still accepts synthetic records only."""
from contextvars import ContextVar
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import hmac
import secrets
import sqlite3
import time
from urllib.parse import urlsplit

from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

doctor_id = ContextVar('doctor_id', default=None)
DATABASE = Path(__file__).with_name('atria.sqlite3')
failures = {}

class ClosingConnection(sqlite3.Connection):
    def __exit__(self, *args):
        try:
            return super().__exit__(*args)
        finally:
            self.close()

def db():
    conn = sqlite3.connect(DATABASE, factory=ClosingConnection)
    conn.execute('CREATE TABLE IF NOT EXISTS doctors (id TEXT PRIMARY KEY, salt TEXT, password TEXT)')
    conn.execute('CREATE TABLE IF NOT EXISTS sessions (token TEXT PRIMARY KEY, doctor TEXT, expires REAL)')
    return conn

def password_hash(password, salt):
    return hashlib.pbkdf2_hmac('sha256', password.encode(), bytes.fromhex(salt), 600000).hex()

class Credentials(BaseModel):
    doctor_id: str = Field(min_length=2, max_length=80, pattern=r'^[A-Za-z0-9_.-]+$')
    password: str = Field(min_length=8, max_length=128)

def install(app):
    @app.middleware('http')
    async def session_guard(request: Request, call_next):
        path = request.url.path
        if path.startswith('/api/'):
            origin = request.headers.get('origin')
            if request.method not in ('GET', 'HEAD', 'OPTIONS') and origin:
                if urlsplit(origin).netloc != request.headers.get('host'):
                    return JSONResponse({'detail': 'Please use this application to save changes.'}, status_code=403)
            with db() as conn:
                session = conn.execute('SELECT doctor FROM sessions WHERE token=? AND expires>?',
                    (hashlib.sha256(request.cookies.get('atria_session', '').encode()).hexdigest(), time.time())).fetchone()
            if not session and path not in ('/api/auth/status', '/api/auth/setup', '/api/auth/login'):
                return JSONResponse({'detail': 'Please sign in.'}, status_code=401)
            token = doctor_id.set(session[0] if session else None)
            try:
                response = await call_next(request)
                response.headers['Cache-Control'] = 'no-store'
                return response
            finally:
                doctor_id.reset(token)
        return await call_next(request)

    @app.get('/api/auth/status')
    def auth_status():
        with db() as conn:
            configured = bool(conn.execute('SELECT 1 FROM doctors LIMIT 1').fetchone())
        return {'configured': configured, 'doctor_id': doctor_id.get()}

    def issue_session(identity):
        token = secrets.token_urlsafe(32)
        with db() as conn:
            conn.execute('DELETE FROM sessions WHERE expires<?', (time.time(),))
            conn.execute('INSERT INTO sessions VALUES (?,?,?)',
                (hashlib.sha256(token.encode()).hexdigest(), identity, time.time()+8*3600))
        response = JSONResponse({'doctor_id': identity})
        response.set_cookie('atria_session', token, httponly=True, samesite='strict', max_age=8*3600)
        return response

    @app.post('/api/auth/setup')
    def setup(data: Credentials):
        with db() as conn:
            conn.execute('BEGIN IMMEDIATE')
            if conn.execute('SELECT 1 FROM doctors LIMIT 1').fetchone():
                raise HTTPException(409, 'A doctor ID is already registered. Please sign in.')
            salt = secrets.token_hex(16)
            conn.execute('INSERT INTO doctors VALUES (?,?,?)', (data.doctor_id, salt, password_hash(data.password, salt)))
            conn.execute('CREATE TABLE IF NOT EXISTS cases (id TEXT PRIMARY KEY, data TEXT)')
            # The first local practitioner retains existing synthetic consultations.
            import json
            for cid, raw in conn.execute('SELECT id,data FROM cases').fetchall():
                case = json.loads(raw)
                if not case.get('doctor_id'):
                    case['doctor_id'] = data.doctor_id
                    conn.execute('UPDATE cases SET data=? WHERE id=?', (json.dumps(case, ensure_ascii=False), cid))
        return issue_session(data.doctor_id)

    @app.post('/api/auth/login')
    def login(data: Credentials, request: Request):
        key = (request.client.host if request.client else '', data.doctor_id)
        count, until = failures.get(key, (0, 0))
        if until < time.time(): count = 0
        if count >= 5: raise HTTPException(429, 'Please wait one minute before trying again.')
        with db() as conn:
            row = conn.execute('SELECT salt,password FROM doctors WHERE id=?', (data.doctor_id,)).fetchone()
        supplied = password_hash(data.password, row[0] if row else '00'*16)
        if not row or not hmac.compare_digest(supplied, row[1]):
            failures[key] = (count+1, time.time()+60)
            raise HTTPException(401, 'Doctor ID or password is incorrect.')
        failures.pop(key, None)
        return issue_session(data.doctor_id)

    @app.post('/api/auth/logout')
    def logout(request: Request):
        with db() as conn:
            conn.execute('DELETE FROM sessions WHERE token=?', (hashlib.sha256(request.cookies.get('atria_session','').encode()).hexdigest(),))
        response = JSONResponse({'signed_out': True})
        response.delete_cookie('atria_session')
        return response
