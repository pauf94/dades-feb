"""
Extractor setmanal de les competicions femenines de la FEB.

Llegeix, per a cada partit d'una jornada:
  - l'acta (línia de cada jugadora, totals, parcials, data),
  - el play-by-play (pestanya "Directo"),
  - el gràfic de tir (pestanya "Gráfico de tiro"),
valida les dades i les desa en JSON a data/<temporada>/<competicio>/J<nn>/<id>.json,
més un informe de la jornada (_jornada.json).

Ús:
  python feb_scraper.py --comp lf2a --season 2026 --jornada last
  python feb_scraper.py --comp challenge --season 2025 --jornada 29
  python feb_scraper.py --test            (prova amb una jornada coneguda de 2025-26)
"""
import argparse, json, re, sys, time
from datetime import datetime, timezone, timedelta
from pathlib import Path
from playwright.sync_api import sync_playwright, TimeoutError as PWTimeout

BASE = "https://www.feb.es"

# Competicions: codi FEB (g), text que ha de contenir la fase al desplegable
COMPS = {
    "lf":        {"g": 4,  "slug": "lf",          "fase": "Liga Regular"},
    "challenge": {"g": 67, "slug": "lfchallenge", "fase": "Liga Regular"},
    "lf2a":      {"g": 9,  "slug": "lf2",         "fase": 'Liga Regular "A"'},
    "lf2b":      {"g": 9,  "slug": "lf2",         "fase": 'Liga Regular "B"'},
}

# ---------------------------------------------------------------- utilitats
def norm_team(t):
    return re.sub(r"\s+", " ", t or "").strip().upper()

def norm_name(n):
    n = re.sub(r"\s+", " ", n or "").strip()
    if "," in n:
        s, f = n.split(",", 1)
        f = f.strip()
        return (f[0].upper() + ". " if f else "") + s.strip().upper()
    return n.upper()

def split_made_att(v):
    v = (v or "").split(" ")[0]
    if "/" in v:
        a, b = v.split("/")
        return int(a or 0), int(b or 0)
    return None

def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def select_and_wait(page, handle, value):
    """Canvia un desplegable i espera la recàrrega (postback d'ASP.NET) o, si no n'hi ha, que la xarxa es calmi."""
    try:
        with page.expect_navigation(wait_until="load", timeout=20000):
            handle.select_option(value)
    except PWTimeout:
        page.wait_for_load_state("networkidle", timeout=30000)
    page.wait_for_selector("select", timeout=30000)

# ---------------------------------------------------------------- dates i jornades
def norm_jornada(j):
    """'J1', 'j01', '1' o 1 -> 1. 'last' es tracta a part."""
    if isinstance(j, int): return j
    m = re.search(r"(\d+)", str(j))
    if not m: raise ValueError(f"Jornada no vàlida: {j!r} (usa un número, p. ex. 1, o 'last')")
    return int(m.group(1))

def parse_date(txt):
    m = re.search(r"(\d{1,2})[-/](\d{1,2})[-/](\d{4}|\d{2})(?![0-9])", txt or "")
    if not m: return None
    y = int(m.group(3))
    if y < 100: y += 2000
    try: return datetime(y, int(m.group(2)), int(m.group(1))).date()
    except ValueError: return None

def split_jornada(rows, jdate, ndate):
    """Separa les files de la taula de resultats entre la jornada triada i la següent.

    rows: [(id, text de la fila)]; jdate / ndate: data oficial de la jornada triada i de la següent.
    La FEB numera els partits de cada jornada de manera consecutiva, i la jornada següent té ids més alts.
    1) Les files amb data a ±3 dies de la jornada següent marquen on comença la següent (tall = id mínim).
    2) Tot el que té un id per sota del tall és de la jornada triada, encara que la fila no tingui data
       (ajornat, «Fecha Por Determinar») o en tingui una de desplaçada (avançat o aplaçat).
    3) Si no hi ha cap fila de la jornada següent, la data decideix i les files sense data o amb data
       desplaçada es queden a la jornada triada (és l'única jornada de la taula).
    Retorna (ids de la jornada, ids d'una altra jornada, ids de la jornada amb data desplaçada o sense data)."""
    dated = {gid: parse_date(txt) for gid, txt in rows}
    near = lambda d, ref: bool(d and ref and abs((d - ref).days) <= 3)
    nxt_ids = [gid for gid, d in dated.items() if near(d, ndate) and not near(d, jdate)]
    if nxt_ids:
        cut = min(nxt_ids)
        mine = sorted(gid for gid in dated if gid < cut)
    else:
        mine = sorted(gid for gid, d in dated.items() if near(d, jdate) or not d or not near(d, ndate))
    others = sorted(gid for gid in dated if gid not in mine)
    off = sorted(gid for gid in mine if not near(dated[gid], jdate))
    return mine, others, off

