"""Deep-dive models for the Check the Call presentation.

  1. Check the Fordham app's strike zone against the 105 challenge rulings
  2. The umpire's zone: P(called strike | location) on a tensor spline, and each umpire edge (logistic
     50% boundary) compared with the app's zone, with a game-level cluster bootstrap
  3. The count effect, holding location fixed (logistic regression, game-clustered SEs)
  4. Challenge outcomes: Wilson CIs, Fisher exact tests, logistic regression, challenge rates
  5. Power analysis for the two-strike result (exact power of the Fisher exact test)

Run:  python deep_dive.py      -> results.pkl + stats.json (figures.py draws the charts)
"""
import json
import pickle
import warnings

import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf
from scipy import stats
from statsmodels.stats.proportion import proportion_confint

from load import ZONE, called_pitches, challenges, features

warnings.filterwarnings("ignore")
rng = np.random.default_rng(2026)
S, R = {}, {}          # S: numbers for the slides, R: arrays for the figures
BOOT = 1000


def wilson(k, n):
    lo, hi = proportion_confint(k, n, method="wilson")
    return [k / n, lo, hi]


def boundary(xv, yv):
    """50% point of a logistic fit of a 0/1 call on one coordinate."""
    m = sm.Logit(np.asarray(yv, float), sm.add_constant(np.asarray(xv, float))).fit(disp=0, method="bfgs", maxiter=5000)
    return -m.params[0] / m.params[1]


def fisher(a_k, a_n, b_k, b_n):
    return float(stats.fisher_exact([[a_k, a_n - a_k], [b_k, b_n - b_k]])[1])


# ================================================================ 1. does the app's zone match the challenge rulings?
ch, raw = challenges()
edge, match = ch.Edge.abs().values, (ch.InZone == ch.RulingStrike).values
CLOSE_IN = 1.25


def matched(mask):
    return dict(n=int(mask.sum()), matched=int(match[mask].sum()))


S["zone"] = dict(width_in=2 * ZONE["half_w"] * 12, bottom_ft=ZONE["bot"], top_ft=ZONE["top"])
S["zone_check"] = dict(
    all=matched(edge >= 0), not_close=matched(edge >= CLOSE_IN), close=matched(edge < CLOSE_IN), close_cutoff_in=CLOSE_IN,
    by_distance={str(c): matched(edge >= c) for c in (1.0, 1.25, 1.5, 2.0)},
    farthest_mismatch_in=float(edge[~match].max()),
    mismatches={f"{d}, ruled {'strike' if r else 'ball'}": int(len(g))
                for (d, r), g in ch[~match].groupby(["Direction", "RulingStrike"])})
# the four zones in our code: the app's main zone, its two special cases, and the dashboard's old zone
OTHER_ZONES = {"App main zone (used here)": ZONE,
               "App Challenges tab (19 in)": dict(half_w=9.5 / 12, bot=1.5, top=3.5),
               "Old dashboard zone (19 in, 0.15 ft margin top and bottom)": dict(half_w=9.5 / 12, bot=1.35, top=3.65),
               "App Umpire Scorecard (0.15 ft margin all around)": dict(half_w=0.98, bot=1.35, top=3.65)}
S["zone_compare"] = {}
for name, z in OTHER_ZONES.items():
    inz = (ch.PlateLocSide.abs() <= z["half_w"]) & ch.PlateLocHeight.between(z["bot"], z["top"])
    S["zone_compare"][name] = dict(matched=int((inz == ch.RulingStrike).sum()), n=len(ch))
R["rulings"] = ch[["PlateLocSide", "PlateLocHeight", "RulingStrike"]].assign(Match=match)
R["zone"] = ZONE

# ================================================================ called pitches
d = called_pitches()
d["y"], d["m"] = d.Strike.astype(int), d.Missed.astype(int)      # ints: a bool outcome flips the GLM
spring, fall = d[d.Session == "Spring games"], d[d.Session == "Fall intersquads"]
gap = smf.glm("m ~ Fall", data=d.assign(Fall=(d.Session == "Fall intersquads").astype(int)),
              family=sm.families.Binomial()).fit(cov_type="cluster", cov_kwds={"groups": pd.factorize(d.Game)[0]})
