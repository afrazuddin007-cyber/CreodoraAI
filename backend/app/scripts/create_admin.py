"""Create the first admin account.

Run from the backend folder:
    python -m app.scripts.create_admin
"""

import getpass
import sys

from app.db.mongo import ensure_indexes, get_db
from app.services.users import (
    DuplicateUserError, create_user, valid_email,
)


def main() -> int:
    db = get_db()
    ensure_indexes(db)

    email = input("Admin email: ").strip()

    if not valid_email(email):
        print("That does not look like an email address.")
        return 1

    password = getpass.getpass("Password (10-72 characters): ")

    if not 10 <= len(password) <= 72:
        print("Password must be 10 to 72 characters.")
        return 1

    if getpass.getpass("Repeat password: ") != password:
        print("Passwords do not match.")
        return 1

    try:
        create_user(db, email=email, password=password, role="admin")
    except DuplicateUserError:
        print("An account with this email already exists.")
        return 1

    print("Admin account created. You can now log in.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
