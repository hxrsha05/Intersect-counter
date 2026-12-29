# ShopSaathi: a visit companion for BDMs

A phone-sized web app that tells a BDM where to go, what to talk about, and what was promised last time.

## Run it

Needs Python 3.9 or newer. Nothing to install.

The supplied data is not in this repo. First copy the four CSV files (`outlets.csv`, `billing-monthly.csv`, `visit-log.csv`, `bdms.csv`) into a folder named `Datas` next to `app.py`.

```
python app.py
```

Open http://localhost:8000. Tests: `python -m unittest`.

To try it from a phone on the same Wi-Fi, set `HOST=0.0.0.0` first (PowerShell: `$env:HOST='0.0.0.0'`) and open `http://<computer-ip>:8000`. There is no login, so only do this on a network you trust.

## Hosting it (Render, free tier)

Create a Web Service from this repo with build command `pip install -r requirements.txt` (there are no packages), start command `python app.py`, and environment variable `HOST=0.0.0.0`. The data is not in the repo, so add the four CSVs under **Secret Files** and set `DATA_DIR=/etc/secrets`. The free tier sleeps when idle, so the first load can take about a minute, and saved visits are lost on restart.

## The flow

1. Pick a BDM and a language (English, Tamil, Hindi, Telugu, Kannada, Malayalam). "Go to these first" lists their outlets by money at stake and time since the last logged visit, with the reason in plain words. Below it are a territory map coloured by status and a monthly billing chart.
2. Open an outlet: last month against the month before, six months of billing, and last visit's promise.
3. Work through at most five checklist items for that outlet type. Record what is holding them back, what we will do, the collection and the next order.
4. The owner reads back a code sent to their phone. Without it, the visit saves as **unconfirmed** with a reason.
5. **Manager** shows priority coverage, overlapping check-ins in the old log, and new visits.

## Why this part

In the supplied data, the top fifth of outlets (by average billing) bring 87% of value but average 6.8 logged visits in three months. The bottom fifth, which billed nothing, average 7.9. A BDM needs to know where to go and what to say there, so that comes first. Honest data for the manager follows from a tool the BDM gets something out of.

## What I found in the data

| Finding | What the build does |
|---|---|
| Towns spelt many ways (Mdu, Madras, cbe, tanjore) | Maps them to the 12 territories |
| Three date formats, mixed phone and credit-day formats | Parses them when loading; source files are not changed |
| `Status` disagrees with billing (52 "Dormant" outlets billed in July) | Ignores it and works out status from billing |
| Likely duplicate outlets | Flags them, never merges |
| 40 outlets have another within 30 m | Warns "check the shop board"; GPS is only a hint |
| About 610 check-ins start before the previous visit ended | Shows the count per BDM as a question to ask, not proof |

## What I assumed

I did not send clarifying questions, so all of these are mine.

- **Checklists:** none were supplied. The ones in `app.py` are my drafts and need the business to rewrite them.
- **Territory:** a BDM covers every outlet whose cleaned town matches their territory.
- **Today** is 1 August 2026, the day after the billing data ends.
- **Quiet:** nothing billed in June or July. **Dropping:** July below 70% of the April to June average. **Growing:** above 120%.
- **Money at stake:** quiet = average billed month; dropping = the shortfall; growing or steady = 10% of recent billing. These weights are judgement, not measured.
- **Owners** have a phone and will read back a code.

## What I left out

- **Amounts owed.** There is no receivables data, and a made-up balance could send a BDM asking an owner for money they do not owe. The BDM records what was collected.
- **Real SMS.** The code is shown on screen, labelled "demo only". So in this demo, "confirmed" proves nothing.
- **Login.** Anyone who can reach the server can act as any BDM or see the manager view.
- **Offline mode.** A half-filled visit is kept on the phone, but the app needs the network to load and save.
- Beat planning, routing, order entry, editing outlet data.
- Checked translations. The non-English text is machine-written and needs a native speaker. The manager view is English only.

## Limits

- Map streets come from OpenStreetMap and need internet. Outlets without a recorded location are not on the map.
- A code shows the owner's phone was involved, not that a good conversation happened. An owner could read it over a call.
- Phone numbers come from the outlet master. If a BDM could change them, the check would be worthless.
- Ranking and labels look only at monthly billing, so one large order can make the next month look like a drop.
- Visits are stored in a local `visits.db`. Delete it to reset the demo.

## What I would do next

1. Sit with two or three BDMs, watch a few counter visits, and fix the checklists and wording.
2. Connect real dues and send the code by SMS or WhatsApp.
3. Make it work offline and add login.
4. After a month, check whether visits to priority outlets rose and whether quiet ones billed again.
