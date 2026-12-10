"""Build data/called_pitches.csv from the Fordham analytics app's TrackMan files.

Usage:  python prepare_data.py [path/to/fordham-pitching-app]

Keeps only umpire-called pitches (StrikeCalled / BallCalled) that TrackMan tracked, from
  - data/*.csv                          -> Spring 2026 games
  - practice_data/intersquad*.csv       -> Fall 2026 intersquads
and labels each call correct or missed with the Fordham app's strike zone (the one in utils/shared.py).
"""
import glob
import os
import re
import sys

import numpy as np
import pandas as pd

REPO = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/Desktop/fordham-pitching-app")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "called_pitches.csv")

# Strike zone (feet): the Fordham app's zone, the same numbers as in_zone in utils/shared.py and app.py
ZONE_LEFT, ZONE_RIGHT = -0.83, 0.83
ZONE_BOTTOM, ZONE_TOP = 1.5, 3.5
CLEAR_MISS_IN = 1.0          # a missed call by 1+ inch past the edge is worth challenging
# a challenge note with one of these words means the call stood (same rule as the app's Challenges tab)
CHALLENGE_LOST = re.compile(r"unsuccess|no good|not good|bad|fail", re.I)

TEAMS = {
    "COL_LION": "Columbia", "COR_BRE": "Cornell", "DAV_WIL": "Davidson", "DAY_FLY": "Dayton",
    "FAI_STA": "Fairfield", "FDU_KNI": "Fairleigh Dickinson", "FOR_RAM": "Fordham",
    "GEO_PAT": "George Mason", "ION_GAE": "Iona", "MAN_JAS": "Manhattan", "MAR_RED": "Marist",
    "RHO_RAM": "Rhode Island", "RIC_SPI": "Richmond", "RUT_SCA": "Rutgers", "SAC_PIO": "Sacred Heart",
    "SLU_BILL": "Saint Louis", "STE_HAT": "Stetson", "STJ_HAW": "Saint Joseph's", "UNC_SEA": "UNCW",
    "VCU_RAM": "VCU", "WAG_SEA": "Wagner",
}
KEEP = ["Date", "Time", "PitchNo", "Inning", "Top/Bottom", "Balls", "Strikes", "Pitcher", "PitcherTeam",
        "Batter", "BatterTeam", "TaggedPitchType", "RelSpeed", "PitchCall", "PlateLocSide", "PlateLocHeight",
        "HomeTeam", "AwayTeam", "Notes"]


def load(pattern, session):
    frames = []
    for path in sorted(glob.glob(os.path.join(REPO, pattern))):
        df = pd.read_csv(path, low_memory=False)
        df = df[[c for c in KEEP if c in df.columns]].copy()
        df["Session"] = session
        df["SourceFile"] = os.path.basename(path)
        frames.append(df)
    return pd.concat(frames, ignore_index=True)


def game_label(g):
    date = pd.to_datetime(g["Date"].iloc[0]).strftime("%b %d")
    if g["Session"].iloc[0] == "Fall 2026 Intersquads":
        return f"{date} - Intersquad"
    teams = set(g["PitcherTeam"]) | set(g["BatterTeam"])
    opp = next((t for t in teams if t != "FOR_RAM"), "")
    where = "vs" if g["HomeTeam"].iloc[0] == "FOR_RAM" else "at"
    return f"{date} - {where} {TEAMS.get(opp, opp)}"


df = pd.concat([load("data/*.csv", "Spring 2026 Games"),
                load("practice_data/intersquad*.csv", "Fall 2026 Intersquads")], ignore_index=True)
total = len(df)
df = df[df["PitchCall"].isin(["StrikeCalled", "BallCalled"])]
called = len(df)
for c in ["PlateLocSide", "PlateLocHeight", "RelSpeed"]:
    df[c] = pd.to_numeric(df[c], errors="coerce")
