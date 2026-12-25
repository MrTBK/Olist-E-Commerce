#!/usr/bin/env python3
"""Build 14-slide French defense deck in Swiss Modern style (frontend-slides).

Fixed 1920x1080 stage scaled uniformly to viewport.
Includes full viewport-base.css inline, staggered CSS reveals, keyboard/touch
navigation, progress bar, and inline editing (E / Ctrl+S).
"""

from __future__ import annotations

import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
WH = ROOT / "data" / "warehouse"
OUT = ROOT / "presentation" / "index.html"

VIEWPORT_BASE_CSS = pathlib.Path("/home/tbk/.gemini/config/skills/frontend-slides/viewport-base.css").read_text(encoding="utf-8")


def fr(v: float, d: int = 2) -> str:
    return f"{v:,.{d}f}".replace(",", " ").replace(".", ",")


def main() -> None:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    kpi = json.loads((WH / "kpi_summary.json").read_text(encoding="utf-8"))
    dq = json.loads((WH / "data_quality_report.json").read_text(encoding="utf-8"))
    fc = json.loads((WH / "forecast_metrics.json").read_text(encoding="utf-8"))
    anom = dq["anomalies"]

    gmv_m = fr(kpi["gmv_delivered_brl"] / 1e6, 2)
    freight_m = fr(kpi["freight_delivered_brl"] / 1e6, 2)
    yoy = fr(kpi["yoy_jan_aug_growth_pct"], 1)
    aov = fr(kpi["aov_delivered_brl"], 2)
    rep = fr(kpi["repeat_rate_delivered_pct"], 2)
    late = fr(kpi["late_delivery_rate_pct"], 2)
    deliv = fr(kpi["avg_delivery_days"], 2)
    est = fr(kpi["avg_estimated_days"], 2)
    rev = fr(kpi["avg_review_score"], 2)
    fr_sh = fr(kpi["freight_share_pct"], 2)
    naive_w = fr(fc["test_metrics"]["Naive"]["wape_pct"], 2)
    ses_w = fr(fc["test_metrics"]["SES"]["wape_pct"], 2)
    theta_w = fr(fc["test_metrics"]["Theta"]["wape_pct"], 2)
    holt_w = fr(fc["test_metrics"]["Damped_Holt"]["wape_pct"], 2)
    ens_w = fr(fc["test_metrics"]["Ensemble_Top3_Val"]["wape_pct"], 2)
    ens_v = fr(fc["validation_metrics"]["Ensemble_Top3_Val"]["wape_pct"], 2)
    sn_w = fr(fc["test_metrics"]["Seasonal_Naive"]["wape_pct"], 2)

    html = f"""<!doctype html>
<html lang="fr">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Olist E-Commerce BI : Soutenance L3 BI</title>
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Archivo:wght@700;800;900&family=IBM+Plex+Sans:wght@400;500;600;700&family=JetBrains+Mono:wght@500;600;700&display=swap" rel="stylesheet" />
  <style>
    /* === VIEWPORT BASE (MANDATORY FIXED 16:9 STAGE) === */
{VIEWPORT_BASE_CSS}

    /* === SWISS MODERN TOKENS === */
    :root {{
      --stage-bg: #111111;
      --slide-bg: #FFFFFF;
      --ink: #0B0B0B;
      --muted: #404040;
      --paper-alt: #F4F4F5;
      --rule: #0B0B0B;
      --rule-soft: #D4D4D8;
      --accent: #E6392E;
      --accent-soft: #FDECEB;
      --ease-out-expo: cubic-bezier(0.16, 1, 0.3, 1);
      --font-display: "Archivo", system-ui, sans-serif;
      --font-body: "IBM Plex Sans", system-ui, sans-serif;
      --font-mono: "JetBrains Mono", ui-monospace, monospace;
    }}

    * {{ box-sizing: border-box; }}
    body {{ font-family: var(--font-body); color: var(--ink); }}

    /* === SLIDE SURFACES === */
    .slide {{
      background: #FFFFFF;
      color: var(--ink);
      transition: opacity 0.42s var(--ease-out-expo), visibility 0.42s var(--ease-out-expo);
    }}
    .slide-grid::before {{
      content: "";
      position: absolute;
      inset: 0;
      pointer-events: none;
      background-image:
        linear-gradient(rgba(11, 11, 11, 0.055) 1px, transparent 1px),
        linear-gradient(90deg, rgba(11, 11, 11, 0.055) 1px, transparent 1px);
      background-size: 96px 96px;
    }}
    .slide-ink {{
      background: #0B0B0B;
      color: #FFFFFF;
    }}
    .slide-ink::before {{
      content: "";
      position: absolute;
      inset: 0;
      pointer-events: none;
      background-image:
        linear-gradient(rgba(255, 255, 255, 0.05) 1px, transparent 1px),
        linear-gradient(90deg, rgba(255, 255, 255, 0.05) 1px, transparent 1px);
      background-size: 96px 96px;
    }}

    .inner {{
      position: relative;
      z-index: 1;
      width: 1920px;
      height: 1080px;
      padding: 68px 96px 92px;
      display: flex;
      flex-direction: column;
    }}
    .topbar {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      border-bottom: 3px solid var(--ink);
      padding-bottom: 18px;
      margin-bottom: 36px;
      font-family: var(--font-mono);
      font-size: 20px;
      font-weight: 600;
      letter-spacing: 0.03em;
    }}
    .slide-ink .topbar {{ border-bottom-color: rgba(255,255,255,0.35); color: #E4E4E7; }}
    .topbar .idx {{ color: var(--accent); }}

    .footbar {{
      position: absolute;
      left: 96px;
      right: 96px;
      bottom: 40px;
      display: flex;
      justify-content: space-between;
      align-items: center;
      border-top: 2px solid var(--ink);
      padding-top: 14px;
      font-family: var(--font-mono);
      font-size: 19px;
      font-weight: 500;
    }}
    .slide-ink .footbar {{ border-top-color: rgba(255,255,255,0.28); color: #A1A1AA; }}

    /* === TYPOGRAPHY === */
    h1 {{
      font-family: var(--font-display);
      font-size: 112px;
      font-weight: 900;
      line-height: 0.96;
      letter-spacing: -0.04em;
      margin: 0;
    }}
    h2 {{
      font-family: var(--font-display);
      font-size: 58px;
      font-weight: 900;
      line-height: 1.04;
      letter-spacing: -0.03em;
      margin: 0 0 14px;
    }}
    .lead {{
      font-size: 27px;
      line-height: 1.38;
      color: var(--muted);
      margin: 0;
      max-width: 1320px;
    }}
    .slide-ink .lead {{ color: #D4D4D8; }}
    .mono {{ font-family: var(--font-mono); font-variant-numeric: tabular-nums; }}
    .accent {{ color: var(--accent); }}
    .bar-accent {{ width: 120px; height: 12px; background: var(--accent); margin-bottom: 22px; }}

    /* === REVEAL === */
    .reveal {{
      opacity: 0;
      transform: translateY(24px);
      transition: opacity 0.6s var(--ease-out-expo), transform 0.6s var(--ease-out-expo);
    }}
    .slide.active .reveal {{ opacity: 1; transform: translateY(0); }}
    .d1 {{ transition-delay: 0.06s; }}
    .d2 {{ transition-delay: 0.14s; }}
    .d3 {{ transition-delay: 0.22s; }}
    .d4 {{ transition-delay: 0.30s; }}

    /* === SWISS COVER RIGHT COLUMN === */
    .red-col {{
      position: absolute;
      right: 0; top: 0;
      width: 460px; height: 1080px;
      background: var(--accent);
      color: #FFFFFF;
      padding: 84px 56px;
      z-index: 2;
      display: flex;
      flex-direction: column;
      justify-content: space-between;
    }}
    .red-stat {{ border-top: 2px solid rgba(255,255,255,0.5); padding-top: 20px; }}
    .red-stat .v {{ font-family: var(--font-mono); font-size: 62px; font-weight: 700; line-height: 1; }}
    .red-stat .l {{ font-size: 21px; margin-top: 8px; opacity: 0.92; }}

    /* === GRIDS & BOXES (ZERO ROUNDED CLUTTER) === */
    .grid-2 {{ display: grid; grid-template-columns: 1fr 1fr; gap: 44px; flex: 1; min-height: 0; align-items: stretch; margin-top: 28px; }}
    .grid-3 {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 32px; margin-top: 32px; flex: 1; min-height: 0; }}
    .grid-4 {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 26px; margin-top: 40px; }}
    .grid-fig {{ display: grid; grid-template-columns: 1.5fr 0.72fr; gap: 40px; flex: 1; min-height: 0; align-items: center; margin-top: 20px; }}

    .box {{
      background: #FFFFFF;
      border: 2.5px solid var(--ink);
      padding: 32px 34px;
      display: flex;
      flex-direction: column;
    }}
    .box-alt {{ background: var(--paper-alt); border: 2px solid var(--ink); padding: 30px 32px; }}
    .box-red {{ background: var(--accent); color: #FFFFFF; border: none; padding: 32px 34px; }}
    .box-dark {{ background: #18181B; color: #FFFFFF; border: 2px solid rgba(255,255,255,0.22); padding: 32px 34px; }}
    .box-dark.hot {{ border-color: var(--accent); }}

    .big-v {{ font-family: var(--font-mono); font-size: 60px; font-weight: 700; line-height: 1.04; letter-spacing: -0.03em; }}
    .big-l {{ font-family: var(--font-mono); font-size: 19px; font-weight: 600; color: var(--muted); margin-bottom: 12px; text-transform: uppercase; letter-spacing: 0.04em; }}
    .box-red .big-l, .box-dark .big-l {{ color: rgba(255,255,255,0.8); }}
    .big-s {{ font-size: 21px; margin-top: 10px; opacity: 0.85; }}

    .fig-box {{
      background: #FFFFFF;
      border: 2.5px solid var(--ink);
      padding: 18px;
      display: flex;
      align-items: center;
      justify-content: center;
      height: 100%;
      max-height: 620px;
    }}
    .fig-box img {{ max-width: 100%; max-height: 100%; object-fit: contain; display: block; }}
    .fig-wide {{
      flex: 1;
      min-height: 0;
      margin-top: 22px;
      background: #FFFFFF;
      border: 2.5px solid var(--ink);
      padding: 20px;
      display: flex;
      align-items: center;
      justify-content: center;
    }}
    .fig-wide img {{ max-width: 100%; max-height: 590px; object-fit: contain; display: block; }}

    ul.swiss {{ margin: 14px 0 0; padding: 0; list-style: none; }}
    ul.swiss li {{
      font-size: 25px;
      line-height: 1.38;
      padding: 15px 0 15px 28px;
      border-bottom: 1.5px solid var(--rule-soft);
      position: relative;
    }}
    ul.swiss li::before {{
      content: "";
      position: absolute;
      left: 0; top: 27px;
      width: 12px; height: 12px;
      background: var(--ink);
    }}
    ul.swiss li.hot::before {{ background: var(--accent); }}
    ul.swiss li:last-child {{ border-bottom: none; }}

    table.swiss-tbl {{
      width: 100%;
      border-collapse: collapse;
      margin-top: 26px;
      background: #FFFFFF;
      border: 2.5px solid var(--ink);
      font-size: 23px;
    }}
    table.swiss-tbl th {{
      background: var(--ink);
      color: #FFFFFF;
      text-align: left;
      padding: 18px 24px;
      font-family: var(--font-mono);
      font-size: 19px;
      font-weight: 600;
    }}
    table.swiss-tbl td {{
      padding: 18px 24px;
      border-bottom: 1.5px solid var(--rule-soft);
      vertical-align: top;
    }}
    table.swiss-tbl tr:nth-child(even) td {{ background: #FAFAFA; }}
    table.swiss-tbl tr:last-child td {{ border-bottom: none; }}
    table.swiss-tbl td.num, table.swiss-tbl th.num {{ text-align: right; font-family: var(--font-mono); }}

    .tag-blk {{
      display: inline-block;
      background: var(--ink);
      color: #FFFFFF;
      font-family: var(--font-mono);
      font-size: 18px;
      font-weight: 600;
      padding: 5px 14px;
      align-self: flex-start;
    }}
    .tag-red {{ background: var(--accent); }}

    /* === CONTROLS OUTSIDE STAGE === */
    .deck-controls {{
      display: flex; align-items: center; gap: 14px;
      background: rgba(11, 11, 11, 0.9);
      border: 1px solid rgba(255, 255, 255, 0.2);
      padding: 8px 16px;
      color: #FFFFFF;
      font-family: var(--font-mono);
      font-size: 13px;
      white-space: nowrap;
    }}
    .deck-controls button {{
      background: transparent;
      border: 1px solid rgba(255, 255, 255, 0.35);
      color: #FFFFFF;
      padding: 5px 13px;
      cursor: pointer;
      font-family: var(--font-mono);
      font-size: 12px;
      font-weight: 600;
    }}
    .deck-controls button:hover {{ background: var(--accent); border-color: var(--accent); }}
    .progress-bar {{
      position: fixed; top: 0; left: 0; height: 5px; background: var(--accent);
      z-index: 1001; transition: width 0.32s var(--ease-out-expo);
    }}
    .edit-toast {{
      position: fixed; top: 18px; right: 20px; z-index: 1002;
      background: var(--accent); color: #fff; padding: 8px 14px;
      font-family: var(--font-mono); font-size: 12px; font-weight: 600; display: none;
    }}
    body.editing .edit-toast {{ display: block; }}
    body.editing [data-editable] {{ outline: 2px dashed rgba(230, 57, 46, 0.65); outline-offset: 3px; }}
  </style>
</head>
<body>
  <div class="progress-bar" id="progressBar"></div>
  <div class="edit-toast">EDITION ACTIVE (Ctrl+S pour sauver)</div>

  <div class="deck-viewport">
    <div class="deck-stage" id="stage">

      <!-- SLIDE 1: COVER -->
      <section class="slide slide-grid active" aria-label="Couverture">
        <div class="red-col">
          <div class="mono" style="font-size:20px;letter-spacing:0.06em;">OLIST · 2016–2018</div>
          <div style="display:flex;flex-direction:column;gap:38px;">
            <div class="red-stat reveal d1"><div class="v">{gmv_m} M</div><div class="l">BRL livres (+{yoy} % YoY)</div></div>
            <div class="red-stat reveal d2"><div class="v">96 478</div><div class="l">Commandes livrees</div></div>
            <div class="red-stat reveal d3"><div class="v">{late} %</div><div class="l">Taux de retard SLA</div></div>
          </div>
          <div class="mono" style="font-size:19px;">Power BI · TMDL · 45 DAX</div>
        </div>
        <div style="position:relative;z-index:1;width:1460px;height:1080px;padding:72px 84px 76px 96px;display:flex;flex-direction:column;justify-content:space-between;">
          <div class="topbar" style="margin-bottom:0;"><span>L3 BI · 2026–2027</span><span>DECEMBRE 2026</span></div>
          <div>
            <div class="bar-accent reveal" style="width:200px;height:16px;margin-bottom:34px;"></div>
            <h1 class="reveal d1">Olist<br/><span style="white-space:nowrap;">E-Commerce</span><br/>Intelligence</h1>
            <p class="lead reveal d2" style="margin-top:34px;max-width:940px;">9 CSV bruts. 1 entrepot en constellation. 47 mesures DAX. 5 pages Power BI. Prevision sans fuite et agent MCP.</p>
          </div>
          <div style="border-top:2px solid var(--ink);padding-top:22px;display:flex;justify-content:space-between;font-size:24px;">
            <strong>Aziz Tabakh · Wissal Jaaref · Ikbel Matmati</strong>
            <span class="mono accent">01 / 14</span>
          </div>
        </div>
      </section>

      <!-- SLIDE 2: PROBLEMATIQUE -->
      <section class="slide slide-grid" aria-label="Problematique">
        <div class="inner">
          <div class="topbar"><span>01 / CONTEXTE ET PROBLEMATIQUE</span><span class="idx">02 / 14</span></div>
          <h2 class="reveal">Unifier 9 sources pour decider</h2>
          <p class="lead reveal d1">Olist relie vendeurs et acheteurs au Bresil. Probleme : ventes, paiements, livraisons et avis vivent dans 9 CSV separes.</p>
          <div class="grid-2 reveal d2">
            <div class="box" style="background:#0B0B0B;color:#FFFFFF;justify-content:center;">
              <div class="big-l" style="color:var(--accent);">4 questions metier</div>
              <p style="font-size:28px;line-height:1.45;margin:0 0 18px;">1. Comment evoluent GMV, commandes et panier moyen ?</p>
              <p style="font-size:28px;line-height:1.45;margin:0 0 18px;">2. Quelles categories et vendeurs portent la charge fret ?</p>
              <p style="font-size:28px;line-height:1.45;margin:0 0 18px;">3. Quelle part des clients revient acheter (RFM) ?</p>
              <p style="font-size:28px;line-height:1.45;margin:0;">4. Combien de points de note perd-on par retard ?</p>
            </div>
            <div class="box" style="justify-content:center;">
              <div class="big-l">Perimetre verifie</div>
              <ul class="swiss">
                <li>Depot officiel <span class="mono">olist/work-at-olist-data</span></li>
                <li>1 550 922 lignes brutes, 99 441 commandes</li>
                <li>Zero donnee synthetique sur les ventes</li>
                <li class="hot">Reponse en 4 actions concretes (slide 14)</li>
              </ul>
            </div>
          </div>
          <div class="footbar"><span>Olist E-Commerce BI</span><span>L3 BI · 2026–2027</span></div>
        </div>
      </section>

      <!-- SLIDE 3: EQUIPE -->
      <section class="slide slide-grid" aria-label="Equipe">
        <div class="inner">
          <div class="topbar"><span>02 / REPARTITION DE L'EQUIPE</span><span class="idx">03 / 14</span></div>
          <h2 class="reveal">3 membres, 3 perimetres clairs</h2>
          <p class="lead reveal d1">Validation croisee obligatoire : chaque chiffre final correspond entre Python, SQLite et DAX.</p>
          <div class="grid-3 reveal d2">
            <div class="box">
              <span class="tag-blk">MEMBRE 1</span>
              <h3 style="font-family:var(--font-display);font-size:38px;margin:22px 0 8px;">Aziz Tabakh</h3>
              <div class="mono accent" style="font-size:19px;margin-bottom:14px;">DATA ENGINEERING &amp; ETL</div>
              <ul class="swiss" style="margin-top:auto;">
                <li>9 CSV officiels Olist</li>
                <li>Audit qualite &amp; dedoublonnage</li>
                <li>ETL Python + Power Query M</li>
                <li>Entrepot SQLite + CSV UTF-8</li>
              </ul>
            </div>
            <div class="box">
              <span class="tag-blk">MEMBRE 2</span>
              <h3 style="font-family:var(--font-display);font-size:38px;margin:22px 0 8px;">Wissal Jaaref</h3>
              <div class="mono accent" style="font-size:19px;margin-bottom:14px;">MODELISATION &amp; DAX</div>
              <ul class="swiss" style="margin-top:auto;">
                <li>Schema en constellation (11 tables)</li>
                <li>Modele TMDL + Dim_Date</li>
                <li>47 mesures DAX (0 warning)</li>
                <li>Validation SQL + prevision</li>
              </ul>
            </div>
            <div class="box" style="border-color:var(--accent);">
              <span class="tag-blk tag-red">MEMBRE 3</span>
              <h3 style="font-family:var(--font-display);font-size:38px;margin:22px 0 8px;">Ikbel Matmati</h3>
              <div class="mono accent" style="font-size:19px;margin-bottom:14px;">VISUALISATION &amp; IA</div>
              <ul class="swiss" style="margin-top:auto;">
                <li>5 pages PBIR &amp; theme IBCS</li>
                <li>Dashboard web hors-ligne</li>
                <li>Outils FastMCP types (bonus)</li>
                <li>Rapport LaTeX &amp; soutenance</li>
              </ul>
            </div>
          </div>
          <div class="footbar"><span>Olist E-Commerce BI</span><span>L3 BI · 2026–2027</span></div>
        </div>
      </section>

      <!-- SLIDE 4: ARCHITECTURE -->
      <section class="slide slide-grid" aria-label="Architecture">
        <div class="inner">
          <div class="topbar"><span>03 / ARCHITECTURE DECISIONNELLE</span><span class="idx">04 / 14</span></div>
          <h2 class="reveal">Pipeline reproductible de bout en bout</h2>
          <p class="lead reveal d1">Une seule source propre alimente Power BI Desktop, le dashboard web et l'agent MCP.</p>
          <div class="fig-wide reveal d2">
            <img src="../assets/figures/architecture_etl.png" alt="Architecture ETL" />
          </div>
          <div class="grid-3 reveal d3" style="flex:none;margin-top:26px;gap:24px;">
            <div class="box-alt" style="padding:20px 26px;"><span class="mono" style="font-size:30px;font-weight:700;">0</span><span style="font-size:21px;"> doublon cle primaire</span></div>
            <div class="box-alt" style="padding:20px 26px;"><span class="mono" style="font-size:30px;font-weight:700;">0</span><span style="font-size:21px;"> cle etrangere orpheline</span></div>
            <div class="box-red" style="padding:20px 26px;"><span class="mono" style="font-size:30px;font-weight:700;">0,00 BRL</span><span style="font-size:21px;"> ecart CSV / SQL / DAX</span></div>
          </div>
          <div class="footbar"><span>Olist E-Commerce BI</span><span>L3 BI · 2026–2027</span></div>
        </div>
      </section>

      <!-- SLIDE 5: AUDIT QUALITE -->
      <section class="slide slide-grid" aria-label="Qualite">
        <div class="inner">
          <div class="topbar"><span>04 / AUDIT QUALITE (ETL)</span><span class="idx">05 / 14</span></div>
          <h2 class="reveal">Anomalies corrigees dans les CSV bruts</h2>
          <p class="lead reveal d1">Journal complet dans <span class="mono">data_quality_report.json</span>. Regles reprises dans <span class="mono">powerbi/power_query/</span>.</p>
          <table class="swiss-tbl reveal d2">
            <thead>
              <tr><th>Anomalie detectee</th><th class="num">Volume</th><th>Correction appliquee</th></tr>
            </thead>
            <tbody>
              <tr><td>Doublons exacts geolocalisation</td><td class="num">{anom['geolocation_exact_duplicates_removed']:,}</td><td>Suppression puis centroide moyen par code postal</td></tr>
              <tr><td>Points GPS hors limites Bresil</td><td class="num">{anom['geolocation_out_of_brazil_bounds_removed']:,}</td><td>Filtre lat [-34 ; 5,5] et lng [-74,5 ; -34]</td></tr>
              <tr><td>Categories produits vides</td><td class="num">{anom['products_missing_category_filled_unknown']:,}</td><td>Remplacement par <span class="mono">unknown</span> + 2 traductions</td></tr>
              <tr><td>Fautes de frappe colonnes Olist</td><td class="num">2 col.</td><td>Renommage <span class="mono">lenght</span> vers <span class="mono">length</span></td></tr>
              <tr><td>Commandes livrees sans date</td><td class="num">{kpi['orders_delivered_missing_date']}</td><td>Flag <span class="mono">is_delivered = 0</span> (1 249,18 BRL isoles)</td></tr>
              <tr><td>Commentaires d'avis vides</td><td class="num">87 658 / 58 274</td><td>Indicateurs binaires <span class="mono">has_comment_*</span></td></tr>
            </tbody>
          </table>
          <div class="footbar"><span>Olist E-Commerce BI</span><span>L3 BI · 2026–2027</span></div>
        </div>
      </section>

      <!-- SLIDE 6: SCHEMA CONSTELLATION -->
      <section class="slide slide-grid" aria-label="Schema">
        <div class="inner">
          <div class="topbar"><span>05 / MODELISATION DIMENSIONNELLE</span><span class="idx">06 / 14</span></div>
          <h2 class="reveal">Constellation : zero double comptage</h2>
          <p class="lead reveal d1">Articles, paiements et avis ont des grains differents. 10 relations actives 1:* en filtrage unidirectionnel.</p>
          <div class="fig-wide reveal d2">
            <img src="../assets/figures/schema_constellation.png" alt="Schema en constellation" />
          </div>
          <div class="footbar"><span>Olist E-Commerce BI</span><span>L3 BI · 2026–2027</span></div>
        </div>
      </section>

      <!-- SLIDE 7: KPI CONSOLIDES (INK SLIDE) -->
      <section class="slide slide-ink" aria-label="KPI">
        <div class="inner">
          <div class="topbar"><span>06 / CHIFFRES CLES VERIFIES</span><span class="idx">07 / 14</span></div>
          <h2 class="reveal" style="color:#FFFFFF;">SQLite = CSV = DAX (47 mesures)</h2>
          <p class="lead reveal d1">Validation croisee : <span class="mono">validate_dw.py</span> + <span class="mono">lint_dax.py</span> (0 warning) + <span class="mono">validate_pbip.py</span> (0 erreur).</p>
          <div class="grid-4 reveal d2" style="margin-top:58px;">
            <div class="box-dark">
              <div class="big-l">CA livre (GMV)</div>
              <div class="big-v">{gmv_m} M</div>
              <div class="big-s">BRL · +{yoy} % YoY</div>
            </div>
            <div class="box-dark">
              <div class="big-l">Commandes livrees</div>
              <div class="big-v">96 478</div>
              <div class="big-s">Panier moy. {aov} BRL</div>
            </div>
            <div class="box-dark hot">
              <div class="big-l" style="color:#FCA5A5;">Taux de re-achat</div>
              <div class="big-v accent">{rep} %</div>
              <div class="big-s">2 801 / 93 358 uniques</div>
            </div>
            <div class="box-dark hot">
              <div class="big-l" style="color:#FCA5A5;">Taux de retard</div>
              <div class="big-v accent">{late} %</div>
              <div class="big-s">6 534 commandes</div>
            </div>
          </div>
          <div class="grid-3 reveal d3" style="flex:none;margin-top:34px;">
            <div class="box-dark" style="padding:26px 30px;"><div class="big-l">Fret livre</div><div class="mono" style="font-size:36px;font-weight:700;">{freight_m} M BRL ({fr_sh} %)</div></div>
            <div class="box-dark" style="padding:26px 30px;"><div class="big-l">Delai reel / estime</div><div class="mono" style="font-size:36px;font-weight:700;">{deliv} j / {est} j</div></div>
            <div class="box-dark" style="padding:26px 30px;"><div class="big-l">Note moyenne avis</div><div class="mono" style="font-size:36px;font-weight:700;">{rev} / 5 (99 224)</div></div>
          </div>
          <div class="footbar"><span>Olist E-Commerce BI</span><span>L3 BI · 2026–2027</span></div>
        </div>
      </section>

      <!-- SLIDE 8: VUE EXECUTIVE -->
      <section class="slide slide-grid" aria-label="GMV">
        <div class="inner">
          <div class="topbar"><span>07 / PAGE 1 : VUE EXECUTIVE</span><span class="idx">08 / 14</span></div>
          <h2 class="reveal">+{yoy} % YoY puis plateau en 2018</h2>
          <div class="grid-fig">
            <div class="fig-box reveal d1"><img src="../assets/figures/fig01_monthly_gmv.png" alt="GMV mensuel" /></div>
            <div class="reveal d2" style="display:flex;flex-direction:column;gap:24px;">
              <div class="box-red">
                <div class="big-l">Pic Black Friday</div>
                <div class="big-v">988 k</div>
                <div class="big-s">BRL livres (nov. 2017)</div>
              </div>
              <div class="box">
                <ul class="swiss" style="margin:0;">
                  <li>20 mois complets retenus</li>
                  <li>7,22 M (2018) vs 2,99 M (2017)</li>
                  <li>Plateau 830–980 k BRL/mois</li>
                </ul>
              </div>
            </div>
          </div>
          <div class="footbar"><span>Olist E-Commerce BI</span><span>L3 BI · 2026–2027</span></div>
        </div>
      </section>

      <!-- SLIDE 9: PAIEMENTS & AVIS -->
      <section class="slide slide-grid" aria-label="Paiements">
        <div class="inner">
          <div class="topbar"><span>08 / PAIEMENTS ET SATISFACTION</span><span class="idx">09 / 14</span></div>
          <h2 class="reveal">Carte dominante, avis polarises</h2>
          <div class="fig-wide reveal d1">
            <img src="../assets/figures/fig06_payments_reviews.png" alt="Paiements et avis" />
          </div>
          <div class="grid-2 reveal d2" style="flex:none;margin-top:24px;gap:24px;">
            <div class="box-alt" style="padding:22px 28px;font-size:24px;"><strong>78,3 % carte de credit</strong> (12,54 M / 16,01 M BRL). Boleto : 17,9 %.</div>
            <div class="box-red" style="padding:22px 28px;font-size:24px;"><strong>11,5 % avis 1 etoile.</strong> 57,8 % a 5 etoiles. Moyenne tiree a 4,09 / 5.</div>
          </div>
          <div class="footbar"><span>Olist E-Commerce BI</span><span>L3 BI · 2026–2027</span></div>
        </div>
      </section>

      <!-- SLIDE 10: RFM -->
      <section class="slide slide-grid" aria-label="RFM">
        <div class="inner">
          <div class="topbar"><span>09 / PAGE 2 : CLIENTS ET RFM</span><span class="idx">10 / 14</span></div>
          <h2 class="reveal">97 % des clients achetent une fois</h2>
          <div class="grid-fig">
            <div class="fig-box reveal d1"><img src="../assets/figures/fig04_rfm_segments.png" alt="Segments RFM" /></div>
            <div class="reveal d2" style="display:flex;flex-direction:column;gap:24px;">
              <div class="box" style="background:#0B0B0B;color:#fff;">
                <div class="big-l" style="color:var(--accent);">Clients uniques</div>
                <div class="big-v">93 358</div>
                <div class="big-s">Re-achat : 3,00 % (2 801)</div>
              </div>
              <div class="box">
                <ul class="swiss" style="margin:0;">
                  <li>Gros paniers = 7,69 M BRL</li>
                  <li class="hot">992 recurrents a risque</li>
                  <li>Cible CRM : 3 % vers 6 %</li>
                </ul>
              </div>
            </div>
          </div>
          <div class="footbar"><span>Olist E-Commerce BI</span><span>L3 BI · 2026–2027</span></div>
        </div>
      </section>

      <!-- SLIDE 11: PRODUITS & FRET -->
      <section class="slide slide-grid" aria-label="Produits">
        <div class="inner">
          <div class="topbar"><span>10 / PAGE 3 : PRODUITS ET FRET</span><span class="idx">11 / 14</span></div>
          <h2 class="reveal">Top categories et charge logistique</h2>
          <div class="fig-wide reveal d1">
            <img src="../assets/figures/fig02_top_categories.png" alt="Top categories" />
          </div>
          <p class="lead reveal d2" style="margin-top:20px;font-size:25px;">Health &amp; Beauty (1,23 M), Watches &amp; Gifts (1,17 M), Bed Bath &amp; Table (1,02 M). Meubles et maison : 18–19 % de fret vs 14,28 % moyen.</p>
          <div class="footbar"><span>Olist E-Commerce BI</span><span>L3 BI · 2026–2027</span></div>
        </div>
      </section>

      <!-- SLIDE 12: LOGISTIQUE -->
      <section class="slide slide-grid" aria-label="Logistique">
        <div class="inner">
          <div class="topbar"><span>11 / PAGE 4 : LOGISTIQUE ET DELAIS</span><span class="idx">12 / 14</span></div>
          <h2 class="reveal">Retards : note chute de 4,31 a 1,68 / 5</h2>
          <div class="grid-2 reveal d1" style="margin-top:20px;align-items:center;">
            <div class="fig-box"><img src="../assets/figures/fig03_delay_vs_review.png" alt="Retards vs avis" /></div>
            <div class="fig-box"><img src="../assets/figures/fig05_states_logistics.png" alt="Logistique par Etat" /></div>
          </div>
          <div class="box-red reveal d2" style="margin-top:20px;padding:18px 28px;font-size:24px;">
            <strong>Seuil critique :</strong> 1 a 3 j de retard = 3,29 / 5. Sao Paulo (38,3 % du CA) livre en 8,8 j ; Nord et Nordeste depassent 18 j.
          </div>
          <div class="footbar"><span>Olist E-Commerce BI</span><span>L3 BI · 2026–2027</span></div>
        </div>
      </section>

      <!-- SLIDE 13: BONUS FORECAST & MCP -->
      <section class="slide slide-grid" aria-label="Bonus">
        <div class="inner">
          <div class="topbar"><span>12 / BONUS : PREVISION ET AGENT MCP</span><span class="idx">13 / 14</span></div>
          <h2 class="reveal">Benchmark sans fuite : Naive et SES battent la tendance</h2>
          <div class="grid-fig">
            <div class="fig-box reveal d1"><img src="../assets/figures/fig07_forecast_ensemble.png" alt="Prevision" /></div>
            <div class="reveal d2" style="display:flex;flex-direction:column;gap:22px;">
              <div class="box">
                <div class="big-l">Test hold-out intact (WAPE)</div>
                <div class="mono" style="font-size:22px;line-height:1.75;">
                  Naive : <strong class="accent">{naive_w} %</strong><br/>
                  SES : {ses_w} %<br/>
                  Theta : {theta_w} %<br/>
                  Damped Holt : {holt_w} %<br/>
                  Ensemble_Top3_Val : {ens_w} % (Val {ens_v} %)<br/>
                  Seasonal Naive : {sn_w} %
                </div>
              </div>
              <div class="box" style="background:#0B0B0B;color:#fff;padding:24px 28px;">
                <div class="big-l" style="color:var(--accent);">Agent FastMCP type</div>
                <div style="font-size:22px;line-height:1.4;">8 outils Pydantic + SQL lecture seule. Zero fan-out. 7 questions verifiees.</div>
              </div>
            </div>
          </div>
          <div class="footbar"><span>Olist E-Commerce BI</span><span>L3 BI · 2026–2027</span></div>
        </div>
      </section>

      <!-- SLIDE 14: PLAN D'ACTION -->
      <section class="slide slide-ink" aria-label="Conclusion">
        <div class="inner">
          <div class="topbar"><span>13 / PLAN D'ACTION ET LIVRABLES</span><span class="idx">14 / 14</span></div>
          <h2 class="reveal" style="color:#FFFFFF;">4 actions prioritaires pour Olist</h2>
          <div class="grid-4 reveal d1" style="margin-top:44px;">
            <div class="box-dark hot">
              <span class="tag-blk tag-red">P1 · CRITIQUE</span>
              <h3 style="font-family:var(--font-display);font-size:30px;margin:20px 0 12px;">Alertes SLA</h3>
              <p style="font-size:22px;color:#D4D4D8;margin:0;line-height:1.45;">Micro-stocks hors Sudeste. Cible : -30 % de retards &gt; 3 j.</p>
            </div>
            <div class="box-dark">
              <span class="tag-blk" style="background:#fff;color:#0B0B0B;">P2 · ELEVEE</span>
              <h3 style="font-family:var(--font-display);font-size:30px;margin:20px 0 12px;">Relance J+30</h3>
              <p style="font-size:22px;color:#D4D4D8;margin:0;line-height:1.45;">Cibler gros acheteurs et 992 a risque. Re-achat : 3 % vers 6 %.</p>
            </div>
            <div class="box-dark">
              <span class="tag-blk" style="background:#fff;color:#0B0B0B;">P3 · MOYENNE</span>
              <h3 style="font-family:var(--font-display);font-size:30px;margin:20px 0 12px;">Scorecard</h3>
              <p style="font-size:22px;color:#D4D4D8;margin:0;line-height:1.45;">Suivi vendeurs mensuel. Alerte si retards &gt; 10 %.</p>
            </div>
            <div class="box-dark">
              <span class="tag-blk" style="background:#fff;color:#0B0B0B;">P4 · MOYENNE</span>
              <h3 style="font-family:var(--font-display);font-size:30px;margin:20px 0 12px;">Fret lourd</h3>
              <p style="font-size:22px;color:#D4D4D8;margin:0;line-height:1.45;">Renegocier tarifs categories &gt; 16 % de part fret.</p>
            </div>
          </div>
          <div class="box-red reveal d2" style="margin-top:44px;padding:26px 34px;font-size:24px;">
            <strong>Livrables :</strong> Olist_BI.pbip (export .pbix Windows) · 9 CSV bruts · rapport.pdf (LaTeX, 9 p.) · dashboard web · soutenance HTML.
          </div>
          <div class="footbar"><span>Aziz Tabakh · Wissal Jaaref · Ikbel Matmati</span><span>Questions ?</span></div>
        </div>
      </section>

    </div>
  </div>

  <!-- CONTROLS OUTSIDE STAGE -->
  <div class="deck-controls" aria-label="Navigation">
    <button id="prevBtn" type="button">PREV</button>
    <span id="counter">01 / 14</span>
    <button id="nextBtn" type="button">NEXT</button>
    <button id="editBtn" type="button">EDIT</button>
  </div>

  <script>
    const STAGE_W = 1920, STAGE_H = 1080;
    const stage = document.getElementById("stage");
    function fitStage() {{
      const k = Math.min(window.innerWidth / STAGE_W, window.innerHeight / STAGE_H);
      stage.style.transform = `translate(${{(window.innerWidth - STAGE_W * k) / 2}}px, ${{(window.innerHeight - STAGE_H * k) / 2}}px) scale(${{k}})`;
    }}
    window.addEventListener("resize", fitStage);
    fitStage();

    const slides = [...document.querySelectorAll(".slide")];
    const counter = document.getElementById("counter");
    const progress = document.getElementById("progressBar");
    let current = 0;

    function go(i) {{
      current = (i + slides.length) % slides.length;
      slides.forEach((s, k) => {{
        const on = k === current;
        s.classList.toggle("active", on);
        s.classList.toggle("visible", on);
      }});
      counter.textContent = `${{String(current + 1).padStart(2, "0")}} / ${{slides.length}}`;
      progress.style.width = `${{((current + 1) / slides.length) * 100}}%`;
    }}
    const startSlide = parseInt(window.location.hash.slice(1), 10);
    if (!isNaN(startSlide)) {{
      slides.forEach((s) => {{ s.style.transition = "none"; }});
      go(startSlide - 1);
      void stage.offsetWidth;
      setTimeout(() => slides.forEach((s) => {{ s.style.transition = ""; }}), 60);
    }} else {{
      go(0);
    }}
    window.addEventListener("hashchange", () => {{
      const h = parseInt(window.location.hash.slice(1), 10);
      if (!isNaN(h)) go(h - 1);
    }});

    document.getElementById("prevBtn").onclick = () => go(current - 1);
    document.getElementById("nextBtn").onclick = () => go(current + 1);

    let editing = false;
    function toggleEdit() {{
      editing = !editing;
      document.body.classList.toggle("editing", editing);
      document.querySelectorAll("h1, h2, h3, p, li, td").forEach((el) => {{
        el.setAttribute("data-editable", "");
        el.contentEditable = editing ? "true" : "false";
      }});
    }}
    document.getElementById("editBtn").onclick = toggleEdit;

    document.addEventListener("keydown", (e) => {{
      if (e.ctrlKey && e.key.toLowerCase() === "s" && editing) {{
        e.preventDefault();
        const blob = new Blob(["<!doctype html>\\n" + document.documentElement.outerHTML], {{ type: "text/html" }});
        const a = document.createElement("a");
        a.href = URL.createObjectURL(blob);
        a.download = "Olist_BI_Presentation.html";
        a.click();
        return;
      }}
      if (editing) return;
      if (e.key === "ArrowRight" || e.key === " " || e.key === "PageDown") {{ e.preventDefault(); go(current + 1); }}
      if (e.key === "ArrowLeft" || e.key === "PageUp") {{ e.preventDefault(); go(current - 1); }}
      if (e.key === "Home") go(0);
      if (e.key === "End") go(slides.length - 1);
      if (e.key.toLowerCase() === "e") toggleEdit();
    }});

    let tx = null;
    document.addEventListener("touchstart", (e) => {{ tx = e.touches[0].clientX; }}, {{ passive: true }});
    document.addEventListener("touchend", (e) => {{
      if (tx === null) return;
      const dx = e.changedTouches[0].clientX - tx;
      if (Math.abs(dx) > 45) go(dx < 0 ? current + 1 : current - 1);
      tx = null;
    }}, {{ passive: true }});
  </script>
</body>
</html>
"""
    OUT.write_text(html, encoding="utf-8")
    print(f"Wrote Swiss Modern presentation: {OUT} ({OUT.stat().st_size:,} B)")


if __name__ == "__main__":
    main()
