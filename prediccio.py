"""Model de probabilitat d'encert d'un tir.

P(encert | jugadora, zona, rival, moment) amb una regressió logística amb
penalització per grups (equivalent a un model jeràrquic amb priors normals):

  logit p = base[competició, zona]
          + moment[m] + moment_triple[m]·(és triple)
          + jugadora[j] + jugadora_grup[j, grup de zona]
          + rival[r] + rival_grup[r, grup de zona]

Els efectes de jugadora i rival s'encongeixen cap a 0 (= mitjana de lliga) en
proporció inversa als tirs que tenen. Moments: Q1, Q2, Q3, Q4, Pròrroga i Clutch
(últims 5 minuts del Q4 o pròrroga amb marge <= 5 abans del tir, com a analitza.py).

El gràfic de tirs només diu el quart; el clutch es treu del play-by-play. Quan dins
d'un quart una jugadora té tirs clutch i no clutch amb el mateix resultat, el tir
del gràfic es reparteix amb pesos entre els dos moments.

Ús:
  python prediccio.py                 # valida (J1-7 -> J8+), ajusta amb tot i desa el model
  python prediccio.py --no-validacio  # només ajusta i desa
"""
import argparse, json, math, re
from collections import defaultdict, Counter
from pathlib import Path

import numpy as np
from scipy import sparse
from scipy.optimize import minimize

import analitza as A

COMPS = ["lf", "challenge", "lf2a", "lf2b"]
ZONES = ["R", "Z", "M_F", "M_AE", "M_AD", "M_BE", "M_BD", "T_F", "T_AE", "T_AD", "T_CE", "T_CD"]
ZONA_NOM = {"R": "Sota cistella", "Z": "Pintura", "M_F": "Mitja frontal", "M_AE": "Mitja 45° esq.",
            "M_AD": "Mitja 45° dta.", "M_BE": "Mitja lateral esq.", "M_BD": "Mitja lateral dta.",
            "T_F": "Triple frontal", "T_AE": "Triple 45° esq.", "T_AD": "Triple 45° dta.",
            "T_CE": "Triple cantonada esq.", "T_CD": "Triple cantonada dta."}
GRUPS = ["R", "Z", "M", "T"]
def grup(z): return z if z in ("R", "Z") else z[0]
MOMENTS = ["Q1", "Q2", "Q3", "Q4", "Prorroga", "Clutch"]

def ndors(d): return str(int(d)) if str(d).isdigit() else str(d)

# ---------------------------------------------------------------- dades
def clutch_counts(g):
    """(equip, dorsal, quart, encert) -> [tirs clutch, tirs totals] segons el play-by-play."""
    teams = g["teams"]; sc = {t: 0 for t in teams}
    name2d = {(g["teams"][p["team"]], p["name"]): ndors(p["dorsal"]) for p in g["players"]}
    out = defaultdict(lambda: [0, 0])
    for e in A.parse_pbp(g):
        if e["team"] not in sc: continue
        act = e["act"]
        if act.startswith("TIRO DE 2") or act.startswith("TIRO DE 3"):
            d = name2d.get((e["team"], e["pl"]))
            if d is not None:
                cl = A.clutch_qual(e["q"], e["rem"]) and abs(sc[teams[0]] - sc[teams[1]]) <= 5
                k = (teams.index(e["team"]), d, e["q"], "ANOTADO" in act)
                out[k][0] += cl; out[k][1] += 1
        sc[e["team"]] += A.pts_of(act)
    return out

CTX = ["seg", "trans", "t8", "t15", "t21", "rob", "prev_ok", "prev_ko"]

