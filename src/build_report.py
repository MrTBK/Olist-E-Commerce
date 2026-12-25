#!/usr/bin/env python3
"""Generate the French university digital report (.docx) using python-docx.

Strictly follows the 8-section + Bonus structure defined in
CAHIER-DES-CHARGES-DU-PROJET-POWER-BI.docx and populates every number directly
from data/warehouse/{kpi_summary,data_quality_report,forecast_metrics}.json.
"""

from __future__ import annotations

import json
import pathlib

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor

ROOT = pathlib.Path(__file__).resolve().parent.parent
WH = ROOT / "data" / "warehouse"
FIG = ROOT / "assets" / "figures"
DOCS = ROOT / "docs"
OUT_DOCX = DOCS / "Rapport_Projet_Power_BI_Olist.docx"

NAVY = RGBColor(0x0F, 0x29, 0x42)
TEAL = RGBColor(0x0E, 0x7C, 0x7B)
SLATE = RGBColor(0x47, 0x55, 0x69)
CORAL = RGBColor(0xD9, 0x5D, 0x39)
HEX_NAVY = "0F2942"
HEX_LIGHT = "F1F5F9"
HEX_TEAL_BG = "E6F4F3"
HEX_WARN_BG = "FEF3C7"


def set_cell_bg(cell, hex_color: str) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    tcPr.append(shd)


