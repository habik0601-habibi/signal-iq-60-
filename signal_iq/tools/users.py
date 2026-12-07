"""
signal_iq/tools/users.py
--------------------------
Manage dashboard accounts in ``data/users.json``.

Usage::

    python -m signal_iq.tools.users list
    python -m signal_iq.tools.users add laraib --role operator     (asks for the password)
    python -m signal_iq.tools.users remove viewer

Roles: viewer (watch, history, exports) < operator (+ overrides, emergency) < admin (+ list users).
"""

from __future__ import annotations

import argparse
import getpass

from signal_iq.api.auth import UserStore
from signal_iq.config import ROLES, SECRET_PATH, USERS_PATH


def main() -> None:
    ap = argparse.ArgumentParser(description="Manage Signal-IQ dashboard accounts.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list")
    add = sub.add_parser("add", help="add a user or change their password / role")
    add.add_argument("name")
    add.add_argument("--role", choices=ROLES, default="operator")
    rm = sub.add_parser("remove")
    rm.add_argument("name")
    args = ap.parse_args()

    store = UserStore(USERS_PATH, SECRET_PATH)
    if args.cmd == "add":
        password = getpass.getpass(f"Password for {args.name}: ")
        if not password or password != getpass.getpass("Repeat: "):
            raise SystemExit("Passwords empty or different - nothing changed.")
        store.set_user(args.name, password, args.role)
        print(f"Saved {args.name} ({args.role}).")
    elif args.cmd == "remove":
        print("Removed." if store.remove_user(args.name) else "No such user.")
    for name, user in store.users.items():
        print(f"  {name:<16} {user['role']}")


if __name__ == "__main__":
    main()
