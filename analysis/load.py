"""Shared data loading for the deep-dive analysis.

Everything uses one strike zone, ZONE: the Fordham app's zone (utils/shared.py), the same one the
dashboard uses (../prepare_data.py). It is 0.83 ft either side of the middle of the plate (19.9 inches
wide) and 1.5-3.5 ft high, with no extra margin.

The analysis reads two snapshots of the TrackMan data in ../data, so it runs from this repo alone:
  analysis_called_pitches.csv   every umpire-called pitch (spring games + fall intersquads), before cleaning
  fall_intersquad_pitches.csv   every pitch from the 21 fall intersquads, for the challenge analysis
export_data.py rewrites them from the raw TrackMan files (raw_called and raw_fall below).
"""
import glob
import os
import re

import numpy as np
import pandas as pd

REPO = os.path.expanduser("~/Desktop/fordham-pitching-app")
EXTRA_FALL = os.path.expanduser("~/Desktop/Fordham 26:27")
DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")
CALLED_CSV = os.path.join(DATA, "analysis_called_pitches.csv")
FALL_CSV = os.path.join(DATA, "fall_intersquad_pitches.csv")

ZONE = dict(half_w=0.83, bot=1.5, top=3.5)
FAIL = re.compile(r"unsuccess|no good|not good|bad|fail", re.I)   # same rule as app.py

KEEP = ["Date", "Time", "PitchNo", "Inning", "Top/Bottom", "Balls", "Strikes", "Pitcher", "PitcherTeam",
        "PitcherThrows", "Batter", "BatterTeam", "BatterSide", "TaggedPitchType", "RelSpeed", "PitchCall",
        "PlateLocSide", "PlateLocHeight", "Notes"]

PITCH_GROUP = {"Fastball": "Fastball", "FourSeamFastBall": "Fastball", "TwoSeamFastBall": "Fastball",
               "Sinker": "Fastball", "Cutter": "Fastball", "Slider": "Breaking ball", "Curveball": "Breaking ball",
               "Sweeper": "Breaking ball", "ChangeUp": "Offspeed", "Splitter": "Offspeed"}


def _load(paths, session):
    frames = []
    for p in sorted(paths):
        d = pd.read_csv(p, low_memory=False)
        d = d[[c for c in KEEP if c in d.columns]].copy()
        d["Session"], d["SourceFile"] = session, os.path.basename(p)
        frames.append(d)
    return pd.concat(frames, ignore_index=True)


def raw_called():
    """Umpire-called pitches straight from the raw TrackMan files (needs the fordham-pitching-app folder)."""
    df = pd.concat([_load(glob.glob(f"{REPO}/data/*.csv"), "Spring games"),
                    _load(glob.glob(f"{REPO}/practice_data/intersquad*.csv"), "Fall intersquads")],
                   ignore_index=True)
    return df[df.PitchCall.isin(["StrikeCalled", "BallCalled"])].copy()


def raw_fall():
    """Every fall intersquad pitch from the raw files: practice_data plus the Fordham 26:27 export (21 sessions)."""
    paths = glob.glob(f"{REPO}/practice_data/intersquad__*.csv") + \
        glob.glob(f"{EXTRA_FALL}/*-FordhamUniversity-Private-*_unverified.csv")
    return _load(paths, "Fall intersquads")