def pbp_context(g, PST=None, comp=None):
    """Context de cada tir de camp segons el play-by-play, fet mitjana per (equip, dorsal, quart, encert),
    perquè el gràfic de tirs no diu l'ordre dins del quart:
      seg      <=3 s després d'un rebot ofensiu propi (segona oportunitat)
      trans    <=7 s des de l'inici de la possessió (rebot defensiu, robatori, cistella o pèrdua rival)
      t8/t15/t21  8-14, 15-20 i 21+ s de possessió
      rob      <=7 s després d'un robatori propi (contraatac net)
      prev_ok / prev_ko  l'anterior tir de camp de la jugadora en el partit va entrar / no va entrar
    Si es passa PST, hi acumula tirs anotats i assistits de cada jugadora (per a la variable de perfil)."""
    teams = g["teams"]
    name2d = {(g["teams"][p["team"]], p["name"]): ndors(p["dorsal"]) for p in g["players"]}
    acc = defaultdict(lambda: defaultdict(float)); miss = None; orb = None
    start = {t: (1, 600, None) for t in teams}   # equip -> (quart, rem, tipus) d'inici de possessió
    prev = {}; lastq = None; pend = None        # pend: tir anotat pendent d'assistència
    ev = A.parse_pbp(g)
    for e in ev:
        if e["team"] not in teams: continue
        if e["q"] != lastq:
            lastq = e["q"]; ql = A.qlen(e["q"])
            start = {t: (e["q"], ql, None) for t in teams}; orb = None; miss = None
        act = e["act"]; t = e["team"]; opp = teams[1] if t == teams[0] else teams[0]
        if act.startswith("ASISTENCIA") and pend and pend[0] == t and pend[1] == (e["q"], e["rem"]) and PST is not None:
            PST[(comp, t, pend[2], g["jornada"])]["ast"] += 1
        if act.startswith("TIRO DE 2") or act.startswith("TIRO DE 3"):
            made = "ANOTADO" in act
            d = name2d.get((t, e["pl"]))
            if d is not None:
                k = (teams.index(t), d, e["q"], made); a = acc[k]
                sq, srem, styp = start[t]; el = srem - e["rem"] if sq == e["q"] else 99
                a["n"] += 1
                a["seg"] += bool(orb and orb[0] == t and orb[1] == e["q"] and orb[2] - e["rem"] <= 3)
                if styp is not None and el <= 7: a["trans"] += 1
                elif el <= 14: a["t8"] += 1
                elif el <= 20: a["t15"] += 1
                else: a["t21"] += 1
                a["rob"] += styp == "rob" and el <= 7
                pv = prev.get((t, e["pl"]))
                if pv is not None: a["prev_ok" if pv else "prev_ko"] += 1
                prev[(t, e["pl"])] = made
            if made:
                start[opp] = (e["q"], e["rem"], "cist")
                if PST is not None and e["pl"]:
                    PST[(comp, t, e["pl"], g["jornada"])]["fgm"] += 1; pend = (t, (e["q"], e["rem"]), e["pl"])
            orb = None
        elif act.startswith("TIRO DE 1 ANOTADO"):
            start[opp] = (e["q"], e["rem"], "cist")
        if act.startswith("PÉRDIDA"): start[opp] = (e["q"], e["rem"], "perd")
        if act.startswith("ROBO"): start[t] = (e["q"], e["rem"], "rob")
        if "FALLADO" in act: miss = t
        elif "ANOTADO" in act: miss = None
        if act.startswith("REBOTE"):
            if miss == t: orb = (t, e["q"], e["rem"]); start[t] = (e["q"], e["rem"], "ro")
            else:
                orb = None
                if miss is not None: start[t] = (e["q"], e["rem"], "rd")
            miss = None
    return {k: {c: a[c] / a["n"] for c in CTX} for k, a in acc.items() if a["n"]}

def shots_of(g, comp, PST=None):
    """Tirs del gràfic amb zona (mateix criteri que analitza.shot_zones), rival i moment amb pes."""
    cc = clutch_counts(g); ctx = pbp_context(g, PST, comp)
    by = defaultdict(list)
    for s in g["shots"]: by[(s["team"], ndors(s["dorsal"]))].append(s)
    rows = []
    for p in g["players"]:
        k = (p["team"], ndors(p["dorsal"])); arr = by.get(k, [])
        if not arr: continue
        sh = []
        for s in arr:
            x, y = A.to_m(s["left"], s["top"])
            d = math.hypot(x - 1.575, y - 7.5)
            metric = max(d / 6.75, (abs(y - 7.5) / 6.6) if x <= 3.2 else 0)
            sh.append(dict(x=x, y=y, made=bool(s["made"]), q=s["q"], m=metric))
        sh.sort(key=lambda s: -s["m"])
        for i, s in enumerate(sh): s["three"] = i < p.get("T3I", 0)
        for s in sh:
            base = dict(comp=comp, game=g["id"], jornada=g["jornada"], equip=g["teams"][p["team"]],
                        jugadora=p["name"], rival=g["teams"][1 - p["team"]],
                        zona=A.zone_of(s["x"], s["y"], s["three"]), y=int(s["made"]),
                        dist=math.hypot(s["x"] - 1.575, s["y"] - 7.5), local=int(p["team"] == 0),
                        x=round(s["x"], 2), yy=round(s["y"], 2), sid=(g["id"], p["team"], k[1], len(rows)),
                        ctx=ctx.get((p["team"], k[1], s["q"], s["made"]), {c: 0.0 for c in CTX}))
            q = s["q"]
            mq = "Q%d" % q if q <= 4 else "Prorroga"
            ncl, ntot = cc.get((p["team"], k[1], q, s["made"]), (0, 0))
            wcl = ncl / ntot if ntot else 0.0
            if wcl > 0: rows.append(dict(base, moment="Clutch", w=wcl))
            if wcl < 1: rows.append(dict(base, moment=mq, w=1 - wcl))
    return rows