JS_IDS = """()=>{
  const WS=[' ',String.fromCharCode(160),String.fromCharCode(9),String.fromCharCode(10),String.fromCharCode(13)];
  const clean=s=>{s=(s||''); for(const w of WS) s=s.split(w).join(' '); return s.split(' ').filter(Boolean).join(' ');};
  const out=[];
  [...document.querySelectorAll('.wrapper-seccion-contents table tr')].forEach(tr=>{
    const a=tr.querySelector('a[href*="Partido.aspx"]'); if(!a) return;
    out.push([+new URL(a.href).searchParams.get('p'), clean(tr.innerText)]);});
  if(!out.length) [...document.querySelectorAll('a[href*="Partido.aspx"]')].forEach(a=>{
    const tr=a.closest('tr'); out.push([+new URL(a.href).searchParams.get('p'), clean(tr?tr.innerText:a.innerText)]);});
  return out;}"""

JS_FECHA = """()=>{const lab=[...document.querySelectorAll('.label')].find(e=>/Fecha/.test(e.textContent));
  return lab?lab.parentElement.textContent:'';}"""

def list_games(page, comp, season, jornada):
    c = COMPS[comp]
    url = f"{BASE}/competiciones/resultados/{c['slug']}/{c['g']}/{season}"
    page.goto(url, wait_until="load")
    page.wait_for_selector("select", timeout=30000)

    def selects():
        return page.query_selector_all("select")

    def choose(idx, predicate, label):
        sel = selects()[idx]
        opts = sel.evaluate("s=>[...s.options].map(o=>[o.value,o.text,o.selected])")
        target = next((o for o in opts if predicate(o[1])), None)
        if not target:
            raise RuntimeError(f"No trobo l'opció de {label}. Opcions: {[o[1] for o in opts]}")
        if target[2]:
            return target
        select_and_wait(page, sel, target[0])
        return target

    # 1) fase (lliga regular / grup)
    fase = choose(1, lambda t: c["fase"].lower() in t.lower(), "fase")
    # 2) jornada
    jsel = selects()[2]
    jopts = jsel.evaluate("s=>[...s.options].map(o=>[o.value,o.text,o.selected])")
    if jornada == "last":
        # La web mostra per defecte la propera jornada un cop acabada l'anterior.
        # Si la data de la jornada per defecte encara no ha arribat, agafem l'anterior.
        cur = next(o for o in jopts if o[2])
        jn = int(re.search(r"Jornada\s+(\d+)", cur[1]).group(1))
        md = re.search(r"(\d{1,2})[-/](\d{1,2})[-/](\d{4})", cur[1])
        if md and jn > 1:
            d = datetime(int(md.group(3)), int(md.group(2)), int(md.group(1)), tzinfo=timezone.utc)
            if d.date() > datetime.now(timezone.utc).date():
                log(f"  la jornada {jn} encara no s'ha jugat ({md.group(0)}); agafo la {jn - 1}")
                jn -= 1
    else:
        jn = norm_jornada(jornada)
    target = next((o for o in jopts if re.search(rf"Jornada\s+{jn}\b", o[1])), None)
    if not target:
        raise RuntimeError(f"No existeix la jornada {jn}")
    # La pàgina, a més dels partits de la jornada triada, enllaça sempre els de la jornada següent.
    # Els separem amb split_jornada (ids consecutius per jornada + data de cada fila).
    if not target[2]:
        select_and_wait(page, selects()[2], target[0])
    rows = page.evaluate(JS_IDS)
    ids_all = [r[0] for r in rows]
    date_txt = re.search(r"\((.*?)\)", target[1])
    dates = {}
    for o in jopts:
        mj, md2 = re.search(r"Jornada\s+(\d+)", o[1]), parse_date(o[1])
        if mj and md2: dates[int(mj.group(1))] = md2.isoformat()
    jdate = parse_date(target[1])
    ndate = datetime.fromisoformat(dates[jn + 1]).date() if jn + 1 in dates else None
    if not any(parse_date(txt) for _, txt in rows):
        log(f"  jornada {jn}: cap partit amb data; encara no s'ha jugat")
    ids, others, off = split_jornada(rows, jdate, ndate)
    if off:
        log(f"  jornada {jn}: {len(off)} partit(s) sense data o amb data desplaçada (ajornats o avançats): {off}")
    files = {gid: txt for gid, txt in rows if gid in ids}
    return {"fase": fase[1], "jornada": jn, "jornada_text": target[1], "dates": dates, "altres_jornades": others,
            "data": date_txt.group(1) if date_txt else None, "ids": ids, "desplacats": off, "files": files}

