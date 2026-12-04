# TalentMatch-AI

## Backend security configuration

For production, set `APP_ENV=production` and configure `JWT_SECRET` in the
backend environment. Generate a unique secret with
`python -c "import secrets; print(secrets.token_hex(32))"` and keep it out of
source control. Production startup rejects a missing secret or one shorter than
32 bytes.

Local development defaults to `APP_ENV=development` and may use a
process-generated secret when `JWT_SECRET` is unset. That development secret
changes when the API process restarts, invalidating existing login tokens.

## Deploy with Vercel and Render

The root `render.yaml` defines the FastAPI service in `backend/`. It stores the
SQLite database and uploaded resumes under a 1 GB persistent disk. Render
requires a paid web-service plan for persistent disks; a disk-backed service is
limited to one instance and does not have zero-downtime deploys.

1. Review the Git changes and push the intended files to the GitHub repository.
   Do not add local databases, uploaded resumes, `.env` files, or the nested
   `TalentMatch-AI/` checkout.
2. In Vercel, import the repository, set its Root Directory to `frontend`, and
   deploy once to obtain the site's HTTPS origin. The API-dependent parts of
   the site will not work until the next steps are complete.
3. In Render, create a Blueprint from the repository and use `render.yaml`.
   Set `FRONTEND_URL` to the Vercel site's exact origin. Render generates
   `JWT_SECRET`; keep it in Render and out of source files.
4. Copy the Render service's HTTPS URL into Vercel's `NEXT_PUBLIC_API_URL` and
   redeploy the frontend. Verify the API at `/health` and test both sites.

The remote SQLite database starts empty. Local database contents and uploaded
resumes are not copied during deployment; arrange a separate, backed-up data
migration if that is needed.
