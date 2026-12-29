<div align="center">

# ShopSaathi

**Tells a field salesperson where to go, what to talk about, and what was promised last time.**

[![Python](https://img.shields.io/badge/Python-3.9+-3776AB?style=flat&logo=python&logoColor=white)](https://python.org)
[![SQLite](https://img.shields.io/badge/SQLite-Storage-003B57?style=flat&logo=sqlite&logoColor=white)](https://sqlite.org)
[![JavaScript](https://img.shields.io/badge/JavaScript-Vanilla-F7DF1E?style=flat&logo=javascript&logoColor=black)](https://developer.mozilla.org/docs/Web/JavaScript)
[![Leaflet](https://img.shields.io/badge/Leaflet-1.9-199900?style=flat&logo=leaflet&logoColor=white)](https://leafletjs.com)

### [Open the live app](https://intersect-counter.onrender.com)

Free hosting: the first load can take up to a minute. Sign-in details are below.

</div>

---

## Overview

ShopSaathi is a phone-friendly web app for BDMs (business development managers) who visit mobile retail outlets. It ranks each BDM's outlets and guides the conversation at the counter. The shop owner signs in to get a visit code and see what was promised, and the manager sees what happened.

```
Outlet + Billing Data → Cleaning → Priority List → Counter Visit → Owner Code → Manager View
```

---

## Demo Sign-in

One sign-in page at `/login`. The account decides which page opens. Every account uses the password `saathi123` (change it with `DEMO_PASSWORD`).

| Role | Email | Opens |
|------|-------|-------|
| Salesperson (Madurai) | `prakash@shopsaathi.demo` | `/bdm` |
| Manager | `manager@shopsaathi.demo` | `/manager` |
| Shop owner | `oa0215@shopsaathi.demo` | `/owner` |

Other salespeople use their first name, and other owners use their outlet code. To try a whole visit, keep the salesperson and the owner open in two tabs: open outlet `OA0215`, send the code, read it on the owner's tab and enter it.

---

## Features

### For everyone
- **A dashboard per role**, in one shared design
- **Light and dark themes**, remembered on the device

### For the BDM
- **Priority list**: outlets ordered by money at stake and time since the last logged visit, with the reason in plain words
- **Outlet screen**: last month against the month before, six months of billing, and the last promise made
- **Checklist**: at most five items, different for each outlet type
- **Visit record**: what is holding the shop back, what we will do, amount collected and next order
- **Territory map and charts**: outlets coloured by status, and monthly billing
- **Six languages**: English, Tamil, Hindi, Telugu, Kannada, Malayalam

### For the shop owner
- **Visit code** to read out when the discussion is done. The salesperson never receives it from the app
- **Promises**: what the company said it would do, the next order and the amount collected
- **Own billing** by month

### For the manager
- **Owner confirmation**: a visit without the owner's code is saved as **unconfirmed**, with a reason
- **Coverage**: share of logged visits that went to priority outlets
- **Log checks**: overlapping check-ins per BDM in the old visit log

---

## Why This Part First

In the supplied data, the top fifth of outlets (by average billing) bring 87% of value but average 6.8 logged visits in three months. The bottom fifth, which billed nothing, average 7.9. A BDM needs to know where to go and what to say there. Honest data for the manager follows from a tool the BDM gets something out of.

---

## What I Found in the Data

| Finding | What the build does |
|---------|---------------------|
| Towns spelt many ways (Mdu, Madras, cbe, tanjore) | Maps them to the 12 territories |
| Three date formats, mixed phone and credit-day formats | Parses them when loading; source files are not changed |
| `Status` disagrees with billing (52 "Dormant" outlets billed in July) | Ignores it and works out status from billing |
| Likely duplicate outlets | Flags them, never merges |
| Some Chennai coordinates are in the sea | Keeps them off the map and asks for a new capture |
| 40 outlets have another within 30 m | Warns "check the shop board"; GPS is only a hint |
| About 610 check-ins start before the previous visit ended | Shows the count per BDM as a question to ask, not proof |

---

## Tech Stack

| Layer | Technology |
|-------|------------|
| Backend | Python standard library (`http.server`) |
| Storage | SQLite |
| Frontend | HTML, CSS, vanilla JavaScript |
| Map | Leaflet, OpenStreetMap |

---

## Project Structure

```
Intersect-counter/
├── app.py            # server, checklists, visit API
├── data.py           # loading, cleaning, ranking
├── auth.py           # demo sign-in and roles
├── test_app.py
├── static/
│   ├── index.html    # landing page
│   ├── login.html
│   ├── app.html      # BDM dashboard and visit screen
│   ├── manager.html
│   ├── owner.html
│   ├── theme.js      # light and dark switch
│   ├── lang.js       # translations
│   ├── icon.svg
│   └── vendor/       # Leaflet
└── Datas/            # the four supplied CSVs (not in the repo)
```

---

## Getting Started

### Prerequisites
- Python 3.9+
- The four supplied CSV files: `outlets.csv`, `billing-monthly.csv`, `visit-log.csv`, `bdms.csv`

### Setup

```bash
git clone https://github.com/hxrsha05/Intersect-counter.git
cd Intersect-counter

# copy the four CSV files into a folder named Datas, then
python app.py
```

Go to `http://localhost:8000`. There are no packages to install. Run tests with `python -m unittest`.

To try it from a phone on the same Wi-Fi, set `HOST=0.0.0.0` first (PowerShell: `$env:HOST='0.0.0.0'`) and open `http://<computer-ip>:8000`. The demo passwords are public, so only do this on a network you trust.

### Hosting (Render, free tier)

Create a Web Service from this repo with build command `pip install -r requirements.txt` (there are no packages), start command `python app.py`, and environment variable `HOST=0.0.0.0`. Add the four CSVs under **Secret Files** and set `DATA_DIR=/etc/secrets`. The free tier sleeps when idle, so the first load can take about a minute, and saved visits are lost on restart.

---

## What I Assumed

I did not send clarifying questions, so all of these are mine.

- **Checklists:** none were supplied. The ones in `app.py` are my drafts and need the business to rewrite them.
- **Territory:** a BDM covers every outlet whose cleaned town matches their territory.
- **Today** is 1 August 2026, the day after the billing data ends.
- **Quiet:** nothing billed in June or July. **Dropping:** July below 70% of the April to June average. **Growing:** above 120%.
- **Money at stake:** quiet = average billed month; dropping = the shortfall; growing or steady = 10% of recent billing. These weights are judgement, not measured.
- **Owners** have a phone and will read back a code.

---

## What I Left Out

- **Amounts owed.** There is no receivables data, and a made-up balance could send a BDM asking an owner for money they do not owe. The BDM records what was collected.
- **Real SMS.** The code appears on the owner's page instead. A real build would send it to their phone.
- **Google and Facebook sign-in.** The buttons are placeholders and say so when clicked.
- **Real accounts.** Sign-in uses made-up emails and one shared password, so anyone who has read this can sign in as anyone. Sessions end when the server restarts.
- **Offline mode.** A half-filled visit is kept on the phone, but the app needs the network to load and save.
- **Checked translations.** The non-English text is machine-written and needs a native speaker. The manager view is English only.
- Beat planning, routing, order entry, editing outlet data.

---

## Notes

- A code shows the owner's phone was involved, not that a good conversation happened. An owner could read it over a call.
- Codes expire after 10 minutes and allow three tries.
- Ranking and labels look only at monthly billing, so one large order can make the next month look like a drop.
- Map streets come from OpenStreetMap and need internet. Outlets without a usable location are not on the map. The sea check is a rough Chennai shoreline and does not catch other wrong points, such as lakes.
- Visits are stored in a local `visits.db`. Delete it to reset the demo.

---

## What I Would Do Next

1. Sit with two or three BDMs, watch a few counter visits, and fix the checklists and wording.
2. Connect real dues, give owners real accounts and send the code by SMS or WhatsApp.
3. Make it work offline, and let a BDM re-capture a wrong shop location.
4. After a month, check whether visits to priority outlets rose and whether quiet ones billed again.

---

## Author

**Sri Harshavardhan Palaniswamy J**
