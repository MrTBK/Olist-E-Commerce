#!/usr/bin/env python3
"""Build self-contained interactive Olist BI portfolio web dashboard.

Reads dashboard/data/olist_dashboard_data.json and writes dashboard/index.html
with GSAP, Lenis, spotlight cards, asymmetrical Bento layout, interactive SVG
charts, region/year filtering, Forecast view, and AI Tool-Query Explorer.
"""

from __future__ import annotations

import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "dashboard" / "data" / "olist_dashboard_data.json"
OUT_PATH = ROOT / "dashboard" / "index.html"

HTML_TEMPLATE = """<!doctype html>
<html lang="fr">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Olist E-Commerce BI — Tableau de Bord Interactif</title>
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;500;600&display=swap" rel="stylesheet" />
  <script src="https://cdn.jsdelivr.net/npm/gsap@3.12.7/dist/gsap.min.js" defer></script>
  <script src="https://cdn.jsdelivr.net/npm/lenis@1.1.20/dist/lenis.min.js" defer></script>
  <style>
    :root {
      --bg: #f4f7fb;
      --bg-elev: #eef3f9;
      --surface: rgba(255, 255, 255, 0.9);
      --surface-solid: #ffffff;
      --border: rgba(15, 41, 66, 0.11);
      --border-hi: rgba(255, 255, 255, 0.95);
      --text: #0f2942;
      --text-body: #1e293b;
      --text-muted: #475569;
      --teal: #0e7c7b;
      --teal-soft: rgba(14, 124, 123, 0.12);
      --coral: #d95d39;
      --coral-soft: rgba(217, 93, 57, 0.12);
      --amber: #d97706;
      --sky: #3b82a6;
      --radius: 14px;
      --font-sans: "Plus Jakarta Sans", system-ui, -apple-system, sans-serif;
      --font-mono: "JetBrains Mono", ui-monospace, monospace;
    }

    * { box-sizing: border-box; }
    ::selection { background: rgba(14, 124, 123, 0.22); color: #0f2942; }
    ::-webkit-scrollbar { width: 8px; height: 8px; }
    ::-webkit-scrollbar-track { background: #eef3f9; }
    ::-webkit-scrollbar-thumb { background: rgba(15, 41, 66, 0.2); border-radius: 99px; }
    ::-webkit-scrollbar-thumb:hover { background: rgba(14, 124, 123, 0.55); }

    body {
      margin: 0;
      font-family: var(--font-sans);
      color: var(--text-body);
      background:
        radial-gradient(ellipse 65% 45% at 10% 0%, rgba(14, 124, 123, 0.08), transparent 65%),
        radial-gradient(ellipse 55% 40% at 90% 6%, rgba(59, 130, 166, 0.08), transparent 60%),
        var(--bg);
      min-height: 100vh;
      line-height: 1.5;
      -webkit-font-smoothing: antialiased;
    }

    .shell { max-width: 1380px; margin: 0 auto; padding: 28px 28px 64px; }

    header.topbar {
      display: flex;
      flex-wrap: wrap;
      align-items: flex-end;
      justify-content: space-between;
      gap: 20px;
      padding-bottom: 22px;
      border-bottom: 1px solid var(--border);
      margin-bottom: 22px;
    }
    .brand h1 {
      margin: 0;
      color: var(--text);
      font-size: clamp(1.55rem, 2.5vw, 2.25rem);
      font-weight: 800;
      letter-spacing: -0.028em;
      text-wrap: balance;
      line-height: 1.1;
    }
    .brand p {
      margin: 8px 0 0;
      color: var(--text-muted);
      font-size: 0.94rem;
      max-width: 62ch;
      text-wrap: pretty;
    }

    .controls { display: flex; flex-wrap: wrap; align-items: center; gap: 10px; }
    .select-wrap {
      display: flex; align-items: center; gap: 8px;
      background: var(--surface); border: 1px solid var(--border);
      border-radius: 10px; padding: 7px 12px;
      backdrop-filter: blur(12px);
    }
    .select-wrap label { font-size: 0.78rem; color: var(--text-muted); font-weight: 600; }
    select {
      background: transparent; border: none; color: var(--text);
      font-family: var(--font-sans); font-size: 0.84rem; font-weight: 600;
      cursor: pointer; outline: none;
    }
    select option { background: #ffffff; color: var(--text); }

    nav.tabs {
      display: flex; flex-wrap: wrap; gap: 8px;
      margin-bottom: 22px;
    }
    .tab-btn {
      background: rgba(255, 255, 255, 0.82);
      border: 1px solid var(--border);
      color: var(--text-muted);
      font-family: var(--font-sans);
      font-size: 0.86rem; font-weight: 600;
      padding: 9px 16px; border-radius: 999px;
      cursor: pointer;
      transition: background 180ms ease, color 180ms ease, border-color 180ms ease, transform 120ms ease;
    }
    .tab-btn:hover { color: var(--text); border-color: rgba(14, 124, 123, 0.45); background: #ffffff; }
    .tab-btn:active { transform: scale(0.98); }
    .tab-btn[aria-selected="true"] {
      background: var(--teal-soft);
      border-color: rgba(14, 124, 123, 0.55);
      color: #0a5b5a;
    }

    .panel { display: none; }
    .panel.active { display: block; }

    .bento {
      display: grid;
      grid-template-columns: repeat(12, minmax(0, 1fr));
      gap: 16px;
    }
    .col-2 { grid-column: span 2; }
    .col-3 { grid-column: span 3; }
    .col-4 { grid-column: span 4; }
    .col-5 { grid-column: span 5; }
    .col-6 { grid-column: span 6; }
    .col-7 { grid-column: span 7; }
    .col-8 { grid-column: span 8; }
    .col-12 { grid-column: span 12; }

    @media (max-width: 1024px) {
      .col-2, .col-3, .col-4, .col-5, .col-7, .col-8 { grid-column: span 6; }
    }
    @media (max-width: 680px) {
      .shell { padding: 18px 14px 48px; }
      .col-2, .col-3, .col-4, .col-5, .col-6, .col-7, .col-8 { grid-column: span 12; }
    }

    .card {
      position: relative;
      overflow: hidden;
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 20px;
      backdrop-filter: blur(14px);
      box-shadow: inset 0 1px 0 var(--border-hi), 0 8px 24px rgba(15, 41, 66, 0.06);
      transition: border-color 200ms ease, transform 140ms ease, box-shadow 200ms ease;
    }
    .card::before {
      content: "";
      position: absolute;
      inset: 0;
      pointer-events: none;
      background: radial-gradient(360px circle at var(--mouse-x, 50%) var(--mouse-y, 50%), rgba(14, 124, 123, 0.08), transparent 55%);
      opacity: 0;
      transition: opacity 220ms ease;
    }
    .card:hover { border-color: rgba(14, 124, 123, 0.3); box-shadow: inset 0 1px 0 var(--border-hi), 0 12px 28px rgba(15, 41, 66, 0.09); }
    .card:hover::before { opacity: 1; }
    .card:active { transform: scale(0.996); }

    .card h2 {
      margin: 0 0 4px;
      color: var(--text);
      font-size: 1rem;
      font-weight: 700;
      letter-spacing: -0.015em;
    }
    .card .sub {
      margin: 0 0 16px;
      font-size: 0.8rem;
      color: var(--text-muted);
    }

    .kpi-label {
      font-size: 0.8rem;
      color: var(--text-muted);
      font-weight: 600;
      margin-bottom: 10px;
    }
    .kpi-val {
      font-family: var(--font-mono);
      font-size: clamp(1.22rem, 1.62vw, 1.62rem);
      font-weight: 600;
      letter-spacing: -0.025em;
      font-variant-numeric: tabular-nums;
      white-space: nowrap;
      color: var(--text);
    }
    .kpi-foot {
      margin-top: 8px;
      font-size: 0.78rem;
      color: var(--text-muted);
      font-variant-numeric: tabular-nums;
    }
    .pos { color: #0a5b5a; font-weight: 600; }
    .neg { color: #b23a1d; font-weight: 600; }

    .chart-box { width: 100%; min-height: 240px; position: relative; }
    .chart-box svg { width: 100%; height: auto; display: block; overflow: visible; }

    .tooltip {
      position: fixed;
      pointer-events: none;
      background: rgba(255, 255, 255, 0.98);
      border: 1px solid rgba(14, 124, 123, 0.35);
      border-radius: 10px;
      padding: 9px 12px;
      font-size: 0.78rem;
      color: var(--text-body);
      font-variant-numeric: tabular-nums;
      box-shadow: 0 12px 28px rgba(15, 41, 66, 0.14);
      z-index: 999;
      opacity: 0;
      transition: opacity 120ms ease;
      max-width: 240px;
    }
    .tooltip strong { display: block; margin-bottom: 3px; color: #0e7c7b; }

    table {
      width: 100%;
      border-collapse: collapse;
      font-size: 0.82rem;
      font-variant-numeric: tabular-nums;
    }
    th, td {
      padding: 9px 10px;
      text-align: left;
      border-bottom: 1px solid #e2e8f0;
    }
    th {
      color: var(--text-muted);
      font-weight: 600;
      font-size: 0.76rem;
      white-space: nowrap;
    }
    td.num, th.num { text-align: right; font-family: var(--font-mono); font-size: 0.79rem; }
    tbody tr:hover { background: rgba(15, 41, 66, 0.03); }
    .table-scroll { overflow-x: auto; }

    .pill {
      display: inline-block;
      padding: 2px 8px;
      border-radius: 999px;
      font-size: 0.72rem;
      font-weight: 600;
      font-variant-numeric: tabular-nums;
    }
    .pill-ok { background: var(--teal-soft); color: #0a5b5a; }
    .pill-bad { background: var(--coral-soft); color: #b23a1d; }
    .pill-warn { background: rgba(217, 119, 6, 0.14); color: #92400e; }

    .tool-btn {
      background: #ffffff;
      border: 1px solid var(--border);
      color: var(--text);
      border-radius: 10px;
      padding: 10px 13px;
      text-align: left;
      cursor: pointer;
      font-family: var(--font-sans);
      font-size: 0.83rem;
      width: 100%;
      transition: border-color 150ms ease, background 150ms ease, transform 120ms ease;
    }
    .tool-btn:hover { border-color: var(--teal); background: rgba(14, 124, 123, 0.06); }
    .tool-btn:active { transform: scale(0.985); }
    .tool-btn code { display: block; font-family: var(--font-mono); font-size: 0.73rem; color: #0e7c7b; margin-top: 3px; }
    pre.json-out {
      margin: 0;
      padding: 14px;
      background: #f1f5f9;
      border: 1px solid #cbd5e1;
      border-radius: 10px;
      font-family: var(--font-mono);
      font-size: 0.76rem;
      color: #1e293b;
      overflow-x: auto;
      max-height: 360px;
      line-height: 1.5;
    }
    .btn-stack { display: flex; flex-direction: column; gap: 9px; }

    footer {
      margin-top: 36px;
      padding-top: 18px;
      border-top: 1px solid var(--border);
      display: flex; flex-wrap: wrap; justify-content: space-between; gap: 10px;
      font-size: 0.78rem; color: var(--text-muted);
    }
  </style>
</head>
<body>
  <div class="shell">
    <header class="topbar">
      <div class="brand">
        <h1>Olist E-Commerce Intelligence</h1>
        <p>Solution decisionnelle Power BI et apercu web interactif sur 99 441 commandes bresiliennes (2016-2018), entrepot en constellation SQLite et benchmark previsionnel sans fuite de donnees.</p>
      </div>
      <div class="controls">
        <div class="select-wrap">
          <label for="regionFilter">Region</label>
          <select id="regionFilter">
            <option value="ALL">Toutes les regions</option>
          </select>
        </div>
        <div class="select-wrap">
          <label for="yearFilter">Periode</label>
          <select id="yearFilter">
            <option value="ALL">2017 - 2018 (complet)</option>
            <option value="2017">Annee 2017</option>
            <option value="2018">Annee 2018 (janv.-aout)</option>
          </select>
        </div>
      </div>
    </header>

    <nav class="tabs" role="tablist" aria-label="Pages analytiques">
      <button class="tab-btn" role="tab" aria-selected="true" data-tab="exec">Vue Executive</button>
      <button class="tab-btn" role="tab" aria-selected="false" data-tab="cust">Clients et RFM</button>
      <button class="tab-btn" role="tab" aria-selected="false" data-tab="prod">Produits et Vendeurs</button>
      <button class="tab-btn" role="tab" aria-selected="false" data-tab="log">Logistique et Delais</button>
      <button class="tab-btn" role="tab" aria-selected="false" data-tab="fc">Previsions et Agent MCP</button>
      <button class="tab-btn" role="tab" aria-selected="false" data-tab="dq">Qualite des Donnees</button>
    </nav>

    <section id="panel-exec" class="panel active" role="tabpanel">
      <div class="bento">
        <div class="card col-4">
          <div class="kpi-label">Chiffre d'affaires livre (GMV)</div>
          <div class="kpi-val" id="kpiGmv">-</div>
          <div class="kpi-foot" id="kpiGmvSub">-</div>
        </div>
        <div class="card col-2">
          <div class="kpi-label">Commandes livrees</div>
          <div class="kpi-val" id="kpiOrders">-</div>
          <div class="kpi-foot">96 470 avec date</div>
        </div>
        <div class="card col-2">
          <div class="kpi-label">Clients uniques</div>
          <div class="kpi-val" id="kpiCust">-</div>
          <div class="kpi-foot" id="kpiRepeat">-</div>
        </div>
        <div class="card col-2">
          <div class="kpi-label">Panier moyen</div>
          <div class="kpi-val" id="kpiAov">-</div>
          <div class="kpi-foot">HT hors fret</div>
        </div>
        <div class="card col-2">
          <div class="kpi-label">Score moyen avis</div>
          <div class="kpi-val" id="kpiReview">-</div>
          <div class="kpi-foot">99 224 avis</div>
        </div>

        <div class="card col-8">
          <h2>Evolution mensuelle du chiffre d'affaires livre</h2>
          <p class="sub">Mois complets (janv. 2017 a aout 2018) avec moyenne mobile 3 mois et pic Black Friday.</p>
          <div class="chart-box" id="chartMonthlyGmv"></div>
        </div>
        <div class="card col-4">
          <h2>Paiements enregistres</h2>
          <p class="sub">Tous statuts : 16,01 M BRL (inclut 162,6 k BRL sur 775 commandes sans article).</p>
          <div class="chart-box" id="chartPayments"></div>
        </div>

        <div class="card col-4">
          <h2>Contribution par macro-categorie</h2>
          <p class="sub">CA produits livre (BRL) par famille.</p>
          <div class="chart-box" id="chartMacroCat"></div>
        </div>
        <div class="card col-4">
          <h2>Distribution des statuts</h2>
          <p class="sub">99 441 commandes brutes (2016-2018).</p>
          <div class="chart-box" id="chartOrderStatus"></div>
        </div>
        <div class="card col-4">
          <h2>Performance par macro-region</h2>
          <p class="sub">Concentration geographique des commandes et du CA.</p>
          <div class="table-scroll" id="tableRegions"></div>
        </div>
      </div>
    </section>

    <section id="panel-cust" class="panel" role="tabpanel">
      <div class="bento">
        <div class="card col-8">
          <h2>Segmentation RFM des clients uniques livres</h2>
          <p class="sub">Recence, frequence et montant monetaires calcules sur 93 358 clients uniques.</p>
          <div class="chart-box" id="chartRfm"></div>
        </div>
        <div class="card col-8">
          <h2>Distribution des notes clients</h2>
          <p class="sub">Tous avis (99 224, moy. 4,09/5). Commandes livrees seules : 96 361 avis, moy. 4,16/5.</p>
          <div class="chart-box" id="chartReviewDist"></div>
        </div>
        <div class="card col-4">
          <h2>Nouveaux vs Recurrents</h2>
          <p class="sub">Sur 93 358 clients uniques livres (identifiant customer_unique_id).</p>
          <div class="chart-box" id="chartNewRepeat"></div>
        </div>
        <div class="card col-12">
          <h2>Synthese detaillee par segment RFM</h2>
          <p class="sub">Lecture rapide des volumes, paniers moyens et recence moyenne pour cibler la retention.</p>
          <div class="table-scroll" id="tableRfm"></div>
        </div>
      </div>
    </section>

    <section id="panel-prod" class="panel" role="tabpanel">
      <div class="bento">
        <div class="card col-7">
          <h2>Top 12 categories produits (GMV livre)</h2>
          <p class="sub">Classement par chiffre d'affaires HT en BRL avec part du fret dans la valeur brute.</p>
          <div class="chart-box" id="chartTopCats"></div>
        </div>
        <div class="card col-5">
          <h2>Poids du fret par categorie</h2>
          <p class="sub">Moyenne marketplace : 14,28% de la valeur brute.</p>
          <div class="chart-box" id="chartCatFreight"></div>
        </div>
        <div class="card col-12">
          <h2>Top 12 vendeurs par chiffre d'affaires livre</h2>
          <p class="sub">Identifiant anonymise (8 premiers caracteres), ville, Etat, volume, taux de retard et note moyenne.</p>
          <div class="table-scroll" id="tableSellers"></div>
        </div>
      </div>
    </section>

    <section id="panel-log" class="panel" role="tabpanel">
      <div class="bento">
        <div class="card col-7">
          <h2>Impact direct des retards sur le score moyen d'avis</h2>
          <p class="sub">Les commandes livrees tres en avance atteignent plus de 4,3/5 contre moins de 2,0/5 au-dela de 7 jours de retard.</p>
          <div class="chart-box" id="chartDelayReview"></div>
        </div>
        <div class="card col-5">
          <h2>Evolution mensuelle du taux de retard (%)</h2>
          <p class="sub">Pics logistiques en fevrier et mars 2018 lies aux delais transporteurs.</p>
          <div class="chart-box" id="chartLateTrend"></div>
        </div>
        <div class="card col-12">
          <h2>Performance logistique par Etat bresilien</h2>
          <p class="sub">Filtree par la region selectionnee en haut de page.</p>
          <div class="table-scroll" id="tableStates"></div>
        </div>
      </div>
    </section>

    <section id="panel-fc" class="panel" role="tabpanel">
      <div class="bento">
        <div class="card col-7">
          <h2>Benchmark sans fuite de donnees (Validation vs Test hold-out vs 6 mois)</h2>
          <p class="sub">Validation 2018-01..04 (jaune) choisit les poids ; Test hold-out 2018-05..08 (bleu) evalue sans biais : Naive 4,71 %, SES 5,22 %, Theta 9,13 %, Ensemble_Top3_Val 14,86 % WAPE.</p>
          <div class="chart-box" id="chartForecast"></div>
        </div>
        <div class="card col-5">
          <h2>Comparaison des 8 modeles + ensembles</h2>
          <p class="sub">Classement sur Test hold-out intact (WAPE / MAPE). Les modeles de tendance surestiment le plateau 2018.</p>
          <div class="table-scroll" id="tableForecastModels"></div>
        </div>
        <div class="card col-5">
          <h2>Explorateur d'outils FastMCP (SQL lecture seule)</h2>
          <p class="sub">Simulation des 7 questions metier exposees par ai_agent/mcp_server.py sur olist_dw.sqlite (zero fan-out).</p>
          <div class="btn-stack" id="toolButtons">
            <button class="tool-btn" data-tool="kpi">Resume KPI executif<code>get_kpi_summary()</code></button>
            <button class="tool-btn" data-tool="cat">Top 5 categories produits<code>get_revenue_by_dimension(dimension="category", top_n=5)</code></button>
            <button class="tool-btn" data-tool="delay">Impact retards sur les avis<code>get_logistics_performance(group_by="delay_bucket")</code></button>
            <button class="tool-btn" data-tool="repeat">Taux de recurrence client<code>get_repeat_customer_metrics()</code></button>
            <button class="tool-btn" data-tool="seller">Vendeurs les plus en retard<code>get_seller_performance(min_orders=50, sort_by="late_rate_desc")</code></button>
            <button class="tool-btn" data-tool="forecast">Previsions 6 mois (Ensemble_Top3_Val)<code>get_forecast_metrics(model_name="Ensemble_Top3_Val")</code></button>
            <button class="tool-btn" data-tool="dq">Resume qualite des donnees<code>get_data_quality_summary()</code></button>
          </div>
        </div>
        <div class="card col-7">
          <h2>Reponse JSON deterministe</h2>
          <p class="sub">Les chiffres proviennent de requetes SQL parametrees, sans arithmetique LLM.</p>
          <pre class="json-out" id="toolOutput">Cliquez sur un outil a gauche pour afficher sa reponse JSON reelle.</pre>
        </div>
      </div>
    </section>

    <section id="panel-dq" class="panel" role="tabpanel">
      <div class="bento">
        <div class="card col-3">
          <div class="kpi-label">Lignes sources brutes (9 CSV)</div>
          <div class="kpi-val" id="dqSourceRows">-</div>
          <div class="kpi-foot">Sources Olist non modifiees</div>
        </div>
        <div class="card col-3">
          <div class="kpi-label">Violations PK / FK</div>
          <div class="kpi-val"><span class="pos">0 / 0</span></div>
          <div class="kpi-foot">11 tables, 8 jointures verifiees</div>
        </div>
        <div class="card col-3">
          <div class="kpi-label">Ecart reconciliation CA / fret</div>
          <div class="kpi-val"><span class="pos">0,00 BRL</span></div>
          <div class="kpi-foot">CSV brut = SQLite = JSON</div>
        </div>
        <div class="card col-3">
          <div class="kpi-label">Commandes livrees sans date</div>
          <div class="kpi-val" id="dqMissingDates">-</div>
          <div class="kpi-foot">Exclues des delais, gardees en CA</div>
        </div>

        <div class="card col-6">
          <h2>Controles d'integrite et anomalies traitees</h2>
          <p class="sub">Distinction source brute vs entrepot nettoye (aucune suppression silencieuse).</p>
          <div class="table-scroll" id="tableDqChecks"></div>
        </div>
        <div class="card col-6">
          <h2>Volumetrie sources brutes vs tables entrepot</h2>
          <p class="sub">Tracabilite complete ETL (src/etl_pipeline.py).</p>
          <div class="table-scroll" id="tableDqVolumes"></div>
        </div>
      </div>
    </section>

    <footer>
      <span>Projet universitaire et portfolio (3 membres) — Source officielle : olist/work-at-olist-data</span>
      <span>Reconciliation SQLite / CSV / DAX verifiee (&lt; 0,01 BRL)</span>
    </footer>
  </div>

  <div class="tooltip" id="tooltip"></div>

  <script>
    const DATA = __DASHBOARD_DATA__;

    const fmtBRL = (v) => new Intl.NumberFormat("fr-FR", { maximumFractionDigits: 0 }).format(v) + " BRL";
    const fmtBRL2 = (v) => new Intl.NumberFormat("fr-FR", { minimumFractionDigits: 2, maximumFractionDigits: 2 }).format(v) + " BRL";
    const fmtInt = (v) => new Intl.NumberFormat("fr-FR").format(Math.round(v));
    const fmtPct = (v) => new Intl.NumberFormat("fr-FR", { minimumFractionDigits: 1, maximumFractionDigits: 2 }).format(v) + " %";
    const escapeHtml = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

    const tip = document.getElementById("tooltip");
    function showTip(ev, title, lines) {
      tip.innerHTML = "<strong>" + escapeHtml(title) + "</strong>" + lines.map((l) => "<div>" + escapeHtml(l) + "</div>").join("");
      tip.style.opacity = "1";
      const x = Math.min(window.innerWidth - 260, ev.clientX + 14);
      const y = Math.min(window.innerHeight - 120, ev.clientY + 14);
      tip.style.left = x + "px";
      tip.style.top = y + "px";
    }
    function hideTip() { tip.style.opacity = "0"; }

    function svgEl(tag, attrs = {}) {
      const el = document.createElementNS("http://www.w3.org/2000/svg", tag);
      for (const [k, v] of Object.entries(attrs)) el.setAttribute(k, v);
      return el;
    }

    function populateRegionFilter() {
      const sel = document.getElementById("regionFilter");
      DATA.regions.forEach((r) => {
        const opt = document.createElement("option");
        opt.value = r.region;
        opt.textContent = r.region;
        sel.appendChild(opt);
      });
    }

    function getFilteredMonthly() {
      const yr = document.getElementById("yearFilter").value;
      if (yr === "ALL") return DATA.monthly;
      return DATA.monthly.filter((d) => d.month.startsWith(yr));
    }

    function getFilteredStates() {
      const reg = document.getElementById("regionFilter").value;
      if (reg === "ALL") return DATA.states;
      return DATA.states.filter((s) => s.region === reg);
    }

    function renderKpis() {
      const reg = document.getElementById("regionFilter").value;
      const k = DATA.kpi;
      if (reg === "ALL") {
        document.getElementById("kpiGmv").textContent = (k.gmv_delivered_brl / 1e6).toFixed(2).replace(".", ",") + " M BRL";
        document.getElementById("kpiGmvSub").innerHTML = `<span class="pos">+${k.yoy_jan_aug_growth_pct.toFixed(1).replace(".", ",")}%</span> YoY janv.-aout 2018`;
        document.getElementById("kpiOrders").textContent = fmtInt(k.orders_delivered_status);
        document.getElementById("kpiCust").textContent = fmtInt(k.unique_customers_delivered);
        document.getElementById("kpiRepeat").textContent = fmtPct(k.repeat_rate_delivered_pct) + " recurrents";
        document.getElementById("kpiAov").textContent = k.aov_delivered_brl.toFixed(2).replace(".", ",") + " BRL";
        document.getElementById("kpiReview").textContent = k.avg_review_score.toFixed(2).replace(".", ",") + " / 5";
      } else {
        const r = DATA.regions.find((x) => x.region === reg);
        document.getElementById("kpiGmv").textContent = (r.gmv / 1e6).toFixed(2).replace(".", ",") + " M BRL";
        document.getElementById("kpiGmvSub").textContent = `Region ${r.region} (toutes annees)`;
        document.getElementById("kpiOrders").textContent = fmtInt(r.orders);
        document.getElementById("kpiCust").textContent = "~" + fmtInt(r.orders * 0.97);
        document.getElementById("kpiRepeat").textContent = fmtPct(r.late_pct) + " retards";
        document.getElementById("kpiAov").textContent = (r.gmv / r.orders).toFixed(2).replace(".", ",") + " BRL";
        document.getElementById("kpiReview").textContent = r.avg_score.toFixed(2).replace(".", ",") + " / 5";
      }
    }

    function drawBarLineMonthly(containerId, rows) {
      const box = document.getElementById(containerId);
      box.innerHTML = "";
      const W = 760, H = 265, pad = { l: 56, r: 22, t: 18, b: 48 };
      const svg = svgEl("svg", { viewBox: `0 0 ${W} ${H}` });
      const maxGmv = Math.max(...rows.map((r) => r.gmv)) * 1.15;
      const plotW = W - pad.l - pad.r, plotH = H - pad.t - pad.b;

      for (let i = 0; i <= 4; i++) {
        const y = pad.t + plotH - (i / 4) * plotH;
        svg.appendChild(svgEl("line", { x1: pad.l, y1: y, x2: W - pad.r, y2: y, stroke: "rgba(15,41,66,0.10)", "stroke-dasharray": "4 4" }));
        const t = svgEl("text", { x: pad.l - 8, y: y + 4, fill: "#64748b", "font-size": "10", "text-anchor": "end", "font-family": "JetBrains Mono, monospace" });
        t.textContent = Math.round((maxGmv * i) / 4000) + "k";
        svg.appendChild(t);
      }

      const step = plotW / rows.length;
      const bw = Math.max(8, step * 0.62);
      const pts = [];
      rows.forEach((r, idx) => {
        const x = pad.l + idx * step + (step - bw) / 2;
        const h = (r.gmv / maxGmv) * plotH;
        const y = pad.t + plotH - h;
        const col = r.month === "2017-11" ? "#0e7c7b" : "#3b82a6";
        const rect = svgEl("rect", { x, y, width: bw, height: h, rx: 4, fill: col, "fill-opacity": r.month === "2017-11" ? "0.95" : "0.84", style: "cursor:pointer" });
        rect.addEventListener("mousemove", (e) => showTip(e, r.month, ["CA livre : " + fmtBRL(r.gmv), "Commandes : " + fmtInt(r.orders), "Retards : " + fmtPct(r.late_pct)]));
        rect.addEventListener("mouseleave", hideTip);
        svg.appendChild(rect);

        const ma = rows.slice(Math.max(0, idx - 2), idx + 1).reduce((a, b) => a + b.gmv, 0) / Math.min(3, idx + 1);
        pts.push(`${pad.l + idx * step + step / 2},${pad.t + plotH - (ma / maxGmv) * plotH}`);

        if (rows.length <= 12 || idx % 2 === 0 || idx === rows.length - 1) {
          const xl = svgEl("text", { x: pad.l + idx * step + step / 2, y: H - pad.b + 16, fill: "#64748b", "font-size": "9.5", "text-anchor": "middle", transform: `rotate(-28 ${pad.l + idx * step + step / 2} ${H - pad.b + 16})` });
          xl.textContent = r.month;
          svg.appendChild(xl);
        }
      });
      svg.appendChild(svgEl("polyline", { points: pts.join(" "), fill: "none", stroke: "#d95d39", "stroke-width": "2.4", "stroke-linecap": "round", "stroke-linejoin": "round" }));
      box.appendChild(svg);
    }

    function drawHBar(containerId, items, labelKey, valKey, fmtVal, colorFn) {
      const box = document.getElementById(containerId);
      box.innerHTML = "";
      const rowH = 26, padL = 165, padR = 76, W = 620, H = Math.max(200, items.length * rowH + 20);
      const maxV = Math.max(...items.map((d) => d[valKey])) * 1.08;
      const plotW = W - padL - padR;
      const svg = svgEl("svg", { viewBox: `0 0 ${W} ${H}` });
      items.forEach((d, i) => {
        const y = 10 + i * rowH;
        const lbl = svgEl("text", { x: padL - 10, y: y + 14, fill: "#334155", "font-size": "10.5", "text-anchor": "end" });
        const rawLabel = String(d[labelKey]).replace(/_/g, " ");
        lbl.textContent = rawLabel.length > 23 ? rawLabel.slice(0, 22) + "..." : rawLabel;
        svg.appendChild(lbl);

        const w = Math.max(2, (d[valKey] / maxV) * plotW);
        const rect = svgEl("rect", { x: padL, y: y + 3, width: w, height: 15, rx: 4, fill: colorFn(d, i), style: "cursor:pointer" });
        rect.addEventListener("mousemove", (e) => showTip(e, rawLabel, [fmtVal(d[valKey])]));
        rect.addEventListener("mouseleave", hideTip);
        svg.appendChild(rect);

        const vt = svgEl("text", { x: padL + w + 7, y: y + 14, fill: "#0f2942", "font-size": "9.8", "font-weight": "600", "font-family": "JetBrains Mono, monospace" });
        vt.textContent = fmtVal(d[valKey]);
        svg.appendChild(vt);
      });
      box.appendChild(svg);
    }

    function drawDonut(containerId, items) {
      const box = document.getElementById(containerId);
      box.innerHTML = "";
      const filtered = items.filter((i) => i.total > 0);
      const total = filtered.reduce((a, b) => a + b.total, 0);
      const colors = ["#0e7c7b", "#3b82a6", "#e09f3e", "#d95d39"];
      const W = 380, H = 250, cx = 110, cy = 120, R = 82, r = 50;
      const svg = svgEl("svg", { viewBox: `0 0 ${W} ${H}` });
      let angle = -Math.PI / 2;
      filtered.forEach((d, idx) => {
        const slice = (d.total / total) * Math.PI * 2;
        const a2 = angle + slice;
        const x1 = cx + R * Math.cos(angle), y1 = cy + R * Math.sin(angle);
        const x2 = cx + R * Math.cos(a2), y2 = cy + R * Math.sin(a2);
        const x3 = cx + r * Math.cos(a2), y3 = cy + r * Math.sin(a2);
        const x4 = cx + r * Math.cos(angle), y4 = cy + r * Math.sin(angle);
        const large = slice > Math.PI ? 1 : 0;
        const p = svgEl("path", {
          d: `M ${x1} ${y1} A ${R} ${R} 0 ${large} 1 ${x2} ${y2} L ${x3} ${y3} A ${r} ${r} 0 ${large} 0 ${x4} ${y4} Z`,
          fill: colors[idx % colors.length],
          stroke: "#ffffff",
          "stroke-width": "2.2",
          style: "cursor:pointer",
        });
        const pct = (d.total / total) * 100;
        p.addEventListener("mousemove", (e) => showTip(e, d.method, [fmtBRL(d.total), fmtPct(pct), "Mensualites moy. : " + d.avg_inst]));
        p.addEventListener("mouseleave", hideTip);
        svg.appendChild(p);
        angle = a2;

        const ly = 56 + idx * 36;
        svg.appendChild(svgEl("rect", { x: 215, y: ly, width: 11, height: 11, rx: 3, fill: colors[idx % colors.length] }));
        const lt = svgEl("text", { x: 233, y: ly + 9, fill: "#0f2942", "font-size": "11", "font-weight": "600" });
        lt.textContent = d.method;
        svg.appendChild(lt);
        const ls = svgEl("text", { x: 233, y: ly + 23, fill: "#64748b", "font-size": "10", "font-family": "JetBrains Mono, monospace" });
        ls.textContent = fmtPct(pct) + " · " + (d.total / 1e6).toFixed(2) + "M";
        svg.appendChild(ls);
      });
      const ct = svgEl("text", { x: cx, y: cy - 2, fill: "#0f2942", "font-size": "14", "font-weight": "700", "text-anchor": "middle", "font-family": "JetBrains Mono, monospace" });
      ct.textContent = (total / 1e6).toFixed(1) + "M";
      svg.appendChild(ct);
      const cs = svgEl("text", { x: cx, y: cy + 14, fill: "#64748b", "font-size": "10", "text-anchor": "middle" });
      cs.textContent = "BRL total";
      svg.appendChild(cs);
      box.appendChild(svg);
    }

    function drawDelayReviewChart() {
      const box = document.getElementById("chartDelayReview");
      box.innerHTML = "";
      const rows = DATA.delay_review;
      const W = 680, H = 270, pad = { l: 48, r: 46, t: 22, b: 56 };
      const plotW = W - pad.l - pad.r, plotH = H - pad.t - pad.b;
      const maxOrd = Math.max(...rows.map((r) => r.orders)) * 1.15;
      const svg = svgEl("svg", { viewBox: `0 0 ${W} ${H}` });
      const step = plotW / rows.length;
      const pts = [];
      rows.forEach((r, i) => {
        const bw = step * 0.56;
        const x = pad.l + i * step + (step - bw) / 2;
        const h = (r.orders / maxOrd) * plotH;
        const rect = svgEl("rect", { x, y: pad.t + plotH - h, width: bw, height: h, rx: 4, fill: "rgba(59,130,166,0.22)", style: "cursor:pointer" });
        rect.addEventListener("mousemove", (e) => showTip(e, r.bucket, ["Commandes : " + fmtInt(r.orders), "Score moyen : " + r.avg_score + "/5", "Detracteurs (1-2*) : " + r.detractors_pct + "%"]));
        rect.addEventListener("mouseleave", hideTip);
        svg.appendChild(rect);

        const cx = pad.l + i * step + step / 2;
        const sy = pad.t + plotH - ((r.avg_score - 1) / 4.2) * plotH;
        pts.push(`${cx},${sy}`);

        const lbl = svgEl("text", { x: cx, y: H - pad.b + 16, fill: "#64748b", "font-size": "9", "text-anchor": "middle" });
        lbl.textContent = r.bucket.split(" (")[0].slice(0, 14);
        svg.appendChild(lbl);
      });
      svg.appendChild(svgEl("polyline", { points: pts.join(" "), fill: "none", stroke: "#d95d39", "stroke-width": "2.6" }));
      rows.forEach((r, i) => {
        const cx = pad.l + i * step + step / 2;
        const sy = pad.t + plotH - ((r.avg_score - 1) / 4.2) * plotH;
        const c = svgEl("circle", { cx, cy: sy, r: 5.5, fill: "#d95d39", stroke: "#ffffff", "stroke-width": "2" });
        c.addEventListener("mousemove", (e) => showTip(e, r.bucket, ["Score : " + r.avg_score + "/5", "Detracteurs : " + r.detractors_pct + "%"]));
        c.addEventListener("mouseleave", hideTip);
        svg.appendChild(c);
        const vt = svgEl("text", { x: cx, y: sy - 10, fill: "#0f2942", "font-size": "10", "font-weight": "700", "text-anchor": "middle", "font-family": "JetBrains Mono, monospace" });
        vt.textContent = r.avg_score.toFixed(2);
        svg.appendChild(vt);
      });
      box.appendChild(svg);
    }

    function drawLateTrendChart(rows) {
      const box = document.getElementById("chartLateTrend");
      box.innerHTML = "";
      const W = 460, H = 270, pad = { l: 42, r: 16, t: 22, b: 48 };
      const plotW = W - pad.l - pad.r, plotH = H - pad.t - pad.b;
      const maxP = Math.max(...rows.map((r) => r.late_pct)) * 1.18;
      const svg = svgEl("svg", { viewBox: `0 0 ${W} ${H}` });
      for (let i = 0; i <= 4; i++) {
        const y = pad.t + plotH - (i / 4) * plotH;
        svg.appendChild(svgEl("line", { x1: pad.l, y1: y, x2: W - pad.r, y2: y, stroke: "rgba(15,41,66,0.10)", "stroke-dasharray": "4 4" }));
        const t = svgEl("text", { x: pad.l - 6, y: y + 4, fill: "#64748b", "font-size": "9.5", "text-anchor": "end", "font-family": "JetBrains Mono, monospace" });
        t.textContent = ((maxP * i) / 4).toFixed(0) + "%";
        svg.appendChild(t);
      }
      const pts = rows.map((r, i) => {
        const x = pad.l + (i / Math.max(1, rows.length - 1)) * plotW;
        const y = pad.t + plotH - (r.late_pct / maxP) * plotH;
        return `${x},${y}`;
      });
      svg.appendChild(svgEl("polyline", { points: pts.join(" "), fill: "none", stroke: "#d97706", "stroke-width": "2.4" }));
      rows.forEach((r, i) => {
        const x = pad.l + (i / Math.max(1, rows.length - 1)) * plotW;
        const y = pad.t + plotH - (r.late_pct / maxP) * plotH;
        const c = svgEl("circle", { cx: x, cy: y, r: 3.8, fill: r.late_pct >= 10 ? "#d95d39" : "#d97706", stroke: "#ffffff", "stroke-width": "1.2", style: "cursor:pointer" });
        c.addEventListener("mousemove", (e) => showTip(e, r.month, ["Taux de retard : " + fmtPct(r.late_pct), "Delai moyen : " + r.avg_days + " j"]));
        c.addEventListener("mouseleave", hideTip);
        svg.appendChild(c);
        if (i % 4 === 0 || i === rows.length - 1) {
          const xl = svgEl("text", { x, y: H - pad.b + 16, fill: "#64748b", "font-size": "9", "text-anchor": "middle" });
          xl.textContent = r.month;
          svg.appendChild(xl);
        }
      });
      box.appendChild(svg);
    }

    function drawForecastChart() {
      const box = document.getElementById("chartForecast");
      box.innerHTML = "";
      const selName = DATA.forecast_metrics.selected_model;
      const act = DATA.forecast_series.filter((r) => r.model === "Actual");
      const sel = DATA.forecast_series.filter((r) => r.model === selName);
      const ses = DATA.forecast_series.filter((r) => r.model === "SES");
      const naive = DATA.forecast_series.filter((r) => r.model === "Naive");
      const theta = DATA.forecast_series.filter((r) => r.model === "Theta");
      const allM = act.map((a) => a.month).concat(sel.map((e) => e.month));
      const maxV = Math.max(...sel.map((e) => e.high95 || e.value), ...act.map((a) => a.value)) * 1.08;
      const W = 780, H = 290, pad = { l: 56, r: 20, t: 22, b: 48 };
      const plotW = W - pad.l - pad.r, plotH = H - pad.t - pad.b;
      const sx = (i) => pad.l + (i / (allM.length - 1)) * plotW;
      const sy = (v) => pad.t + plotH - (v / maxV) * plotH;
      const svg = svgEl("svg", { viewBox: `0 0 ${W} ${H}` });

      // Shaded Validation (12..15) and Hold-out Test (16..19)
      svg.appendChild(svgEl("rect", { x: sx(11.5), y: pad.t, width: sx(15.5) - sx(11.5), height: plotH, fill: "rgba(217,119,6,0.08)" }));
      svg.appendChild(svgEl("rect", { x: sx(15.5), y: pad.t, width: sx(19.5) - sx(15.5), height: plotH, fill: "rgba(59,130,166,0.10)" }));
      const lblVal = svgEl("text", { x: (sx(11.5) + sx(15.5)) / 2, y: pad.t + 12, fill: "#92400e", "font-size": "8.5", "text-anchor": "middle", "font-weight": "600" });
      lblVal.textContent = "Validation";
      svg.appendChild(lblVal);
      const lblTest = svgEl("text", { x: (sx(15.5) + sx(19.5)) / 2, y: pad.t + 12, fill: "#1e40af", "font-size": "8.5", "text-anchor": "middle", "font-weight": "600" });
      lblTest.textContent = "Test hold-out";
      svg.appendChild(lblTest);

      for (let i = 0; i <= 4; i++) {
        const y = pad.t + plotH - (i / 4) * plotH;
        svg.appendChild(svgEl("line", { x1: pad.l, y1: y, x2: W - pad.r, y2: y, stroke: "rgba(15,41,66,0.10)", "stroke-dasharray": "4 4" }));
        const t = svgEl("text", { x: pad.l - 8, y: y + 4, fill: "#64748b", "font-size": "9.5", "text-anchor": "end", "font-family": "JetBrains Mono, monospace" });
        t.textContent = Math.round((maxV * i) / 4000) + "k";
        svg.appendChild(t);
      }

      const splitX = sx(act.length - 1);
      svg.appendChild(svgEl("line", { x1: splitX, y1: pad.t, x2: splitX, y2: pad.t + plotH, stroke: "rgba(15,41,66,0.32)", "stroke-dasharray": "4 4" }));

      // 80% CI band
      const bandTop = [act[act.length - 1].value].concat(sel.map((e) => e.high80)).map((v, k) => `${sx(act.length - 1 + k)},${sy(v)}`);
      const bandBot = [act[act.length - 1].value].concat(sel.map((e) => e.low80)).map((v, k) => `${sx(act.length - 1 + k)},${sy(v)}`).reverse();
      svg.appendChild(svgEl("polygon", { points: bandTop.concat(bandBot).join(" "), fill: "rgba(14,124,123,0.16)" }));

      // Actual line
      svg.appendChild(svgEl("polyline", { points: act.map((a, i) => `${sx(i)},${sy(a.value)}`).join(" "), fill: "none", stroke: "#0f2942", "stroke-width": "2.4" }));
      // Theta / SES / Naive baselines
      const mkPts = (arr) => [`${sx(act.length - 1)},${sy(act[act.length - 1].value)}`].concat(arr.map((t, k) => `${sx(act.length + k)},${sy(t.value)}`)).join(" ");
      svg.appendChild(svgEl("polyline", { points: mkPts(theta), fill: "none", stroke: "#0e7c7b", "stroke-width": "1.8", "stroke-dasharray": "3 3" }));
      svg.appendChild(svgEl("polyline", { points: mkPts(ses), fill: "none", stroke: "#2563eb", "stroke-width": "1.9", "stroke-dasharray": "5 3" }));
      svg.appendChild(svgEl("polyline", { points: mkPts(naive), fill: "none", stroke: "#64748b", "stroke-width": "1.6", "stroke-dasharray": "2 3" }));
      // Selected Val winner line
      svg.appendChild(svgEl("polyline", { points: mkPts(sel), fill: "none", stroke: "#d95d39", "stroke-width": "2.5", "stroke-dasharray": "6 4" }));

      sel.forEach((e, k) => {
        const c = svgEl("circle", { cx: sx(act.length + k), cy: sy(e.value), r: 4.5, fill: "#d95d39", stroke: "#ffffff", "stroke-width": "1.5", style: "cursor:pointer" });
        c.addEventListener("mousemove", (ev) => showTip(ev, "Prevision " + e.month, [selName + " : " + fmtBRL(e.value), "SES : " + fmtBRL(ses[k].value), "IC approx. 80% : " + fmtBRL(e.low80) + " - " + fmtBRL(e.high80)]));
        c.addEventListener("mouseleave", hideTip);
        svg.appendChild(c);
      });
      allM.forEach((m, i) => {
        if ((i % 3 === 0 && i < allM.length - 2) || i === allM.length - 1) {
          const xl = svgEl("text", { x: sx(i), y: H - pad.b + 16, fill: "#64748b", "font-size": "9", "text-anchor": "middle" });
          xl.textContent = m;
          svg.appendChild(xl);
        }
      });
      box.appendChild(svg);
    }

    function renderTables() {
      document.getElementById("tableRegions").innerHTML =
        `<table><thead><tr><th>Region</th><th class="num">Cmds</th><th class="num">CA</th><th class="num">Retards</th></tr></thead><tbody>` +
        DATA.regions.map((r) => `<tr><td>${escapeHtml(r.region)}</td><td class="num">${fmtInt(r.orders)}</td><td class="num">${(r.gmv / 1e6).toFixed(2)} M</td><td class="num"><span class="pill ${r.late_pct > 10 ? "pill-bad" : r.late_pct > 7 ? "pill-warn" : "pill-ok"}">${r.late_pct.toFixed(1)}%</span></td></tr>`).join("") +
        `</tbody></table>`;

      document.getElementById("tableRfm").innerHTML =
        `<table><thead><tr><th>Segment RFM</th><th class="num">Clients</th><th class="num">Recence moy.</th><th class="num">Panier cumule moy.</th><th class="num">CA cumule</th></tr></thead><tbody>` +
        DATA.rfm.map((r) => `<tr><td>${escapeHtml(r.segment)}</td><td class="num">${fmtInt(r.customers)}</td><td class="num">${r.avg_recency} j</td><td class="num">${fmtBRL2(r.avg_monetary)}</td><td class="num">${fmtBRL(r.total_monetary)}</td></tr>`).join("") +
        `</tbody></table>`;

      document.getElementById("tableSellers").innerHTML =
        `<table><thead><tr><th>Vendeur</th><th>Ville</th><th>Etat</th><th class="num">Commandes</th><th class="num">CA livre</th><th class="num">Retards</th><th class="num">Note</th></tr></thead><tbody>` +
        DATA.top_sellers.map((s) => `<tr><td style="font-family:var(--font-mono)">${s.seller_id}</td><td>${escapeHtml(s.city)}</td><td>${s.state}</td><td class="num">${fmtInt(s.orders)}</td><td class="num">${fmtBRL(s.gmv)}</td><td class="num"><span class="pill ${s.late_pct > 10 ? "pill-bad" : "pill-ok"}">${s.late_pct}%</span></td><td class="num">${s.avg_score}/5</td></tr>`).join("") +
        `</tbody></table>`;

      document.getElementById("tableStates").innerHTML =
        `<table><thead><tr><th>Etat</th><th>Region</th><th class="num">Commandes</th><th class="num">CA livre</th><th class="num">Delai moy.</th><th class="num">Retards</th><th class="num">Part fret</th><th class="num">Note</th></tr></thead><tbody>` +
        getFilteredStates().map((s) => `<tr><td><strong>${s.state}</strong> ${escapeHtml(s.name)}</td><td>${escapeHtml(s.region)}</td><td class="num">${fmtInt(s.orders)}</td><td class="num">${fmtBRL(s.gmv)}</td><td class="num">${s.avg_days} j</td><td class="num"><span class="pill ${s.late_pct > 10 ? "pill-bad" : s.late_pct > 7 ? "pill-warn" : "pill-ok"}">${s.late_pct}%</span></td><td class="num">${s.freight_pct}%</td><td class="num">${s.avg_score}</td></tr>`).join("") +
        `</tbody></table>`;

      const fm = DATA.forecast_metrics;
      document.getElementById("tableForecastModels").innerHTML =
        `<table><thead><tr><th>Modele</th><th class="num">Val</th><th class="num">Test WAPE</th><th class="num">MAPE</th></tr></thead><tbody>` +
        Object.entries(fm.test_metrics).map(([k, tv]) => {
          const vv = fm.validation_metrics[k] ? fm.validation_metrics[k].wape_pct + "%" : "-";
          const mark = k === fm.selected_model ? " *" : "";
          return `<tr><td style="font-family:var(--font-mono);white-space:nowrap;font-size:0.75rem">${k}${mark}</td><td class="num">${vv}</td><td class="num"><strong>${tv.wape_pct}%</strong></td><td class="num">${tv.mape_pct}%</td></tr>`;
        }).join("") +
        `</tbody></table><div class="sub" style="margin:8px 0 0">* Selectionne sur Validation uniquement (2018-01..04).</div>`;

      // Data quality tab
      document.getElementById("dqSourceRows").textContent = fmtInt(DATA.quality.total_source_rows);
      document.getElementById("dqMissingDates").textContent = fmtInt(DATA.kpi.orders_delivered_missing_date);
      document.getElementById("tableDqChecks").innerHTML =
        `<table><thead><tr><th>Controle</th><th class="num">Mesure</th><th>Statut</th></tr></thead><tbody>` +
        DATA.quality.checks.map((c) => `<tr><td>${escapeHtml(c.check)}</td><td class="num">${escapeHtml(c.metric)}</td><td><span class="pill ${c.status === "OK" ? "pill-ok" : "pill-warn"}">${c.status}</span></td></tr>`).join("") +
        `</tbody></table>`;

      const srcRows = Object.entries(DATA.quality.sources).map(([k, v]) => `<tr><td style="font-family:var(--font-mono)">${escapeHtml(k)}</td><td>Source</td><td class="num">${fmtInt(v.raw_rows)}</td></tr>`);
      const whRows = Object.entries(DATA.quality.warehouse_tables).map(([k, v]) => `<tr><td style="font-family:var(--font-mono)">${escapeHtml(k)}</td><td>Entrepot</td><td class="num">${fmtInt(v.rows)}</td></tr>`);
      document.getElementById("tableDqVolumes").innerHTML =
        `<table><thead><tr><th>Table / Fichier</th><th>Couche</th><th class="num">Lignes</th></tr></thead><tbody>` +
        srcRows.concat(whRows).join("") +
        `</tbody></table>`;
    }

    function renderAll() {
      const mRows = getFilteredMonthly();
      renderKpis();
      drawBarLineMonthly("chartMonthlyGmv", mRows);
      drawDonut("chartPayments", DATA.payments);
      drawHBar("chartMacroCat", DATA.macro_categories.slice(0, 8), "macro", "gmv", (v) => (v / 1e6).toFixed(2) + " M", (_, i) => i < 2 ? "#0e7c7b" : "#3b82a6");
      drawHBar("chartOrderStatus", DATA.order_status, "status", "orders", fmtInt, (d) => d.status === "delivered" ? "#0e7c7b" : d.status === "canceled" || d.status === "unavailable" ? "#d95d39" : "#3b82a6");
      drawHBar("chartRfm", DATA.rfm, "segment", "customers", fmtInt, (d) => d.segment.includes("Champion") || d.segment.includes("fidele") ? "#0e7c7b" : d.segment.includes("risque") ? "#d95d39" : "#3b82a6");
      drawHBar("chartReviewDist", DATA.review_dist.map((d) => ({ label: d.score + " etoile(s)", count: d.count })), "label", "count", fmtInt, (_, i) => ["#d95d39", "#e07a3e", "#e09f3e", "#3da37d", "#0e7c7b"][i]);
      drawHBar("chartNewRepeat", DATA.new_vs_repeat, "group", "customers", fmtInt, (_, i) => i === 0 ? "#3b82a6" : "#0e7c7b");
      drawHBar("chartTopCats", DATA.top_categories, "category", "gmv", (v) => Math.round(v / 1000) + " k", (_, i) => i < 3 ? "#0e7c7b" : "#3b82a6");
      drawHBar("chartCatFreight", DATA.top_categories, "category", "freight_pct", (v) => v.toFixed(1) + "%", (d) => d.freight_pct >= 16 ? "#d95d39" : d.freight_pct >= 13 ? "#d97706" : "#0e7c7b");
      drawDelayReviewChart();
      drawLateTrendChart(mRows);
      drawForecastChart();
      renderTables();
    }

    // Tabs
    function activateTab(tabId) {
      const btn = document.querySelector(`.tab-btn[data-tab="${tabId}"]`);
      if (!btn) return;
      document.querySelectorAll(".tab-btn").forEach((b) => b.setAttribute("aria-selected", "false"));
      btn.setAttribute("aria-selected", "true");
      document.querySelectorAll(".panel").forEach((p) => p.classList.remove("active"));
      const target = document.getElementById("panel-" + tabId);
      if (target) {
        target.classList.add("active");
        if (window.gsap) {
          gsap.fromTo(target.querySelectorAll(".card"), { y: 14, opacity: 0.3 }, { y: 0, opacity: 1, duration: 0.42, stagger: 0.04, ease: "power3.out", clearProps: "transform" });
        }
      }
    }
    document.querySelectorAll(".tab-btn").forEach((btn) => {
      btn.addEventListener("click", () => activateTab(btn.dataset.tab));
    });
    const initTab = location.hash.replace("#", "");
    if (initTab) activateTab(initTab);

    // AI tool explorer payloads (derived from real warehouse outputs)
    const TOOL_RESPONSES = {
      kpi: { tool: "get_kpi_summary", result: { delivered_orders: DATA.kpi.orders_delivered_status, delivered_with_date: DATA.kpi.orders_delivered, gmv_brl: DATA.kpi.gmv_delivered_brl, freight_brl: DATA.kpi.freight_delivered_brl, aov_brl: DATA.kpi.aov_delivered_brl, avg_delivery_days: DATA.kpi.avg_delivery_days, late_rate_pct: DATA.kpi.late_delivery_rate_pct } },
      cat: { tool: "get_revenue_by_dimension", params: { dimension: "category", top_n: 5 }, result: DATA.top_categories.slice(0, 5) },
      delay: { tool: "get_logistics_performance", params: { group_by: "delay_bucket" }, result: DATA.delay_review },
      repeat: { tool: "get_repeat_customer_metrics", result: { unique_customers_delivered: DATA.kpi.unique_customers_delivered, repeat_customers_delivered: DATA.kpi.repeat_customers_delivered, repeat_rate_pct: DATA.kpi.repeat_rate_delivered_pct } },
      seller: { tool: "get_seller_performance", params: { min_orders: 50, sort_by: "late_rate_desc" }, result: { top_worst_example: { seller_id_prefix: "54965bbe", seller_city: "Foz Do Iguacu", seller_state: "PR", delivered_orders: 73, late_rate_pct: 30.14, avg_review_score: 3.14 } } },
      forecast: { tool: "get_forecast_metrics", params: { model_name: DATA.forecast_metrics.selected_model }, result: DATA.forecast_series.filter((r) => r.model === DATA.forecast_metrics.selected_model) },
      dq: { tool: "get_data_quality_summary", result: { total_source_rows: DATA.quality.total_source_rows, checks: DATA.quality.checks, anomalies: DATA.quality.anomalies } },
    };
    document.querySelectorAll(".tool-btn").forEach((b) => {
      b.addEventListener("click", () => {
        document.getElementById("toolOutput").textContent = JSON.stringify(TOOL_RESPONSES[b.dataset.tool], null, 2);
      });
    });

    // Spotlight cursor tracking
    document.addEventListener("mousemove", (e) => {
      document.querySelectorAll(".card").forEach((card) => {
        const r = card.getBoundingClientRect();
        card.style.setProperty("--mouse-x", `${e.clientX - r.left}px`);
        card.style.setProperty("--mouse-y", `${e.clientY - r.top}px`);
      });
    });

    populateRegionFilter();
    document.getElementById("regionFilter").addEventListener("change", renderAll);
    document.getElementById("yearFilter").addEventListener("change", renderAll);
    renderAll();

    window.addEventListener("load", () => {
      if (window.Lenis) {
        const lenis = new Lenis({ duration: 1.05, smoothWheel: true });
        function raf(time) { lenis.raf(time); requestAnimationFrame(raf); }
        requestAnimationFrame(raf);
      }
      if (window.gsap) {
        gsap.from(".topbar, .tabs", { y: 12, opacity: 0, duration: 0.48, stagger: 0.08, ease: "power3.out" });
        gsap.from("#panel-exec .card", { y: 16, opacity: 0, duration: 0.5, stagger: 0.045, ease: "power3.out", clearProps: "transform" });
      }
    });
  </script>
</body>
</html>
"""


def main() -> None:
    payload = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    compact = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    html = HTML_TEMPLATE.replace("__DASHBOARD_DATA__", compact)
    OUT_PATH.write_text(html, encoding="utf-8")
    print(f"Wrote interactive dashboard: {OUT_PATH} ({OUT_PATH.stat().st_size:,} B)")


if __name__ == "__main__":
    main()
