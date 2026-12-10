"""Check the Call: review umpire ball/strike calls from Fordham TrackMan data.

Run:  streamlit run app.py
"""
import base64
import os

import altair as alt
import pandas as pd
import streamlit as st

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data", "called_pitches.csv")
LOGO = os.path.join(HERE, "assets", "fordham_logo.png")

# Fordham app colors
MAROON, MAROON_DARK, GOLD = "#8C1515", "#5E0F0F", "#C7A45D"
TEXT, MUTED, GRID = "#F8EFE2", "#CDBFAF", "rgba(248,239,226,0.10)"
RESULT_COLORS = alt.Scale(domain=["Correct", "Missed - should be Ball", "Missed - should be Strike"],
                          range=["#4CAF50", "#E5484D", GOLD])

# strike zone and home plate: the same numbers as the Fordham app (utils/shared.py and utils/plotting.py)
ZONE = dict(left=-0.83, right=0.83, bottom=1.5, top=3.5)
PLATE_X, PLATE_Y = [-0.83, 0.83, 0.83, 0, -0.83, -0.83], [0, 0, 0.17, 0.34, 0.17, 0]
COUNTS = [f"{b}-{s}" for b in range(4) for s in range(3)]
SHOULD_BE_BALL, SHOULD_BE_STRIKE, CLEAR = "Missed - should be Ball", "Missed - should be Strike", "Yes - clear miss"

st.set_page_config(page_title="Check the Call", layout="wide")


def style_page():
    logo = ""
    if os.path.exists(LOGO):
        logo = f"<img class='hero-logo' src='data:image/png;base64,{base64.b64encode(open(LOGO, 'rb').read()).decode()}'>"
    st.markdown(f"""
    <style>
      .stApp {{
        background: radial-gradient(circle at top left, rgba(140,21,21,0.34), transparent 34rem),
                    linear-gradient(180deg, #100D0C 0px, #171312 44%, #0F0E0D 100%);
        color: {TEXT};
      }}
      section[data-testid="stSidebar"], button[kind="header"] {{ display: none; }}
      .block-container {{ padding-top: 1.7rem; padding-bottom: 4rem; max-width: 1480px; }}
      h1, h2, h3 {{ color: {TEXT}; letter-spacing: 0; }}
      .hero {{ display: flex; align-items: center; gap: 1rem; margin: 0.35rem 0 1.1rem 0; padding: 1.15rem 1.35rem;
              border-radius: 10px; border: 1px solid rgba(199,164,93,0.56); box-shadow: 0 16px 42px rgba(0,0,0,0.34);
              background: linear-gradient(135deg, rgba(94,15,15,0.98), rgba(36,20,18,0.96)), {MAROON}; }}
      .hero-logo {{ width: 72px; height: 72px; object-fit: contain; filter: drop-shadow(0 4px 12px rgba(0,0,0,0.35)); }}
      .hero h1 {{ margin: 0; color: #fff9ee; font-size: 2.05rem; line-height: 1.12; }}
      .hero p {{ margin: 0.35rem 0 0 0; color: #f0dcc0; font-size: 0.98rem; }}
      div[data-testid="stMetric"] {{ background: linear-gradient(180deg, #24201E, #171514);
              border: 1px solid rgba(199,164,93,0.28); border-left: 5px solid {GOLD}; border-radius: 10px;
              padding: 0.8rem 0.9rem; box-shadow: 0 10px 26px rgba(0,0,0,0.24); }}
      div[data-testid="stMetricLabel"] p {{ color: {MUTED}; font-weight: 720; }}
      div[data-testid="stMetricValue"] {{ color: #FFF8E9; font-weight: 820; }}
      div[data-testid="stTabs"] button {{ border-radius: 999px; padding: 0.5rem 0.9rem; color: #F3E4D0; }}
      div[data-testid="stTabs"] button[aria-selected="true"] {{ background: {MAROON}; color: white;
              border: 1px solid rgba(199,164,93,0.62); }}
      div[data-testid="stDataFrame"] {{ border: 1px solid rgba(199,164,93,0.28); border-radius: 10px; overflow: hidden; }}
      div[data-testid="stSelectbox"] label, div[data-testid="stRadio"] label {{ color: #F7E9D0; font-weight: 750; }}
      div[data-baseweb="select"] > div {{ background-color: #211C1A !important; color: #FFF8E9 !important;
              border-color: rgba(199,164,93,0.38) !important; }}
      .note {{ color: {MUTED}; font-size: 0.9rem; }}
    </style>
    <div class="hero">{logo}<div><h1>Check the Call</h1>
      <p>Every umpire ball/strike call from Fordham's TrackMan data, and which missed calls were worth an ABS challenge.</p>
    </div></div>""", unsafe_allow_html=True)