# ---------------------------------------------------------------- extracció d'un partit
JS_BOX = """()=>{
 const teams=[...document.querySelectorAll('h1,h2,h3,h4')].map(h=>h.innerText.trim())
   .filter(x=>x&&!/loading|cookies|Personalizar|preferencias/i.test(x)).slice(0,2);
 const WS=[' ',String.fromCharCode(160),String.fromCharCode(9),String.fromCharCode(10),String.fromCharCode(13)];
 const clean=s=>{s=(s||''); for(const w of WS) s=s.split(w).join(' '); return s.split(' ').filter(Boolean).join(' ');};
 const lab=[...document.querySelectorAll('.label')].find(e=>/Fecha/.test(e.textContent));
 const fecha=lab?clean(lab.parentElement.textContent).replace('Fecha','').trim():'';
 const isScore=v=>{const p=(v||'').split('/'); return p.length===2 && p.every(x=>x.length>0 && /^[0-9]+$/.test(x));};
 const q=[...document.querySelectorAll('span.cuarto')].map(e=>clean(e.nextElementSibling?.textContent)).filter(isScore);
 const isMin=v=>/^[0-9]{1,3}:[0-9]{2}$/.test(v), isDorsal=v=>/^[0-9]{1,3}$/.test(v), hasName=v=>/[A-Za-zÀ-ÿ]{3}/.test(v);
 // Una acta pot tenir diverses còpies de la mateixa taula (escriptori i versió reduïda) i
 // alguna pot estar incompleta: llegim totes i ens quedem amb la més completa de cada equip.
 const parse=tb=>{const rows=[],skipped=[];
   [...tb.querySelectorAll('tr')].forEach(tr=>{
     const c=[...tr.querySelectorAll('td')].map(x=>clean(x.innerText));
     if(c.length<21) return;
     const m=c.findIndex((v,i)=>i>=2&&isMin(v));      // ancoratge: la cel·la de minuts
     if(m<2||c.length-m<19) return;
     const dorsal=c[m-2], name=c[m-1];
     if(!isDorsal(dorsal)||!hasName(name)){ if(c.some(hasName)) skipped.push(c.slice(0,6)); return; }
     rows.push({starter:(c[m-3]||'').indexOf('*')>=0,dorsal,name,min:c[m],cols:c.slice(m+1,m+19)});});
   return {rows,skipped};};
 const cand=[...document.querySelectorAll('table')].map((tb,i)=>({i,...parse(tb)})).filter(x=>x.rows.length);
 // Empremta d'una fila: dorsal, minuts i punts (els noms varien entre còpies).
 const key=r=>r.dorsal+'|'+r.min+'|'+r.cols[0];
 const chosen=[];
 [...cand].sort((a,b)=>b.rows.length-a.rows.length).forEach(c=>{
   if(chosen.length===2) return;
   const ks=new Set(c.rows.map(key));
   const same=chosen.some(o=>{const inter=o.rows.filter(r=>ks.has(key(r))).length;
     return inter>=Math.min(o.rows.length,ks.size)*0.5;});
   if(!same) chosen.push(c);});
 chosen.sort((a,b)=>a.i-b.i);
 const players=[]; let skipped=[];
 chosen.forEach((c,ti)=>{c.rows.forEach(r=>players.push({team:ti,...r})); skipped=skipped.concat(c.skipped);});
 return {teams,fecha,quarters:q.slice(0,q.length/2),players,skipped,tables:cand.map(c=>c.rows.length)};}"""