def escuts(data_dir, season):
    """comp -> equip -> URL de l'escut a imagenes.feb.es. Surt del camp `logos` de cada partit i,
    per als partits baixats abans que existís, de les pàgines desades a proves/diag."""
    diag = {}
    for f in Path("proves/diag").glob("*.html"):
        h = f.read_text(encoding="utf-8", errors="ignore")
        ids = [re.search(r'%s" src="[^"]*?i=(\d+)' % k, h) for k in ("equipoLocalLogo", "equipoVisitanteLogo")]
        diag[f.stem] = [f"https://imagenes.feb.es/Imagen.aspx?i={m.group(1)}&ti=1" if m else None for m in ids]
    out = defaultdict(dict)
    for c in COMPS:
        for g in A.load(data_dir, season, c):
            logos = g.get("logos") or diag.get(str(g["id"])) or [None, None]
            for t, u in zip(g["teams"], logos):
                if u: out[c][t] = u.replace("&amp;", "&")
    return out

# perfil de cada jugadora per jornada: (comp, equip, nom, jornada) -> tirs lliures, anotats i assistits
PSTATS = defaultdict(lambda: defaultdict(float))

def load_all(data_dir, season):
    rows = []; PSTATS.clear()
    for c in COMPS:
        for g in A.load(data_dir, season, c):
            if not (g.get("shots") and g.get("pbp")): continue
            for p in g["players"]:
                st = PSTATS[(c, g["teams"][p["team"]], p["name"], g["jornada"])]
                st["tla"] += p.get("TLA", 0); st["tli"] += p.get("TLI", 0)
            rows += shots_of(g, c, PSTATS)
    return rows

def perfil(cut=99):
    """Trets de cada jugadora amb les jornadas <= cut, encongits cap a la mitjana:
    tl = logit del % de tirs lliures; ast = logit de la part de cistelles que són assistides."""
    tot = defaultdict(lambda: defaultdict(float))
    for (c, e, n, j), st in PSTATS.items():
        if j <= cut:
            for k, v in st.items(): tot[(c, e, n)][k] += v
    lg = lambda p: math.log(p / (1 - p))
    tla = sum(t["tla"] for t in tot.values()); tli = sum(t["tli"] for t in tot.values())
    ast = sum(t["ast"] for t in tot.values()); fgm = sum(t["fgm"] for t in tot.values())
    m_tl = tla / tli if tli else .72; m_as = ast / fgm if fgm else .5
    out = {}
    for k, t in tot.items():
        out[k] = dict(tl=lg((t["tla"] + 20 * m_tl) / (t["tli"] + 20)) - lg(m_tl),
                      ast=lg((t["ast"] + 15 * m_as) / (t["fgm"] + 15)) - lg(m_as))
    return out

# ---------------------------------------------------------------- model
EXT = ("dist", "seg", "poss", "rob")   # variables de context que han demostrat ajudar (el % de TL no: es va provar i no millorava)
POSS = ("trans", "t15", "t21")               # trams de possessió (8-14 s és la referència)

