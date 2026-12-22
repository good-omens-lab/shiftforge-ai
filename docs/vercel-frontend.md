# Independent Vercel frontend preview

The submitted Render deployment remains unchanged. The preview deploys only the Vite dashboard and forwards /api/* to the existing FastAPI service. The same-origin rewrite means the frontend does not need a new CORS allowlist entry.

- Import the public repository into a free Vercel Hobby project for the personal portfolio.
- Select branch `preview/vercel-frontend` and set Root Directory to `frontend`.
- Framework: Vite. Install: `npm ci`. Build: `npm run build`. Output: `dist`.
- Leave `VITE_API_URL` unset to use the same-origin rewrite in `vercel.json`.
- Verify homepage, /api/health (status ok), schedule/benchmark GET, custom and recovery POST, on desktop and mobile.
- During a cold start, read-only GET requests retry temporary gateway failures and startup HTML for up to two minutes. Invalid client requests are not retried; POST submissions are never automatically replayed.
- This preview does not replace the already-submitted Render URL. The backend remains subject to Render free-tier quotas and startup delays.