COLS = ["PT","T2","T3","TC","TL","RO","RD","RT","AS","BR","BP","TF","TCo","MT","FC","FR","VAL","PM"]

def parse_player(p):
    out = {"team": p["team"], "starter": p["starter"], "dorsal": p["dorsal"],
           "name": norm_name(p["name"]), "name_raw": p["name"]}
    mm, _, ss = (p["min"] or "0:0").partition(":")
    out["min"] = round(int(mm or 0) + int(ss or 0) / 60, 2)
    for k, v in zip(COLS, p["cols"]):
        ma = split_made_att(v)
        if ma:
            out[k + "A"], out[k + "I"] = ma
        else:
            try: out[k] = int(v)
            except ValueError: out[k] = 0
    return out

def click_tab(page, text, timeout=8000):
    """Clica una pestanya del partit. Si no és visible en 8 s, retorna False en lloc d'encallar-se."""
    try:
        page.locator("a.btn-tab", has_text=re.compile(text, re.I)).first.click(timeout=timeout)
        return True
    except PWTimeout:
        log(f"  la pestanya {text!r} no és visible")
        return False

def save_diag(page, gid):
    """Desa captura i HTML de la pàgina quan no hi ha acta, per poder veure què mostra la FEB."""
    d = Path("proves") / "diag"; d.mkdir(parents=True, exist_ok=True)
    try:
        page.screenshot(path=str(d / f"{gid}.png"), full_page=True)
        (d / f"{gid}.html").write_text(page.content(), encoding="utf-8")
        log(f"  {gid}: diagnosi desada a proves/diag/")
    except Exception as e:
        log(f"  {gid}: no s'ha pogut desar la diagnosi ({e})")

def read_pbp(page, timeout_s=40):
    if not click_tab(page, r"^\s*Directo\s*$"): return []
    last, stable, t0 = -1, 0, time.time()
    while time.time() - t0 < timeout_s:
        n = page.evaluate("()=>{const k=document.querySelector('.widget-keyfacts');return k?k.children.length:0}")
        stable = stable + 1 if (n > 50 and n == last) else 0
        last = n
        if stable >= 3:
            ok = page.evaluate("""()=>[...document.querySelector('.widget-keyfacts').children].slice(-15)
                                   .some(c=>/Comienzo del Cuarto 1/.test(c.textContent))""")
            if ok: break
            stable = 0
        time.sleep(0.8)
    return page.evaluate(r"""()=>{const k=document.querySelector('.widget-keyfacts'); if(!k) return [];
      return [...k.children].reverse().map(c=>{const q=+(c.className.match(/cuarto-(\d+)/)||[])[1];
        const acc=(c.querySelector('.accion')?.textContent||'').replace(/\s+/g,' ').trim();
        const tm=c.textContent.match(/(\d\d):(\d\d)/); return tm?[q,+tm[1]*60+ +tm[2],acc]:null}).filter(Boolean);}""")

