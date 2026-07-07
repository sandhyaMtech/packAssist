# Deploying PackAssist for Free (Beginner Guide)

This deploys the **entire app** — backend, frontend, database, vector store and
ML model — in **one free container** on **Hugging Face Spaces**. The only thing
you need is a free **Groq API key**. No separate databases to set up.

**What you'll end up with:** a public URL like
`https://your-name-packassist.hf.space` running the full app.

**Time:** ~20 minutes (plus ~10–15 min for the first build to finish on its own).

**Heads-up (free tier):** the app **sleeps after ~48 min of inactivity**; the
first visit after it sleeps takes ~30–60 seconds to wake up. Demo data resets
when it restarts (that's fine for a portfolio).

---

## Before you start

1. **Your code is on GitHub and the repo is PUBLIC.**
   Hugging Face will clone it, so it must be public. On GitHub → your repo →
   *Settings* → *General* → scroll to *Danger Zone* → *Change visibility* →
   *Make public* (if it isn't already).
2. **A free Groq API key** — get one at <https://console.groq.com/keys> (sign in,
   click *Create API Key*, copy it — it starts with `gsk_`). Keep it handy.

---

## Step 1 — Push the deployment changes to GitHub

I added the files that make the app deployable. Push them:

```powershell
cd C:\Users\HAI\Desktop\packassist\PackAssist
git add .
git commit -m "Add free single-container deployment (Hugging Face)"
git push
```

---

## Step 2 — Create a Hugging Face account

1. Go to <https://huggingface.co/join> and sign up (free). Verify your email.
2. Sign in.

---

## Step 3 — Create a Docker Space

1. Go to <https://huggingface.co/new-space>.
2. Fill in:
   - **Owner:** your username
   - **Space name:** `packassist`
   - **License:** MIT (optional)
   - **Select the Space SDK:** click **Docker** → choose **Blank**
   - **Space hardware:** *CPU basic* (free)
   - **Visibility:** Public
3. Click **Create Space**. You now have an empty Space with its own little repo.

---

## Step 4 — Add the two Space files

Your Space needs two files: a `Dockerfile` and a `README.md`. Add them in the
browser (no git needed):

1. In your new Space, click the **Files** tab → **+ Add file** → **Create a new file**.
2. **File 1 — `Dockerfile`:**
   - Name it exactly `Dockerfile`.
   - Open `deploy/Dockerfile` from your repo, copy its entire contents, and paste
     it in.
   - **Edit the two lines** that say `YOUR_USERNAME` — replace `YOUR_USERNAME`
     with your **GitHub** username (there are two, one per build stage). So the
     lines become e.g. `https://github.com/keerthi/packassist.git`.
   - Click **Commit new file to main**.
3. **File 2 — `README.md`:**
   - **+ Add file** → **Create a new file** → name it `README.md`.
   - Copy the contents of `deploy/README.md` from your repo and paste it in.
   - Click **Commit new file to main**.

---

## Step 5 — Add your Groq key as a secret

1. In the Space, go to **Settings** (top-right of the Space page).
2. Scroll to **Variables and secrets** → **New secret**.
3. **Name:** `GROQ_API_KEY`   **Value:** your `gsk_...` key → **Save**.

(Never put the key in the Dockerfile — a secret keeps it private.)

---

## Step 6 — Let it build

- As soon as the files are committed, the Space starts **building** automatically
  (you'll see a "Building" status and live logs).
- The **first build takes ~10–15 minutes** (it installs PyTorch and builds the
  frontend). This is normal — grab a coffee.
- When it finishes you'll see **"Running"**, and the app appears in the Space.

---

## Step 7 — Use your live app

- Click the Space's app view, or open `https://<your-username>-packassist.hf.space`.
- You'll get the **sign-in screen** → pick a role → you're in.
- Try the Copilot ("Which machines are at risk?"), the operator's raise-request
  flow, the supervisor approvals, etc. — all live.

Share that URL in your portfolio / résumé. 🎉

---

## Troubleshooting

| Symptom | Fix |
|---|---|
| Build fails at `git clone` | Your GitHub repo isn't public — make it public (see *Before you start*). |
| Build fails at `npm run build` | You didn't push the latest code — re-run Step 1. |
| App loads but chat errors with a key message | `GROQ_API_KEY` secret is missing or wrong — re-add it in Settings, then **Factory reboot** the Space (Settings → *Factory reboot*). |
| "This Space is sleeping" | Free tier sleeps when idle; just wait ~30–60s for it to wake. |
| Chat says model/manual not found | The container re-seeds/ingests on boot; if it just woke, retry after a few seconds. |
| You changed code and want to redeploy | Push to GitHub, then in the Space: Settings → **Factory reboot** (it re-clones and rebuilds). |

---

## How it works (for the curious)

The `deploy/Dockerfile` builds a single image that:
1. builds the React app (stage 1) and copies the static files in,
2. installs the Python backend and **trains the ML model** at build time,
3. on startup, **creates the SQLite schema + seeds demo data**
   (`app.scripts.bootstrap`), **ingests the manuals** into an embedded on-disk
   Qdrant, then serves everything with `uvicorn` on port 7860.

Config that makes it self-contained (set as env in the Dockerfile):
`DATABASE_URL` (SQLite), `QDRANT_PATH` (embedded Qdrant), `FRONTEND_DIST`
(same-origin SPA). The app code reads these and switches modes automatically, so
your local Docker Compose (PostgreSQL + Qdrant) still works unchanged.