S["data"] = dict(n=len(d), games=int(d.Game.nunique()), spring=len(spring), fall=len(fall),
                 acc=1 - d.Missed.mean(), acc_spring=1 - spring.Missed.mean(), acc_fall=1 - fall.Missed.mean(),
                 p_spring_vs_fall=float(gap.pvalues["Fall"]))
half_w, bot, top = ZONE["half_w"] * 12, ZONE["bot"], ZONE["top"]      # inches, ft, ft

# ================================================================ 2. the umpire's zone
zone_fit = smf.glm("y ~ te(cr(XB, df=7), cr(PlateLocHeight, df=7))", data=d, family=sm.families.Binomial()).fit()
gx, gz = np.linspace(-1.6, 1.6, 161), np.linspace(0.8, 4.2, 171)
GX, GZ = np.meshgrid(gx, gz)
R["umpzone"] = dict(gx=gx, gz=gz, p=zone_fit.predict(pd.DataFrame({"XB": GX.ravel(), "PlateLocHeight": GZ.ravel()}))
                    .values.reshape(GZ.shape))

mid = (bot + top) / 2
xin = d.PlateLocSide.abs() * 12
band_v = d.PlateLocHeight.between(bot + 0.25, top - 0.25)        # well away from the corners
band_h = xin <= half_w - 3
EDGES = {
    "Inside": (band_v & (d.XB > 0), xin, 1),
    "Outside": (band_v & (d.XB < 0), xin, 1),
    "Top": (band_h & (d.PlateLocHeight > mid), d.PlateLocHeight * 12, 1),
    "Bottom": (band_h & (d.PlateLocHeight < mid), d.PlateLocHeight * 12, -1),
}
rule_edge = {"Inside": half_w, "Outside": half_w, "Top": top * 12, "Bottom": bot * 12}
games = d.Game.unique()
gidx = {g: np.where(d.Game.values == g)[0] for g in games}
edge_est = {k: boundary(v[m], d.y[m]) for k, (m, v, _) in EDGES.items()}
edge_boot = {k: [] for k in EDGES}
for _ in range(BOOT):
    rows = np.concatenate([gidx[g] for g in rng.choice(games, len(games))])
    sub = d.iloc[rows]
    for k, (m, v, _) in EDGES.items():
        mm = m.values[rows]
        try:
            edge_boot[k].append(boundary(v.values[rows][mm], sub.y.values[mm]))
        except Exception:
            pass
S["ump_edges"] = {}
for k, (_, _, sgn) in EDGES.items():
    extra = sgn * (edge_est[k] - rule_edge[k])                   # + = the umpire's zone is bigger here
    b = sgn * (np.array(edge_boot[k]) - rule_edge[k])
    S["ump_edges"][k] = dict(ump=edge_est[k], rule=rule_edge[k], extra_in=extra,
                             ci=[float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))],
                             n=int(EDGES[k][0].sum()))
c4 = d[d.Edge.abs() <= 4]
S["close_calls"] = dict(n=len(c4), by_edge={e: dict(n=int(len(g)), miss=wilson(int(g.m.sum()), len(g)),
                                                     strike_on_ball=int((g.Missed & g.Strike).sum()),
                                                     ball_on_strike=int((g.Missed & ~g.Strike).sum()))
                                             for e, g in c4.groupby("Edge4")})
S["close_calls"]["side"] = wilson(int(c4[c4.Direction == "Side to side"].m.sum()), int((c4.Direction == "Side to side").sum()))
S["close_calls"]["updown"] = wilson(int(c4[c4.Direction == "Up and down"].m.sum()), int((c4.Direction == "Up and down").sum()))
S["close_calls"]["p_side_vs_updown"] = float(stats.chi2_contingency(pd.crosstab(c4.Direction, c4.Missed))[1])