def read_shots(page, fga, timeout_s=25):
    if not click_tab(page, r"Gr.{1,2}fico de tiro"): return []
    t0 = time.time()
    while time.time() - t0 < timeout_s:
        n = page.evaluate("()=>document.querySelectorAll('.court-shoots .shoot').length")
        if n >= fga: break
        time.sleep(0.8)
    return page.evaluate(r"""()=>[...document.querySelectorAll('.court-shoots .shoot')].map(e=>{
        const st=e.getAttribute('style')||''; const c=e.className.split(/\s+/);
        const g=p=>(c.find(x=>x.startsWith(p))||'').slice(p.length);
        return {team:+g('t'),dorsal:g('p-'),made:g('success')==='1',q:+g('q-'),
                left:+(st.match(/left:\s*([\d.]+)%/)||[])[1],top:+(st.match(/top:\s*([\d.]+)%/)||[])[1]};})""")

PBP_RE = re.compile(r"^\((.+?)\) (?:(.+?): )?(.+)$")

def pbp_points(raw):
    pts = {}
    for q, rem, acc in raw:
        m = PBP_RE.match(acc)
        if not m: continue
        team, act = norm_team(m.group(1)), m.group(3)
        p = 2 if act.startswith("TIRO DE 2 ANOTADO") else 3 if act.startswith("TIRO DE 3 ANOTADO") else 1 if act.startswith("TIRO DE 1 ANOTADO") else 0
        pts[team] = pts.get(team, 0) + p
    return pts

# Algunes actes només publiquen la taula sencera a partir d'una certa amplada de finestra:
# si el recompte no quadra, ho reintentem amb una finestra més gran.
VIEWPORTS = [(1680, 1050), (1920, 1200), (1366, 900)]

