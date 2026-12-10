# Check the Call

A small Streamlit dashboard that lets Fordham Baseball players review every umpire ball/strike call
from TrackMan data and see which missed calls were worth an ABS (Automated Ball-Strike) challenge.
It is a stripped-down version of the Fordham pitching analytics app, built for the Data Visualization
final project.

## Run it

```
pip install -r requirements.txt
streamlit run app.py
```

## Files

| File | What it is |
|---|---|
| `app.py` | The dashboard: Game Review, Players (any hitter or pitcher, Fordham or opponent, with a leaderboard) and Team Trends |
| `assets/fordham_logo.png`, `.streamlit/config.toml` | Fordham logo and dark maroon theme, the same as the Fordham app |
| `data/called_pitches.csv` | 8,897 umpire-called pitches: 43 spring 2026 games and 16 fall 2026 intersquads |
| `prepare_data.py` | Rebuilds the CSV from the Fordham app's raw TrackMan files |
| `requirements.txt` | streamlit 1.65.0, pandas 3.0.6, altair 6.3.0 |
| `analysis/` | The tests and charts behind the "Going Deeper" section (in the project zip, not in this repo) |

## How a call is judged

The strike zone and home plate use the same numbers as the Fordham app (`utils/shared.py` and `utils/plotting.py`):

- Strike zone: 19.9 inches wide (±0.83 ft from the center of the plate) and 1.5 to 3.5 ft high, with no extra margin.
- In the fall files, TrackMan's call is the one after any challenge. `prepare_data.py` puts back the umpire's own call
  when a challenge overturned it.
- A called strike outside that area, or a called ball inside it, is a missed call.
- A missed call by 1 inch or more past the edge is a clear miss worth challenging. Anything closer is
  marked "Too close to call".

## Data

TrackMan data is private to Fordham Baseball. `prepare_data.py` keeps only called pitches
(StrikeCalled and BallCalled), drops the few pitches TrackMan didn't track, removes duplicate files,
and keeps 19 columns (game, count, pitcher, batter, pitch type, speed, location and the call).
