# Instructions for coding agents (Codex etc.)

Read `CLAUDE.md` first: it is the single source for this project (product, rules, tech). The same owner rules apply to you.

Extra rules for agents other than Claude:
- Work on your own branch and open a pull request. Never push to `main`, never merge yourself.
- Don't deploy (`tools/deploy.sh`), don't apply Supabase migrations, don't call Discord or Cloudflare. You have no secrets for them; the owner or Claude deploys after review.
- The app is one file: `daily-pro-routine/index.html`. Build with `python3 daily-pro-routine/tools/build_app.py`, check locally with `python3 -m http.server 8765 -d daily-pro-routine/app`.
- Keep features, texts and facts as they are unless the task says otherwise. Never invent features.
