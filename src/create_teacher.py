import getpass
import hashlib
import json
import os
import secrets
import sys
from pathlib import Path


PASSWORD_HASH_ITERATIONS = 310_000
TEACHERS_FILE = Path(__file__).with_name("teachers.json")


def main():
    if len(sys.argv) != 2 or not sys.argv[1].strip():
        print("Usage: python src/create_teacher.py USERNAME", file=sys.stderr)
        return 2

    username = sys.argv[1].strip()
    if "\n" in username:
        print("Username cannot contain a newline.", file=sys.stderr)
        return 2

    password = getpass.getpass("Teacher password (minimum 12 characters): ")
    if len(password) < 12:
        print("Password must be at least 12 characters.", file=sys.stderr)
        return 2
    if password != getpass.getpass("Confirm password: "):
        print("Passwords do not match.", file=sys.stderr)
        return 2

    if TEACHERS_FILE.exists():
        try:
            with TEACHERS_FILE.open(encoding="utf-8") as teachers_file:
                data = json.load(teachers_file)
        except (OSError, json.JSONDecodeError) as error:
            print(f"Could not read teacher account file: {error}", file=sys.stderr)
            return 1
        if not isinstance(data, dict) or not isinstance(
            data.get("teachers"), dict
        ):
            print("Teacher account file has an invalid format.", file=sys.stderr)
            return 1
    else:
        data = {"teachers": {}}

    salt = secrets.token_bytes(16)
    password_hash = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, PASSWORD_HASH_ITERATIONS
    )
    data["teachers"][username] = {
        "salt": salt.hex(),
        "password_hash": password_hash.hex(),
        "iterations": PASSWORD_HASH_ITERATIONS,
    }

    if TEACHERS_FILE.exists():
        TEACHERS_FILE.chmod(0o600)
    descriptor = os.open(
        TEACHERS_FILE, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600
    )
    with os.fdopen(descriptor, "w", encoding="utf-8") as teachers_file:
        json.dump(data, teachers_file, indent=2)
        teachers_file.write("\n")
    print(f"Teacher account saved to {TEACHERS_FILE}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
