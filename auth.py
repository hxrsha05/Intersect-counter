"""Demo sign-in. One email and password box; the account decides the role.

These are demo accounts sharing one password, not real authentication.
Sessions live in memory, so a restart signs everyone out.
"""
import hmac
import os
import secrets

PASSWORD = os.environ.get("DEMO_PASSWORD", "saathi123")
DOMAIN = "shopsaathi.demo"
HOME = {"manager": "/manager", "bdm": "/bdm", "owner": "/owner"}
SESSIONS = {}


def accounts(data):
    """manager@, one per BDM by first name, one per outlet by outlet code."""
    users = {f"manager@{DOMAIN}": {"role": "manager", "name": "Manager"}}
    for b in data["bdms"].values():
        users[f"{b['name'].split()[0].lower()}@{DOMAIN}"] = {
            "role": "bdm", "bdm": b["code"], "name": b["name"]}
    for o in data["outlets"].values():
        users[f"{o['code'].lower()}@{DOMAIN}"] = {
            "role": "owner", "outlet": o["code"], "name": o["owner"]}
    return users


def sign_in(users, email, password):
    user = users.get(str(email).strip().lower())
    if not hmac.compare_digest(str(password).encode(), PASSWORD.encode()) or not user:
        raise PermissionError("Email or password is not correct")
    token = secrets.token_urlsafe(32)
    SESSIONS[token] = user
    return {"token": token, "role": user["role"], "name": user["name"],
            "home": HOME[user["role"]]}
