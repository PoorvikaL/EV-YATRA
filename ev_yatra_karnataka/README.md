# EV Yatra – Karnataka MVP

## What it does
- Accepts car brand/model, connector, battery percentage, origin and destination.
- Uses Google Routes API to get a driving route.
- Searches Google Places (New) for EV charging stations near sampled route points.
- Estimates range linearly from battery percentage.
- Displays the route and station markers on a Google Map.
- Uses Groq for a conversational trip summary.
- Includes an optional local MCP server with read-only vehicle lookup and range estimation tools.

## Google Maps Demo Key (free prototype)
1. Sign in with a personal Google Account.
2. Open https://mapsplatform.google.com/intl/en/maps-demo-key/
3. Click Get a Demo Key and accept the terms.
4. Copy the key. The demo key does not require a billing account or credit card.
5. Google's current documentation says supported APIs have a 100-request/day limit per API. When the limit is reached, requests pause until the next day without charges.
6. Supported services currently include Maps JavaScript API, Places API (New), Routes Compute Routes and Geocoding v4. Check Google's docs for current eligibility and limits:
   https://developers.google.com/maps/documentation/javascript/demo-key

## Groq key
1. Visit https://console.groq.com/keys
2. Create and copy an API key.

## Environment setup
1. Copy `.env.example` to `.env`.
2. Paste both keys into `.env`.
3. Never commit `.env` to GitHub.

## Windows PowerShell
```powershell
py -m venv .venv
.venv\\Scripts\\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
# Edit .env and paste your keys
streamlit run app.py
```

## macOS/Linux
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env and paste your keys
streamlit run app.py
```

## Important limitations
- Places search is not a complete official EV-station registry and may omit stations.
- The search does not reliably establish connector compatibility, charger power, or live availability. The UI therefore does not claim those facts.
- Range is a rough linear estimate, not a guarantee. Real range depends on speed, terrain, weather, load, AC use and battery health.
- The starter vehicle TXT file is intentionally empty apart from format guidance. Add exact model-year/variant specifications from manufacturer sources.
- The app appends Karnataka, India to locations. It is a Karnataka-focused prototype.
- The included MCP server is a separate local server. The Streamlit MVP currently calls deterministic Python services directly; wiring Groq tool-calling to MCP is a subsequent integration task.


## Groq model selection
The default model in this starter is `openai/gpt-oss-20b`. If your Groq account does not have access, check https://console.groq.com/docs/models and set `GROQ_MODEL` in `.env` to an active model ID shown for your account.


## Conversational chat
After a trip is planned, the app displays a Streamlit chat box. Users can ask follow-up questions about the current route, estimated range, candidate charging stations, or general EV travel. The recent chat history and current trip facts are sent to Groq. The assistant is instructed not to invent live station availability or connector compatibility.


## Vehicle range UX (updated)
The app no longer asks users to enter a fallback/full-charge range. Vehicle specifications are internal data. If an exact vehicle model/variant is missing from `data/vehicle_specs.txt`, the app still plans the route and searches candidate charging stations, but labels the range as unavailable and tells the user that the variant needs to be added to the verified dataset. It does not invent a range.