df = df.dropna(subset=["PlateLocSide", "PlateLocHeight"])
tracked = len(df)
# the same game can be in the folder twice under different file names
df = df.drop_duplicates(subset=["Date", "Time", "Pitcher", "Batter", "PitchCall"])
df["Date"] = pd.to_datetime(df["Date"]).dt.strftime("%Y-%m-%d")

# PitchCall is the call after any challenge, so put back the umpire's own call where one was overturned
notes = df["Notes"].fillna("").astype(str)
overturned = notes.str.contains("chall", case=False) & ~notes.str.contains(CHALLENGE_LOST)
df.loc[overturned, "PitchCall"] = df.loc[overturned, "PitchCall"].map(
    {"StrikeCalled": "BallCalled", "BallCalled": "StrikeCalled"})

# distance (inches) from the pitch to the edge of the zone: positive = outside the zone, negative = inside it
x, y = df["PlateLocSide"], df["PlateLocHeight"]
dx = np.maximum(ZONE_LEFT - x, x - ZONE_RIGHT)
dy = np.maximum(ZONE_BOTTOM - y, y - ZONE_TOP)
outside = np.hypot(np.clip(dx, 0, None), np.clip(dy, 0, None))
inside = np.minimum(-dx, -dy)
df["EdgeInches"] = np.where((dx > 0) | (dy > 0), outside, -inside) * 12
df["InZone"] = df["EdgeInches"] <= 0
df["Correct"] = (df["PitchCall"].eq("StrikeCalled") & df["InZone"]) | (df["PitchCall"].eq("BallCalled") & ~df["InZone"])
df["Result"] = np.select([df["Correct"], df["PitchCall"].eq("StrikeCalled")],
                         ["Correct", "Missed - should be Ball"], "Missed - should be Strike")
df["MissInches"] = np.where(df["Correct"], 0.0, df["EdgeInches"].abs()).round(1)
df["Challenge"] = np.select([df["Correct"], df["MissInches"] >= CLEAR_MISS_IN],
                            ["No - right call", "Yes - clear miss"], "Too close to call")
df["Count"] = df["Balls"].astype(int).astype(str) + "-" + df["Strikes"].astype(int).astype(str)
df["PitcherTeamName"] = df["PitcherTeam"].map(TEAMS).fillna(df["PitcherTeam"])
df["BatterTeamName"] = df["BatterTeam"].map(TEAMS).fillna(df["BatterTeam"])
df["Game"] = df["SourceFile"].map({f: game_label(g) for f, g in df.groupby("SourceFile")})
# a doubleheader gives two games with the same label
dup = df.groupby("Game")["SourceFile"].transform("nunique") > 1
df.loc[dup, "Game"] = df.loc[dup, "Game"] + " (G" + df.loc[dup].groupby("Game")["SourceFile"].rank(method="dense").astype(int).astype(str) + ")"

cols = ["Session", "Game", "Date", "Inning", "Top/Bottom", "Count", "Pitcher", "PitcherTeamName", "Batter",
        "BatterTeamName", "TaggedPitchType", "RelSpeed", "PitchCall", "PlateLocSide", "PlateLocHeight",
        "Correct", "Result", "MissInches", "Challenge"]
out = df[cols].sort_values(["Date", "Game"]).round({"RelSpeed": 1, "PlateLocSide": 3, "PlateLocHeight": 3})
os.makedirs(os.path.dirname(OUT), exist_ok=True)
out.to_csv(OUT, index=False)
print(f"{total} pitches -> {called} called -> {tracked} tracked -> {len(out)} after removing duplicates")
print(f"{int(overturned.sum())} overturned calls set back to the umpire's original call")
print(out.groupby("Session").agg(games=("Game", "nunique"), pitches=("Game", "size"),
                                 accuracy=("Correct", "mean")).round(3))
print("saved", OUT, f"({os.path.getsize(OUT) / 1024:.0f} KB)")
