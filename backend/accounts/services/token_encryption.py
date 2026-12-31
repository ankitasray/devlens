import os

from cryptography.fernet import Fernet


def get_fernet():
    key = os.getenv("GITHUB_TOKEN_ENCRYPTION_KEY")

    if not key:
        raise ValueError("GITHUB_TOKEN_ENCRYPTION_KEY is missing")

    return Fernet(key.encode())


def encrypt_token(token: str) -> str:
    return get_fernet().encrypt(token.encode()).decode()


def decrypt_token(encrypted_token: str) -> str:
    return get_fernet().decrypt(
        encrypted_token.encode()
    ).decode()