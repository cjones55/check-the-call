# Check the Call

**Visualizing pitch location to help Fordham players use ABS challenges.**
Data Visualization final project by Chris Jones, fall 2026.

Check the Call is a Streamlit dashboard that shows Fordham Baseball players every umpire ball/strike call from our
TrackMan data, so they can learn which missed calls are worth an ABS (Automated Ball-Strike) challenge before college
baseball adds challenges in 2027.

- **Live dashboard:** https://checkthecall.streamlit.app
- **Report:** [`docs/Check the Call - Final Report.pdf`](docs/Check%20the%20Call%20-%20Final%20Report.pdf)
- **Slides:** [`docs/Check the Call - Final Presentation.pptx`](docs/Check%20the%20Call%20-%20Final%20Presentation.pptx)

## What's in this repo

| Path | What it is |
|---|---|
| `app.py` | The dashboard: Game Review, Players (any hitter or pitcher, Fordham or opponent, with a leaderboard) and Team Trends |
| `data/called_pitches.csv` | The dashboard's data: 8,897 umpire-called pitches from 43 spring 2026 games and 16 fall 2026 intersquads, each judged against the strike zone |
| `prepare_data.py` | Builds `called_pitches.csv` from the raw TrackMan files |
| `analysis/` | The tests and charts in the report's "Testing the Results" section and the deck's "Going Deeper" slides ([details](analysis/README.md)) |
| `data/analysis_called_pitches.csv` | The TrackMan columns the analysis reads for every umpire-called pitch |
| `data/fall_intersquad_pitches.csv` | Every pitch from the 21 fall 2026 intersquads, used for the 105 ABS challenges |
| `docs/` | The final report (PDF) and presentation (PowerPoint) |
| `assets/`, `.streamlit/` | Fordham logo and the dark maroon theme, the same as the Fordham analytics app |
| `requirements.txt` | The dashboard's packages (streamlit 1.65.0, pandas 3.0.6, altair 6.3.0) |

## Run the dashboard

```
pip install -r requirements.txt
streamlit run app.py
```

## Reproduce the analysis

```
pip install -r analysis/requirements.txt
cd analysis
python deep_dive.py   # fits the models, writes stats.json and results.pkl
python figures.py     # draws the charts into analysis/figures/
```

Everything runs from the CSV files in `data/`. Running these gives the same numbers as `analysis/stats.json`
and the same charts as `analysis/figures/`, which are the ones in the report and slides.

## How a call is judged

Every result uses one strike zone, the main zone from Fordham's analytics app:

- The zone is 19.9 inches wide (±0.83 ft from the middle of the plate) and 1.5 to 3.5 ft high, with no extra margin.
- A called strike outside that area, or a called ball inside it, is a missed call.
- A miss of 1 inch or more past the edge is a clear miss worth challenging. Anything closer is marked "Too close to call".
- In the fall files, TrackMan's call is the one after any challenge, so the umpire's original call is put back for
  the 40 calls a challenge overturned.

The official college ABS zone is 19 inches wide, and its top and bottom depend on each batter's height, which
TrackMan does not record. The report explains how our zone compares with 105 real challenge rulings.

## Data

All data comes from Fordham Baseball's TrackMan system: 43 spring 2026 games (Feb 20 to May 10) and 16 fall 2026
intersquads (Sep 16 to Oct 15) for the umpire calls, and all 21 fall intersquads (through Oct 30) for the challenges.
Only umpire-called pitches (StrikeCalled and BallCalled) with a tracked location are used, and duplicate files are
removed. `prepare_data.py` and `analysis/export_data.py` rebuild the CSVs from the raw TrackMan files, which are not
in this repo.