# ================================================================ 3. the count moves the zone
near = d[d.Edge.abs() <= 6].copy()
m_cnt = smf.glm("y ~ cr(Edge, df=5) * C(Edge4) + C(Count, Treatment('0-0'))", data=near,
                family=sm.families.Binomial()).fit(cov_type="cluster", cov_kwds={"groups": pd.factorize(near.Game)[0]})
ci = m_cnt.conf_int()
S["count_or"] = {}
for c in ["0-2", "1-2", "2-2", "0-1", "1-1", "3-2", "2-1", "1-0", "3-1", "2-0", "3-0"]:
    k = f"C(Count, Treatment('0-0'))[T.{c}]"
    S["count_or"][c] = dict(or_=float(np.exp(m_cnt.params[k])), lo=float(np.exp(ci.loc[k, 0])),
                            hi=float(np.exp(ci.loc[k, 1])), p=float(m_cnt.pvalues[k]), n=int((near.Count == c).sum()))
S["count_or_n"] = dict(n=len(near), games=int(near.Game.nunique()))
cs = d[d.Strike]
S["strike_call_wrong"] = {("2 strikes" if k else "0-1 strikes"): wilson(int((~g.InZone).sum()), len(g))
                          for k, g in cs.groupby(cs.Strikes == 2)}

# ================================================================ 4. challenges
hit = ch[ch.Role == "Hitter"]
groups = {
    "All challenges": ch, "Hitters": hit, "Catchers": ch[ch.Role == "Catcher"],
    "Hitters, 0 or 1 strike": hit[~hit.TwoStrikes], "Hitters, 2 strikes": hit[hit.TwoStrikes],
    "Hitters, up and down": hit[hit.Direction == "Up and down"], "Hitters, side to side": hit[hit.Direction == "Side to side"],
}
S["challenge_groups"] = {k: dict(n=len(g), won=int(g.Won.sum()), rate=wilson(int(g.Won.sum()), len(g)))
                         for k, g in groups.items()}
S["sessions"], S["sessions_with_challenges"] = int(raw.Date.nunique()), int(ch.Date.nunique())
G = S["challenge_groups"]


def fg(a, b):
    return fisher(G[a]["won"], G[a]["n"], G[b]["won"], G[b]["n"])


S["fisher"] = dict(two_strike=fg("Hitters, 0 or 1 strike", "Hitters, 2 strikes"),
                   direction=fg("Hitters, up and down", "Hitters, side to side"),
                   role=fg("Hitters", "Catchers"))
two = hit[hit.TwoStrikes]
S["two_strike_detail"] = dict(n=len(two), side=int((two.Direction == "Side to side").sum()),
                              lost_were_strikes=int(two.RulingStrike.sum()), counts=two.Count.value_counts().to_dict(),
                              zero_two=dict(n=int((hit.Count == "0-2").sum()), won=int(hit[hit.Count == "0-2"].Won.sum())),
                              side_share_01=float((hit[~hit.TwoStrikes].Direction == "Side to side").mean()))
hm = hit.assign(W=hit.Won.astype(int), Two=hit.TwoStrikes.astype(int), Side=(hit.Direction == "Side to side").astype(int))
m6a = smf.logit("W ~ Two", data=hm).fit(disp=0)
m6b = smf.logit("W ~ Two + Side", data=hm).fit(disp=0)
S["two_strike_logit"] = dict(or_raw=float(np.exp(m6a.params["Two"])), p_raw=float(m6a.pvalues["Two"]),
                             ci_raw=np.exp(m6a.conf_int().loc["Two"]).tolist(),
                             or_adj=float(np.exp(m6b.params["Two"])), p_adj=float(m6b.pvalues["Two"]),
                             ci_adj=np.exp(m6b.conf_int().loc["Two"]).tolist())