def dark(chart):
    """Altair styling that matches the app's dark maroon theme."""
    return chart.configure(background="transparent").configure_view(stroke=None) \
        .configure_axis(labelColor=MUTED, titleColor=MUTED, gridColor=GRID, domainColor=GRID, tickColor=GRID) \
        .configure_legend(labelColor=TEXT, titleColor=MUTED) \
        .configure_title(color=TEXT, fontSize=15, anchor="start")


def show(container, chart, stretch=True):
    """stretch=False keeps a chart's own width, so strike zones stay true to scale."""
    container.altair_chart(dark(chart), use_container_width=stretch, theme=None)


@st.cache_data
def load(modified):
    """`modified` is the file's timestamp, so rebuilding the CSV with prepare_data.py refreshes the cache."""
    df = pd.read_csv(DATA)
    df["Date"] = pd.to_datetime(df["Date"])
    return df


def zone_layers():
    """Strike zone drawn like the Fordham app: white box with a faint fill, thirds and home plate."""
    w, h = ZONE["right"] - ZONE["left"], ZONE["top"] - ZONE["bottom"]
    ax, ay = alt.Axis(grid=False, title="Side (ft, catcher's view)"), alt.Axis(grid=False, title="Height (ft)")
    x, y = alt.X("x:Q", axis=ax), alt.Y("y:Q", axis=ay)
    fill = alt.Chart(pd.DataFrame([ZONE])).mark_rect(color="white", opacity=0.06).encode(
        x=alt.X("left:Q", axis=ax), x2="right:Q", y=alt.Y("bottom:Q", axis=ay), y2="top:Q")
    thirds = pd.DataFrame([dict(x=ZONE["left"] + w * i / 3, x2=ZONE["left"] + w * i / 3, y=ZONE["bottom"], y2=ZONE["top"]) for i in (1, 2)]
                          + [dict(x=ZONE["left"], x2=ZONE["right"], y=ZONE["bottom"] + h * i / 3, y2=ZONE["bottom"] + h * i / 3) for i in (1, 2)])
    grid = alt.Chart(thirds).mark_rule(color="white", opacity=0.18).encode(x=x, x2="x2:Q", y=y, y2="y2:Q")
    box = alt.Chart(pd.DataFrame([ZONE])).mark_rect(fill=None, stroke="white", strokeWidth=2.5).encode(
        x=alt.X("left:Q", axis=ax), x2="right:Q", y=alt.Y("bottom:Q", axis=ay), y2="top:Q")
    plate = alt.Chart(pd.DataFrame(dict(x=PLATE_X, y=PLATE_Y, order=range(6)))).mark_line(
        color="white", strokeWidth=2).encode(
        x=x, y=y, order="order:O")
    return [fill, grid, plate, box]


def zone_chart(df, title=""):
    """Every called pitch on the strike zone, true to scale (catcher's view): green = right call, red/gold = missed."""
    pts = alt.Chart(df).mark_circle(size=80, opacity=0.9, stroke="white", strokeWidth=0.7, clip=True).encode(
        x=alt.X("PlateLocSide:Q", title="Side (ft, catcher's view)", scale=alt.Scale(domain=[-2.5, 2.5]),
                axis=alt.Axis(grid=False)),
        y=alt.Y("PlateLocHeight:Q", title="Height (ft)", scale=alt.Scale(domain=[0, 5]), axis=alt.Axis(grid=False)),
        color=alt.Color("Result:N", scale=RESULT_COLORS,
                        legend=alt.Legend(orient="bottom", direction="vertical", title=None, labelLimit=0)),
        tooltip=["Game", "Inning", "Count", "Pitcher", "Batter", "TaggedPitchType",
                 alt.Tooltip("RelSpeed:Q", title="Speed (mph)"), "PitchCall", "Result",
                 alt.Tooltip("MissInches:Q", title="Missed by (in)"), "Challenge"])
    # same feet per pixel on both axes, so the zone keeps its real shape
    return alt.layer(*zone_layers(), pts).properties(width=460, height=460, title=title)


