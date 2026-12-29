"""Load the four supplied CSVs, clean them in memory, and rank outlets.

The source files are never modified.
"""
import csv
import datetime as dt
import math
import os
import re
from collections import Counter, defaultdict
from pathlib import Path

DATA_DIR = Path(os.environ.get("DATA_DIR") or Path(__file__).parent / "Datas")
AS_OF = dt.date(2026, 8, 1)  # billing ends Jul 2026, so "today" is the day after

TOWN_ALIASES = {
    "cbe": "Coimbatore", "tanjore": "Thanjavur", "nellai": "Tirunelveli",
    "mdu": "Madurai", "madras": "Chennai", "tiruchirappalli": "Trichy",
    "tiruppur": "Tirupur",
}
DATE_FORMATS = ("%Y-%m-%d", "%d/%m/%Y", "%d-%b-%y")


def clean_town(raw):
    key = raw.strip().lower()
    return TOWN_ALIASES.get(key, key.title())


def parse_date(raw):
    for fmt in DATE_FORMATS:
        try:
            return dt.datetime.strptime(raw.strip(), fmt).date()
        except ValueError:
            pass
    return None


def clean_phone(raw):
    digits = re.sub(r"\D", "", raw or "")[-10:]
    return digits if len(digits) == 10 else ""


def clean_credit(raw):
    """'COD' and '0' both mean cash; '30 days' means 30; blank is unknown."""
    text = (raw or "").strip().upper()
    if text in ("COD", "0"):
        return "Cash on delivery"
    match = re.match(r"\d+", text)
    return f"{match.group()} days" if match else "Unknown"


