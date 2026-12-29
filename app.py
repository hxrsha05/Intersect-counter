"""ShopSaathi: a visit companion for BDMs.  Run:  python app.py"""
import datetime as dt
import json
import os
import secrets
import sqlite3
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import auth
import data

ROOT = Path(__file__).parent
DB = Path(os.environ.get("COUNTER_DB", ROOT / "visits.db"))

# Drafts by us, not supplied by the business. Never more than five.
CHECKLISTS = {
    "General Trade": [
        "Compare last month's sales with the month before",
        "Which models sat, which ran out?",
        "Is money or credit holding back the next order?",
        "Is iPhone visible at the counter?",
        "Collect dues and book the next order"],
    "Mobile Specialist": [
        "Compare last month's sales with the month before",
        "What are customers buying instead, and why?",
        "Is the demo unit working and on display?",
        "Do counter staff know current offers and finance options?",
        "Collect dues and book the next order"],
    "Premium Reseller": [
        "Review sales against last month, model by model",
        "Stock cover: enough of the fast models until next visit?",
        "Display and demo area up to standard?",
        "Plan the next offer or launch together",
        "Collect dues and book the next order"],
    "Multi-Yard": [
        "Review sales against last month across counters",
        "Any counter or branch falling behind?",
        "Stock placed where it is selling?",
        "Schemes, claims or payouts stuck?",
        "Collect dues and book the next order"],
}
BLOCKERS = ["Margin", "Stock not available", "Credit / cash flow", "Low walk-ins",
            "Competitor offer", "Staff / training", "Claim or service issue", "Nothing"]
NO_CODE_REASONS = ["Owner not available", "Shop closed", "No phone / no signal",
                   "Owner declined"]

DATA = data.load()
USERS = auth.accounts(DATA)
CODE_MINUTES = 10