class Model:
    def __init__(self, lam, ext=EXT):
        self.lam = dict(dict(x=1.0), **lam)  # grup -> penalització (1/variància a priori, escala logit)
        self.ext = set(ext)

    def _index(self, rows):
        cols = {}; groups = []
        def add(key, grp):
            if key not in cols: cols[key] = len(cols); groups.append(grp)
        for r in rows:
            for key, grp, *_ in self._feats(r): add(key, grp)
        self.cols, self.groups = cols, groups

    def _feats(self, r):
        j = (r["comp"], r["equip"], r["jugadora"]); riv = (r["comp"], r["rival"]); gz = grup(r["zona"])
        f = [(("base", r["comp"], r["zona"]), "base"),
             (("mom", r["moment"]), "mom"),
             (("jug", j), "jug"), (("jugz", j, gz), "jugz"), (("jzz", j, r["zona"]), "jzz"),
             (("riv", riv), "riv"), (("rivz", riv, gz), "rivz")]
        if gz == "T": f.append((("momT", r["moment"]), "mom"))
        E = self.ext; c = r.get("ctx", {})
        # un sol efecte de distància per tipus de zona (per zona era sorollós: p. ex. cantonades al revés)
        if "dist" in E: f.append((("dist", gz), "x", r["dist"] - self.zm.get(r["zona"], r["dist"])))
        if "seg" in E: f.append((("seg", gz), "x", c.get("seg", 0.0)))
        if "tl" in E: f.append((("tl", gz), "x", self.pf.get(j, {}).get("tl", 0.0)))
        if "poss" in E:
            for k in POSS: f.append(((k, gz), "x", c.get(k, 0.0)))
        if "rob" in E: f.append((("rob", gz), "x", c.get("rob", 0.0)))
        return f

    def _X(self, rows):
        I, J, V = [], [], []
        for i, r in enumerate(rows):
            for key, _, *v in self._feats(r):
                c = self.cols.get(key)
                if c is not None: I.append(i); J.append(c); V.append(v[0] if v else 1.0)
        return sparse.csr_matrix((V, (I, J)), shape=(len(rows), len(self.cols)))

    def fit(self, rows):
        # perfil de tirs lliures i distància mitjana de cada zona, només amb les jornades d'entrenament
        self.cut = max(r["jornada"] for r in rows); self.pf = perfil(self.cut)
        zd = defaultdict(list)
        for r in rows: zd[r["zona"]].append(r["dist"])
        self.zm = {z: float(np.mean(v)) for z, v in zd.items()}
        self._index(rows)
        X = self._X(rows); y = np.array([r["y"] for r in rows], float); w = np.array([r["w"] for r in rows])
        L = np.array([self.lam[g] for g in self.groups])
        def f(b):
            z = X @ b; p = 1 / (1 + np.exp(-z))
            ll = np.sum(w * (np.logaddexp(0, z) - y * z)) + 0.5 * np.sum(L * b * b)
            g = X.T @ (w * (p - y)) + L * b
            return ll, g
        res = minimize(f, np.zeros(X.shape[1]), jac=True, method="L-BFGS-B", options=dict(maxiter=2000))
        self.b = res.x; self._X_train, self._w, self._L = X, w, L
        return self

    def predict_logit(self, rows):
        return self._X(rows) @ self.b

    def predict(self, rows):
        return 1 / (1 + np.exp(-self.predict_logit(rows)))

    def covariance(self):
        """Aproximació de Laplace: inversa de l'hessiana a l'òptim."""
        X = self._X_train; p = 1 / (1 + np.exp(-(X @ self.b)))
        H = (X.T @ sparse.diags(self._w * p * (1 - p)) @ X).toarray() + np.diag(self._L)
        return np.linalg.inv(H)

# ---------------------------------------------------------------- mètriques
def metrics(y, p, w):
    p = np.clip(p, 1e-4, 1 - 1e-4)
    ll = -np.sum(w * (y * np.log(p) + (1 - y) * np.log(1 - p))) / w.sum()
    br = np.sum(w * (p - y) ** 2) / w.sum()
    return ll, br

def baseline_lliga(train, test):
    acc = defaultdict(lambda: [0.0, 0.0])
    for r in train: acc[(r["comp"], r["zona"])][0] += r["w"] * r["y"]; acc[(r["comp"], r["zona"])][1] += r["w"]
    return np.array([acc[(r["comp"], r["zona"])][0] / acc[(r["comp"], r["zona"])][1] for r in test])

def baseline_jugadora(train, test, nmin=10):
    lg = baseline_lliga(train, test)
    acc = defaultdict(lambda: [0.0, 0.0])
    for r in train:
        k = (r["comp"], r["equip"], r["jugadora"], r["zona"]); acc[k][0] += r["w"] * r["y"]; acc[k][1] += r["w"]
    out = []
    for r, b in zip(test, lg):
        a = acc.get((r["comp"], r["equip"], r["jugadora"], r["zona"]))
        out.append(a[0] / a[1] if a and a[1] >= nmin else b)
    return np.array(out)

def yw(rows): return np.array([r["y"] for r in rows], float), np.array([r["w"] for r in rows])

# ---------------------------------------------------------------- validació
NOM_EXT = dict(dist="distància exacta", seg="segona oportunitat", tl="% de tirs lliures",
               poss="temps de possessió", rob="contraatac després de robatori")
# penalitzacions per defecte: jugadora, jugadora×grup i jugadora×zona poc encongides (mateixa precisió,
# però els mapes de cada jugadora es diferencien més); rival i moment molt encongits
LAM0 = dict(base=0.01, jug=30, jugz=30, jzz=30, riv=300, rivz=300, mom=100, x=5)  # x: context de jugada, moderat (mateixa precisió que x=1)
GRID = dict(jzz=[30, 100],jug=[10, 30, 100], jugz=[10, 30, 100], riv=[30, 100, 300], rivz=[30, 100, 300], mom=[10, 100])

def tune(train, val):
    """Cerca per coordenades sobre la graella (validació temporal)."""
    lam = dict(LAM0)
    yv, wv = yw(val); best = metrics(yv, Model(lam).fit(train).predict(val), wv)[0]
    for _ in range(2):
        for g, vals in GRID.items():
            for v in vals:
                if v == lam[g]: continue
                l2 = dict(lam, **{g: v})
                s = metrics(yv, Model(l2).fit(train).predict(val), wv)[0]
                # només canvia si millora de veritat: en cas d'empat, es queda el model més detallat
                if s < best - 2e-4: best, lam = s, l2
    return lam, best

