# Raggy AI Architect: frontend

React + Vite. Talks to the Raggy backend over plain `fetch`; no UI or router libraries.

## Run it (Windows Command Prompt)
Start the backend first (see its README), then in a second window:
```bat
cd raggy-frontend
copy .env.example .env
npm install
npm run dev
```
Open http://localhost:5173. The backend's `CORS_ORIGINS` already allows this address.

```bat
npm test          rem logic tests (citations, errors, routing)
npm run build     rem production build into dist\
```

## What it does
- Five questions plus an optional free-text description of the project, sent to `POST /recommend`.
  Your answers are remembered in the browser between visits.
- Ranked results. Each stack is drawn as the six pipeline stages (chunker to LLM); a stage the
  project doesn't use shows as empty. Evidence level, match score, rule warnings, a link to the
  source, and a "How it scored" breakdown.
- "Why these fit": the AI explanation with clickable `[n]` markers that jump to the cited result.
  The badge says whether the text was written by the AI and passed the backend's grounding check,
  or is the standard fallback summary.
- "Ruled out": every precedent that was excluded and why.
- Project details page (`#/precedent/<id>`) with the full use case and reported results.
- Plain error messages for: backend unreachable, rate limited (with the wait time), validation,
  database down, slow cold start (shows a "still working" note after 4 seconds, gives up after 90).
- Light and dark theme follow the system setting. Works down to phone width, keyboard accessible.

## Deploy (Vercel)
1. Import the repo, framework preset **Vite**.
2. Add the environment variable `VITE_API_URL` = your backend URL (no trailing slash).
3. Add the Vercel URL to the backend's `CORS_ORIGINS`, e.g. `["https://your-app.vercel.app"]`.

`VITE_API_URL` is baked in at build time, so change it and redeploy rather than editing it live.

## Layout
```
src/api.js          fetch wrapper, error mapping, 90 s timeout, cancels superseded searches
src/lib.js          pure helpers (+ lib.test.js)
src/App.jsx         state, routing by URL hash
src/components/     RequirementsForm, Results, Explanation, MatchCard, Pipeline, PrecedentPage, ...
src/styles.css      all styling; colours and fonts are CSS variables at the top
```

## Not included
The feedback button from the roadmap (needs a backend endpoint to receive it) and the
compare-two-stacks view.
