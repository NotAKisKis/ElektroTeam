# Authentication and product archive (T04–T05)

Local setup:
```powershell
python -m pip install -r requirements.txt
python -m app.create_user admin --staff
python -m uvicorn app.main:app --reload
```

The password is entered twice through getpass, not as a command argument.
A user without --staff cannot modify products. No public registration is
included in this batch. The current plan uses a staff flag, not RBAC.

## API

| Method | Path | Access |
|---|---|---|
| POST | /api/auth/login | Public, JSON username and password |
| GET | /api/auth/me | Session cookie |
| POST | /api/auth/logout | Session cookie and CSRF header |
| GET | /api/products | Public, active products only |
| GET | /api/products/{id} | Public, active product only |
| POST | /api/products | Staff + CSRF |
| PUT | /api/products/{id} | Staff + CSRF |
| DELETE | /api/products/{id} | Staff + CSRF; archives, returns 204 |
| GET | /api/admin/products/archived | Staff |
| POST | /api/admin/products/{id}/restore | Staff + CSRF; returns restored product |

Login and me return id, username, is_staff, csrf_token and expires_at
(Unix timestamp in seconds). The server sets an HttpOnly session cookie.
The browser should not copy the cookie to localStorage.

Use matching hostnames (e.g. 127.0.0.1 for both ports, not localhost and
127.0.0.1 mixed). Use credentials: "include" for all authenticated requests.
Keep the CSRF token from login/me in memory and send X-CSRF-Token on writes.
Call GET /api/auth/me after a reload to retrieve it again.
401 = no valid session or bad login credentials.
403 = insufficient rights, bad CSRF token, or disallowed origin.
404 = product absent or archived in public queries.
422 = invalid input.

The session expires eight hours after login; logout revokes it on the server.
Existing product records are migrated to archived=0 without deleting them.
Archived products are absent from public GETs; restore via admin endpoint.
Stock zero remains visible.

Local HTTP is for development only. For HTTPS deployments configure
ELEKTRO_COOKIE_SECURE=1 and ELEKTRO_ALLOWED_ORIGINS (comma-delimited exact
origins). Use HTTPS and a login rate limiter before public deployment.
No public-production hardening or password recovery is included.
