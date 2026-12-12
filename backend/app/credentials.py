from argon2 import PasswordHasher

hasher = PasswordHasher()


def email_key(email: str) -> str:
    return email.lower()
