# Deployment Guide

## Primary target: bare Python on the client's server (per JD)

The JD explicitly avoids a heavy deployment stack: "Python installed once on
the target machine, service package deployed on top of that environment, no
dependency on Docker, Node.js ... unless separately discussed later."

### Backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
# edit .env: set QUERYMATE_SHARED_SECRET, ENFORCE_REQUEST_SIGNATURE=true,
# CONTROL_DB_PATH / CUSTOMER_DB_DIR to local-disk paths, CORS_ALLOWED_ORIGINS
# to the host platform's origin.

python -m scripts.init_control_db
# Optional, for a quick demo: python -m scripts.seed_demo_data

uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Run it as a long-lived service with systemd (example unit):

```ini
[Unit]
Description=QueryMate Service
After=network.target

[Service]
WorkingDirectory=/opt/querymate/backend
Environment="PATH=/opt/querymate/backend/.venv/bin"
ExecStart=/opt/querymate/backend/.venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 2
Restart=always

[Install]
WantedBy=multi-user.target
```

### Frontend

The widget is a static bundle; build it once and let the host platform (or any static
file server / the same reverse proxy) serve the assets -- no Node.js needed
at runtime on the server.

```bash
cd frontend
npm install
npm run build   # outputs frontend/dist/
```

Copy `dist/` wherever the host platform serves static embed assets from, and mount
`window.QueryMateEmbedConfig` + a `<div id="querymate-root">` in the host page
(see `frontend/README.md`).

### Per-customer initialization

For each new tenant:

```python
from app.db.customer_db import initialize_customer_db
initialize_customer_db("acme-co", template_sql_path="/path/to/querymate_template.sql")
```

Replace `backend/scripts/customer_db_template.sql` with the client's
authoritative schema template before running this in production.

## Optional: Docker (for CI/staging convenience only)

```bash
docker compose up --build
```

Backend on `:8000`, frontend on `:5173`. Not required/used for the
client's production self-hosted deployment.

## Hosting a public demo (not a real host-platform deployment)

Everything above is for the real JD scenario: embedded behind an
already-authenticated host-platform session, never exposed to the open internet
on its own (see `docs/SECURITY.md` -- "Trusted Embedded Access Model").

If instead you want to put this project on the internet so other people
can try the chatbot themselves -- e.g. to demo it -- that's a different,
lower-trust scenario, and this repo supports it via two things already
built in:

- The frontend's `SetupScreen` lets a visitor enter their *own* AI
  provider + API key once; it's saved only in their browser (localStorage)
  and sent straight to your backend as a request header, never persisted
  server-side.
- `AUTO_SEED_DEMO_DATA=true` seeds the safe, fake `demo-customer` dataset
  on first boot, so there's no real customer data at risk, and no shell
  access is required on the host.

With `ENFORCE_REQUEST_SIGNATURE` left `false` (the frontend has no way to
compute the HMAC signature -- that's meant to come from the host platform, not a
browser), anyone can call the API directly with any `customerId`. That's
fine as long as the only data behind it is the fake seeded demo -- **don't
point a public deployment at a customer DB directory containing real
business data.**

### Storage requirement: pick a host with a persistent volume

SQLite needs real, persistent disk. Most "free" hosting tiers use an
ephemeral filesystem that resets on every redeploy/restart, which would
wipe `control.db` and the seeded customer DB. Railway and Render both
support attaching a persistent volume/disk to a service, but as of 2026
neither offers this for free -- expect a small monthly cost (roughly
$0.25/GB/month on either platform at time of writing; confirm current
pricing on their sites before committing).

### Step-by-step (Railway, backend + frontend as two services)

1. **Push this repo to GitHub first** (see "Push to GitHub" below) --
   Railway/Render deploy by connecting to a GitHub repo.
2. **Backend service**: New service -> Deploy from GitHub repo -> set root
   directory to `backend/` (it will detect `backend/Dockerfile`
   automatically). Attach a volume mounted at `/app/storage`. Set
   environment variables:
   ```
   AUTO_SEED_DEMO_DATA=true
   CONTROL_DB_PATH=/app/storage/control.db
   CUSTOMER_DB_DIR=/app/storage/customer_dbs
   UPLOAD_DIR=/app/storage/uploads
   EXPORT_DIR=/app/storage/exports
   ENFORCE_REQUEST_SIGNATURE=false
   CORS_ALLOWED_ORIGINS=*   # tighten this once you know the frontend's real domain
   ```
   Deploy, then note the public backend URL Railway assigns.
3. **Frontend**: build with the backend's public URL baked in, then deploy
   the static output. Two options:
   - **Vercel/Netlify** (simplest, genuinely free for static hosting): set
     build command `npm run build`, output directory `dist`, and env var
     `VITE_API_BASE_URL=https://your-backend.up.railway.app/api/v1`.
   - **Same platform as the backend**: a second Railway/Render service using
     `frontend/Dockerfile` (nginx serving the built assets), same
     `VITE_API_BASE_URL` env var at build time.
4. **Lock down CORS**: once you know the frontend's real domain, go back to
   the backend service and set `CORS_ALLOWED_ORIGINS=https://your-frontend-domain`
   instead of `*`.
5. Open the frontend URL -- you should land on `SetupScreen` (no query
   params needed anymore); pick "Mock" to verify everything works with zero
   cost, or enter a real key to test with a live provider.

### Push to GitHub

```bash
git init                      # if not already a repo
git add .
git status                    # confirm .venv/.env/node_modules are NOT listed
git commit -m "QueryMate service"

# with the gh CLI:
gh auth login
gh repo create querymate --public --source=. --remote=origin --push

# or manually: create an empty repo at github.com/new, then:
git remote add origin https://github.com/YOUR_USERNAME/querymate.git
git branch -M main
git push -u origin main
```

## Environment checklist before go-live

- [ ] `ENFORCE_REQUEST_SIGNATURE=true` and `QUERYMATE_SHARED_SECRET` rotated per environment
- [ ] `CORS_ALLOWED_ORIGINS` restricted to the actual host-platform origin(s)
- [ ] `CONTROL_DB_PATH` / `CUSTOMER_DB_DIR` on local disk, not network-mounted storage
- [ ] Customer DB template finalized with the client's real schema
- [ ] Backups configured for `control.db` and each `customer_dbs/*.db`
- [ ] TLS terminated in front of the service (reverse proxy / load balancer)
- [ ] Log rotation confirmed (`storage/service.log`, 10MB/14 days by default)