def extract_game(page, gid, tries=3):
    for attempt in range(1, tries + 1):
        try:
            vw, vh = VIEWPORTS[min(attempt - 1, len(VIEWPORTS) - 1)]
            page.set_viewport_size({"width": vw, "height": vh})
            page.goto(f"{BASE}/competiciones/partido/{gid}", wait_until="load", timeout=60000)
            # Esperem que les dues taules estiguin senceres: la fila de totals (200:00, o més amb pròrroga)
            # només apareix quan s'han pintat totes les jugadores.
            # La pàgina pinta primer les taules reduïdes i després hi afegeix les completes.
            # Esperem que deixin d'aparèixer taules i files noves durant 3 segons seguits.
            box_complete = False
            snap, stable = None, 0
            for _ in range(80):                      # fins a ~40 s
                cur = page.evaluate("""()=>{const t=[...document.querySelectorAll('table')];
                  const isMin=v=>/^[0-9]{1,3}:[0-9]{2}$/.test(v);
                  const pl=x=>[...x.querySelectorAll('tr')].filter(r=>{const c=[...r.querySelectorAll('td')];
                    return c.length>=21 && c.some((y,i)=>i>=2&&isMin(y.innerText.trim()));}).length;
                  const counts=t.map(pl).filter(n=>n>0);
                  return {tables:counts.length, rows:counts.reduce((a,b)=>a+b,0)};}""")
                if cur == snap:
                    stable += 1
                    if stable >= 6 and cur["tables"] >= 2:
                        box_complete = True
                        break
                    if stable >= 20 and cur["tables"] == 0:   # 10 s sense cap taula: no hi ha acta
                        break
                else:
                    snap, stable = cur, 0
                time.sleep(0.5)
            if not box_complete:
                log(f"  {gid}: la pàgina no s'acaba d'estabilitzar ({snap}); llegeixo el que hi ha")
            if not snap or snap.get("tables", 0) == 0:
                # Sense taules d'acta: partit no jugat, acta no publicada o pàgina canviada.
                # Reintentar no hi ajuda; desem diagnosi i passem al següent.
                save_diag(page, gid)
                fecha = page.evaluate(JS_FECHA)
                d = parse_date(fecha)
                return {"id": gid, "error": "sense_acta", "date": d.strftime("%d/%m/%Y") if d else "",
                        "date_raw": " ".join(fecha.split())}
            box = page.evaluate(JS_BOX)
            players = [parse_player(p) for p in box["players"]]
            teams = [norm_team(t) for t in box["teams"]]
            box_pts = [sum(p.get("PT", 0) for p in players if p["team"] == i) for i in (0, 1)]
            fga = sum(p.get("T2I", 0) + p.get("T3I", 0) for p in players)
            raw = read_pbp(page)
            pp = pbp_points(raw)
            pbp_ok = all(pp.get(t) == box_pts[i] for i, t in enumerate(teams))
            shots = read_shots(page, fga)
            # validació de tirs per jugadora (dorsal numèric per evitar "00" vs "0")
            by = {}
            for s in shots:
                k = (s["team"], int(s["dorsal"]) if str(s["dorsal"]).isdigit() else s["dorsal"])
                by[k] = by.get(k, 0) + 1
            pl_keys = {(p["team"], int(p["dorsal"]) if p["dorsal"].isdigit() else p["dorsal"]): p for p in players}
            fga_p = lambda p: p.get("T2I", 0) + p.get("T3I", 0)
            mism = [f'{p["name"]} {by.get(k,0)}/{fga_p(p)}' for k, p in pl_keys.items() if by.get(k, 0) != fga_p(p)]
            orphans = [f"t{k[0]}|{k[1]}:{n}" for k, n in by.items() if k not in pl_keys]
            fecha_raw = (box["fecha"] or "").strip()
            mdate = re.search(r"(\d{1,2})[-/](\d{1,2})[-/](\d{4})", fecha_raw)
            mtime = re.search(r"(\d{1,2}:\d{2})", fecha_raw)
            date_txt = f"{int(mdate.group(1)):02d}/{int(mdate.group(2)):02d}/{mdate.group(3)}" if mdate else ""
            try:   # escuts dels dos equips (local, visitant), per al joc i la web
                logos = page.evaluate("""()=>['equipoLocalLogo','equipoVisitanteLogo'].map(k=>{
                  const i=document.querySelector('img[id$="'+k+'"]'); return i?i.src:null;})""")
            except Exception:
                logos = [None, None]
            game = {"id": gid, "teams": teams, "teams_raw": box["teams"], "logos": logos,
                    "date": date_txt, "time": mtime.group(1) if mtime else "", "date_raw": fecha_raw,
                    "quarters": box["quarters"], "score": box_pts, "players": players,
                    "pbp": raw, "shots": shots,
                    "checks": {"pbp_ok": pbp_ok, "pbp_points": pp, "pbp_events": len(raw),
                               "shots": len(shots), "fga": fga, "shots_ok": len(shots) == fga,
                               "shot_mismatch": mism, "shot_orphans": orphans,
                               "rows_skipped": box.get("skipped", []), "box_complete": box_complete,
                               "tables": box.get("tables", [])}}
            game["checks"]["viewport"] = [vw, vh]
            if (pbp_ok and not orphans) or attempt == tries:
                return game
            log(f"  {gid}: l'acta no quadra amb el play-by-play "
                f"(acta {box_pts}, play-by-play {pp}); reintent amb una finestra més gran")
        except PWTimeout as e:
            log(f"  {gid}: temps d'espera esgotat ({attempt}/{tries}): {e}")
            if attempt == tries:
                return {"id": gid, "error": "timeout"}
    return {"id": gid, "error": "unknown"}

# ---------------------------------------------------------------- execució
def game_date(g):
    return parse_date(g.get("date") or g.get("date_raw") or "")

def save_game(folder, g, report):
    (folder / f"{g['id']}.json").write_text(json.dumps(g, ensure_ascii=False), encoding="utf-8")
    ch = g.get("checks", {})
    report["games"].append({"id": g["id"], "teams": g.get("teams"), "score": g.get("score"), "error": g.get("error"),
                            "date": g.get("date"), "pbp_ok": ch.get("pbp_ok"), "shots_ok": ch.get("shots_ok"),
                            "shot_mismatch": ch.get("shot_mismatch"), "shot_orphans": ch.get("shot_orphans")})
    log(f"  {g['id']} {g.get('teams')} {g.get('score')} pbp_ok={ch.get('pbp_ok')} "
        f"tirs={ch.get('shots')}/{ch.get('fga')}" + (f" [{g['error']} {g.get('date','')}]" if g.get("error") else ""))