def miss_table(df):
    misses = df[~df["Correct"]].sort_values("MissInches", ascending=False)
    return misses[["Game", "Inning", "Count", "Pitcher", "Batter", "Result", "MissInches", "Challenge"]] \
        .rename(columns={"MissInches": "Missed by (in)"})


def scorecard(df, against=None):
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Called pitches", f"{len(df):,}")
    c2.metric("Umpire accuracy", f"{df['Correct'].mean():.1%}" if len(df) else "-")
    if against is None:
        c3.metric("Missed calls", f"{int((~df['Correct']).sum()):,}")
        c4.metric("Worth challenging", f"{int(df['Challenge'].eq(CLEAR).sum()):,}")
    else:
        c3.metric("Missed calls against", f"{len(against):,}")
        c4.metric("Should have challenged", f"{int(against['Challenge'].eq(CLEAR).sum()):,}")


def calls_against(df, role):
    """A hitter is hurt by a strike that should be a ball; a pitcher by a ball that should be a strike."""
    return df[df["Result"] == (SHOULD_BE_BALL if role == "Hitter" else SHOULD_BE_STRIKE)]


def leaderboard(df, role):
    name, team = ("Batter", "BatterTeamName") if role == "Hitter" else ("Pitcher", "PitcherTeamName")
    hurt = SHOULD_BE_BALL if role == "Hitter" else SHOULD_BE_STRIKE
    t = df.assign(against=df["Result"].eq(hurt), clear=df["Result"].eq(hurt) & df["Challenge"].eq(CLEAR))
    board = t.groupby([name, team]).agg(called=("Correct", "size"), accuracy=("Correct", "mean"),
                                        against=("against", "sum"), clear=("clear", "sum")).reset_index()
    board["accuracy"] = (board["accuracy"] * 100).round(1)
    return board.rename(columns={name: role, team: "Team", "called": "Called pitches", "accuracy": "Umpire accuracy %",
                                 "against": "Missed calls against", "clear": "Should have challenged"}) \
        .sort_values("Called pitches", ascending=False)


style_page()
data = load(os.path.getmtime(DATA))
pick = st.radio("Data", ["Spring 2026 Games", "Fall 2026 Intersquads", "Both"], horizontal=True)
df = data if pick == "Both" else data[data["Session"] == pick]
st.markdown("<p class='note'>Strike zone: the Fordham app's zone, 19.9 inches wide (0.83 ft either side of the middle of "
            "the plate) and 1.5-3.5 ft high. A missed call by 1 inch or more is a clear miss worth challenging.</p>",
            unsafe_allow_html=True)
tab_game, tab_players, tab_team = st.tabs(["Game Review", "Players", "Team Trends"])

with tab_game:
    games = df.drop_duplicates("Game").sort_values("Date")["Game"].tolist()
    c1, c2 = st.columns([2, 1])
    game = c1.selectbox("Game", games, index=len(games) - 1)
    g = df[df["Game"] == game]
    side = c2.radio("Pitches", ["All", "Fordham hitting", "Fordham pitching"], horizontal=True,
                    disabled=g["Session"].iloc[0] != "Spring 2026 Games")
    if side == "Fordham hitting":
        g = g[g["BatterTeamName"] == "Fordham"]
    elif side == "Fordham pitching":
        g = g[g["PitcherTeamName"] == "Fordham"]
    scorecard(g)
    left, right = st.columns([1, 1.25])
    show(left, zone_chart(g, game), stretch=False)
    right.subheader("Should we have challenged?")
    right.dataframe(miss_table(g).drop(columns="Game"), hide_index=True, use_container_width=True, height=460)

