Source of the AppShuk listings editor (Cloudflare Worker "appshuk-admin", free plan).
worker.js = worker.src.js + the editor page (page.html) embedded as the PAGE string.
Secrets (ADMIN_PASSWORD, SESSION_SECRET, GITHUB_TOKEN) live only in the Worker settings, never in this repo.
The editor rebuilds pages in the browser with build/build.py and commits changed files to the branch set in the Worker's BRANCH variable.