def validate(rows, cut=7, inner=5):
    train = [r for r in rows if r["jornada"] <= cut]; test = [r for r in rows if r["jornada"] > cut]
    lam, _ = tune([r for r in train if r["jornada"] <= inner], [r for r in train if inner < r["jornada"] <= cut])
    m = Model(lam).fit(train)
    y, w = yw(test)
    pm = m.predict(test); p0 = baseline_lliga(train, test); p1 = baseline_jugadora(train, test)
    rate = np.sum(w * y) / w.sum()
    res = dict(n_train=float(sum(r["w"] for r in train)), n_test=float(w.sum()), lam=lam,
               constant=metrics(y, np.full(len(y), rate), w),
               lliga_zona=metrics(y, p0, w), jugadora_crua=metrics(y, p1, w), model=metrics(y, pm, w))
    # calibratge per desils de probabilitat del model
    order = np.argsort(pm); cal = []
    for chunk in np.array_split(order, 10):
        cal.append((float(np.sum(w[chunk] * pm[chunk]) / w[chunk].sum()),
                    float(np.sum(w[chunk] * y[chunk]) / w[chunk].sum()), float(w[chunk].sum())))
    res["calibratge"] = cal
    # interval de la millora respecte del % de lliga per zona (bootstrap per partits)
    pc = lambda p: np.clip(p, 1e-4, 1 - 1e-4)
    loss = lambda p: -(y * np.log(pc(p)) + (1 - y) * np.log(1 - pc(p))) * w
    d = loss(p0) - loss(pm); games = np.array([r["game"] for r in test]); ug = np.unique(games)
    idx = {g: np.where(games == g)[0] for g in ug}; rng = np.random.default_rng(1); bs = []
    for _ in range(2000):
        ii = np.concatenate([idx[g] for g in rng.choice(ug, len(ug))]); bs.append(d[ii].sum() / w[ii].sum())
    res["bootstrap"] = dict(millora=float(d.sum() / w.sum()), ic95=[float(x) for x in np.percentile(bs, [2.5, 97.5])],
                            p_millora=float(np.mean(np.array(bs) > 0)))
    # què aporta cada factor (traient-lo del model)
    off = 1e6
    res["ablacions"] = {nom: float(loss(Model(dict(lam, **kw)).fit(train).predict(test)).sum() / w.sum())
                        for nom, kw in [("sense rival", dict(riv=off, rivz=off)), ("sense moment", dict(mom=off)),
                                        ("sense jugadora", dict(jug=off, jugz=off, jzz=off))]}
    for nom in EXT:
        res["ablacions"][f"sense {NOM_EXT[nom]}"] = float(loss(Model(lam, [e for e in EXT if e != nom]).fit(train).predict(test)).sum() / w.sum())
    res["model_original"] = float(loss(Model(lam, ()).fit(train).predict(test)).sum() / w.sum())
    # per competició
    res["per_comp"] = {}
    for c in COMPS:
        ix = np.array([r["comp"] == c for r in test])
        if ix.any():
            res["per_comp"][c] = dict(lliga_zona=metrics(y[ix], p0[ix], w[ix])[0],
                                      jugadora_crua=metrics(y[ix], p1[ix], w[ix])[0],
                                      model=metrics(y[ix], pm[ix], w[ix])[0], n=float(w[ix].sum()))
    # tirs de jugadores amb molt volum (on el model hauria de diferenciar més)
    vol = Counter((r["comp"], r["equip"], r["jugadora"]) for r in train)
    ix = np.array([vol[(r["comp"], r["equip"], r["jugadora"])] >= 60 for r in test])
    res["volum_alt"] = dict(n=float(w[ix].sum()), lliga_zona=metrics(y[ix], p0[ix], w[ix])[0],
                            jugadora_crua=metrics(y[ix], p1[ix], w[ix])[0], model=metrics(y[ix], pm[ix], w[ix])[0])
    return res