def db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS visit(
            id INTEGER PRIMARY KEY, outlet TEXT, bdm TEXT, started TEXT, saved TEXT,
            confirmed INTEGER, body TEXT);
        CREATE TABLE IF NOT EXISTS owner_code(
            outlet TEXT PRIMARY KEY, code TEXT, tries INTEGER, bdm TEXT, sent TEXT);
    """)
    return conn


def saved_visits(conn, where="", args=()):
    rows = conn.execute(f"SELECT * FROM visit {where} ORDER BY id DESC", args)
    return [{**json.loads(r["body"]), "outlet": r["outlet"], "bdm": r["bdm"],
             "saved": r["saved"], "confirmed": bool(r["confirmed"])} for r in rows]


def brief(o):
    keys = ("code", "name", "type", "town", "segment", "reason", "stake",
            "days_since", "flags", "lat", "lon", "units")
    return {k: o[k] for k in keys}


def today(bdm, conn):
    week_ago = (dt.datetime.now() - dt.timedelta(days=7)).isoformat()
    done = {r["outlet"] for r in conn.execute(
        "SELECT outlet FROM visit WHERE bdm=? AND saved>?", (bdm, week_ago))}
    mine = [o for o in DATA["outlets"].values() if o["bdm"] == bdm]
    queue = sorted((o for o in mine if o["code"] not in done and o["score"] > 0),
                   key=lambda o: -o["score"])
    counts = {}
    for o in mine:
        counts[o["segment"]] = counts.get(o["segment"], 0) + 1
    promises, seen = [], set()
    for v in saved_visits(conn, "WHERE bdm=?", (bdm,)):
        if v.get("action") and v["outlet"] not in seen:  # latest promise per outlet
            seen.add(v["outlet"])
            promises.append({"outlet": v["outlet"], "name": DATA["outlets"][v["outlet"]]["name"],
                             "action": v["action"], "saved": v["saved"],
                             "confirmed": v["confirmed"]})
    return {"promises": promises[:6], "stake": sum(o["stake"] for o in mine),
            "today": [brief(o) for o in queue[:8]], "all": [brief(o) for o in mine],
            "done": len(done), "counts": counts, "months": DATA["months"],
            "trend": [sum(column) for column in zip(*(o["units"] for o in mine))]}


def outlet_detail(code, conn):
    o = DATA["outlets"][code]
    previous = saved_visits(conn, "WHERE outlet=?", (code,))
    return {**o, "checklist": CHECKLISTS[o["type"]], "previous": previous[:3]}


def manager(conn):
    visits = saved_visits(conn)
    rows = []
    for code, b in DATA["bdms"].items():
        log = [v for v in DATA["visits"] if v["BDM Code"] == code]
        mine = [o for o in DATA["outlets"].values() if o["bdm"] == code]
        # Priority: money at stake is in the territory's top fifth.
        top = {o["code"] for o in sorted(mine, key=lambda o: -o["stake"])[:len(mine) // 5]}
        new = [v for v in visits if v["bdm"] == code]
        segments = {}
        for o in mine:
            segments[o["segment"]] = segments.get(o["segment"], 0) + 1
        rows.append({
            **b, "segments": segments, "stake": sum(o["stake"] for o in mine),
            "logged": len(log),
            "on_priority": round(100 * sum(v["Outlet Code"] in top for v in log) / max(len(log), 1)),
            "overlaps": DATA["overlaps"][code],
            "new": len(new), "confirmed": sum(v["confirmed"] for v in new)})
    for v in visits:
        v["outlet_name"] = DATA["outlets"][v["outlet"]]["name"]
        v["bdm_name"] = DATA["bdms"][v["bdm"]]["name"]
    every = list(DATA["outlets"].values())
    watch = [o for o in every if o["segment"] in ("quiet", "dropping")]
    # Money at risk that nobody has logged a visit to for three weeks.
    saved = {v["outlet"] for v in visits}
    stale = sorted((o for o in watch if o["code"] not in saved
                    and (o["days_since"] is None or o["days_since"] >= 21)),
                   key=lambda o: -o["stake"])
    blockers = {}
    for v in visits:
        if v.get("blocker"):
            blockers[v["blocker"]] = blockers.get(v["blocker"], 0) + 1
    summary = {
        "outlets": len(every), "billed": sum(o["units"][-1] > 0 for o in every),
        "months": DATA["months"],
        "units": [sum(column) for column in zip(*(o["units"] for o in every))],
        "stake": sum(o["stake"] for o in watch),
        "quiet": sum(o["segment"] == "quiet" for o in watch),
        "dropping": sum(o["segment"] == "dropping" for o in watch),
        "confirmed": sum(v["confirmed"] for v in visits), "saved": len(visits)}
    attention = [{**brief(o), "bdm_name": DATA["bdms"][o["bdm"]]["name"]} for o in stale[:8]]
    points = [{k: o[k] for k in ("name", "segment", "lat", "lon", "stake")}
              for o in watch if o["lat"] is not None]
    return {"bdms": rows, "recent": visits[:12], "summary": summary,
            "attention": attention, "blockers": blockers, "points": points}


def live_code(outlet, conn):
    """The unexpired code for an outlet, or None."""
    oldest = (dt.datetime.now() - dt.timedelta(minutes=CODE_MINUTES)).isoformat()
    return conn.execute("SELECT * FROM owner_code WHERE outlet=? AND sent>? AND tries<3",
                        (outlet, oldest)).fetchone()


def issue_code(outlet, bdm, conn):
    """Put a code on the owner's page. The BDM never receives it."""
    o = DATA["outlets"].get(outlet)
    if not o or o["bdm"] != bdm:
        raise ValueError("Outlet is not in this territory")
    code = f"{secrets.randbelow(10000):04d}"
    conn.execute("REPLACE INTO owner_code VALUES(?,?,0,?,?)",
                 (outlet, code, bdm, dt.datetime.now().isoformat()))
    return {"sent": True}


def check_code(outlet, given, conn):
    row = live_code(outlet, conn)
    if not row:
        raise ValueError("Send a new code")
    if not secrets.compare_digest(row["code"].encode(), given.encode()):
        conn.execute("UPDATE owner_code SET tries=tries+1 WHERE outlet=?", (outlet,))
        conn.commit()
        raise ValueError("Wrong code")
    conn.execute("DELETE FROM owner_code WHERE outlet=?", (outlet,))


def owner_view(outlet, conn):
    """Only what concerns the shop: no internal notes, rankings or log remarks."""
    o = DATA["outlets"][outlet]
    row = live_code(outlet, conn)
    visits = [{**{k: v.get(k) for k in ("saved", "confirmed", "blocker", "action",
                                        "nextUnits", "collected")},
               "bdm_name": DATA["bdms"][v["bdm"]]["name"]}
              for v in saved_visits(conn, "WHERE outlet=?", (outlet,))[:10]]
    pending = row and {"code": row["code"], "bdm_name": DATA["bdms"][row["bdm"]]["name"]}
    return {"name": o["name"], "owner": o["owner"], "code": o["code"], "town": o["town"],
            "units": o["units"], "values": o["values"], "months": o["months"],
            "bdm_name": DATA["bdms"][o["bdm"]]["name"], "pending": pending, "visits": visits}


