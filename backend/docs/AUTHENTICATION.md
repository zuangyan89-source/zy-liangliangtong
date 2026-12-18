# Account authentication (MVP)

- Public registration creates learner accounts only. The client cannot choose a role.
- Passwords are stored as Argon2 hashes; plaintext passwords are never persisted.
- Login returns a signed JWT access token that expires after 60 minutes.
- Configure a long, random `JWT_SECRET_KEY` in the hosting platform's secret settings. Never commit the secret.
- Apply schema changes from `backend/` with `alembic upgrade head`.
- Admin accounts must be provisioned through a controlled operator process; there is no public admin-registration endpoint.
- This MVP does not yet include email verification, password reset, refresh tokens, rate limiting, or SSO. Add those before broad public launch.