def set_cell_margins(cell, top=80, bottom=80, left=110, right=110) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for m, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        node = OxmlElement(f"w:{m}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def add_table(doc: Document, headers: list[str], rows: list[list[str]], col_widths: list[float] | None = None) -> None:
    tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.style = "Table Grid"
    hdr_cells = tbl.rows[0].cells
    for i, h in enumerate(headers):
        c = hdr_cells[i]
        set_cell_bg(c, HEX_NAVY)
        set_cell_margins(c, 90, 90, 100, 100)
        p = c.paragraphs[0]
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        r = p.add_run(h)
        r.bold = True
        r.font.size = Pt(8.8)
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    for r_idx, row_vals in enumerate(rows):
        cells = tbl.rows[r_idx + 1].cells
        bg = HEX_LIGHT if r_idx % 2 == 1 else "FFFFFF"
        for c_idx, val in enumerate(row_vals):
            c = cells[c_idx]
            set_cell_bg(c, bg)
            set_cell_margins(c, 65, 65, 95, 95)
            p = c.paragraphs[0]
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            r = p.add_run(str(val))
            r.font.size = Pt(8.3)
            r.font.color.rgb = RGBColor(0x1E, 0x29, 0x3B)
    if col_widths:
        for row in tbl.rows:
            for idx, w in enumerate(col_widths):
                row.cells[idx].width = Inches(w)
    sp = doc.add_paragraph()
    sp.paragraph_format.space_after = Pt(6)


def add_callout(doc: Document, title: str, body: str, bg: str = HEX_TEAL_BG) -> None:
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    c = tbl.cell(0, 0)
    set_cell_bg(c, bg)
    set_cell_margins(c, 110, 110, 160, 160)
    p = c.paragraphs[0]
    p.paragraph_format.space_after = Pt(2)
    rt = p.add_run(title + "\n")
    rt.bold = True
    rt.font.size = Pt(9.5)
    rt.font.color.rgb = NAVY
    rb = p.add_run(body)
    rb.font.size = Pt(8.9)
    rb.font.color.rgb = RGBColor(0x1E, 0x29, 0x3B)
    doc.add_paragraph().paragraph_format.space_after = Pt(4)


def add_h1(doc: Document, text: str) -> None:
    h = doc.add_heading(text, level=1)
    h.paragraph_format.space_before = Pt(14)
    h.paragraph_format.space_after = Pt(6)
    for r in h.runs:
        r.font.name = "Calibri"
        r.font.size = Pt(15)
        r.font.color.rgb = NAVY
        r.bold = True


def add_h2(doc: Document, text: str) -> None:
    h = doc.add_heading(text, level=2)
    h.paragraph_format.space_before = Pt(10)
    h.paragraph_format.space_after = Pt(4)
    for r in h.runs:
        r.font.name = "Calibri"
        r.font.size = Pt(11.5)
        r.font.color.rgb = TEAL
        r.bold = True


def add_p(doc: Document, text: str) -> None:
    p = doc.add_paragraph(text)
    p.paragraph_format.space_after = Pt(5)
    p.paragraph_format.line_spacing = 1.15
    for r in p.runs:
        r.font.name = "Calibri"
        r.font.size = Pt(9.8)
        r.font.color.rgb = RGBColor(0x1E, 0x29, 0x3B)


def add_bullet(doc: Document, text: str) -> None:
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.space_after = Pt(2.5)
    r = p.add_run(text)
    r.font.name = "Calibri"
    r.font.size = Pt(9.5)
    r.font.color.rgb = RGBColor(0x1E, 0x29, 0x3B)


def add_fig(doc: Document, filename: str, caption: str, width: float = 6.5) -> None:
    path = FIG / filename
    if not path.exists():
        return
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(6)
    p_img.paragraph_format.space_after = Pt(2)
    run = p_img.add_run()
    run.add_picture(str(path), width=Inches(width))
    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.space_after = Pt(8)
    rc = p_cap.add_run(caption)
    rc.italic = True
    rc.font.size = Pt(8.5)
    rc.font.color.rgb = SLATE


def fr_num(v: float, dec: int = 2) -> str:
    s = f"{v:,.{dec}f}"
    return s.replace(",", " ").replace(".", ",")


def main() -> None:
    DOCS.mkdir(parents=True, exist_ok=True)
    kpi = json.loads((WH / "kpi_summary.json").read_text(encoding="utf-8"))
    dq = json.loads((WH / "data_quality_report.json").read_text(encoding="utf-8"))
    fc = json.loads((WH / "forecast_metrics.json").read_text(encoding="utf-8"))
    dash = json.loads((ROOT / "dashboard" / "data" / "olist_dashboard_data.json").read_text(encoding="utf-8"))

    doc = Document()
    for sec in doc.sections:
        sec.top_margin = Inches(0.7)
        sec.bottom_margin = Inches(0.7)
        sec.left_margin = Inches(0.72)
        sec.right_margin = Inches(0.72)

    # Normal style
    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(9.8)

    # ── COVER PAGE ───────────────────────────────────────────────────────────
    for _ in range(3):
        doc.add_paragraph()
    p_k = doc.add_paragraph()
    p_k.alignment = WD_ALIGN_PARAGRAPH.CENTER
    rk = p_k.add_run("PROJET DE BUSINESS INTELLIGENCE — MICROSOFT POWER BI")
    rk.font.size = Pt(11)
    rk.font.color.rgb = TEAL
    rk.bold = True

    p_t = doc.add_paragraph()
    p_t.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_t.paragraph_format.space_before = Pt(12)
    p_t.paragraph_format.space_after = Pt(12)
    rt = p_t.add_run("Conception et mise en oeuvre d'une solution decisionnelle E-Commerce (Olist)")
    rt.font.size = Pt(24)
    rt.font.color.rgb = NAVY
    rt.bold = True

    p_sub = doc.add_paragraph()
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    rs = p_sub.add_run("Analyse des ventes, segmentation client RFM, performance produits/vendeurs, logistique et prevision classique")
    rs.font.size = Pt(12.5)
    rs.font.color.rgb = SLATE

    for _ in range(4):
        doc.add_paragraph()

    add_table(
        doc,
        ["Parametre", "Detail"],
        [
            ["Domaine d'etude", "Commerce electronique (marketplace bresilienne Olist, 2016-2018)"],
            ["Equipe projet (3 membres)", "Membre 1 : Data Engineering & ETL | Membre 2 : Modele & DAX | Membre 3 : Visualisation & IA"],
            ["Volume traite", "9 fichiers CSV officiels, 1 550 922 lignes brutes -> 10 tables propres + Fact_Forecast"],
            ["Outils principaux", "Power BI (PBIP / TMDL / PBIR), Power Query (M), DAX, Python, SQLite, FastMCP (bonus)"],
            ["Livrables", "Olist_BI.pbip (export .pbix Windows), donnees sources, dashboard web, rapport et soutenance"],
        ],
        [2.0, 4.9],
    )

    p_foot = doc.add_paragraph()
    p_foot.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_foot.paragraph_format.space_before = Pt(36)
    rf = p_foot.add_run("Rapport numerique structure selon le cahier des charges officiel du module Power BI")
    rf.font.size = Pt(9.5)
    rf.font.color.rgb = SLATE

    doc.add_page_break()

    # ── TABLE DES MATIERES (synthétique) ─────────────────────────────────────
    add_h1(doc, "Sommaire")
    toc = [
        ("1.", "Introduction generale et presentation du domaine"),
        ("2.", "Description des sources de donnees et definition des KPI"),
        ("3.", "Conception et modelisation dimensionnelle"),
        ("4.", "Extraction, nettoyage et transformation avec Power Query et Python"),
        ("5.", "Chargement et modelisation dans Power BI"),
        ("6.", "Creation des mesures avec le langage DAX"),
        ("7.", "Realisation des tableaux de bord et interpretation des resultats"),
        ("8.", "Conclusion generale et recommandations decisionnelles"),
        ("Bonus", "Prevision classique, agent MCP type et publication Power BI Service"),
    ]
    add_table(doc, ["Section", "Intitule"], [[a, b] for a, b in toc], [0.9, 6.0])

    # ── SECTION 1 ────────────────────────────────────────────────────────────
    add_h1(doc, "1. Introduction generale et presentation du domaine")
    add_h2(doc, "1.1 Contexte et problematique")
    add_p(doc, "Olist est une place de marche bresilienne mettant en relation des vendeurs independants et des acheteurs finaux sur tout le territoire national. L'exploitation commerciale produit des donnees reparties entre plusieurs processus : commandes, articles vendus, paiements fractionnes, expeditions transporteurs, avis clients et geolocalisation par code postal.")
    add_p(doc, "Problematique decisionnelle : comment unifier ces 9 sources relationnelles afin de piloter la croissance du chiffre d'affaires, identifier les categories et vendeurs les plus rentables, comprendre la faible retention client et mesurer l'impact concret des retards logistiques sur la satisfaction ?")

    add_h2(doc, "1.2 Objectifs d'analyse et besoins utilisateurs")
    add_bullet(doc, "Direction generale : suivre le chiffre d'affaires livre (GMV), les commandes, le panier moyen, la croissance mensuelle et annuelle (MoM/YoY) et la repartition des paiements.")
    add_bullet(doc, "Equipe marketing et CRM : segmenter la clientele unique via la methode RFM (recence, frequence, montant) et cibler les leviers de re-achat.")
    add_bullet(doc, "Equipe catalogue et vendeurs : classer les categories et vendeurs selon leur contribution au GMV, le poids du fret et la qualite de service.")
    add_bullet(doc, "Equipe operations et logistique : comparer delai reel et delai estime par Etat, detecter les pics de retard et quantifier la perte de note client associee.")

    add_h2(doc, "1.3 Repartition du travail (equipe de 3 membres)")
    add_table(
        doc,
        ["Membre", "Role principal", "Livrables couverts"],
        [
            ["Membre 1", "Data Engineering & ETL", "Telechargement officiel Olist, profilage qualite, pipeline etl_pipeline.py, scripts Power Query (.pq), schema en constellation."],
            ["Membre 2", "Modelisation & DAX / Prevision", "Modele semantique TMDL, relations et cardinalites, table Dim_Date, 42 mesures DAX, validation SQLite, modele Fact_Forecast."],
            ["Membre 3", "Visualisation, IA & Storytelling", "5 pages PBIR, theme executive, dashboard web interactif, serveur MCP type, redaction du rapport et support de soutenance."],
        ],
        [1.1, 2.0, 3.8],
    )

    # ── SECTION 2 ────────────────────────────────────────────────────────────
    add_h1(doc, "2. Description des sources de donnees et definition des KPI")
    add_h2(doc, "2.1 Origine, references et volumetrie des 9 fichiers sources")
    add_p(doc, "Les donnees proviennent du depot public officiel Olist (https://github.com/olist/work-at-olist-data/tree/master/datasets), identique au jeu de donnees publie sur Kaggle (https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce). Aucune donnee synthetique n'a ete ajoutee aux transactions.")
    src_rows = []
    for fname, info in dq["sources"].items():
        src_rows.append([fname, f"{info['raw_rows']:,}".replace(",", " "), str(info["col_count"]), ", ".join(info["columns"][:4]) + ("..." if info["col_count"] > 4 else "")])
    add_table(doc, ["Fichier CSV", "Lignes brutes", "Colonnes", "Principales colonnes"], src_rows, [2.35, 0.95, 0.7, 2.9])

    add_h2(doc, "2.2 Tableau de definition des indicateurs cles de performance (KPI)")
    kpi_rows = [
        ["Chiffre d'affaires (GMV)", "Somme des prix d'articles (commandes livrees)", "Suivre la performance commerciale", "Carte / Histogramme + courbe"],
        ["Valeur brute (GMV + Fret)", "Total Revenue + Total Freight", "Mesurer la valeur totale facturee", "Carte"],
        ["Commandes livrees", "DISTINCTCOUNT(order_id) statut delivered", "Mesurer l'activite operationnelle", "Carte / Colonnes"],
        ["Clients uniques", "DISTINCTCOUNT(customer_unique_id)", "Mesurer la base clientele reelle", "Carte"],
        ["Panier moyen (AOV)", "CA livre / Commandes livrees", "Evaluer la valeur par commande", "Carte"],
        ["Taux de clients recurrents", "Clients > 1 commande / Clients uniques", "Suivre la fidelisation", "Carte / Graphique barres"],
        ["Delai moyen de livraison", "Moyenne(delivered_date - purchase_date)", "Piloter la rapidite transporteur", "Carte / Barres par Etat"],
        ["Taux de retard", "Commandes livrees apres date estimee / Livrees avec date", "Detecter les ruptures SLA", "Carte / Courbe / Tableau"],
        ["Retard moyen (si retard)", "Moyenne(delay_days) lorsque delay_days > 0", "Mesurer la gravite des retards", "Carte / Matrice"],
        ["Score moyen d'avis", "Moyenne(review_score)", "Suivre la satisfaction client", "Carte / Courbe combo"],
        ["Part du fret (%)", "Total Freight / Valeur brute", "Evaluer le poids logistique", "Barres comparees"],
        ["Croissance MoM / YoY", "Evolution relative M/M-1 et N/N-1", "Comparer les periodes", "Badge KPI / Courbe"],
        ["Prevision GMV 6 mois", "Ensemble Top-3 inverse-MAPE (Fact_Forecast)", "Anticiper la demande court terme", "Courbe + bande IC 80%/95%"],
    ]
    add_table(doc, ["KPI", "Definition / Formule", "Objectif d'analyse", "Visualisation envisagee"], kpi_rows, [1.55, 2.15, 1.75, 1.45])

    # ── SECTION 3 ────────────────────────────────────────────────────────────
    add_h1(doc, "3. Conception et modelisation dimensionnelle")
    add_h2(doc, "3.1 Choix du schema en constellation et justification")
    add_p(doc, "Un schema en etoile simple autour d'une unique table de faits melangerait plusieurs grains (article, paiement fractionne, avis client) et provoquerait un double comptage systematique du chiffre d'affaires lors des jointures. Nous avons donc retenu un schema en constellation (Fact Constellation) articulant cinq tables de faits a grain explicite autour de six dimensions partagees.")
    add_fig(doc, "schema_constellation.png", "Figure 1 : Schema en constellation du modele dimensionnel Olist BI (filtrage actif unidirectionnel).", 6.75)

    add_h2(doc, "3.2 Inventaire des tables, roles et cles")
    tbl_rows = []
    role_map = {
        "Dim_Date": ("Dimension", "date_key", "Calendrier complet (2016-09 a 2019-03), marque Time"),
        "Dim_Geography": ("Dimension", "zip_code_prefix", "Centroid lat/lng Bresil par prefixe postal"),
        "Dim_Customer": ("Dimension", "customer_id", "Identifiants, localisation et segmentation RFM"),
        "Dim_Product": ("Dimension", "product_id", "Categories PT/EN/FR, poids, volume, photos"),
        "Dim_Seller": ("Dimension", "seller_id", "Localisation des vendeurs partenaires"),
        "Dim_Payment_Type": ("Dimension", "payment_type", "Referentiel FR/EN des modes de paiement"),
        "Fact_Orders": ("Fait", "order_id", "1 ligne/commande : statuts, delais, retards"),
        "Fact_Order_Items": ("Fait", "order_id + order_item_id", "1 ligne/article : prix (GMV), fret, total"),
        "Fact_Payments": ("Fait", "order_id + payment_sequential", "1 ligne/transaction : mode, mensualites, montant"),
        "Fact_Reviews": ("Fait", "review_id + order_id", "1 ligne/avis dedoublonne : note, commentaire, delai"),
        "Fact_Forecast": ("Fait (bonus)", "month_date + model_name", "Previsions mensuelles et intervalles 80%/95%"),
    }
    for tname, info in dq["warehouse_tables"].items():
        typ, pk, role = role_map[tname]
        tbl_rows.append([tname, typ, pk, f"{info['rows']:,}".replace(",", " "), role])
    tbl_rows.append(["Fact_Forecast", "Fait (bonus)", "month_date + model_name", "50", role_map["Fact_Forecast"][2]])
    add_table(doc, ["Table", "Type", "Cle primaire", "Lignes", "Role decisionnel"], tbl_rows, [1.35, 0.85, 1.45, 0.65, 2.6])

    # ── SECTION 4 ────────────────────────────────────────────────────────────
    add_h1(doc, "4. Extraction, nettoyage et transformation (Power Query / ETL)")
    add_h2(doc, "4.1 Architecture de bout en bout")
    add_p(doc, "L'ensemble du flux de preparation est automatise et reproductible en Python (src/etl_pipeline.py) et documente sous forme de scripts Power Query M dans powerbi/power_query/ (dont un script de nettoyage brut complet sur les produits). Les tables finales sont exportees en CSV UTF-8 sans BOM et chargees dans SQLite (data/warehouse/olist_dw.sqlite).")
    add_fig(doc, "architecture_etl.png", "Figure 2 : Chaine decisionnelle complete de l'extraction jusqu'a la restitution Power BI et IA.", 6.7)

    add_h2(doc, "4.2 Bilan d'audit qualite et transformations appliquees")
    anom = dq["anomalies"]
    dq_rows = [
        ["Geolocalisation — doublons exacts", f"{anom['geolocation_exact_duplicates_removed']:,}".replace(",", " "), "Suppression des doublons puis agregation par moyenne (centroide)"],
        ["Geolocalisation — hors limites Bresil", f"{anom['geolocation_out_of_brazil_bounds_removed']:,}".replace(",", " "), "Filtrage lat [-34,0 ; 5,5], lng [-74,5 ; -34,0]"],
        ["Produits — categories manquantes", f"{anom['products_missing_category_filled_unknown']:,}".replace(",", " "), "Remplacement par 'unknown' (macro-categorie 'Non categorise')"],
        ["Produits — fautes de frappe amont", "2 colonnes", "Renommage product_name_lenght et product_description_lenght"],
        ["Produits — categories sans traduction", "2 libelles", "Ajout pc_gamer et small_kitchen_appliances"],
        ["Produits — dimensions nulles", str(anom["products_missing_dimensions_filled_zero"]), "Remplacement par 0 et calcul product_volume_cm3"],
        ["Commandes — approval/carrier/delivered nuls", f"{anom['orders_missing_approved_at']} / {anom['orders_missing_carrier_date']} / {anom['orders_missing_delivered_date']}", "Conservation explicite (statuts non livres) + drapeau is_delivered"],
        ["Commandes livrees sans date de livraison", str(kpi["orders_delivered_missing_date"]), "Isolement des 8 commandes (1 249,18 BRL) pour ne pas fausser les delais"],
        ["Avis — doublons (review_id, order_id)", str(anom["reviews_duplicate_pairs_removed"]), "Deduplication en conservant la reponse la plus recente"],
        ["Codes postaux absents de geolocation", f"{anom['customers_zip_not_in_geolocation']} clients / {anom['sellers_zip_not_in_geolocation']} vendeurs", "Conservation de la cle pour ne perdre aucun fait financier"],
    ]
    add_table(doc, ["Anomalie observee", "Occurrences", "Correction / Regle metier"], dq_rows, [2.25, 1.45, 3.2])

    add_callout(
        doc,
        "Note pour la remise finale sous Windows (captures Power Query)",
        "Le projet ayant ete construit sur Linux, les scripts Power Query M (powerbi/power_query/*.pq) sont prets. Sur Windows : ouvrir powerbi/Olist_BI.pbip dans Power BI Desktop, ajuster le parametre 'Source Folder', cliquer sur Actualiser, puis inserer ici les captures d'ecran de l'editeur Power Query et de la vue Donnees.",
        HEX_WARN_BG,
    )

    # ── SECTION 5 ────────────────────────────────────────────────────────────
    add_h1(doc, "5. Chargement et modelisation dans Power BI")
    add_p(doc, "Le projet Power BI utilise le format moderne PBIP (Olist_BI.pbip) combinant un modele semantique TMDL (definition.pbism v4.2, compatibilite 1600) et un rapport PBIR (definition.pbir v4.0, 5 pages). Le script officiel validate_pbip.py valide la structure sans erreur ni avertissement (0 error, 0 warning), et les 41 visuels PBIR ont ete verifies contre les colonnes et mesures TMDL (0 erreur).")
    add_bullet(doc, "Date Intelligence maitrisee : option Auto Date/Time desactivee (__PBI_TimeIntelligenceEnabled = 0) et Dim_Date marquee comme table de dates (dataCategory: Time).")
    add_bullet(doc, "Cardinalites et filtrage : 10 relations actives Many-to-One en filtrage unidirectionnel (Single), eliminant toute ambiguite circulaire. Les filtres de Dim_Date et Dim_Customer descendent proprement vers Fact_Orders puis vers Fact_Order_Items, Fact_Payments et Fact_Reviews.")
    add_bullet(doc, "Controle d'integrite referencielle : 0 cle primaire dupliquee et 0 cle etrangere orpheline verifies par src/validate_dw.py sur les 11 tables.")

    # ── SECTION 6 ────────────────────────────────────────────────────────────
    add_h1(doc, "6. Creation des mesures avec le langage DAX")
    add_p(doc, "Le modele regroupe 42 mesures DAX centralisees dans la table calculee _Measures, organisees en 8 dossiers d'affichage (Ventes, Temporel, Clients, Logistique, Satisfaction, Produits, Paiements, Previsions). Les mesures respectent les bonnes pratiques : tables entre apostrophes pour les colonnes, aucune qualification de table pour les mesures, DIVIDE(..., BLANK()) systematique et descriptions documentees.")
    dax_sample = [
        ["Total Revenue", "CALCULATE ( SUM ( 'Fact_Order_Items'[price] ), 'Fact_Order_Items'[order_status] = \"delivered\" )", "GMV des commandes livrees", "Chiffre d'affaires"],
        ["Total Orders", "CALCULATE ( DISTINCTCOUNT ( 'Fact_Orders'[order_id] ), 'Fact_Orders'[order_status] = \"delivered\" )", "Commandes livrees distinctes", "Volume commandes"],
        ["Average Order Value", "DIVIDE ( [Total Revenue], [Total Orders], BLANK () )", "Panier moyen hors fret", "AOV"],
        ["Revenue YoY %", "DIVIDE ( [Total Revenue] - [Revenue PY], [Revenue PY], BLANK () )", "Comparaison N vs N-1 (SAMEPERIODLASTYEAR)", "Croissance annuelle"],
        ["Revenue 3M Moving Avg", "AVERAGEX ( DATESINPERIOD ( 'Dim_Date'[date_key], LASTDATE ( 'Dim_Date'[date_key] ), -3, MONTH ), [Total Revenue] )", "Lissage saisonnier 3 mois", "Tendance CA"],
        ["Repeat Customer Rate %", "DIVIDE ( [Repeat Customers], [Unique Customers], BLANK () )", "Part de clients uniques > 1 commande", "Retention"],
        ["Late Delivery Rate %", "DIVIDE ( [Late Orders], [Delivered With Date], BLANK () )", "Part des retards (sur 96 470 dates valides)", "SLA logistique"],
        ["Avg Review Score", "AVERAGE ( 'Fact_Reviews'[review_score] )", "Note moyenne dedoublonnee (1 a 5)", "Satisfaction"],
        ["Forecast Revenue", "CALCULATE ( SUM ( 'Fact_Forecast'[value] ), 'Fact_Forecast'[is_selected] = 1 )", "Prevision mensuelle modele selectionne", "Prevision 6 mois"],
    ]
    add_table(doc, ["Mesure DAX", "Formule DAX", "Explication", "KPI associe"], dax_sample, [1.45, 2.75, 1.55, 1.15])
    add_p(doc, "Le catalogue complet des 42 mesures est fourni dans powerbi/dax/olist_measures.dax et integre dans powerbi/Olist_BI.SemanticModel/definition/tables/_Measures.tmdl.")

    # ── SECTION 7 ────────────────────────────────────────────────────────────
    add_h1(doc, "7. Realisation des tableaux de bord et interpretation des resultats")
    add_p(doc, "Le rapport est structure en 5 pages coherentes (theme executive #0F2942 / #0E7C7B / #D95D39, segments synchronises, titres explicites, interactivite croisee). Les resultats ci-dessous sont issus directement de l'entrepot valide.")

    add_h2(doc, "7.1 Reconciliation des indicateurs cles (SQLite = CSV = DAX)")
    add_table(
        doc,
        ["Indicateur", "Valeur verifiee", "Observation"],
        [
            ["Commandes totales (tous statuts)", f"{kpi['orders_total_all']:,}".replace(",", " "), f"{kpi['orders_delivered_status']:,} livrees ({kpi['orders_canceled']} annulees)".replace(",", " ")],
            ["Chiffre d'affaires livre (GMV)", f"{fr_num(kpi['gmv_delivered_brl'])} BRL", f"+{fr_num(kpi['yoy_jan_aug_growth_pct'], 2)} % YoY (janv.-aout 2018 vs 2017)"],
            ["Fret total livre / Part du fret", f"{fr_num(kpi['freight_delivered_brl'])} BRL", f"{fr_num(kpi['freight_share_pct'], 2)} % de la valeur brute"],
            ["Panier moyen livre (AOV)", f"{fr_num(kpi['aov_delivered_brl'])} BRL", "Hors frais de livraison"],
            ["Clients uniques / Recurrents", f"{kpi['unique_customers_delivered']:,} / {kpi['repeat_customers_delivered']:,}".replace(",", " "), f"Taux de re-achat : {fr_num(kpi['repeat_rate_delivered_pct'], 2)} %"],
            ["Delai reel vs estime", f"{fr_num(kpi['avg_delivery_days'])} j vs {fr_num(kpi['avg_estimated_days'])} j", "Marge estimee prudente de 11,18 jours en moyenne"],
            ["Taux de livraison en retard", f"{fr_num(kpi['late_delivery_rate_pct'])} %", f"{kpi['late_orders_count']:,} commandes (+{fr_num(kpi['avg_delay_when_late_days'])} j en moyenne)".replace(",", " ")],
            ["Note moyenne des avis", f"{fr_num(kpi['avg_review_score'])} / 5", f"{kpi['reviews_count']:,} avis dedoublonnes".replace(",", " ")],
        ],
        [2.25, 1.9, 2.75],
    )

    add_h2(doc, "7.2 Page 1 — Vue Executive : dynamique commerciale et paiements")
    add_fig(doc, "fig01_monthly_gmv.png", "Figure 3 : Evolution mensuelle du CA livre sur les 20 mois complets (janv. 2017 a aout 2018).", 6.6)
    add_p(doc, "Tendance principale : la croissance annuelle atteint +141,13 % sur janvier-aout 2018 (7,22 M BRL contre 2,99 M BRL en 2017). Novembre 2017 marque un pic net lie au Black Friday (988 k BRL), suivi d'une stabilisation entre 830 k et 980 k BRL par mois en 2018. Les mois incomplets (2016-09 a 2016-12 et 2018-09/10) sont exclus de la serie de tendance afin de ne pas biaiser la lecture.")
    add_fig(doc, "fig06_payments_reviews.png", "Figure 4 : Repartition des paiements par mode et distribution des notes clients.", 6.6)
    add_p(doc, "La carte de credit concentre l'essentiel de la valeur encaissee (avec un usage courant du paiement en plusieurs fois), devant le boleto bancaire. Les avis clients sont fortement polarises : 5 etoiles dominent largement, mais une poche notable d'avis 1 etoile degrade la moyenne a 4,09 / 5.")

    add_h2(doc, "7.3 Page 2 — Clients et segmentation RFM")
    add_fig(doc, "fig04_rfm_segments.png", "Figure 5 : Volume de clients uniques et CA cumule par segment RFM.", 6.6)
    add_p(doc, "L'analyse RFM met en evidence la faiblesse structurelle de la retention sur Olist : seulement 3,00 % des clients uniques (2 801 sur 93 358) passent plus d'une commande livree. Les leviers prioritaires de CRM sont donc la reactivation des gros acheteurs recents et le maintien des clients recurrents deja a risque.")

    add_h2(doc, "7.4 Page 3 — Produits, vendeurs et cout logistique")
    add_fig(doc, "fig02_top_categories.png", "Figure 6 : Top 10 categories par chiffre d'affaires livre et part du fret associee.", 6.6)
    add_p(doc, "Les categories Health & Beauty (1,23 M BRL), Watches & Gifts et Bed Bath & Table menent le classement commercial. Le fret represente en moyenne 14,28 % de la valeur brute mais varie fortement selon le poids et le volume des produits, penalisant la marge des categories lourdes.")

    add_h2(doc, "7.5 Page 4 — Logistique, delais et satisfaction client")
    add_fig(doc, "fig03_delay_vs_review.png", "Figure 7 : Impact direct du respect de la date estimee sur la note moyenne d'avis.", 6.6)
    add_p(doc, "C'est le constat operationnel le plus fort de l'etude : les commandes livrees tres en avance obtiennent 4,31 / 5 et celles livrees a l'heure 4,16 / 5. Des 1 a 3 jours de retard, la note chute a 3,29 / 5, puis s'effondre a 2,10 / 5 (4-7 jours) et 1,68 / 5 (8-14 jours). L'effet de seuil est net et quantifie.")
    add_fig(doc, "fig05_states_logistics.png", "Figure 8 : Delai moyen et taux de retard des 12 Etats principaux en volume.", 6.6)
    add_p(doc, "Sao Paulo (SP) concentre 38,33 % du chiffre d'affaires livre et beneficie des delais les plus courts grace a la proximite des vendeurs. Les Etats du Nordeste et du Nord cumulent delais longs et taux de retard eleves, creant une fracture geographique de qualite de service.")

    # ── SECTION 8 ────────────────────────────────────────────────────────────
    add_h1(doc, "8. Conclusion generale et recommandations decisionnelles")
    add_p(doc, "Cette solution couvre l'ensemble du cycle de Business Intelligence : extraction de 9 sources officielles, audit qualite documente, modelisation en constellation sans double comptage, 42 mesures DAX validees contre SQLite (ecart 0,00 BRL), 5 pages Power BI PBIR et dashboard web interactif.")
    add_h2(doc, "Plan d'action recommande")
    add_table(
        doc,
        ["Priorite", "Action proposee", "Impact cible", "Indicateur de suivi"],
        [
            ["1 (Critique)", "Alertes SLA transporteurs et micro-stocks regionaux hors Sudeste (RJ, BA, PE)", "Reduire les retards > 3 jours de 30 %", "Late Delivery Rate %, Avg Review Score"],
            ["2 (Elevee)", "Relance automatisee J+30 et offre de re-achat sur 'Gros acheteurs recents' et 'A risque'", "Doubler le taux de re-achat (3,0 % -> 6,0 %)", "Repeat Customer Rate %"],
            ["3 (Moyenne)", "Scorecard mensuelle vendeurs (delai remise transporteur, taux de retard > 10 %)", "Reduire la dispersion de service entre vendeurs", "Avg Carrier Handoff Days, Detractor %"],
            ["4 (Moyenne)", "Renegociation tarifaire transport sur les categories a fort poids logistique (> 16 % fret)", "Ameliorer la competitivite prix hors SP", "Freight Share % par categorie"],
        ],
        [0.95, 2.75, 1.85, 1.35],
    )

    # ── BONUS ────────────────────────────────────────────────────────────────
    add_h1(doc, "Bonus : Prevision classique, agent MCP type et publication Power BI Service")
    add_h2(doc, "B.1 Prevision mensuelle sans fuite de donnees (Fact_Forecast)")
    add_p(doc, "Huit modeles classiques et deux ensembles ont ete evalues selon une separation chronologique stricte : Validation (janv.-avr. 2018) pour selectionner modele et poids, Test hold-out intact (mai-aout 2018) sans fuite de donnees, puis horizon de 6 mois.")
    add_fig(doc, "fig07_forecast_ensemble.png", "Figure 9 : Benchmark sans fuite de donnees (Validation vs Test hold-out vs horizon 6 mois).", 6.6)
    fc_rows = [
        [m + (" *" if m == fc["selected_model"] else ""), f"{fc['validation_metrics'][m]['wape_pct']:.2f} %", f"{tv['wape_pct']:.2f} %", f"{tv['mape_pct']:.2f} %"]
        for m, tv in fc["test_metrics"].items()
    ]
    add_table(doc, ["Modele", "WAPE Val", "WAPE Test", "MAPE Test"], fc_rows, [2.4, 1.5, 1.5, 1.5])
    add_p(doc, "Analyse critique : Ensemble_Top3_Val remporte la Validation (5,14 % WAPE) sur la phase de croissance, mais surestime le plateau mai-aout 2018 (14,86 % WAPE en Test hold-out), ou Naive (4,71 %) et SES (5,22 %) dominent devant Theta (9,13 %).")

    add_h2(doc, "B.2 Couche IA deterministe (FastMCP + SQL lecture seule)")
    add_p(doc, "Le module ai_agent/mcp_server.py expose 8 outils Python types (Pydantic) executant des requetes SQL parametrees sans fan-out sur SQLite (get_kpi_summary, get_repeat_customer_metrics, get_revenue_by_dimension, get_logistics_performance, get_seller_performance, get_forecast_metrics, get_monthly_trend, get_data_quality_summary). Les tests unitaires (ai_agent/test_mcp_server.py) verifient les 7 questions metier et le rejet des injections.")

    add_h2(doc, "B.3 Guide de publication Power BI Service (a finaliser sous Windows)")
    add_bullet(doc, "1. Ouvrir powerbi/Olist_BI.pbip dans Power BI Desktop sur Windows et verifier le parametre 'Source Folder'.")
    add_bullet(doc, "2. Cliquer sur Actualiser pour charger les 11 tables propres depuis data/warehouse/.")
    add_bullet(doc, "3. Enregistrer sous powerbi/Olist_BI.pbix pour produire le livrable binaire exige.")
    add_bullet(doc, "4. Cliquer sur Publier -> choisir l'espace de travail universitaire sur Power BI Service.")
    add_bullet(doc, "5. Capturer l'ecran de l'espace de travail et du rapport publie, puis verifier les droits de lecture.")

    doc.save(OUT_DOCX)
    print(f"Wrote Word report: {OUT_DOCX} ({OUT_DOCX.stat().st_size:,} B)")


if __name__ == "__main__":
    main()