R["hit_margin"] = hit[["Margin", "Won", "TwoStrikes", "Direction", "Count"]].copy()
S["margin"] = {("2 strikes" if k else "0-1 strikes"): float(g.Margin.median()) for k, g in hit.groupby("TwoStrikes")}
S["margin_side_lost_median"] = float(hit[(hit.Direction == "Side to side") & ~hit.Won].Margin.median())

# how often hitters challenged a called strike, and how often that strike was actually right
raw = raw.copy()
raw["Orig"] = raw.PitchCall.map({"StrikeCalled": "Strike", "BallCalled": "Ball"})
won_idx = ch[ch.Won].set_index(["Date", "PitchNo"]).index
flip = raw.set_index(["Date", "PitchNo"]).index.isin(won_idx)
raw.loc[flip, "Orig"] = raw.loc[flip, "Orig"].map({"Strike": "Ball", "Ball": "Strike"})
called_k = raw[raw.Orig.eq("Strike") & raw.PlateLocSide.notna()]
called_k = features(called_k.assign(PitchCall="StrikeCalled"))
called_k["Challenged"] = called_k.set_index(["Date", "PitchNo"]).index.isin(hit.set_index(["Date", "PitchNo"]).index)
rates = {}
for two_k, g in called_k.groupby(called_k.Strikes == 2):
    right = g[g.InZone]
    rates["2 strikes" if two_k else "0-1 strikes"] = dict(
        called=len(g), challenged=int(g.Challenged.sum()), rate=wilson(int(g.Challenged.sum()), len(g)),
        right_calls=len(right), right_challenged=int(right.Challenged.sum()),
        right_rate=wilson(int(right.Challenged.sum()), len(right)))
a, b = rates["0-1 strikes"], rates["2 strikes"]
rates["p_rate"] = fisher(a["challenged"], a["called"], b["challenged"], b["called"])
rates["p_right"] = fisher(a["right_challenged"], a["right_calls"], b["right_challenged"], b["right_calls"])
S["challenge_rates"] = rates

# ================================================================ 5. power analysis
p1, p2 = G["Hitters, 0 or 1 strike"]["rate"][0], G["Hitters, 2 strikes"]["rate"][0]
share2 = len(two) / len(hit)
per_session = len(hit) / S["sessions"]


def exact_power(n_total):
    """Chance a Fisher exact test finds p < 0.05, adding up every possible result (no simulation noise)."""
    n2 = max(int(round(n_total * share2)), 1)
    n1 = n_total - n2
    pa, pb = stats.binom.pmf(np.arange(n1 + 1), n1, p1), stats.binom.pmf(np.arange(n2 + 1), n2, p2)
    power = 0.0
    for x in np.where(pa > 1e-7)[0]:
        for y in np.where(pb > 1e-7)[0]:
            if fisher(x, n1, y, n2) < 0.05:
                power += pa[x] * pb[y]
    return float(power)


ns = np.array([40, 60, 83, 100, 125, 150, 175, 200, 225, 250, 300, 350, 400])
pw = np.array([exact_power(n) for n in ns])
need = int(np.ceil(np.interp(0.8, pw, ns)))
R["power"] = dict(n=ns, power=pw)
S["power"] = dict(p_01=p1, p_2=p2, share_two=share2, now_n=len(hit), now_power=float(np.interp(len(hit), ns, pw)),
                  n_for_80=need, sessions_for_80=need / per_session, extra_sessions=need / per_session - S["sessions"],
                  per_session=per_session, umpire_close_calls=len(c4))

with open("results.pkl", "wb") as f:
    pickle.dump(dict(S=S, R=R), f)


def clean(o):
    if isinstance(o, dict):
        return {str(k): clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple, np.ndarray)):
        return [clean(v) for v in o]
    if isinstance(o, (np.floating, float)):
        return round(float(o), 4)
    if isinstance(o, np.integer):
        return int(o)
    return o


with open("stats.json", "w") as f:
    json.dump(clean(S), f, indent=1)
print(json.dumps(clean(S), indent=1))