# ---------------------------------------------------------------- export
def export(m, rows, season, path):
    cov = m.covariance()
    inv = {v: k for k, v in m.cols.items()}
    coef = lambda key: float(m.b[m.cols[key]]) if key in m.cols else 0.0
    sd = np.sqrt(np.diag(cov))
    def block(keys):
        ix = [m.cols[k] for k in keys if k in m.cols]
        return dict(keys=[list(map(str, inv[i][1:])) for i in ix], cov=cov[np.ix_(ix, ix)].round(6).tolist())
    n_pz = defaultdict(float); n_p = defaultdict(float); n_rz = defaultdict(float); n_mom = defaultdict(float)
    for r in rows:
        n_pz[(r["comp"], r["equip"], r["jugadora"], r["zona"])] += r["w"]
        n_p[(r["comp"], r["equip"], r["jugadora"])] += r["w"]
        n_rz[(r["comp"], r["rival"], grup(r["zona"]))] += r["w"]
        n_mom[(r["comp"], r["moment"])] += r["w"]
    out = dict(season=season, lam=m.lam, zones=ZONA_NOM, moments=MOMENTS, comps={},
               dist_mitjana=m.zm, dist={gz: coef(("dist", gz)) for gz in GRUPS},
               context={k: {gz: dict(b=coef((k, gz)), sd=float(sd[m.cols[(k, gz)]]) if (k, gz) in m.cols else 0.0)
                            for gz in GRUPS} for k in ("seg", "tl", "rob") + POSS})
    out["moment"] = {mo: dict(b=coef(("mom", mo)), bT=coef(("momT", mo)),
                              sd=float(sd[m.cols[("mom", mo)]]) if ("mom", mo) in m.cols else None) for mo in MOMENTS}
    for c in COMPS:
        players = {}
        for (cc, eq, jn), n in n_p.items():
            if cc != c: continue
            j = (c, eq, jn)
            keys = [("jug", j)] + [("jugz", j, gz) for gz in GRUPS]
            players[f"{eq}|{jn}"] = dict(equip=eq, jugadora=jn, tirs=round(n),
                                        b=coef(("jug", j)), bz={gz: coef(("jugz", j, gz)) for gz in GRUPS},
                                        cov=block(keys)["cov"], keys=["*"] + GRUPS,
                                        tirs_zona={z: round(n_pz.get((c, eq, jn, z), 0)) for z in ZONES},
                                        tl=m.pf.get(j, {}).get("tl", 0.0),
                                        bzz={z: coef(("jzz", j, z)) for z in ZONES},
                                        sdzz={z: float(sd[m.cols[("jzz", j, z)]]) if ("jzz", j, z) in m.cols else float(m.lam["jzz"] ** -.5)
                                              for z in ZONES})
        rivals = {}
        for t in sorted({r["rival"] for r in rows if r["comp"] == c}):
            riv = (c, t); keys = [("riv", riv)] + [("rivz", riv, gz) for gz in GRUPS]
            rivals[t] = dict(b=coef(("riv", riv)), bz={gz: coef(("rivz", riv, gz)) for gz in GRUPS},
                             cov=block(keys)["cov"], tirs_contra={gz: round(n_rz.get((c, t, gz), 0)) for gz in GRUPS})
        base = {z: dict(b=coef(("base", c, z)), sd=float(sd[m.cols[("base", c, z)]]) if ("base", c, z) in m.cols else None)
                for z in ZONES}
        out["comps"][c] = dict(base=base, jugadores=players, rivals=rivals)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    return out

def zona_de_punt(x, y):
    """Punt de mitja pista en metres (x des de la línia de fons, y de banda a banda, 0-15) -> (zona, distància)."""
    d = math.hypot(x - 1.575, y - 7.5)
    three = d > 6.75 or (x <= 3.2 and abs(y - 7.5) > 6.6)
    return A.zone_of(x, y, three), d

def predict_from_json(M, comp, equip, jugadora, rival, moment, zona=None, x=None, y=None,
                      possessio="t8", segona=False, contraatac=False):
    """Predicció amb interval del 80% a partir del model desat (sense covariàncies entre blocs).
    Es dona la zona o bé el punt (x, y) en metres. possessio: trans (0-7 s), t8, t15 o t21.
    contraatac = tir en els primers 7 s després d'un robatori (implica possessio="trans")."""
    if x is not None: zona, dist = zona_de_punt(x, y)
    else: dist = M["dist_mitjana"][zona]
    C = M["comps"][comp]; gz = grup(zona); three = zona.startswith("T")
    P = C["jugadores"][f"{equip}|{jugadora}"]; R = C["rivals"][rival]; mo = M["moment"][moment]; X = M["context"]
    if contraatac: possessio = "trans"
    z = C["base"][zona]["b"] + mo["b"] + (mo["bT"] if three else 0) + P["b"] + P["bz"][gz] + P["bzz"][zona] + R["b"] + R["bz"][gz]
    z += M["dist"][gz] * (dist - M["dist_mitjana"][zona]) + X["tl"][gz]["b"] * P["tl"]
    var = 0.0
    for k, on in [("seg", segona), ("rob", contraatac)] + [(k, possessio == k) for k in POSS]:
        if on: z += X[k][gz]["b"]; var += X[k][gz]["sd"] ** 2
    gi = 1 + GRUPS.index(gz)
    def v(cov): return cov[0][0] + cov[gi][gi] + 2 * cov[0][gi]
    var += P["sdzz"][zona] ** 2 + (C["base"][zona]["sd"] or 0) ** 2 + (mo["sd"] or 0) ** 2 + v(P["cov"]) + v(R["cov"])
    s = math.sqrt(var); sig = lambda t: 1 / (1 + math.exp(-t))
    return dict(p=sig(z), baix=sig(z - 1.2816 * s), alt=sig(z + 1.2816 * s), zona=zona, dist=round(dist, 2),
                tirs_jugadora_zona=P["tirs_zona"][zona], tirs_jugadora=P["tirs"])

