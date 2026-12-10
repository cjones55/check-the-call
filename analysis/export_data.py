"""Write the two TrackMan snapshots the analysis reads (../data/*.csv) from the raw TrackMan files.

Only needed to refresh the data: it reads the fordham-pitching-app folder and the fall export in
~/Desktop/Fordham 26:27 (see load.py). Everyone else can skip it, because the snapshots are in ../data.

Run:  python export_data.py
"""
from load import CALLED_CSV, FALL_CSV, raw_called, raw_fall

for path, df in ((CALLED_CSV, raw_called()), (FALL_CSV, raw_fall())):
    df.to_csv(path, index=False)
    print(f"wrote {path} ({len(df):,} rows)")
