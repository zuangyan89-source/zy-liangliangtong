"""Create the first administrator from a trusted deployment console.

Run from backend/: python scripts/create_admin.py
The password is entered interactively and is never echoed.
"""
import getpass
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import select

from app.database import SessionLocal
from app.models import User
from app.security import hash_password


def main() -> None:
    email = input("Administrator email: ").strip().lower()
    display_name = input("Administrator display name: ").strip()
    password = getpass.getpass("Initial password (at least 14 characters): ")
    confirmation = getpass.getpass("Confirm password: ")

    if "@" not in email or not display_name:
        raise SystemExit("A valid email and display name are required.")
    if len(password) < 14:
        raise SystemExit("Password must contain at least 14 characters.")
    if password != confirmation:
        raise SystemExit("Passwords do not match.")

    with SessionLocal() as session:
        existing = session.scalar(select(User).where(User.email == email))
        if existing:
            raise SystemExit("This email already exists. No account was changed.")
        admin = User(
            email=email,
            display_name=display_name,
            password_hash=hash_password(password),
            role="admin",
            is_active=True,
        )
        session.add(admin)
        session.commit()
        print(f"Administrator account created: {email}")


if __name__ == "__main__":
    main()
