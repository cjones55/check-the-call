# Analysis

The tests and charts behind the report's "Testing the Results" section and the deck's "Going Deeper" slides.

```
pip install -r requirements.txt
python deep_dive.py   # fits everything, writes results.pkl and stats.json (~20 s)
python figures.py     # draws the charts into figures/
```

Tested with Python 3.14 and the versions in `requirements.txt`.

## Data

The analysis reads two CSV files in `../data`, so it runs from this repo alone:

| File | What it holds |
|---|---|
| `analysis_called_pitches.csv` | Every umpire-called pitch from the 43 spring games and 16 fall intersquads, before cleaning (8,940 rows) |
| `fall_intersquad_pitches.csv` | Every pitch from the 21 fall intersquads, including the TrackMan notes that record each ABS challenge (3,975 rows) |

`export_data.py` rebuilds both files from the raw TrackMan files (the Fordham analytics app's data folders), which are
not in this repo. `load.py` does the cleaning: it drops untracked pitches and duplicates, and puts back the umpire's own
call where a challenge overturned it.

## What each step does

| Step | What it does |
|---|---|
| Zone check | Compares the Fordham app's zone, which everything uses (`ZONE` in `load.py`), with the 105 challenge rulings by distance from the edge, and with the other three zones in our code |
| Umpire zone | Spline logistic regression of strike calls on location; each umpire edge with a game-level cluster bootstrap |
| Count | Strike-call odds by count holding location fixed, game-clustered standard errors |
| Challenges | Wilson intervals, Fisher exact tests, logistic regression, challenge rates on called strikes |
| Power | Exact power of the Fisher test for the two-strike gap |

The results are in `stats.json` (numbers) and `results.pkl` (arrays for the charts), and the charts are in `figures/`.

Note: the outcome columns are cast to integers before modelling. A boolean outcome makes a statsmodels
formula GLM model the opposite class and flips every odds ratio.