def read(name, data_dir=DATA_DIR):
    with open(Path(data_dir) / name, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def classify(units):
    """units: list of monthly units, oldest first. Returns (segment, reason)."""
    latest, prior = units[-1], units[-4:-1]
    prior_avg = sum(prior) / len(prior)
    if not any(units):
        return "never", "No billing in the last 6 months"
    if not any(units[-2:]):
        active = [u for u in units if u]
        return "quiet", (f"Nothing billed for 2+ months. Used to take about "
                         f"{sum(active) / len(active):.0f} a month")
    if prior_avg and latest < 0.7 * prior_avg:
        return "dropping", (f"Billed {latest} in July against about "
                            f"{prior_avg:.0f} a month before")
    if latest > 1.2 * prior_avg:
        return "growing", f"Up: {latest} in July against about {prior_avg:.0f} before"
    return "steady", f"Holding: {latest} in July, about {prior_avg:.0f} before"


def value_at_stake(segment, values):
    """Rough monthly rupees a good visit could protect or recover."""
    latest = values[-1]
    prior_avg = sum(values[-4:-1]) / 3
    if segment == "quiet":
        billed = [v for v in values if v]
        return sum(billed) / len(billed)
    if segment == "dropping":
        return max(prior_avg - latest, 0)
    if segment in ("growing", "steady"):
        return 0.1 * sum(values[-3:]) / 3
    return 0


def priority(stake, days_since_visit):
    """Money at stake, weighted up the longer the outlet has gone unvisited."""
    waited = 28 if days_since_visit is None else min(days_since_visit, 28)
    return stake * (0.25 + waited / 28)


def metres(a_lat, a_lon, b_lat, b_lon):
    return math.hypot((a_lat - b_lat) * 111_000, (a_lon - b_lon) * 109_000)


# Rough Chennai shoreline as (latitude, longitude), south to north.
COAST = [(12.90, 80.252), (12.95, 80.262), (13.00, 80.274), (13.05, 80.284),
         (13.10, 80.297), (13.15, 80.310), (13.20, 80.322)]


def in_sea(lat, lon):
    """True if a point is east of the shoreline. Covers the Chennai coast only."""
    for (lat_a, lon_a), (lat_b, lon_b) in zip(COAST, COAST[1:]):
        if lat_a <= lat <= lat_b:
            return lon > lon_a + (lon_b - lon_a) * (lat - lat_a) / (lat_b - lat_a)
    return False


def overlapping_checkins(visits):
    """Count log entries that start before the same BDM's previous one ended."""
    days = defaultdict(list)
    for v in visits:
        if v["Check In"]:
            hour, minute = map(int, v["Check In"].split(":"))
            days[(v["BDM Code"], parse_date(v["Visit Date"]))].append(
                (hour * 60 + minute, int(v["Duration (mins)"] or 0)))
    counts = Counter()
    for (bdm, _), entries in days.items():
        entries.sort()
        counts[bdm] += sum(s + d > nxt for (s, d), (nxt, _) in zip(entries, entries[1:]))
    return counts


def load(data_dir=DATA_DIR):
    raw_outlets = read("outlets.csv", data_dir)
    billing_rows = read("billing-monthly.csv", data_dir)
    visits = read("visit-log.csv", data_dir)
    bdm_rows = read("bdms.csv", data_dir)

    months = sorted({r["Month"] for r in billing_rows})
    billing = defaultdict(dict)
    for r in billing_rows:
        billing[r["Outlet Code"]][r["Month"]] = (int(r["Units"]), float(r["Value"]))

    bdms = {r["BDM Code"]: {"code": r["BDM Code"], "name": r["Name"],
                            "territory": r["Territory"]} for r in bdm_rows}
    by_territory = {b["territory"]: b["code"] for b in bdms.values()}

    log = defaultdict(list)
    for v in visits:
        log[v["Outlet Code"]].append({
            "date": parse_date(v["Visit Date"]).isoformat(), "time": v["Check In"],
            "bdm": v["BDM Name"], "minutes": v["Duration (mins)"],
            "purpose": v["Purpose"], "remarks": v["Remarks"]})

    outlets = {}
    for r in raw_outlets:
        code = r["Outlet Code"]
        series = [billing[code].get(m, (0, 0.0)) for m in months]
        units, values = [u for u, _ in series], [v for _, v in series]
        segment, reason = classify(units)
        history = sorted(log[code], key=lambda x: (x["date"], x["time"]), reverse=True)
        last = history[0]["date"] if history else None
        days = (AS_OF - dt.date.fromisoformat(last)).days if last else None
        stake = value_at_stake(segment, values)
        town = clean_town(r["Town"])
        outlets[code] = {
            "code": code,
            "name": r["Outlet Name"].strip() or f"(no name) {code}",
            "type": r["Type"], "town": town, "owner": r["Owner Name"].strip(),
            "phone": clean_phone(r["Phone"]),
            "credit": clean_credit(r["Credit Days"]),
            "lat": float(r["Latitude"]) if r["Latitude"] else None,
            "lon": float(r["Longitude"]) if r["Longitude"] else None,
            "bdm": by_territory.get(town),
            "months": months, "units": units, "values": values,
            "segment": segment, "reason": reason, "stake": round(stake),
            "last_visit": last, "days_since": days,
            "score": priority(stake, days),
            "history": history[:8], "raw": r, "flags": [],
        }
        o = outlets[code]
        if o["lat"] is not None and in_sea(o["lat"], o["lon"]):
            o["lat"] = o["lon"] = None  # the supplied row stays visible under "raw"
            o["flags"].append("Recorded location is in the sea: capture it again")
    add_flags(outlets)
    return {"outlets": outlets, "bdms": bdms, "months": months,
            "overlaps": overlapping_checkins(visits), "visits": visits}


def add_flags(outlets):
    """Warn about likely duplicates and shared walls. Nothing is merged."""
    same = defaultdict(list)
    for o in outlets.values():
        if not o["name"].startswith("(no name)"):
            same[(re.sub(r"\W", "", o["name"].lower()), o["town"],
                  o["owner"].lower())].append(o["code"])
    for codes in same.values():
        for code in codes:
            others = [c for c in codes if c != code]
            if others:
                outlets[code]["flags"].append(f"Possible duplicate of {', '.join(others)}")

    located = [o for o in outlets.values() if o["lat"] is not None]
    for o in located:
        near = [p["code"] for p in located
                if p is not o and metres(o["lat"], o["lon"], p["lat"], p["lon"]) < 30]
        if near:
            o["flags"].append(f"Within 30 m of {', '.join(near)}: check the shop board")
    if not all(o["phone"] for o in outlets.values()):
        for o in outlets.values():
            if not o["phone"]:
                o["flags"].append("No usable phone: owner cannot confirm by code")