def extract_jornada(page, comp, season, info, outdir):
    """Extreu els partits d'una jornada. Salta els que ja tenen acta i deixa els ajornats com a pendents.
    Els fitxers pendents d'una altra jornada (d'execucions antigues) s'eliminen; els que tenen acta no es toquen mai."""
    jn = info["jornada"]
    folder = Path(outdir) / str(season) / comp / f"J{jn:02d}"
    folder.mkdir(parents=True, exist_ok=True)
    own = set(info["ids"])
    root = Path(outdir) / str(season) / comp
    for f in folder.glob("[0-9]*.json"):
        old = json.loads(f.read_text(encoding="utf-8"))
        if old["id"] in own: continue
        if "players" not in old:
            log(f"  {old['id']}: no és de la J{jn}; elimino el fitxer pendent"); f.unlink()
        elif any(p.parent != folder for p in root.glob(f"J*/{old['id']}.json")):
            log(f"  {old['id']}: no és de la J{jn} i ja és a la seva jornada; elimino el duplicat"); f.unlink()
        else:
            log(f"  avís: {old['id']} té acta però no és de la J{jn}; el deixo fins que s'extregui la seva jornada")
    report = {"comp": comp, "season": season, **{k: v for k, v in info.items() if k != "files"},
              "ids_method": IDS_METHOD, "generated": datetime.now(timezone.utc).isoformat(), "games": []}
    today = datetime.now(timezone.utc).date()
    for gid in info["ids"]:
        f = folder / f"{gid}.json"
        if f.exists():
            old = json.loads(f.read_text(encoding="utf-8"))
            if "players" in old:
                report["games"].append({"id": gid, "teams": old["teams"], "score": old["score"], "date": old.get("date"),
                                        "pbp_ok": old["checks"].get("pbp_ok"), "shots_ok": old["checks"].get("shots_ok")})
                continue
            d = game_date(old)
            if d and d >= today:
                # Encara no s'ha jugat: no tornem a obrir la fitxa fins al dia després de la data anotada.
                log(f"  {gid}: pendent, es juga el {old.get('date')}")
                report["games"].append({"id": gid, "error": old.get("error"), "date": old.get("date"),
                                        "fila": old.get("fila")}); continue
        g = extract_game(page, gid)
        if g.get("error"):
            # Partit sense acta (ajornat, «Fecha Por Determinar» o acta no publicada): el desem com a pendent
            # amb la data que doni la FEB (fitxa del partit o, si no n'hi ha, la fila de la taula).
            g["fila"] = info.get("files", {}).get(gid, "")
            if not g.get("date"):
                d = parse_date(g["fila"])
                if d and abs((d - (parse_date(info.get("data") or "") or d)).days) > 3:
                    g["date"] = d.strftime("%d/%m/%Y")
        save_game(folder, g, report)
        if g.get("error"): report["games"][-1]["fila"] = g.get("fila")
    report["pendents"] = [{"id": x["id"], "date": x.get("date") or "", "fila": x.get("fila") or ""}
                          for x in report["games"] if x.get("error")]
    report["completa"] = not report["pendents"] and len(report["games"]) == len(info["ids"])
    if report["pendents"]:
        log(f"  J{jn}: {len(report['pendents'])} partit(s) pendent(s): "
            + ", ".join(f"{p['id']} ({p['date'] or 'sense data'})" for p in report["pendents"]))
    (folder / "_jornada.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    return report

IDS_METHOD = 3   # versió del mètode per separar els partits de cada jornada (3: ids consecutius + pendents)

def complete(folder):
    """Una jornada està completa si s'ha processat amb el mètode actual, a la carpeta hi ha
    exactament els seus partits i tots tenen acta."""
    rep = folder / "_jornada.json"
    if not rep.exists(): return False
    r = json.loads(rep.read_text(encoding="utf-8"))
    if r.get("ids_method") != IDS_METHOD: return False
    files = {int(f.stem): f for f in folder.glob("[0-9]*.json")}
    if set(files) != set(r.get("ids", [])): return False
    return all("players" in json.loads(f.read_text(encoding="utf-8")) for f in files.values())

def run(comp, season, jornada, outdir):
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        ctx = browser.new_context(viewport={"width": 1280, "height": 900}, locale="es-ES",
                                  user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36")
        page = ctx.new_page()
        info = list_games(page, comp, season, jornada)
        if jornada != "last":
            log(f"{comp} {season} {info['jornada_text']}: {len(info['ids'])} partits {info['ids']}")
            report = extract_jornada(page, comp, season, info, outdir)
            browser.close(); return report
        # 'last': totes les jornades amb data fins a d'aquí a 2 dies (hi ha jornades entre setmana amb
        # partits abans de la data oficial) que encara no estiguin completes. Recupera ajornats i jornades saltades.
        limit = datetime.now(timezone.utc).date() + timedelta(days=2)
        upto = max([n for n, d in info["dates"].items() if datetime.fromisoformat(d).date() <= limit] or [info["jornada"]])
        report = None
        for n in range(1, upto + 1):
            folder = Path(outdir) / str(season) / comp / f"J{n:02d}"
            if complete(folder): continue
            info_n = info if n == info["jornada"] else list_games(page, comp, season, n)
            log(f"{comp} {season} {info_n['jornada_text']}: {len(info_n['ids'])} partits {info_n['ids']}"
                + (f" (descarto {len(info_n['altres_jornades'])} d'una altra jornada)" if info_n.get("altres_jornades") else ""))
            report = extract_jornada(page, comp, season, info_n, outdir)
        browser.close()
        return report

def self_test(outdir):
    """Prova amb una jornada coneguda: LF-2 grup A 2025-26, J26 (partits 2479858-2479864)."""
    # la prova ha d'extreure de nou: esborrem els partits desats d'una prova anterior
    for f in (Path(outdir) / "2025" / "lf2a" / "J26").glob("[0-9]*.json"): f.unlink()
    rep = run("lf2a", 2025, 26, outdir)
    expected = {2479859: [69, 45],   # CB Claret 69 - 45 Spar Gran Canaria
                2479861: [71, 63]}   # Alcorcón 71 - 63 GMASB (acta amb una fila extra)
    problems = []
    if len(rep["ids"]) != 7: problems.append(f"S'esperaven 7 partits i n'he trobat {len(rep['ids'])}")
    for g in rep["games"]:
        if g.get("error"): problems.append(f"{g['id']}: {g['error']}")
        if g["id"] in expected and g.get("score") != expected[g["id"]]:
            problems.append(f"{g['id']}: marcador {g.get('score')} i s'esperava {expected[g['id']]}")
    for g in rep["games"]:
        if g.get("pbp_ok") is False: problems.append(f'{g["id"]}: el play-by-play no quadra amb l\'acta')
        if g.get("shot_orphans"): problems.append(f'{g["id"]}: tirs amb dorsal desconegut {g["shot_orphans"]}')
    ok_pbp = sum(1 for g in rep["games"] if g.get("pbp_ok"))
    ok_sh = sum(1 for g in rep["games"] if g.get("shots_ok"))
    print("\n=== RESULTAT DE LA PROVA ===")
    print(f"Partits: {len(rep['games'])} | play-by-play correcte: {ok_pbp} | tirs correctes: {ok_sh}")
    print("PROVA SUPERADA" if not problems else "PROBLEMES:\n - " + "\n - ".join(problems))
    return 0 if not problems else 1

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--comp", choices=list(COMPS) + ["all"], default="all")
    ap.add_argument("--season", type=int, default=2026)
    ap.add_argument("--jornada", default="last", help="número o 'last'")
    ap.add_argument("--out", default="data")
    ap.add_argument("--test", action="store_true")
    a = ap.parse_args()
    if a.test:
        sys.exit(self_test(a.out))
    comps = list(COMPS) if a.comp == "all" else [a.comp]
    failed = []
    for c in comps:
        try:
            run(c, a.season, a.jornada, a.out)
        except Exception as e:
            log(f"ERROR a {c}: {e}")
            failed.append(c)
    sys.exit(1 if failed and len(failed) == len(comps) else 0)
