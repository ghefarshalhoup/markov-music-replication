# Listening test app

This app runs the listening test described in [`reports/listening_test_plan.md`](../reports/listening_test_plan.md). It runs entirely on this laptop and needs no internet.

**Parts:**
- **Frontend:** React, Vite, Animate.css and mo.js, all bundled in `dist/`. The Inter font is included.
- **Server:** `serve.py`, which uses only Python's standard library. It serves the app and stores every answer in SQLite.

## Before the first session (once)

Python 3.11+ is needed. Node is needed only to rebuild the page.

```bash
cd listening_test
npm install        # only if node_modules is missing
npm run build      # makes dist/
```

## Each testing day

```bash
python listening_test/serve.py
```

Then open **http://127.0.0.1:8765** in Chrome or Edge. The home page has two choices:
- **Start a study session** goes to `/study`.
- **Explore the music** goes to `/explore`.

**The researcher area** opens with **Ctrl + Shift + L** from any page, or with the small *Researcher* link on the home page. It has two tabs:
- **Study:** sessions and the study's CSVs.
- **Game:** the explorer's game results and their CSVs.

**Study lock.** While a participant session is open, the home page and the explorer lead back to the study, so a participant can't wander off. The lock lifts when you press *Start next participant*.

**Always use the same browser and exactly this address.** The browser keeps its backup copy per address, and `localhost:8765` counts as a different address.

1. **Set up the session.** On the *New session* screen:
   - the participant ID (P01, P02 …) is assigned automatically;
   - the group alternates on its own, and you can override it;
   - the name is optional;
   - switch on *Pilot* for practice runs.
2. **Hand over the laptop** after pressing *Start experiment*.
3. **When the laptop comes back**, press **Ctrl + Shift + L** to open the dashboard, then *Start next participant*.

## Where the data goes

| File | Contents |
|---|---|
| `results/listening/listening.sqlite` | **Main record.** Sessions and every answer; no names. |
| `results/listening/names.sqlite` | Optional names, linked only by participant ID |
| `results/listening/trials_log.jsonl` | Append-only copy of each answer as it arrived |
| Browser storage (IndexedDB) | Backup copy and refresh recovery |

**How an answer is saved.** When the participant presses *Next*:
1. The answer is written to the browser's backup.
2. It is sent to the server, which stores it in SQLite.
3. It is marked as sent.

**If the server is briefly unreachable,** answers wait in the browser and are sent automatically later. The dashboard shows anything still waiting.

**Rules the server enforces:**
- Each answer is stored under (session, position), so a retry can never create a duplicate or change an answer.
- The clip order is drawn and saved once, at the start of a session. After a refresh, the participant continues at the first unanswered clip, in the same order. A clip that was half-played starts again.
- Conditions are never sent to the browser. They are joined in from `results/listening/clip_key.json` only when exporting.

**Exports** (dashboard, or the addresses below while the server runs):

| Address | Contents |
|---|---|
| `/api/export/answers.csv` | One row per clip heard, with condition, clip number and attention-check label. Pilots are marked `pilot = 1`. |
| `/api/export/sessions.csv` | One row per session, with its seed and full clip order |
| `/api/export/names.csv` | ID and name only; keep this private |

**Backup.** Copy the `results/listening/` folder to a USB stick after each testing day. Never put `names.sqlite` in a public repository.

## Music explorer (`/explore`)

Open it from the home page, or go to **http://127.0.0.1:8765/explore**.

**Its clips.** It uses 42 clips of its own, and none of them is in the test, so it can be shown to anyone without spoiling the study:
- **Human-made:** 10 other phrase-end excerpts of test and validation songs.
- **Markov chain and MDP:** pieces 11–20 of each.
- **MDP 4×** and **MDP without leash:** 6 pieces each.

**The two modes:**
- **Library mode:** one column per way of making a melody. Click a card to play it, and flip it for details: method, source, ends on C, ends long, beat accent.
- **Game mode:** a visitor enters an optional nickname once, then plays rounds:
  - Six cards are dealt at a time (2 human, 2 Markov, 2 MDP). **Deal more** brings new ones, up to all 30.
  - Play a card, guess Human or AI, and it flips to show the answer.
  - **End round** at any time shows a quick report.
  - *New player* starts over with a new nickname.
- **Game results:** in the researcher area's *Game* tab: totals, plus every guess, every round and every player as CSV.

**Where the game data goes:** `results/listening/explore.sqlite`, a separate database that is never mixed with the study.
- Each guess is saved at once under (round, card number), so a retry is stored once and never changes the answer.
- Who really made a clip comes from `explore.json` on the server, not from the browser.
- If the server is unreachable, guesses wait in the browser and are sent later.
- A round someone walks away from is marked `not finished` when the next round starts.

**Making the clips:** `python -I scripts/make_listening_clips.py --explore` writes `public/explore/*.mp3` and `explore.json`. Then run `npm run build`. This needs the 20 pieces per version that `scripts/run_mdp.py` saves.

## A trial run that doesn't touch the real data

```bash
python listening_test/serve.py --data some/other/folder
```

## Replacing the audio

1. Run `python -I scripts/make_listening_clips.py`. It rewrites `public/clips/*.mp3`, `clips.json` and `results/listening/clip_key.json` together.
2. Run `npm run build` again.

Do this before the first real participant, never in the middle of the study.
