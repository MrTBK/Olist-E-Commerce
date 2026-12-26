#!/usr/bin/env python3
"""Generate a clean 10-slide French HTML defense deck matching the university brief."""

from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from generate_charts import load_data

OUT_HTML = ROOT / "presentation" / "index.html"


def fr(val: float | int, dec: int = 0) -> str:
    return f"{val:,.{dec}f}".replace(",", " ").replace(".", ",")


def build_html() -> str:
    s = load_data()
    return f"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Soutenance Projet Power BI - Olist</title>
<style>
  :root {{
    --navy: #0F4C81;
    --teal: #2B7A78;
    --coral: #D9534F;
    --bg: #F5F7FA;
    --card: #FFFFFF;
    --text: #1E293B;
    --muted: #64748B;
    --border: #D6DEE8;
  }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    background: #0B1D30;
    color: var(--text);
    height: 100vh;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    overflow: hidden;
  }}
  .deck {{
    width: min(94vw, 1120px);
    aspect-ratio: 16 / 9;
    background: var(--bg);
    border-radius: 12px;
    box-shadow: 0 24px 60px rgba(0, 0, 0, 0.35);
    position: relative;
    overflow: hidden;
  }}
  .slide {{
    display: none;
    height: 100%;
    padding: 44px 56px 56px;
    flex-direction: column;
    justify-content: flex-start;
  }}
  .slide.active {{ display: flex; }}
  .cover {{
    background: linear-gradient(135deg, #0F4C81 0%, #155E75 100%);
    color: #FFFFFF;
    justify-content: center;
  }}
  .kicker {{
    font-size: 13px;
    text-transform: uppercase;
    letter-spacing: 1.5px;
    color: var(--teal);
    font-weight: 700;
    margin-bottom: 10px;
  }}
  .cover .kicker {{ color: #B8E1DE; }}
  h1 {{ font-size: 40px; line-height: 1.18; margin-bottom: 18px; }}
  h2 {{ font-size: 28px; color: var(--navy); margin-bottom: 18px; }}
  p.lead {{ font-size: 18px; line-height: 1.5; max-width: 780px; opacity: 0.92; }}
  .meta {{ margin-top: 34px; font-size: 16px; border-top: 1px solid rgba(255,255,255,0.28); padding-top: 16px; }}
  ul {{ margin-left: 22px; font-size: 17px; line-height: 1.65; }}
  li {{ margin-bottom: 6px; }}
  .grid-2 {{ display: grid; grid-template-columns: 1fr 1fr; gap: 22px; flex: 1; align-items: center; }}
  .grid-4 {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 14px; margin-bottom: 20px; }}
  .card {{
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 18px;
  }}
  .kpi-label {{ font-size: 12px; color: var(--muted); text-transform: uppercase; margin-bottom: 6px; }}
  .kpi-val {{ font-size: 24px; font-weight: 700; color: var(--navy); font-variant-numeric: tabular-nums; }}
  .kpi-sub {{ font-size: 12px; color: var(--muted); margin-top: 4px; }}
  img.fig {{
    width: 100%;
    max-height: 390px;
    object-fit: contain;
    background: #FFFFFF;
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 8px;
  }}
  table {{ width: 100%; border-collapse: collapse; background: #FFFFFF; border: 1px solid var(--border); font-size: 14px; }}
  th, td {{ padding: 9px 12px; border-bottom: 1px solid var(--border); text-align: left; }}
  th {{ background: var(--navy); color: #FFFFFF; }}
  .footer {{
    position: absolute;
    bottom: 14px;
    left: 56px;
    right: 56px;
    display: flex;
    justify-content: space-between;
    font-size: 12px;
    color: var(--muted);
  }}
  .cover .footer {{ color: rgba(255,255,255,0.72); }}
  .controls {{
    margin-top: 14px;
    display: flex;
    gap: 12px;
    align-items: center;
    color: #CBD5E1;
    font-size: 13px;
  }}
  button {{
    background: var(--navy);
    color: #FFFFFF;
    border: none;
    padding: 8px 16px;
    border-radius: 6px;
    cursor: pointer;
    font-size: 13px;
  }}
  button:hover {{ background: var(--teal); }}
</style>
</head>
<body>
<div class="deck" id="deck">

  <!-- Slide 1 -->
  <section class="slide cover active">
    <div class="kicker">Licence 3 Business Intelligence | 2026-2027</div>
    <h1>Projet Power BI : Analyse E-Commerce Olist</h1>
    <p class="lead">De l'extraction CSV avec Power Query jusqu'aux tableaux de bord interactifs et a l'interpretation des KPI.</p>
    <div class="meta">Aziz Tabakh &nbsp;|&nbsp; Wissal Jaaref &nbsp;|&nbsp; Ikbel Matmati</div>
    <div class="footer"><span>Olist E-Commerce BI</span><span>1 / 10</span></div>
  </section>

  <!-- Slide 2 -->
  <section class="slide">
    <div class="kicker">Partie 1 | Domaine et problematique (Aziz)</div>
    <h2>Contexte, objectifs et sources de donnees</h2>
    <div class="grid-2">
      <div class="card">
        <p style="font-weight:700; color:var(--navy); margin-bottom:10px;">Problematique</p>
        <ul>
          <li>Donnees Olist (Bresil, 2016-2018) reparties dans 9 CSV.</li>
          <li>Suivre ventes, clients, produits, vendeurs et delais sans double comptage.</li>
          <li>Aider a prendre des decisions simples et concretes.</li>
        </ul>
      </div>
      <div class="card">
        <p style="font-weight:700; color:var(--navy); margin-bottom:10px;">Chiffres sources</p>
        <ul>
          <li>9 fichiers CSV officiels ({fr(s['total_raw_rows'])} lignes brutes).</li>
          <li>{fr(s['total_orders_all'])} commandes ({fr(s['delivered_orders'])} livrees).</li>
          <li>{fr(s['total_products'])} produits et {fr(s['total_sellers'])} vendeurs.</li>
          <li>Source : github.com/olist/work-at-olist-data</li>
        </ul>
      </div>
    </div>
    <div class="footer"><span>Olist E-Commerce BI</span><span>2 / 10</span></div>
  </section>

  <!-- Slide 3 -->
  <section class="slide">
    <div class="kicker">Partie 2 | Modelisation (Wissal)</div>
    <h2>Modele en constellation : 5 dimensions, 4 faits</h2>
    <img class="fig" src="../assets/figures/schema_constellation.png" alt="Schema en constellation" style="max-height:420px;">
    <p style="margin-top:10px; font-size:14px; color:var(--muted);">Pourquoi la constellation ? Une commande a plusieurs articles, paiements et un avis. Separer les 4 tables de faits evite le double comptage du chiffre d'affaires. 8 relations actives 1:* en filtrage unidirectionnel.</p>
    <div class="footer"><span>Olist E-Commerce BI</span><span>3 / 10</span></div>
  </section>

  <!-- Slide 4 -->
  <section class="slide">
    <div class="kicker">Partie 3 | Power Query M (Aziz)</div>
    <h2>Extraction et nettoyage directement dans Power Query</h2>
    <table>
      <thead><tr><th>Operation Power Query</th><th>Action concrete sur data/raw/</th></tr></thead>
      <tbody>
        <tr><td>Suppression des doublons</td><td><code>Table.Distinct</code> sur les cles primaires de chaque table.</td></tr>
        <tr><td>Valeurs manquantes</td><td>{fr(s['null_cat'])} categories vides remplacees par <code>unknown</code>; dimensions nulles mises a 0.</td></tr>
        <tr><td>Correction anomalies</td><td>{s['delivered_missing_date']} commandes livrees sans date isolees (<code>is_delivered_with_date = 0</code>).</td></tr>
        <tr><td>Renommage / formats</td><td>Fautes Olist corrigees (<code>lenght</code> vers <code>length</code>), codes postaux sur 5 chiffres.</td></tr>
        <tr><td>Colonnes inutiles</td><td>Textes libres d'avis remplaces par <code>has_comment</code>; fichier geo (1 M lignes) exclu.</td></tr>
        <tr><td>Colonnes calculees</td><td><code>macro_region</code>, <code>product_volume_cm3</code>, <code>delivery_days</code>, <code>delay_bucket</code>.</td></tr>
      </tbody>
    </table>
    <div class="footer"><span>Olist E-Commerce BI</span><span>4 / 10</span></div>
  </section>

  <!-- Slide 5 -->
  <section class="slide">
    <div class="kicker">Partie 4 et 5 | Modele et DAX (Wissal)</div>
    <h2>18 mesures DAX classees en 5 themes</h2>
    <div class="grid-2">
      <table>
        <thead><tr><th>Theme</th><th>Mesures DAX</th></tr></thead>
        <tbody>
          <tr><td>Ventes (5)</td><td>Total Revenue, Total Orders, Average Order Value, Gross Order Value, Cancellation Rate %</td></tr>
          <tr><td>Temporel (3)</td><td>Revenue PM, Revenue MoM %, Revenue YoY %</td></tr>
          <tr><td>Clients (3)</td><td>Unique Customers, Repeat Customer Rate %, Revenue per Customer</td></tr>
          <tr><td>Produits / Paiements (3)</td><td>Total Items Sold, Active Sellers, Total Payments Value</td></tr>
          <tr><td>Logistique / Avis (4)</td><td>Total Freight, Avg Delivery Days, Late Delivery Rate %, Avg Review Score</td></tr>
        </tbody>
      </table>
      <div class="card">
        <p style="font-weight:700; color:var(--navy); margin-bottom:10px;">Bonnes pratiques appliquees</p>
        <ul>
          <li>Table dediee <code>_Measures</code> et mesures explicites.</li>
          <li><code>DIVIDE(..., BLANK())</code> pour eviter les divisions par zero.</li>
          <li><code>Dim_Date</code> marquee comme table de dates.</li>
          <li>Fonctions temporelles : <code>DATEADD</code> et <code>SAMEPERIODLASTYEAR</code>.</li>
        </ul>
      </div>
    </div>
    <div class="footer"><span>Olist E-Commerce BI</span><span>5 / 10</span></div>
  </section>

  <!-- Slide 6 -->
  <section class="slide">
    <div class="kicker">Partie 6 | Resultats - Ventes (Ikbel)</div>
    <h2>Chiffres cles et evolution mensuelle</h2>
    <div class="grid-4">
      <div class="card"><div class="kpi-label">CA livre (hors fret)</div><div class="kpi-val">{fr(s['revenue_brl'] / 1e6, 2)} M</div><div class="kpi-sub">BRL (+{fr(s['yoy_jan_aug_pct'], 1)} % YoY)</div></div>
      <div class="card"><div class="kpi-label">Commandes livrees</div><div class="kpi-val">{fr(s['delivered_orders'])}</div><div class="kpi-sub">Annulation : {fr(s['cancellation_rate_pct'], 2)} %</div></div>
      <div class="card"><div class="kpi-label">Panier moyen</div><div class="kpi-val">{fr(s['aov_brl'], 2)}</div><div class="kpi-sub">BRL par commande</div></div>
      <div class="card"><div class="kpi-label">Note moyenne</div><div class="kpi-val">{fr(s['avg_review_score'], 2)} / 5</div><div class="kpi-sub">{fr(s['total_reviews'])} avis</div></div>
    </div>
    <img class="fig" src="../assets/figures/fig01_monthly_revenue.png" alt="CA mensuel" style="max-height:310px;">
    <div class="footer"><span>Olist E-Commerce BI</span><span>6 / 10</span></div>
  </section>

  <!-- Slide 7 -->
  <section class="slide">
    <div class="kicker">Partie 6 | Paiements et Categories (Ikbel)</div>
    <h2>Modes de paiement, avis et top categories</h2>
    <div class="grid-2">
      <img class="fig" src="../assets/figures/fig05_payments_reviews.png" alt="Paiements et notes">
      <img class="fig" src="../assets/figures/fig02_top_categories.png" alt="Top categories">
    </div>
    <p style="margin-top:10px; font-size:14px; color:var(--muted);">La carte de credit domine les paiements. Les categories sante-beaute, montres-cadeaux et maison tirent le chiffre d'affaires.</p>
    <div class="footer"><span>Olist E-Commerce BI</span><span>7 / 10</span></div>
  </section>

  <!-- Slide 8 -->
  <section class="slide">
    <div class="kicker">Partie 6 | Logistique et Satisfaction (Ikbel)</div>
    <h2>Les retards font chuter la note client</h2>
    <div class="grid-2">
      <img class="fig" src="../assets/figures/fig03_delay_vs_review.png" alt="Note selon delai">
      <img class="fig" src="../assets/figures/fig04_states_logistics.png" alt="Retard par Etat">
    </div>
    <p style="margin-top:10px; font-size:14px; color:var(--muted);">Delai moyen : {fr(s['avg_delivery_days'], 2)} jours | Retard global : {fr(s['late_rate_pct'], 2)} % ({fr(s['late_orders'])} commandes). Des 1 a 3 jours de retard, la note chute nettement.</p>
    <div class="footer"><span>Olist E-Commerce BI</span><span>8 / 10</span></div>
  </section>

  <!-- Slide 9 -->
  <section class="slide">
    <div class="kicker">Partie 6 | Decisions et Recommandations</div>
    <h2>4 actions concretes proposees</h2>
    <div class="grid-2">
      <div class="card"><p style="font-weight:700; color:var(--navy); margin-bottom:6px;">1. Alertes logistiques</p><p>Suivre les colis en retard d'expedition avant la date promise, surtout vers le Nord et le Nord-Est.</p></div>
      <div class="card"><p style="font-weight:700; color:var(--navy); margin-bottom:6px;">2. Fidelisation client</p><p>Seulement {fr(s['repeat_rate_pct'], 2)} % des clients rachetent. Lancer une relance apres livraison.</p></div>
      <div class="card"><p style="font-weight:700; color:var(--navy); margin-bottom:6px;">3. Suivi vendeurs et fret</p><p>Comparer le cout du port ({fr(s['freight_share_pct'], 1)} % du total brut) et les retards par vendeur.</p></div>
      <div class="card"><p style="font-weight:700; color:var(--navy); margin-bottom:6px;">4. Qualite des donnees</p><p>Corriger la saisie des {s['delivered_missing_date']} commandes livrees sans date et des categories vides.</p></div>
    </div>
    <div class="footer"><span>Olist E-Commerce BI</span><span>9 / 10</span></div>
  </section>

  <!-- Slide 10 -->
  <section class="slide cover">
    <div class="kicker">Conclusion et Bonus (Partie 7)</div>
    <h1>Livrables prets et etape finale Windows</h1>
    <ul style="font-size:19px; line-height:1.8;">
      <li>Donnees sources : <code>data/raw/</code> (9 CSV officiels Olist).</li>
      <li>Projet Power BI : <code>powerbi/Olist_BI.pbip</code> (4 pages, 18 DAX, Power Query M).</li>
      <li>Rapport numerique : <code>docs/rapport.pdf</code> (8 sections + bonus).</li>
      <li>Action Windows (10 min) : ouvrir <code>Olist_BI.pbip</code>, regler <code>Source Folder</code>, actualiser, capturer et enregistrer en <code>.pbix</code>.</li>
    </ul>
    <div class="meta">Merci pour votre attention --- Aziz Tabakh, Wissal Jaaref, Ikbel Matmati</div>
    <div class="footer"><span>Olist E-Commerce BI</span><span>10 / 10</span></div>
  </section>

</div>
<div class="controls">
  <button id="prev">Precedent</button>
  <span id="counter">1 / 10</span>
  <button id="next">Suivant</button>
  <span>(Fleches gauche/droite ou Espace)</span>
</div>
<script>
  const slides = Array.from(document.querySelectorAll('.slide'));
  const counter = document.getElementById('counter');
  let i = 0;
  function show(n) {{
    i = (n + slides.length) % slides.length;
    slides.forEach((s, idx) => s.classList.toggle('active', idx === i));
    counter.textContent = (i + 1) + ' / ' + slides.length;
  }}
  document.getElementById('prev').onclick = () => show(i - 1);
  document.getElementById('next').onclick = () => show(i + 1);
  document.addEventListener('keydown', e => {{
    if (e.key === 'ArrowRight' || e.key === ' ') show(i + 1);
    if (e.key === 'ArrowLeft') show(i - 1);
  }});
</script>
</body>
</html>
"""


def main() -> None:
    OUT_HTML.parent.mkdir(parents=True, exist_ok=True)
    OUT_HTML.write_text(build_html(), encoding="utf-8")
    print(f"Wrote {OUT_HTML}")


if __name__ == "__main__":
    main()
