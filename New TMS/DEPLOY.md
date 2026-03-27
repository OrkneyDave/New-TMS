# Sinclair Haulage TMS — Deployment Guide

## Deploying to Railway (recommended)

Railway is the easiest way to host this app. It's free for low-traffic use and adds a PostgreSQL
database with one click.

### Steps

1. **Create a Railway account** at https://railway.app (free)

2. **Create a new project** → "Deploy from GitHub repo"
   - Push this folder to a private GitHub repository first
   - Connect Railway to your GitHub account and select the repo

3. **Add a PostgreSQL database**
   - In your Railway project, click "+ New" → "Database" → "PostgreSQL"
   - Railway will automatically set the `DATABASE_URL` environment variable

4. **Set your SECRET_KEY**
   - In Railway: go to your service → Variables
   - Add: `SECRET_KEY` = (a long random string — generate one at https://djecrety.ir)

5. **Deploy** — Railway will build and deploy automatically on every git push

6. **Your app will be live** at a URL like `https://your-app.railway.app`

---

## Running locally (for testing)

```bash
# Install dependencies
pip install -r requirements.txt

# Run the development server
python app.py
```

Then open http://localhost:5000 in your browser.

The database will be created automatically at `/tmp/sinclair_tms.db` on first run.

---

## First-time setup after deployment

1. Go to **Resources → Drivers** and add all 12 drivers with their home islands and PINs
2. Go to **Resources → Vehicles** and add all vehicles
3. Go to **Resources → Trailers** and add all trailers
4. Go to **Customers** and add your customers
5. Go to **Ferry Sailings → Bulk Add** to generate the week's North Isles sailings

---

## Driver app

Drivers access the app on their phone at: `https://your-app.railway.app/driver`

They select their name, enter their PIN, and can see and manage their allocated loads.
GPS is captured automatically when they confirm a delivery.

---

## Phase 2 — QuickBooks invoicing

QuickBooks Online integration will be added in Phase 2. This will allow weekly
batch invoicing of all delivered consignments directly to QuickBooks.

For now, you can export delivered consignments by filtering the consignments list
by status "Delivered" and using your browser's print function for a summary.
