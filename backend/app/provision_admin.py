import argparse
import sys
import warnings
from contextlib import contextmanager
from getpass import GetPassWarning, getpass

from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.database import get_session
from app.registration import EmailAlreadyRegistered, RegistrationRequest, create_account


def provision_admin(credentials: RegistrationRequest, session: Session) -> None:
    create_account(credentials, session, role="admin")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Create a new administrator account offline."
    )
    parser.add_argument("email")
    args = parser.parse_args()
    if not sys.stdin.isatty():
        parser.exit(1, "Administrator provisioning requires an interactive terminal.\n")
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", GetPassWarning)
            password = getpass("Administrator password: ")
            confirmation = getpass("Confirm password: ")
    except GetPassWarning, EOFError:
        parser.exit(1, "Could not read the password without echo.\n")
    if password != confirmation:
        parser.exit(1, "Passwords do not match.\n")
    try:
        credentials = RegistrationRequest(email=args.email, password=password)
        with contextmanager(get_session)() as session:
            provision_admin(credentials, session)
    except ValidationError:
        parser.exit(1, "Enter a valid email and a password of 15 to 128 characters.\n")
    except EmailAlreadyRegistered:
        parser.exit(1, "Email already registered. Use a new administrator email.\n")
    print("Administrator account created.")


if __name__ == "__main__":
    main()
