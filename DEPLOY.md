# Deploying Aetheria OS (Production)

## 1. Push to GitHub
```bash
git remote add origin https://github.com/<your-username>/aetheria-os.git
git push -u origin main
```

## 2. Deploy Backend + PostgreSQL (Render Blueprint — 1 Click)
1. In [Render](https://dashboard.render.com/), click **New → Blueprint** and select your `aetheria-os` repo.
2. Render reads `render.yaml`, provisions `aetheria-db` (PostgreSQL) and `aetheria-api` (FastAPI Docker), and auto-generates `JWT_SECRET`, `WEB_MOR_WEBHOOK_SECRET`, and `REVENUECAT_WEBHOOK_AUTH`.
3. Paste your rotated `GEMINI_API_KEY` when prompted, then click **Apply**.
4. Copy your live backend URL (e.g. `https://aetheria-api.onrender.com`).

## 3. Deploy Frontend (Vercel — 1 Click)
1. In [Vercel](https://vercel.com/new), import your `aetheria-os` repo and set **Root Directory** to `apps/web`.
2. Add environment variable:
   - `NEXT_PUBLIC_API_URL` = `https://aetheria-api.onrender.com`
   - `NEXT_PUBLIC_ENABLE_DEV_BILLING_SIMULATOR` = `false`
3. Click **Deploy**, then add your live Vercel URL to `CORS_ORIGINS` in Render's `aetheria-api` environment variables.
