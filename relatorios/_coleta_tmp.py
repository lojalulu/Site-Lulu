"""Coleta TEMPORÁRIA da auditoria mensal (apagar depois). Só imprime números agregados."""
import json, os, re, sys, urllib.parse
from datetime import datetime, timedelta, timezone, date
sys.path.insert(0, "relatorios")
import relatorio_semanal as R
SAL = R.SALVADOR
ini = date(2026, 9, 2); fim = date(2026, 11, 30)
out = {"posts": [], "dias": {}, "site": {}}
params = dict(fields="id,caption,media_product_type,media_type,timestamp,like_count,comments_count", limit=50)
midias = []
for _ in range(20):
    pg = R.ig("me/media", **params) or {}
    dd = pg.get("data", []); velho = None
    for p in dd:
        ts = datetime.strptime(p["timestamp"][:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=timezone.utc).astimezone(SAL)
        velho = ts.date()
        if ini <= velho <= fim: midias.append((p, ts))
    aft = ((pg.get("paging") or {}).get("cursors") or {}).get("after")
    if not dd or not aft or (velho and velho < ini): break
    params["after"] = aft
for p, ts in midias:
    reel = p.get("media_product_type") == "REELS"
    met = "reach,saved,shares,views,ig_reels_avg_watch_time" if reel else "reach,saved,shares,views"
    ins = R.ig(f"{p['id']}/insights", metric=met) or {}
    v = {m["name"]: (m.get("values") or [{}])[0].get("value", 0) for m in ins.get("data", [])}
    leg = re.sub(r"\s+", " ", (p.get("caption") or "")).strip()
    out["posts"].append({"t": "R" if reel else ("C" if p.get("media_type") == "CAROUSEL_ALBUM" else "P"),
        "ts": ts.strftime("%Y-%m-%d %H:%M"), "al": v.get("reach", 0), "vw": v.get("views"),
        "sv": v.get("saved", 0), "sh": v.get("shares", 0), "lk": p.get("like_count", 0),
        "cm": p.get("comments_count", 0), "wt": v.get("ig_reels_avg_watch_time"), "leg": leg[:90]})
d = ini
while d <= fim:
    s = int(datetime.combine(d, datetime.min.time(), SAL).timestamp()); u = s + 86400
    x = R.ig("me/insights", metric="reach,views,profile_links_taps,accounts_engaged", period="day",
             metric_type="total_value", since=s, until=u) or {}
    out["dias"][str(d)] = {m["name"]: (m.get("total_value") or {}).get("value") for m in x.get("data", [])}
    d += timedelta(days=1)
tok = R.token_oidc()
if tok:
    import urllib.request
    for a, b in [("2026-11-01", "2026-11-15"), ("2026-11-16", "2026-11-30")]:
        try:
            req = urllib.request.Request(f"{R.SITE}/.netlify/functions/dados?de={a}&ate={b}", headers={"Authorization": f"Bearer {tok}"})
            with urllib.request.urlopen(req, timeout=240) as r:
                ev = json.loads(r.read()).get("eventos", [])
            s = R.resumir_site(ev)
            out["site"][a] = {"n_eventos": len(ev), "vis": s["visitantes"], "whats": s["whats"], "ped": s["pedidos"],
                "valor": s["valor"], "ov": dict(s["origem_visit"]), "op": dict(s["origem_ped"]), "pag": dict(s["pag"]),
                "dia": dict(s["por_dia"]), "prod": {f"{k[0]}:{k[1]}": q for k, q in s["produtos"].most_common(15)}}
        except Exception as e:
            out["site"][a] = {"erro": str(e)[:150]}
txt = json.dumps(out, ensure_ascii=False)
if re.search(r"IGAA|access_token|eyJ[A-Za-z0-9_-]{20,}", txt): sys.exit("token detectado — abortado")
print("@@INICIO@@"); print(txt); print("@@FIM@@")