with tab_players:
    c1, c2, c3 = st.columns([1, 1, 2])
    role = c1.radio("Role", ["Hitter", "Pitcher"], horizontal=True)
    team_col = "BatterTeamName" if role == "Hitter" else "PitcherTeamName"
    teams = sorted(df[team_col].unique(), key=lambda t: (t != "Fordham", t))
    team = c2.selectbox("Team", ["All teams"] + teams, index=1 if "Fordham" in teams else 0)
    pool = df if team == "All teams" else df[df[team_col] == team]
    board = leaderboard(pool, role)
    names = board[role].tolist()
    player = c3.selectbox(role, names, format_func=lambda n: f"{n} ({int(board.loc[board[role] == n, 'Called pitches'].iloc[0])} called pitches)")
    p = pool[pool["Batter" if role == "Hitter" else "Pitcher"] == player]
    against = calls_against(p, role)
    scorecard(p, against)
    left, right = st.columns([1, 1.25])
    show(left, zone_chart(p, player), stretch=False)
    right.subheader("Should I have challenged?")
    right.dataframe(miss_table(against), hide_index=True, use_container_width=True, height=300)
    right.markdown("<p class='note'>Only the missed calls that went against this player. Clear misses are the ones "
                   "worth an ABS challenge.</p>", unsafe_allow_html=True)
    by_count = p.groupby("Count").agg(pitches=("Correct", "size"), missed=("Correct", lambda s: int((~s).sum())))
    by_count = by_count.reindex(COUNTS).fillna(0).reset_index()
    show(right, alt.Chart(by_count).mark_bar(color=GOLD).encode(
        x=alt.X("Count:N", sort=COUNTS), y=alt.Y("missed:Q", title="Missed calls"),
        tooltip=["Count", "pitches", "missed"]).properties(height=150, title="Missed calls by count"))
    st.subheader(f"All {role.lower()}s" + ("" if team == "All teams" else f" - {team}"))
    st.dataframe(board, hide_index=True, use_container_width=True, height=320)

with tab_team:
    scorecard(df)
    left, right = st.columns(2)
    # where misses happen: miss rate in 3-inch squares around the zone
    b = df.assign(bx=(df["PlateLocSide"] // 0.25) * 0.25, by=(df["PlateLocHeight"] // 0.25) * 0.25)
    b = b[b["bx"].between(-1.75, 1.5) & b["by"].between(0.75, 4.0)]
    heat = b.groupby(["bx", "by"]).agg(pitches=("Correct", "size"), miss_rate=("Correct", lambda s: 1 - s.mean()))
    heat = heat[heat["pitches"] >= 5].reset_index().assign(bx2=lambda t: t["bx"] + 0.25, by2=lambda t: t["by"] + 0.25)
    heat_chart = alt.Chart(heat).mark_rect().encode(
        x=alt.X("bx:Q", title="Side (ft, catcher's view)", scale=alt.Scale(domain=[-1.75, 1.75])), x2="bx2",
        y=alt.Y("by:Q", title="Height (ft)", scale=alt.Scale(domain=[0.75, 4.25])), y2="by2",
        color=alt.Color("miss_rate:Q", title="Miss rate", scale=alt.Scale(range=["#2A1A17", MAROON, GOLD]),
                        legend=alt.Legend(format="%")),
        tooltip=[alt.Tooltip("miss_rate:Q", title="Miss rate", format=".0%"), "pitches"])
    box = alt.Chart(pd.DataFrame([ZONE])).mark_rect(fill=None, stroke=TEXT, strokeWidth=2).encode(
        x="left:Q", x2="right:Q", y="bottom:Q", y2="top:Q")
    show(left, (heat_chart + box).properties(width=440, height=440, title="Where umpires miss"), stretch=False)

    by_count = df.groupby("Count").agg(pitches=("Correct", "size"), miss_rate=("Correct", lambda s: 1 - s.mean()))
    by_count = by_count.reindex(COUNTS).dropna().reset_index()
    show(right, alt.Chart(by_count).mark_bar(color=MAROON, stroke=GOLD, strokeWidth=1).encode(
        x=alt.X("Count:N", sort=COUNTS), y=alt.Y("miss_rate:Q", title="Miss rate", axis=alt.Axis(format="%")),
        tooltip=["Count", alt.Tooltip("miss_rate:Q", title="Miss rate", format=".1%"), "pitches"],
    ).properties(height=440, title="Miss rate by count"))

    by_game = df.groupby(["Game", "Date"]).agg(accuracy=("Correct", "mean"), pitches=("Correct", "size")).reset_index()
    show(st, alt.Chart(by_game).mark_line(color=GOLD, point=alt.OverlayMarkDef(color=GOLD)).encode(
        x=alt.X("Game:N", sort=alt.SortField("Date"), title=None),
        y=alt.Y("accuracy:Q", title="Accuracy", scale=alt.Scale(domain=[0.6, 1]), axis=alt.Axis(format="%")),
        tooltip=["Game", alt.Tooltip("accuracy:Q", format=".1%"), "pitches"],
    ).properties(height=300, title="Umpire accuracy by game"))
