
# PRO BOT v9 — Final (BingX Futures)

## Highlights
- Robust BingX connectivity (markets load, swap mode, retries).
- Indicators & balance logger every 60s + /debug/indicators.
- Balanced strategy with TP/SL & protections.
- Compound PnL tracking in /metrics and home.
- render.yaml defines API_KEY / API_SECRET with sync:false for Render input.
- /setup (optional) to input keys via browser (protected with SETUP_TOKEN).

## Quick Deploy
1) Push to GitHub. 2) Deploy on Render (Blueprint). 3) In Environment fill API_KEY, API_SECRET. 4) Open /debug/indicators and watch logs.