# ---------------------------------------------------------------- informe
def pct(x): return f"{100 * x:.1f}%"

def report(rows, val, M, m_full, path):
    L = []
    L.append("# Model de probabilitat d'encert · temporada %s\n" % M["season"])
    tot = sum(r["w"] for r in rows); cl = sum(r["w"] for r in rows if r["moment"] == "Clutch")
    L.append(f"Tirs de camp al model: **{round(tot)}** (de {len({r['game'] for r in rows})} partits). "
             f"Tirs clutch: **{round(cl)}**.\n")
    if val:
        L.append("## Validació temporal: entrenat amb J1–7, avaluat amb J8 i posteriors\n")
        L.append(f"Tirs d'entrenament: {round(val['n_train'])} · tirs d'avaluació: {round(val['n_test'])}\n")
        L.append("Log-loss: més baix és millor. Brier: error quadràtic mitjà de la probabilitat.\n")
        L.append("| Predictor | Log-loss | Brier | Millora log-loss vs % lliga per zona |")
        L.append("|---|---|---|---|")
        ref = val["lliga_zona"][0]
        for k, nom in [("constant", "% global de tirs (sense res)"), ("lliga_zona", "% de la lliga per zona"),
                       ("jugadora_crua", "% de la jugadora per zona (≥10 tirs; si no, lliga)"), ("model", "**Model**")]:
            ll, br = val[k]
            L.append(f"| {nom} | {ll:.4f} | {br:.4f} | {100 * (ref - ll) / ref:+.2f}% |")
        L.append("")
        b = val["bootstrap"]
        L.append(f"Millora del model sobre el % de lliga per zona: {b['millora']:.4f} de log-loss per tir "
                 f"(IC95% per bootstrap de partits: {b['ic95'][0]:.4f} a {b['ic95'][1]:.4f}; "
                 f"P(millora > 0) = {b['p_millora']:.3f}).\n")
        L.append("Què aporta cada factor (log-loss traient-lo; si puja, el factor ajuda):\n")
        L.append(f"- Model complet: {val['model'][0]:.4f}")
        L.append(f"- Model original (sense distància ni context de jugada): {val['model_original']:.4f}")
        for k, v_ in val["ablacions"].items(): L.append(f"- {k.capitalize()}: {v_:.4f}")
        L.append("")
        v = val["volum_alt"]
        L.append(f"Només jugadores amb ≥60 tirs a l'entrenament ({round(v['n'])} tirs d'avaluació): "
                 f"lliga {v['lliga_zona']:.4f} · jugadora crua {v['jugadora_crua']:.4f} · model {v['model']:.4f}\n")
        L.append("Per competició (log-loss):\n")
        L.append("| Competició | Tirs | Lliga per zona | Jugadora crua | Model |"); L.append("|---|---|---|---|---|")
        for c, d in val["per_comp"].items():
            L.append(f"| {c} | {round(d['n'])} | {d['lliga_zona']:.4f} | {d['jugadora_crua']:.4f} | {d['model']:.4f} |")
        L.append("\nCalibratge (desils de probabilitat predita):\n")
        L.append("| Predit | Real | Tirs |"); L.append("|---|---|---|")
        for p_, r_, n_ in val["calibratge"]: L.append(f"| {pct(p_)} | {pct(r_)} | {round(n_)} |")
        L.append(f"\nPenalitzacions triades (validació J1–5 → J6–7): `{val['lam']}`\n")
    # efectes del moment
    L.append("## Efecte del moment del partit (model amb totes les jornades)\n")
    L.append("Canvi en punts percentuals sobre un tir que de base entra el 50% (2) o el 33% (triple). Interval ±1,28 sd (80%).\n")
    L.append("| Moment | Tirs | Tir de 2 (base 50%) | Triple (base 33%) |"); L.append("|---|---|---|---|")
    sig = lambda t: 1 / (1 + math.exp(-t)); lg = lambda p: math.log(p / (1 - p))
    nm = Counter()
    for r in rows: nm[r["moment"]] += r["w"]
    for mo in MOMENTS:
        e = M["moment"][mo]; sd = e["sd"] or 0
        d2 = 100 * (sig(lg(.5) + e["b"]) - .5); d3 = 100 * (sig(lg(1 / 3) + e["b"] + e["bT"]) - 1 / 3)
        lo2 = 100 * (sig(lg(.5) + e["b"] - 1.28 * sd) - .5); hi2 = 100 * (sig(lg(.5) + e["b"] + 1.28 * sd) - .5)
        L.append(f"| {mo} | {round(nm[mo])} | {d2:+.1f} pp ({lo2:+.1f} a {hi2:+.1f}) | {d3:+.1f} pp |")
    L.append("\nEls efectes de moment estan centrats: s'interpreten els uns respecte dels altres.\n")
    # dispersió de jugadores i rivals
    L.append("## Efecte del context de la jugada (model amb totes les jornades)\n")
    L.append("Canvi en pp sobre un tir que de base entra el 50% (tir de 2) o el 33% (triple). "
             "Possessió: comparat amb un tir als 8-14 s.\n")
    L.append("| Context | Sota cistella | Pintura | Mitja distància | Triple |"); L.append("|---|---|---|---|---|")
    noms = dict(seg="Segona oportunitat (≤3 s després de rebot ofensiu)", rob="Contraatac després de robatori (s'hi suma transició)",
                trans="Transició (0-7 s de possessió)", t15="15-20 s de possessió", t21="21 s o més de possessió",
                tl="Tiradora de tirs lliures +10 pp (p. ex. 82% vs 72%)")
    tl10 = lg(.82) - lg(.72)
    for k in ("seg", "rob", "trans", "t15", "t21"):
        cells = []
        for gz in GRUPS:
            b = M["context"][k][gz]["b"] * (tl10 if k == "tl" else 1); base = 1 / 3 if gz == "T" else .5
            cells.append(f"{100 * (sig(lg(base) + b) - base):+.1f}")
        L.append(f"| {noms[k]} | " + " | ".join(cells) + " |")
    L.append("")
    L.append("## Quant diferencia cada factor\n")
    L.append("Rang (percentil 10–90) de l'efecte estimat, en pp sobre un tir del 50%:\n")
    def spread(vals):
        a = np.array(vals); lo, hi = np.percentile(a, [10, 90])
        return f"{100 * (sig(lo) - .5):+.1f} a {100 * (sig(hi) - .5):+.1f} pp"
    for c in COMPS:
        C = M["comps"][c]
        pj = [P["b"] + P["bz"][grup(z)] + P["bzz"][z] for P in C["jugadores"].values() if P["tirs"] >= 40 for z in ZONES]
        rv = [R["b"] + R["bz"][g] for R in C["rivals"].values() for g in GRUPS]
        L.append(f"- **{c}** · jugadora×zona (≥40 tirs): {spread(pj)} · rival×grup de zona: {spread(rv)}")
    L.append("")
    Path(path).write_text("\n".join(L), encoding="utf-8")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--season", type=int, default=2026)
    ap.add_argument("--data", default="data")
    ap.add_argument("--out", default="prediccio")
    ap.add_argument("--web", default="docs/data", help="on desar la còpia lleugera per al predictor web")
    ap.add_argument("--no-validacio", action="store_true")
    a = ap.parse_args()
    rows = load_all(a.data, a.season)
    print(f"tirs: {round(sum(r['w'] for r in rows))} · files (amb repartiment clutch): {len(rows)}")
    val = None
    if not a.no_validacio:
        val = validate(rows)
        for k in ("constant", "lliga_zona", "jugadora_crua", "model"): print(f"  {k:14s} logloss {val[k][0]:.4f} brier {val[k][1]:.4f}")
        lam = val["lam"]
    else:
        lam = dict(LAM0)
    m = Model(lam).fit(rows)
    M = export(m, rows, a.season, Path(a.out) / f"model_{a.season}.json")
    report(rows, val, M, m, Path(a.out) / "informe.md")
    if a.web:
        def rnd(o):
            if isinstance(o, float): return round(o, 4)
            if isinstance(o, dict): return {k: rnd(v) for k, v in o.items()}
            if isinstance(o, list): return [rnd(v) for v in o]
            return o
        W = rnd(dict(M, escuts=escuts(a.data, a.season), generat=__import__("datetime").date.today().isoformat(),
                     jornades={c: max(r["jornada"] for r in rows if r["comp"] == c) for c in COMPS},
                     validacio=dict(model=val["model"][0], lliga=val["lliga_zona"][0]) if val else None))
        tirs = defaultdict(lambda: defaultdict(list)); seen = set()
        for r in rows:
            if r["sid"] in seen: continue
            seen.add(r["sid"])
            tirs[r["comp"]][f"{r['equip']}|{r['jugadora']}"].append([round(r["x"], 1), round(r["yy"], 1), r["y"]])
        (Path(a.web) / f"tirs_{a.season}.json").write_text(json.dumps(tirs, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        wp = Path(a.web) / f"model_{a.season}.json"; wp.parent.mkdir(parents=True, exist_ok=True)
        wp.write_text(json.dumps(W, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        print(f"còpia web a {wp}")
    print(f"model desat a {a.out}/model_{a.season}.json · informe a {a.out}/informe.md")
