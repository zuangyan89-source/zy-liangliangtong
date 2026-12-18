# Account authentication (MVP)

- Public registration creates learner accounts only. The client cannot choose a role.
- Passwords are stored as Argon2 hashes; plaintext passwords are never persisted.
- Login returns a signed JWT access token that expires after 60 minutes.
- Configure a long, random `JWT_SECRET_KEY` in the hosting platform's secret settings. Never commit the secret.
- Apply schema changes from `backend/` with `alembic upgrade head`.
- Create the first administrator from a trusted server console with `python scripts/create_admin.py` (run from `backend/`). The script prompts for the password without echoing it and refuses to overwrite an existing account.
- Admin role is checked against the current database record on every protected request; public registration cannot grant admin privileges.
- Configure exact frontend origins in `CORS_ORIGINS`; do not use a wildcard when credentials are enabled.
- The frontend keeps the short-lived access token in session storage for the current browser tab.

## Before broad public launch

This MVP does not yet include email verification, password reset, refresh tokens, rate limiting, account lockout, multi-factor authentication or SSO. Add these controls before broad public launch and use HTTPS everywhere.
