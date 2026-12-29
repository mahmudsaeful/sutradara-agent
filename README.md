# 🎄 Sutradara Agent — Ugliest Sweater Edition

**Live demo:** https://sutradara-agent-caq23.sprites.app


A serious AI film director agent wearing a gloriously tacky Christmas sweater.
Built for **Fly.io Hackmas** (deadline: before midnight PST, Jan 1 2027 =
**Jan 2, 15:00 WIB**).

Give it **one sentence**. It returns, like a real director would before any
paid generation:

1. Title, logline, concept, and a 0.5-second hook
2. A per-second shot list (hook → world → want → turn → proof → payoff,
   hard cuts, camera always playing, geography locked)
3. A copy-paste **9-paragraph video prompt** (FORMAT / REFERENCE ROLES /
   STYLE / CHARACTER / SCREEN GEOGRAPHY / SHOT LIST / ANTI-STAGNAN /
   AUDIO / RESTRICTIONS)
4. A **layered verification checklist** (story → character → geography →
   prompt → cost → result audit → post)
5. A caption with **no hashtags** that never starts with "I made"

The sweater is ugly. The directing is not.

## Run locally

```bash
python3 server.py            # http://localhost:8080
```

Stdlib only, Python 3.10+. With no connector attached, a built-in local
directing engine answers, so the demo never dead-ends.

## Deploy on a Fly.io Sprite + activate the connector (Hackmas requirement)

1. Create a Fly.io account (free plan) and open your organization.
2. Create a Sprite. Copy this folder onto it (git clone / file upload) and run:
   ```bash
   PORT=8080 python3 server.py
   ```
   The Sprite's `http` service serves port 8080 at its URL.
3. In the Fly dashboard open **Connectors** and add the **Box** connector
   (OAuth, free Box account). This is the connector proven in the demo:
   the Project Bible is saved to and fetched from Box through the Sprites
   gateway. The credential is stored in your organization — it never
   enters the Sprite. OpenRouter BYOK is an optional extra for live-model
   directing; it is not the connector proof.
4. On the connector, set the access policy to allow **this Sprite**
   (deny-by-default: no policy = refused). Note the provider name and the
   connection ID from the connector detail page.
5. Restart the agent on the Sprite with:
   ```bash
   SPRITES_GATEWAY_URL=http://sprite.internal/v1/gateway \
   BOX_CONNECTOR_PROVIDER=box \
   BOX_CONNECTOR_CONNECTION_ID=<connection-id-from-dashboard> \
   PORT=8080 python3 server.py
   ```
   On Sprites 1 the gateway base is `https://api.sprites.dev/v1/gateway`
   instead. The agent calls the Box API through
   `$SPRITES_GATEWAY_URL/box/$BOX_CONNECTOR_CONNECTION_ID/...`
   with **no Authorization header** — the gateway identifies the calling
   Sprite, checks the policy, and attaches the stored credential.
   Save Bible to Box and Fetch Bible from Box prove it both ways.
6. Open the Sprite URL and run the demo: fetch the bible from Box, plant
   the errors, check, fix, save back to Box.

## Submit to Hackmas

1. Push this folder to a public repo (link to code).
2. Post a short demo on X tagging **@flydotio** (video demo = bonus points).
3. Submit code link + demo link + 1–2 sentence description via the form at
   https://fly.io/hackmas before midnight PST Jan 1, 2027.

Suggested description: "Sutradara Agent is an AI film continuity director
in a gloriously ugly Christmas sweater: it keeps a Project Bible of
character, outfit, voice and location locks in Box through a Sprites
connector, catches planted continuity errors and fixes them in one click,
and turns one idea into a concept, per-second shot list, 9-paragraph
video prompt, layered verification checklist and a no-hashtag caption.
It runs on a Fly.io Sprite, and the Box credential never enters the
Sprite — the gateway attaches it."

## Files

- `server.py` — agent + HTTP server + connector call + local engine
- `static/index.html` — tacky sweater UI (blinking lights, snow, Comic Sans)
- `.env.example` — connector environment variables

## Continuity Agent (the star)

The prompt generator is the front door. The star is continuity:

1. **Project Bible** — character / outfit / voice / location locks + progress
   tracker, persisted to `data/project-bible.json` on the Sprite disk
   (survives sleeps and restarts), auto-applied to every generated prompt.
   `GET/POST /api/bible`. Bonus: with `BOX_CONNECTOR_CONNECTION_ID` set,
   saving the bible also uploads it to Box through the Sprites gateway;
   status is reported honestly (`uploaded` / `failed` / `not-configured`).
2. **Tanam Kesalahan (Plant the Errors)** — one click plants 3 continuity
   errors (outfit changed, voice swapped, wrong speaker). **Check** marks
   each violation red and names the exact lock broken. **Fix in 1 click**
   restores outfit/voice/speaker from the bible and stamps it
   🦌✅ CONTINUITY APPROVED. `POST /api/plant|check|fix`.
3. **Estimate + tracker** — frames, clips, duration and credits quoted
   before any generate (`POST /api/estimate`), spend tracked in the bible
   (`POST /api/track`).

Connector status is always honest: Box save/fetch report uploaded,
fetched or failed exactly as the gateway answered. No credential ever
enters the Sprite.
