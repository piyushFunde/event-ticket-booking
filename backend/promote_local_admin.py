"""Promote an existing Seatline account on the local development cluster."""

import argparse
from contextlib import contextmanager

from pydantic import EmailStr, TypeAdapter
from sqlalchemy import select

from app.credentials import email_key
from app.database import get_session
from app.users import User
from seed_demo import verify_target


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("email", type=TypeAdapter(EmailStr).validate_python)
    args = parser.parse_args()
    with contextmanager(get_session)() as session, session.begin():
        verify_target(session)
        query = select(User).where(User.email_key == email_key(args.email))
        user = session.scalars(query.with_for_update()).one_or_none()
        if user is None:
            parser.error("No existing account matches that email.")
        if user.role == "admin":
            print("Account is already an administrator.")
            return
        user.role = "admin"
    print("Local account promoted to administrator.")


if __name__ == "__main__":
    main()