def save_visit(p, conn):
    o = DATA["outlets"].get(p.get("outlet"))
    if not o or p.get("bdm") != o["bdm"]:
        raise ValueError("Outlet is not in this territory")
    checks = p.get("checks") or []
    code = str(p.get("code") or "").strip()
    reason = p.get("noCodeReason") or ""
    if not code and reason not in NO_CODE_REASONS:
        raise ValueError("Enter the owner's code, or say why there is none")
    if reason != "Shop closed" or code:
        if len(checks) != len(CHECKLISTS[o["type"]]) or not all(checks):
            raise ValueError("Mark every checklist item")
        if not p.get("blocker") or not str(p.get("action") or "").strip():
            raise ValueError("Say what is holding them back and what we will do")
    if code:
        check_code(o["code"], code, conn)
    body = {k: p.get(k) for k in ("checks", "blocker", "action", "collected",
                                  "nextUnits", "note", "distance")}
    body["noCodeReason"] = "" if code else reason
    now = dt.datetime.now().isoformat(timespec="seconds")
    body["started"] = p.get("started")
    conn.execute("INSERT INTO visit(outlet,bdm,started,saved,confirmed,body) VALUES(?,?,?,?,?,?)",
                 (o["code"], o["bdm"], p.get("started"), now, int(bool(code)), json.dumps(body)))
    return {"confirmed": bool(code)}


PAGES = {"/login": "/login.html", "/bdm": "/app.html", "/manager": "/manager.html",
         "/owner": "/owner.html"}


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT / "static"), **kwargs)

    def end_headers(self):
        # Make the browser check for a newer page or script instead of reusing an old one.
        if not self.path.startswith("/api/"):
            self.send_header("Cache-Control", "no-cache")
        super().end_headers()

    def reply(self, payload, status=200):
        body = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def api(self, fn, *roles):
        """Run fn(conn, user) if the signed-in user has one of the roles."""
        token = self.headers.get("Authorization", "").removeprefix("Bearer ")
        user = auth.SESSIONS.get(token)
        if not user:
            return self.reply({"error": "Please sign in"}, 401)
        if user["role"] not in roles:
            return self.reply({"error": "Not allowed for this account"}, 403)
        conn = db()
        try:
            result = fn(conn, user)
            conn.commit()
            self.reply(result)
        except KeyError:
            self.reply({"error": "Not found"}, 404)
        except ValueError as e:
            self.reply({"error": str(e)}, 400)
        finally:
            conn.close()

    def do_GET(self):
        url = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(url.query).items()}
        if url.path == "/api/setup":
            self.api(lambda c, u: {
                "bdm": DATA["bdms"].get(u.get("bdm")), "blockers": BLOCKERS,
                "noCodeReasons": NO_CODE_REASONS, "asOf": data.AS_OF.isoformat()},
                "bdm", "manager")
        elif url.path == "/api/today":
            self.api(lambda c, u: today(u["bdm"], c), "bdm")
        elif url.path == "/api/outlet":
            def own_outlet(c, u):
                if DATA["outlets"][q.get("code")]["bdm"] != u["bdm"]:
                    raise ValueError("Outlet is not in this territory")
                return outlet_detail(q["code"], c)
            self.api(own_outlet, "bdm")
        elif url.path == "/api/manager":
            self.api(lambda c, u: manager(c), "manager")
        elif url.path == "/api/owner":
            self.api(lambda c, u: owner_view(u["outlet"], c), "owner")
        else:
            if url.path in PAGES:
                self.path = PAGES[url.path]
            super().do_GET()

    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length", 0))
            if not 0 < length < 20_000 or "json" not in self.headers.get("Content-Type", ""):
                raise ValueError
            p = json.loads(self.rfile.read(length))
            if not isinstance(p, dict):
                raise ValueError
        except ValueError:
            return self.reply({"error": "Bad request"}, 400)
        if self.path == "/api/login":
            try:
                self.reply(auth.sign_in(USERS, p.get("email", ""), p.get("password", "")))
            except PermissionError as e:
                self.reply({"error": str(e)}, 401)
        elif self.path == "/api/code":
            self.api(lambda c, u: issue_code(p.get("outlet"), u["bdm"], c), "bdm")
        elif self.path == "/api/visits":
            # The BDM comes from the session, never from the request.
            self.api(lambda c, u: save_visit({**p, "bdm": u["bdm"]}, c), "bdm")
        else:
            self.reply({"error": "Not found"}, 404)


if __name__ == "__main__":
    host = os.environ.get("HOST", "127.0.0.1")  # hosting: set HOST=0.0.0.0
    port = int(os.environ.get("PORT", 8000))
    print(f"ShopSaathi is running: open http://localhost:{port}  (Ctrl+C to stop)")
    ThreadingHTTPServer((host, port), Handler).serve_forever()