def geometry(x, y, zone=ZONE):
    """Signed inches from the zone edge (+ outside, - inside) and which edge decides the call."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    dx = np.abs(x) - zone["half_w"]
    dy = np.maximum(zone["bot"] - y, y - zone["top"])
    out = (dx > 0) | (dy > 0)
    edge = np.where(out, np.hypot(np.clip(dx, 0, None), np.clip(dy, 0, None)), np.maximum(dx, dy)) * 12
    side = np.where(out, dx >= dy, -dx < -dy)   # outside: the edge it is farthest past; inside: nearest edge
    mid = (zone["bot"] + zone["top"]) / 2
    name = np.where(side, "Side", np.where(y > mid, "Top", "Bottom"))
    return edge, name


def features(df, zone=ZONE):
    df = df.copy()
    df["Edge"], df["EdgeName"] = geometry(df.PlateLocSide, df.PlateLocHeight, zone)
    df["Direction"] = np.where(df.EdgeName == "Side", "Side to side", "Up and down")
    df["InZone"] = df.Edge <= 0
    df["Strike"] = df.PitchCall.eq("StrikeCalled")
    df["Missed"] = df.Strike != df.InZone
    df["Count"] = df.Balls.astype(int).astype(str) + "-" + df.Strikes.astype(int).astype(str)
    df["CountState"] = np.select([df.Balls > df.Strikes, df.Balls < df.Strikes], ["Hitter ahead", "Pitcher ahead"], "Even")
    df["PitchGroup"] = df.TaggedPitchType.map(PITCH_GROUP).fillna("Other")
    # In TrackMan's PlateLocSide a right-handed hitter stands at x > 0 (checked: hit-by-pitches average
    # +1.7 ft for righties, -2.0 ft for lefties). XB = side in batter terms: + = inside, - = outside.
    df["XB"] = df.PlateLocSide * np.where(df.BatterSide.eq("Left"), -1, 1)
    df["InOut"] = np.where(df.XB > 0, "Inside", "Outside")
    df["Edge4"] = np.where(df.EdgeName == "Side", df.InOut, df.EdgeName)
    df["Game"] = df.SourceFile
    return df


def called_pitches(zone=ZONE):
    """Every umpire-called pitch: 43 spring 2026 games + 16 fall 2026 intersquads (8,897 pitches)."""
    df = pd.read_csv(CALLED_CSV, low_memory=False)          # = raw_called(), saved by export_data.py
    for c in ["PlateLocSide", "PlateLocHeight", "RelSpeed", "Balls", "Strikes"]:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df = df.dropna(subset=["PlateLocSide", "PlateLocHeight"])
    df = df.drop_duplicates(subset=["Date", "Time", "Pitcher", "Batter", "PitchCall"])
    # PitchCall is the call after any challenge: put back the umpire's own call where one was overturned
    notes = df.Notes.fillna("").astype(str)
    over = notes.str.contains("chall", case=False) & ~notes.str.contains(FAIL)
    df.loc[over, "PitchCall"] = df.loc[over, "PitchCall"].map(
        {"StrikeCalled": "BallCalled", "BallCalled": "StrikeCalled"})
    return features(df, zone)


def challenges(zone=ZONE):
    """ABS challenges from the fall intersquads (TrackMan Notes), parsed with the app's rules.

    Uses every fall file (practice_data + the Fordham 26:27 export) so all 21 intersquads count.
    The final PitchCall is after the challenge, so the umpire's original call is reconstructed.
    RulingStrike = what the challenge system ruled (the final call).
    """
    df = pd.read_csv(FALL_CSV, low_memory=False)            # = raw_fall(), saved by export_data.py
    # one session (Oct 8) is in two files under different player names, so match on time, not names
    df = df.drop_duplicates(subset=["Date", "Time", "PitchNo"])
    df = df[pd.to_datetime(df.Date, errors="coerce") >= "2026-08-01"]
    for c in ["PlateLocSide", "PlateLocHeight", "Balls", "Strikes"]:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    ch = df[df.Notes.fillna("").str.contains("chall", case=False)].copy()
    ch["Won"] = ~ch.Notes.str.contains(FAIL)
    final = ch.PitchCall.map({"BallCalled": "Ball", "StrikeCalled": "Strike"})
    ch["Original"] = np.where(ch.Won, final.map({"Ball": "Strike", "Strike": "Ball"}), final)
    ch = ch[ch.Original.notna() & ch.PlateLocSide.notna()]
    ch["RulingStrike"] = final.loc[ch.index].eq("Strike")
    ch["Role"] = ch.Original.map({"Strike": "Hitter", "Ball": "Catcher"})
    ch = features(ch, zone)
    ch["TwoStrikes"] = ch.Strikes == 2
    # inches the pitch was on the challenger's side of the edge (+ = the challenger was right)
    ch["Margin"] = np.where(ch.Role == "Hitter", ch.Edge, -ch.Edge)
    return ch, df
