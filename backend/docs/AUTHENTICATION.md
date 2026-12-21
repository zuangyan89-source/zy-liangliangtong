# Account authentication (MVP)

- Public self-registration is disabled. Staff do not need accounts or passwords; they use published materials, fault lookup and practice features without signing in.
- Passwords are stored as Argon2 hashes; plaintext passwords are never persisted.
- Only administrator accounts can use interactive login; login returns a signed JWT access token that expires after 60 minutes.
- Configure a long, random `JWT_SECRET_KEY` in the hosting platform's secret settings. Never commit the secret.
- Apply schema changes from `backend/` with `alembic upgrade head`.
- Create the first administrator from a trusted server console with `python scripts/create_admin.py` (run from `backend/`). The script prompts for the password without echoing it and refuses to overwrite an existing account.
- Admin role is checked against the current database record on every protected request. Administrator accounts are created only from a trusted server console.
- Configure exact frontend origins in `CORS_ORIGINS`; do not use a wildcard when credentials are enabled.
- The frontend keeps the short-lived access token in session storage for the current browser tab.

## Before broad public launch

This MVP does not yet include email verification, password reset, refresh tokens, rate limiting, account lockout, multi-factor authentication or SSO. Add these controls before broad public launch and use HTTPS everywhere.
