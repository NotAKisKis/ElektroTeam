import argparse
import getpass
import sqlite3

from app.database import init_db
from app.services.auth import create_user


def main():
    parser = argparse.ArgumentParser(description="Create a local user")
    parser.add_argument("username")
    parser.add_argument("--staff", action="store_true")
    args = parser.parse_args()
    password = getpass.getpass("Password: ")
    if password != getpass.getpass("Repeat password: "):
        parser.exit(1, "Passwords do not match\n")
    init_db()
    try:
        create_user(args.username, password, args.staff)
    except (ValueError, sqlite3.IntegrityError) as exc:
        parser.exit(1, f"Could not create user: {exc}\n")
    print("User created")


if __name__ == "__main__":
    main()
