"""Run python -m app_model for the registration and login menu."""

from contextlib import closing
from getpass import getpass

from .db import connect_database
from .schema import create_user_table
from .users import login_user, register_user


def main():
    with closing(connect_database()) as conn:
        create_user_table(conn)
        while True:
            print("\n1. Register\n2. Log in\n3. Exit")
            try:
                choice = input("> ").strip()
                if choice == "3":
                    break
                if choice not in ("1", "2"):
                    print("Choose 1, 2 or 3.")
                    continue
                name = input("Username: ")
                password = getpass("Password: ")
            except (EOFError, KeyboardInterrupt):
                break
            if choice == "1":
                ok, message = register_user(conn, name, password)
            else:
                ok, message = login_user(conn, name, password)
            print(("OK: " if ok else "NO: ") + message)
    print("Goodbye!")


if __name__ == "__main__":
    main()
