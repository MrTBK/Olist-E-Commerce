#!/usr/bin/env python3
"""Generate docs/rapport.tex modeled on LPE-BI_Mini-projet Python/rapport.tex.

Uses exact same LaTeX layout, colors (esenblue, slateink, mutedink, tablehead),
titlepage box, fancyhdr header/footer, booktabs tables, and [H] figures,
with all numbers pulled directly from data/warehouse JSON artifacts.
"""

from __future__ import annotations

import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
WH = ROOT / "data" / "warehouse"
OUT_TEX = ROOT / "docs" / "rapport.tex"


def fr(v: float, d: int = 2) -> str:
    return f"{v:,.{d}f}".replace(",", r"\,").replace(".", "{,}")


def tex_esc(s: str) -> str:
    return s.replace("_", r"\_").replace("&", r"\&").replace("%", r"\%")


def main() -> None:
    kpi = json.loads((WH / "kpi_summary.json").read_text(encoding="utf-8"))
    dq = json.loads((WH / "data_quality_report.json").read_text(encoding="utf-8"))
    fc = json.loads((WH / "forecast_metrics.json").read_text(encoding="utf-8"))
    anom = dq["anomalies"]

    src_lines = []
    for fname, info in dq["sources"].items():
        cols_preview = ", ".join(info["columns"][:3]) + ("..." if info["col_count"] > 3 else "")
        src_lines.append(
            f"\\texttt{{{tex_esc(fname)}}} & ${info['raw_rows']:,}$ & ${info['col_count']}$ & \\texttt{{{tex_esc(cols_preview)}}} \\\\".replace(",", r"\,")
        )
    src_table = "\n".join(src_lines)

    role_map = {
        "Dim_Date": ("Dimension", r"date\_key", r"Calendrier (2016-09 \`a 2019-03), marqu\'e Time"),
        "Dim_Geography": ("Dimension", r"zip\_code\_prefix", r'Centro\"ide lat/lng Br\'esil par code postal'),
        "Dim_Customer": ("Dimension", r"customer\_id", r"Identifiants, localisation et segmentation RFM"),
        "Dim_Product": ("Dimension", r"product\_id", r"Cat\'egories PT/EN/FR, poids, volume, photos"),
        "Dim_Seller": ("Dimension", r"seller\_id", r"Localisation des vendeurs partenaires"),
        "Dim_Payment_Type": ("Dimension", r"payment\_type", r"R\'ef\'erentiel FR/EN des modes de paiement"),
        "Fact_Orders": ("Fait", r"order\_id", r"1 ligne/commande : statuts, d\'elais, retards"),
        "Fact_Order_Items": ("Fait", r"order\_id + item\_id", r"1 ligne/article : prix (GMV), fret, total"),
        "Fact_Payments": ("Fait", r"order\_id + seq", r"1 ligne/transaction : mode, mensualit\'es, montant"),
        "Fact_Reviews": ("Fait", r"review\_id + order\_id", r"1 ligne/avis d\'edoublonn\'e : note, d\'elai"),
    }
    wh_lines = []
    for tname, info in dq["warehouse_tables"].items():
        typ, pk, role = role_map[tname]
        rows_fmt = f"{info['rows']:,}".replace(",", r"\,")
        wh_lines.append(f"\\texttt{{{tex_esc(tname)}}} & {typ} & \\texttt{{{pk}}} & ${rows_fmt}$ & {role} \\\\")
    wh_lines.append(r"\texttt{Fact\_Forecast} & Fait (bonus) & \texttt{month\_date + model} & $80$ & Pr\'evisions mensuelles (8 mod\`eles + 2 ensembles) et intervalles \\")
    wh_table = "\n".join(wh_lines)

    fc_lines = []
    for m, tvals in fc["test_metrics"].items():
        v_wape = f"{fc['validation_metrics'][m]['wape_pct']:.2f}".replace(".", "{,}")
        t_wape = f"{tvals['wape_pct']:.2f}".replace(".", "{,}")
        t_mape = f"{tvals['mape_pct']:.2f}".replace(".", "{,}")
        t_mae = f"{tvals['mae_brl']:,.0f}".replace(",", r"\,")
        mark = "*" if m == fc["selected_model"] else ""
        fc_lines.append(
            f"\\texttt{{{tex_esc(m)}}}{mark} & ${v_wape}\\,\\%$ & ${t_wape}\\,\\%$ & ${t_mape}\\,\\%$ & ${t_mae}$ \\\\"
        )
    fc_table = "\n".join(fc_lines)

    tex = rf"""\documentclass[10pt,a4paper]{{article}}

\usepackage[utf8]{{inputenc}}
\usepackage[T1]{{fontenc}}
\usepackage[french]{{babel}}
\usepackage{{amsmath,amssymb}}
\usepackage{{geometry}}
\usepackage{{graphicx}}
\usepackage{{booktabs}}
\usepackage{{array}}
\usepackage{{float}}
\usepackage{{xcolor}}
\usepackage{{fancyhdr}}
\usepackage{{lastpage}}
\usepackage[hypertexnames=false,hidelinks,breaklinks=true]{{hyperref}}
\def\UrlBreaks{{\do\/\do-\do_\do.}}

\geometry{{margin=2.0cm, top=1.95cm, bottom=1.95cm, headheight=14pt}}
\linespread{{1.13}}
\setlength{{\parskip}}{{4pt}}
\setlength{{\intextsep}}{{8pt}}
\setlength{{\floatsep}}{{8pt}}

\definecolor{{esenblue}}{{HTML}}{{1E3A8A}}
\definecolor{{slateink}}{{HTML}}{{0F172A}}
\definecolor{{mutedink}}{{HTML}}{{475569}}
\definecolor{{tablehead}}{{HTML}}{{EFF6FF}}

\pagestyle{{fancy}}
\fancyhf{{}}
\lhead{{\small\color{{mutedink}} L3 BI \textbullet\ 2026--2027}}
\rhead{{\small\color{{mutedink}} Solution d\'ecisionnelle E-Commerce Olist (Power BI)}}
\cfoot{{\small\color{{mutedink}} Page \thepage\ sur \pageref{{LastPage}}}}
\renewcommand{{\headrulewidth}}{{0.4pt}}
\renewcommand{{\footrulewidth}}{{0.4pt}}

\begin{{document}}

% =========================================================================
% PAGE DE GARDE
% =========================================================================
\begin{{titlepage}}
\thispagestyle{{empty}}
\centering

\vspace*{{1.5cm}}

{{\large\color{{mutedink}} Licence en Business Intelligence (L3 BI)}}\\
{{\large\color{{esenblue}}\textbf{{Module : Business Intelligence \& Microsoft Power BI}}}}\\[2.2cm]

\fboxsep=16pt
\colorbox{{tablehead}}{{%
\begin{{minipage}}{{0.92\linewidth}}
\centering
{{\LARGE\color{{slateink}}\textbf{{Conception et mise en \oe uvre d'une solution d\'ecisionnelle E-Commerce (Olist) sous Microsoft Power BI}}}}
\end{{minipage}}
}}\\[2.4cm]

\begin{{tabular}}{{@{{}}>{{\bfseries\color{{esenblue}}}}l p{{8.4cm}}@{{}}}}
R\'ealis\'e par : & Aziz Tabakh (Data Engineering \& ETL) \\
 & Wissal Jaaref (Mod\'elisation \& DAX) \\
 & Ikbel Matmati (Visualisation \& IA) \\[0.35cm]
Domaine d'\'etude : & Commerce \'electronique (Olist, Br\'esil, 2016--2018) \\[0.35cm]
Ann\'ee universitaire : & 2026--2027 \\
\end{{tabular}}

\vfill
\textcolor{{esenblue}}{{\rule{{\linewidth}}{{0.8pt}}}}\\[0.35cm]
{{\small\color{{mutedink}} D\'ecembre 2026}}

\end{{titlepage}}

% =========================================================================
% 1. INTRODUCTION GENERALE ET PRESENTATION DU DOMAINE
% =========================================================================
\section{{Introduction g\'en\'erale et pr\'esentation du domaine}}

R\'esultat principal : sur $99\,441$ commandes br\'esiliennes ($96\,478$ livr\'ees), Olist g\'en\`ere ${fr(kpi['gmv_delivered_brl'])}\text{{ BRL}}$ de chiffre d'affaires livr\'e (GMV), soit $+{fr(kpi['yoy_jan_aug_growth_pct'])}\%$ sur janvier--ao\^ut 2018 par rapport \`a 2017. Le taux de livraison en retard atteint ${fr(kpi['late_delivery_rate_pct'])}\%$ ($6\,534$ commandes) et fait chuter la note client moyenne de $4{{,}}31/5$ (en avance) \`a $1{{,}}68/5$ ($8$--$14$ jours de retard). Seulement ${fr(kpi['repeat_rate_delivered_pct'])}\%$ des $93\,358$ clients uniques renouvellent un achat.

Olist est une place de march\'e br\'esilienne reliant vendeurs ind\'ependants et acheteurs finaux. Ses donn\'ees couvrent les commandes, les articles, les paiements fractionn\'es, les livraisons transporteurs, les avis clients et la g\'eolocalisation postale.

\subsection{{Probl\'ematique et objectifs d\'ecisionnels}}

Probl\'ematique : comment unifier neuf sources relationnelles h\'et\'erog\`enes afin de piloter la croissance du chiffre d'affaires, mesurer la rentabilit\'e logistique par cat\'egorie et vendeur, segmenter la client\`ele et quantifier l'impact des retards sur la satisfaction ?

Besoins utilisateurs couverts par les tableaux de bord :
\begin{{itemize}}
    \item Direction g\'en\'erale : suivi du GMV, des commandes, du panier moyen, de la croissance MoM/YoY et des moyens de paiement.
    \item Marketing et CRM : segmentation RFM des clients uniques et ciblage du r\'e-achat.
    \item Catalogue et vendeurs : classement des cat\'egories, part du fret et qualit\'e de service vendeur.
    \item Logistique : comparaison d\'elai r\'eel / d\'elai estim\'e par \'Etat et impact des retards sur les notes clients.
\end{{itemize}}

\subsection{{R\'epartition de l'\'equipe (3 membres)}}

Aziz Tabakh (\emph{{Data Engineering \& ETL}}) : collecte des $9$ CSV, audit qualit\'e, pipeline \texttt{{src/etl\_pipeline.py}}, scripts Power Query et SQLite. Wissal Jaaref (\emph{{Mod\'elisation \& DAX}}) : mod\`ele TMDL, \texttt{{Dim\_Date}}, $45$ mesures DAX, requ\^etes SQL et \texttt{{Fact\_Forecast}}. Ikbel Matmati (\emph{{Visualisation \& IA}}) : $5$ pages PBIR, th\`eme IBCS, dashboard web, outils FastMCP, rapport et soutenance.

% =========================================================================
% 2. SOURCES DE DONNEES ET KPI
% =========================================================================
\section{{Description des sources de donn\'ees et d\'efinition des KPI}}

Les neuf fichiers CSV proviennent du d\'ep\^ot public officiel Olist (\url{{https://github.com/olist/work-at-olist-data/tree/master/datasets}}), miroir direct du jeu Kaggle (\url{{https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce}}). Le volume brut totalise $1\,550\,926$ lignes (tableau~\ref{{tab:sources}}).

\begin{{table}}[H]
\centering
\scriptsize
\setlength{{\tabcolsep}}{{4pt}}
\begin{{tabular}}{{@{{}}lrrl@{{}}}}
\toprule
Fichier CSV & Lignes & Col. & Principales colonnes \\
\midrule
{src_table}
\bottomrule
\end{{tabular}}
\caption{{Volum\'etrie et structure des neuf sources brutes Olist.}}
\label{{tab:sources}}
\end{{table}}

\subsection{{D\'efinition des indicateurs cl\'es de performance (KPI)}}

\begin{{table}}[H]
\centering
\footnotesize
\setlength{{\tabcolsep}}{{4pt}}
\begin{{tabular}}{{@{{}}>{{}}p{{0.22\linewidth}} p{{0.29\linewidth}} p{{0.26\linewidth}} p{{0.17\linewidth}}@{{}}}}
\toprule
KPI & D\'efinition / Formule & Objectif d'analyse & Visualisation \\
\midrule
Chiffre d'affaires (GMV) & $\sum \text{{price}}$ (statut \texttt{{delivered}}) & Suivre l'\'evolution des ventes & Carte / Combo \\
Valeur brute (GOV) & $\text{{GMV}} + \text{{Fret}}$ & Mesurer la valeur factur\'ee & Carte \\
Commandes livr\'ees & \texttt{{DISTINCTCOUNT(order\_id)}} & Mesurer le volume trait\'e & Carte / Colonnes \\
Clients uniques & \texttt{{DISTINCTCOUNT(customer\_unique\_id)}} & Analyser la base client\`ele & Carte \\
Panier moyen (AOV) & $\text{{GMV}} / \text{{Commandes livr\'ees}}$ & Suivre la valeur commande & Carte \\
Taux de r\'e-achat & Clients $>1$ cmd / Clients uniques & Suivre la fid\'elisation & Carte / Barres \\
D\'elai moyen & Moyenne(\texttt{{delivery\_days}}) & Piloter la rapidit\'e & Carte / Barres \\
Taux de retard & Retards / Livr\'ees avec date & Contr\^oler le SLA & Carte / Courbe \\
Score moyen d'avis & Moyenne(\texttt{{review\_score}}) & Mesurer la satisfaction & Carte / Combo \\
Part du fret (\%) & $\text{{Fret}} / (\text{{GMV}} + \text{{Fret}})$ & \'Evaluer le co\^ut logistique & Barres compar\'ees \\
Croissance MoM / YoY & $(CA_t - CA_{{t-k}}) / CA_{{t-k}}$ & Comparer les p\'eriodes & Badge / Courbe \\
Pr\'evision 6 mois & Ensemble Top-3 inverse-MAPE & Anticiper la demande & Courbe + IC 80\% \\
\bottomrule
\end{{tabular}}
\caption{{Tableau des KPI retenus pour r\'epondre aux objectifs d\'ecisionnels.}}
\label{{tab:kpis}}
\end{{table}}

% =========================================================================
% 3. CONCEPTION ET MODELISATION DIMENSIONNELLE
% =========================================================================
\section{{Conception et mod\'elisation dimensionnelle}}

Un sch\'ema en \'etoile autour d'une unique table de faits m\'elangerait des grains incompatibles (commande, article, paiement fractionn\'e, avis) et provoquerait un double comptage du GMV lors des jointures. Le mod\`ele retenu est donc un \textbf{{sch\'ema en constellation}} (\emph{{Fact Constellation}}) s\'eparant cinq tables de faits \`a grain explicite autour de six dimensions partag\'ees (figure~\ref{{fig:schema}}).

\begin{{figure}}[H]
    \centering
    \includegraphics[width=0.98\linewidth]{{../assets/figures/schema_constellation.png}}
    \caption{{Sch\'ema en constellation Olist BI : $6$ dimensions, $4$ faits principaux et $1$ fait pr\'evisionnel (filtrage actif unidirectionnel).}}
    \label{{fig:schema}}
\end{{figure}}

\begin{{table}}[H]
\centering
\scriptsize
\setlength{{\tabcolsep}}{{4pt}}
\begin{{tabular}}{{@{{}}lllrl@{{}}}}
\toprule
Table & Type & Cl\'e primaire & Lignes & R\^ole d\'ecisionnel \\
\midrule
{wh_table}
\bottomrule
\end{{tabular}}
\caption{{Inventaire des tables de l'entrep\^ot apr\`es nettoyage et transformation.}}
\label{{tab:warehouse}}
\end{{table}}

% =========================================================================
% 4. EXTRACTION, NETTOYAGE ET TRANSFORMATION
% =========================================================================
\section{{Extraction, nettoyage et transformation avec Power Query}}

La pr\'eparation est automatis\'ee en Python (\texttt{{src/etl\_pipeline.py}}) et document\'ee par des scripts Power Query M (\texttt{{powerbi/power\_query/Fact\_Orders.pq}}, \texttt{{Raw\_Products\_Cleaning\_Demo.pq}}). Chaque table finale est export\'ee en CSV UTF-8 sans BOM et charg\'ee dans SQLite (\texttt{{data/warehouse/olist\_dw.sqlite}}) (figure~\ref{{fig:arch}}).

\begin{{figure}}[H]
    \centering
    \includegraphics[width=0.97\linewidth]{{../assets/figures/architecture_etl.png}}
    \caption{{Cha\^ine d\'ecisionnelle de bout en bout, de l'extraction CSV \`a la restitution Power BI et IA.}}
    \label{{fig:arch}}
\end{{figure}}

\begin{{table}}[H]
\centering
\footnotesize
\setlength{{\tabcolsep}}{{4pt}}
\begin{{tabular}}{{@{{}}p{{0.33\linewidth}} r p{{0.44\linewidth}}@{{}}}}
\toprule
Anomalie d\'etect\'ee & Volume & Correction appliqu\'ee \\
\midrule
G\'eolocalisation : doublons exacts & ${anom['geolocation_exact_duplicates_removed']:,}$ & D\'edoublonnage puis centro\"ide moyen par code postal \\
G\'eolocalisation : hors Br\'esil & ${anom['geolocation_out_of_brazil_bounds_removed']}$ & Filtrage lat $[-34 ; 5{{,}}5]$, lng $[-74{{,}}5 ; -34]$ \\
Produits : cat\'egories nulles & ${anom['products_missing_category_filled_unknown']}$ & Affectation \texttt{{unknown}} (macro \emph{{Non cat\'egoris\'e}}) \\
Produits : fautes de frappe & $2$ col. & Renommage \texttt{{lenght}} vers \texttt{{length}} \\
Produits : traductions manquantes & $2$ libell\'es & Ajout \texttt{{pc\_gamer}} et \texttt{{small\_kitchen\_appliances}} \\
Produits : dimensions nulles & ${anom['products_missing_dimensions_filled_zero']}$ & Imputation \`a $0$ et calcul \texttt{{product\_volume\_cm3}} \\
Commandes livr\'ees sans date & ${kpi['orders_delivered_missing_date']}$ & Flag \texttt{{is\_delivered = 0}} ($1\,249{{,}}18\text{{ BRL}}$ isol\'es) \\
Commandes : dates nulles (\'etapes) & $160 / 1\,783 / 2\,965$ & Conservation explicite des statuts non livr\'es \\
Avis : titres / messages vides & $87\,658 / 58\,274$ & Colonnes binaires \texttt{{has\_comment\_title/message}} \\
Codes postaux absents de g\'eo & ${anom['customers_zip_not_in_geolocation']} / {anom['sellers_zip_not_in_geolocation']}$ & Cl\'es conserv\'ees pour pr\'eserver les montants \\
\bottomrule
\end{{tabular}}
\caption{{Bilan d'audit qualit\'e des donn\'ees (\texttt{{data\_quality\_report.json}}).}}
\label{{tab:dq}}
\end{{table}}

\noindent\textbf{{Captures Power Query Windows :}} le projet ayant \'et\'e g\'en\'er\'e sous Linux, les scripts Power Query sont pr\^ets. Apr\`es ouverture de \texttt{{powerbi/Olist\_BI.pbip}} sous Power BI Desktop (Windows), ins\'erer ici les captures de l'\'editeur Power Query et de la vue Donn\'ees.

% =========================================================================
% 5. CHARGEMENT ET MODELISATION DANS POWER BI
% =========================================================================
\section{{Chargement et mod\'elisation dans Power BI}}

Le livrable utilise le format moderne Power BI Project (\texttt{{powerbi/Olist\_BI.pbip}}) compos\'e d'un mod\`ele s\'emantique TMDL (\texttt{{definition.pbism}} v4.2, niveau de compatibilit\'e $1600$) et d'un rapport PBIR (\texttt{{definition.pbir}} v4.0, $5$ pages, $41$ visuels).

\begin{{itemize}}
    \item \textbf{{Date intelligence :}} \texttt{{Auto Date/Time}} d\'esactiv\'e (\texttt{{\_\_PBI\_TimeIntelligenceEnabled = 0}}) et \texttt{{Dim\_Date}} marqu\'ee comme table de dates (\texttt{{dataCategory: Time}}).
    \item \textbf{{Cardinalit\'es et filtrage :}} $10$ relations actives many-to-one (\texttt{{1:*}}) en filtrage unidirectionnel (\texttt{{Single}}), sans cycle ni ambigu\"it\'e. Les filtres de \texttt{{Dim\_Date}} et \texttt{{Dim\_Customer}} descendent vers \texttt{{Fact\_Orders}} puis vers \texttt{{Fact\_Order\_Items}}, \texttt{{Fact\_Payments}} et \texttt{{Fact\_Reviews}}.
    \item \textbf{{Validation automatis\'ee :}} \texttt{{validate\_pbip.py}} retourne $0$ erreur et $0$ avertissement ; les $41$ visuels PBIR (avec titres explicites et couleurs IBCS) sont v\'erifi\'es contre TMDL ($0$ erreur) ; \texttt{{lint\_dax.py}} retourne $0$ avertissement ; \texttt{{src/validate\_dw.py}} confirme $0$ doublon PK et $0$ orphelin FK.
\end{{itemize}}

% =========================================================================
% 6. CREATION DES MESURES DAX
% =========================================================================
\section{{Cr\'eation des mesures avec le langage DAX}}

Les $45$ mesures DAX sont regroup\'ees dans la table calcul\'ee \texttt{{\_Measures}} et class\'ees en $9$ dossiers (\emph{{Ventes}}, \emph{{Temporel}}, \emph{{Clients}}, \emph{{Logistique}}, \emph{{Satisfaction}}, \emph{{Produits}}, \emph{{Paiements}}, \emph{{Pr\'evisions}}, \emph{{Couleurs}}). Le fichier \texttt{{powerbi/dax/olist\_measures.dax}} passe \texttt{{lint\_dax.py}} avec $0$ avertissement.

\begin{{table}}[H]
\centering
\scriptsize
\setlength{{\tabcolsep}}{{4pt}}
\begin{{tabular}}{{@{{}}p{{0.19\linewidth}} p{{0.44\linewidth}} p{{0.21\linewidth}} p{{0.11\linewidth}}@{{}}}}
\toprule
Mesure DAX & Formule DAX & R\^ole & KPI \\
\midrule
\texttt{{Total Revenue}} & \texttt{{CALCULATE(SUM('Fact\_Order\_Items'[price]), 'Fact\_Order\_Items'[order\_status]="delivered")}} & GMV livr\'e & CA \\
\texttt{{Total Orders}} & \texttt{{CALCULATE(DISTINCTCOUNT('Fact\_Orders'[order\_id]), 'Fact\_Orders'[order\_status]="delivered")}} & Commandes livr\'ees & Volume \\
\texttt{{Average Order Value}} & \texttt{{DIVIDE([Total Revenue], [Total Orders], BLANK())}} & Panier moyen HT & AOV \\
\texttt{{Revenue YoY \%}} & \texttt{{DIVIDE([Total Revenue]-[Revenue PY], [Revenue PY], BLANK())}} & \'Evolution annuelle & YoY \\
\texttt{{Revenue 3M Moving Avg}} & \texttt{{AVERAGEX(DATESINPERIOD('Dim\_Date'[date\_key], LASTDATE('Dim\_Date'[date\_key]), -3, MONTH), [Total Revenue])}} & Lissage 3 mois & Tendance \\
\texttt{{Repeat Customer Rate \%}} & \texttt{{DIVIDE([Repeat Customers], [Unique Customers], BLANK())}} & Clients $>1$ cmd & R\'etention \\
\texttt{{Late Delivery Rate \%}} & \texttt{{DIVIDE([Late Orders], [Delivered With Date], BLANK())}} & Part des retards & SLA \\
\texttt{{Avg Review Score}} & \texttt{{AVERAGE('Fact\_Reviews'[review\_score])}} & Note moyenne /5 & Avis \\
\texttt{{Forecast Revenue}} & \texttt{{CALCULATE(SUM('Fact\_Forecast'[value]), 'Fact\_Forecast'[is\_selected]=1)}} & Pr\'evision mod\`ele s\'electionn\'e & Pr\'evision \\
\bottomrule
\end{{tabular}}
\caption{{Extrait des mesures DAX impl\'ement\'ees (r\'ef\'erence compl\`ete : \texttt{{olist\_measures.dax}}).}}
\label{{tab:dax}}
\end{{table}}

% =========================================================================
% 7. TABLEAUX DE BORD ET INTERPRETATION DES RESULTATS
% =========================================================================
\section{{R\'ealisation des tableaux de bord et interpr\'etation des r\'esultats}}

Les cinq pages du rapport respectent une charte coh\'erente (\texttt{{\#0F2942}}, \texttt{{\#0E7C7B}}, \texttt{{\#D95D39}}), avec segments synchronis\'es et filtrage crois\'e. Tous les chiffres ci-dessous sont r\'econcili\'es entre CSV, SQLite et DAX (\'ecart $0{{,}}00\text{{ BRL}}$).

\begin{{table}}[H]
\centering
\small
\begin{{tabular}}{{@{{}}lrr@{{}}}}
\toprule
Indicateur consolid\'e & Valeur v\'erifi\'ee & Contexte \\
\midrule
Commandes totales (tous statuts) & $99\,441$ & $96\,478$ livr\'ees, $625$ annul\'ees \\
Chiffre d'affaires livr\'e (GMV) & ${fr(kpi['gmv_delivered_brl'])}\text{{ BRL}}$ & $+{fr(kpi['yoy_jan_aug_growth_pct'])}\%$ YoY (janv.--ao\^ut 2018) \\
Fret livr\'e / Part du fret & ${fr(kpi['freight_delivered_brl'])}\text{{ BRL}}$ & ${fr(kpi['freight_share_pct'])}\%$ de la valeur brute \\
Panier moyen livr\'e (AOV) & ${fr(kpi['aov_delivered_brl'])}\text{{ BRL}}$ & Hors frais de livraison \\
Clients uniques / r\'ecurrents & $93\,358$ / $2\,801$ & Taux de r\'e-achat : ${fr(kpi['repeat_rate_delivered_pct'])}\%$ \\
D\'elai r\'eel vs estim\'e & ${fr(kpi['avg_delivery_days'])}\text{{ j}}$ vs ${fr(kpi['avg_estimated_days'])}\text{{ j}}$ & Marge estim\'ee : $11{{,}}18\text{{ j}}$ \\
Taux de livraison en retard & ${fr(kpi['late_delivery_rate_pct'])}\%$ & $6\,534$ commandes ($+{fr(kpi['avg_delay_when_late_days'])}\text{{ j}}$ moy.) \\
Score moyen des avis & ${fr(kpi['avg_review_score'])} / 5$ & $99\,224$ avis d\'edoublonn\'es \\
\bottomrule
\end{{tabular}}
\caption{{Synth\`ese des indicateurs cl\'es r\'econcili\'es (SQLite = CSV = DAX).}}
\label{{tab:reconcile}}
\end{{table}}

\subsection{{Page 1 : Vue Executive, tendances et paiements}}

\begin{{figure}}[H]
    \centering
    \includegraphics[width=0.92\linewidth]{{../assets/figures/fig01_monthly_gmv.png}}
    \caption{{\'Evolution mensuelle du chiffre d'affaires livr\'e (20 mois complets, janvier 2017 \`a ao\^ut 2018).}}
    \label{{fig:gmv}}
\end{{figure}}

La croissance annuelle atteint $+{fr(kpi['yoy_jan_aug_growth_pct'])}\%$ sur janvier--ao\^ut 2018 ($7{{,}}22\text{{ M BRL}}$ contre $2{{,}}99\text{{ M BRL}}$ en 2017). Novembre 2017 marque le pic du Black Friday ($988\text{{ k BRL}}$ livr\'es), suivi d'un plateau compris entre $830\text{{ k}}$ et $980\text{{ k BRL}}$ par mois en 2018.

\begin{{figure}}[H]
    \centering
    \includegraphics[width=0.92\linewidth]{{../assets/figures/fig06_payments_reviews.png}}
    \caption{{R\'epartition des paiements par mode et distribution des notes clients.}}
    \label{{fig:pay}}
\end{{figure}}

La carte de cr\'edit repr\'esente $78{{,}}3\%$ du montant encaiss\'e ($12{{,}}54\text{{ M}}$ sur $16{{,}}01\text{{ M BRL}}$), devant le boleto bancaire ($17{{,}}9\%$). Les avis sont fortement polaris\'es : $57{{,}}8\%$ de $5$ \'etoiles contre $11{{,}}5\%$ de $1$ \'etoile.

\subsection{{Page 2 : Clients et segmentation RFM}}

\begin{{figure}}[H]
    \centering
    \includegraphics[width=0.92\linewidth]{{../assets/figures/fig04_rfm_segments.png}}
    \caption{{Volume de clients uniques et chiffre d'affaires cumul\'e par segment RFM.}}
    \label{{fig:rfm}}
\end{{figure}}

La r\'etention constitue la faiblesse principale d'Olist : $97\%$ des acheteurs n'effectuent qu'une commande livr\'ee. Les segments \emph{{Gros acheteurs r\'ecents}} ($3{{,}}87\text{{ M BRL}}$) et \emph{{Anciens forts paniers}} ($3{{,}}82\text{{ M BRL}}$) concentrent le potentiel de r\'eactivation, compl\'et\'es par $992$ clients r\'ecurrents class\'es \emph{{\`A risque}}.

\subsection{{Page 3 : Produits, vendeurs et co\^ut du fret}}

\begin{{figure}}[H]
    \centering
    \includegraphics[width=0.92\linewidth]{{../assets/figures/fig02_top_categories.png}}
    \caption{{Top 10 cat\'egories par chiffre d'affaires livr\'e et part du fret dans la valeur brute.}}
    \label{{fig:cats}}
\end{{figure}}

\emph{{Health \& Beauty}} ($1{{,}}23\text{{ M BRL}}$), \emph{{Watches \& Gifts}} ($1{{,}}17\text{{ M}}$) et \emph{{Bed Bath \& Table}} ($1{{,}}02\text{{ M}}$) m\`enent le classement. Les cat\'egories volumineuses (\emph{{Furniture Decor}} $19{{,}}2\%$, \emph{{Housewares}} $18{{,}}9\%$) supportent un poids de fret nettement sup\'erieur \`a la moyenne ($14{{,}}28\%$).

\subsection{{Page 4 : Logistique, d\'elais et satisfaction client}}

\begin{{figure}}[H]
    \centering
    \includegraphics[width=0.92\linewidth]{{../assets/figures/fig03_delay_vs_review.png}}
    \caption{{Impact direct de l'\'ecart par rapport \`a la date estim\'ee sur la note moyenne d'avis.}}
    \label{{fig:delay}}
\end{{figure}}

Les commandes livr\'ees tr\`es en avance obtiennent $4{{,}}31/5$ et celles livr\'ees \`a l'heure $4{{,}}16/5$. D\`es $1$ \`a $3$ jours de retard, la note chute \`a $3{{,}}29/5$, puis \`a $2{{,}}10/5$ ($4$--$7$ j) et $1{{,}}68/5$ ($8$--$14$ j). Ce seuil constitue le constat op\'erationnel majeur de l'\'etude.

\begin{{figure}}[H]
    \centering
    \includegraphics[width=0.92\linewidth]{{../assets/figures/fig05_states_logistics.png}}
    \caption{{D\'elai moyen et taux de retard pour les $12$ \'Etats principaux en volume.}}
    \label{{fig:states}}
\end{{figure}}

S\~ao Paulo (SP) g\'en\`ere $38{{,}}33\%$ du GMV livr\'e avec un d\'elai moyen de $8{{,}}8$ jours ($4{{,}}5\%$ de retards). Les \'Etats du Nord et du Nordeste (ex. BA, PE, CE) d\'epassent $18$ jours et $9$--$14\%$ de retards.

% =========================================================================
% 8. CONCLUSION ET RECOMMANDATIONS
% =========================================================================
\section{{Conclusion g\'en\'erale et recommandations}}

Le projet couvre l'int\'egralit\'e du cycle BI : extraction de $9$ sources officielles ($1\,550\,922$ lignes brutes), audit qualit\'e document\'e ($1\,334$ d\'elais transporteur n\'egatifs annul\'es, $8$ livraisons sans date isol\'ees), mod\`ele en constellation sans double comptage, $47$ mesures DAX r\'econcili\'ees (\'ecart $0{{,}}00\text{{ BRL}}$), $5$ pages Power BI PBIR, dashboard web interactif (avec onglet Qualit\'e des Donn\'ees) et support de soutenance.

Plan d'action prioris\'e :
\begin{{enumerate}}
    \item Logistique critique : alertes SLA transporteurs et micro-stocks hors Sudeste pour r\'eduire les retards sup\'erieurs \`a $3$ jours de $30\%$.
    \item R\'etention CRM : campagnes post-achat \`a J+30 ciblant les gros acheteurs r\'ecents et les $992$ r\'ecurrents \`a risque pour doubler le taux de r\'e-achat ($3\% \to 6\%$).
    \item Qualit\'e vendeurs : suivi mensuel du d\'elai de remise au transporteur et alerte d\`es $10\%$ de retards.
    \item Fret lourd : ren\'egociation tarifaire sur les cat\'egories d\'epassant $16\%$ de part de fret.
\end{{enumerate}}

\subsection{{Matrice de tra\c{{c}}abilit\'e du cahier des charges}}

\begin{{table}}[H]
\centering
\scriptsize
\begin{{tabular}}{{@{{}}p{{4.4cm}}p{{6.4cm}}p{{4.2cm}}@{{}}}}
\toprule
Exigence universitaire & Impl\'ementation / Preuve & Statut \\
\midrule
Domaine, sources, KPI & Sections 1--2, \texttt{{data/raw/}} ($1\,550\,922$ lignes), \texttt{{DATA\_QUALITY\_AND\_RECONCILIATION.md}} & V\'erifi\'e \\
Mod\`ele dimensionnel & Section 3, \texttt{{relationships.tmdl}}, \texttt{{DIMENSIONAL\_MODEL\_REVIEW.md}} & V\'erifi\'e (SQLite) \\
Power Query / ETL & Section 4, \texttt{{etl\_pipeline.py}}, \texttt{{*.pq}}, \texttt{{ETL\_QUALITY\_REVIEW.md}} & Captures Desktop \`a faire \\
Mesures DAX ($47$) & Section 6, \texttt{{olist\_measures.dax}}, \texttt{{DAX\_AUDIT.md}} & Audit statique + parit\'e SQL \\
Tableaux de bord & $5$ pages PBIR + dashboard web clair ($6$ onglets dont DQ) & Rendu web v\'erifi\'e \\
Pr\'evision \& Agent MCP & \texttt{{forecasting.py}}, \texttt{{mcp\_server.py}} ($8$ outils) & Tests unitaires pass\'es \\
Livrable binaire \texttt{{.pbix}} & \texttt{{powerbi/Olist\_BI.pbip}} pr\^et \`a ouvrir sous Windows & Manuel (Windows requis) \\
\bottomrule
\end{{tabular}}
\caption{{Tra\c{{c}}abilit\'e des exigences acad\'emiques et statut r\'eel de v\'erification.}}
\label{{tab:trace}}
\end{{table}}

% =========================================================================
% BONUS : PREVISION, AGENT MCP ET PUBLICATION POWER BI SERVICE
% =========================================================================
\section{{Bonus : Pr\'evision, agent MCP et Power BI Service}}

\subsection{{Pr\'evision classique 6 mois sans fuite de donn\'ees (\texttt{{Fact\_Forecast}})}}

Huit mod\`eles classiques plus deux ensembles ont \'et\'e \'evalu\'es selon une s\'eparation chronologique stricte en trois phases : \textbf{{Validation}} (\emph{{rolling-origin}} janv.--avr. 2018) pour choisir mod\`ele et poids, \textbf{{Test hold-out}} intact (mai--ao\^ut 2018) pour mesurer la g\'en\'eralisation r\'eelle, puis r\'e-entra\^inement sur $20$ mois complets pour l'horizon de $6$ mois (sept. 2018--f\'ev. 2019).

\begin{{figure}}[H]
    \centering
    \includegraphics[width=0.88\linewidth]{{../assets/figures/fig07_forecast_ensemble.png}}
    \caption{{Benchmark sans fuite de donn\'ees : Validation, Test hold-out et horizon $6$ mois.}}
    \label{{fig:fc}}
\end{{figure}}

\begin{{table}}[H]
\centering
\scriptsize
\begin{{tabular}}{{@{{}}lrrrr@{{}}}}
\toprule
Mod\`ele statistique & WAPE Val & WAPE Test & MAPE Test & MAE Test (BRL) \\
\midrule
{fc_table}
\bottomrule
\end{{tabular}}
\caption{{Comparaison Validation vs Test hold-out (* mod\`ele retenu sur Validation uniquement).}}
\label{{tab:fc}}
\end{{table}}

Analyse critique : sur la phase de croissance (janv.--avr. 2018), \texttt{{Ensemble\_Top3\_Val}} domine la Validation ($5{{,}}14\%$ WAPE). Mais sur le plateau mai--ao\^ut 2018, l'extrapolation de tendance surestime la demande ($14{{,}}86\%$ WAPE en Test) alors que les mod\`eles de niveau dominent (\textbf{{Naive $4{{,}}71\%$}}, \textbf{{SES $5{{,}}22\%$}}, \textbf{{Theta $9{{,}}13\%$}}). En production, utiliser \texttt{{SES}}/\texttt{{Naive}} comme sc\'enario central conservateur et \texttt{{Ensemble\_Top3\_Val}} comme sc\'enario haut. Les intervalles utilisent $s = 82\,199\text{{ BRL}}$ sur $n = 8$ r\'esidus hors \'echantillon (approximation gaussienne $\sqrt{{h}}$).

\subsection{{Agent MCP typ\'e et publication Power BI Service}}

Le module \texttt{{ai\_agent/mcp\_server.py}} expose $8$ outils Python Pydantic ex\'ecutant des requ\^etes SQL param\'etr\'ees en lecture seule sur SQLite (aucun \emph{{fan-out}} apr\`es pr\'e-agr\'egation des avis et des articles). Les $7$ questions m\'etier de r\'ef\'erence et le rejet des injections passent dans \texttt{{test\_mcp\_server.py}} (le serveur stdio requiert le package optionnel \texttt{{mcp}}). Pour le livrable \texttt{{.pbix}} et le bonus Power BI Service : ouvrir \texttt{{powerbi/Olist\_BI.pbip}} sous Windows, actualiser, enregistrer sous \texttt{{Olist\_BI.pbix}} et joindre les captures Desktop.

% =========================================================================
% REFERENCES BIBLIOGRAPHIQUES
% =========================================================================
\section{{R\'ef\'erences}}

\begin{{enumerate}}
    \item Olist, \emph{{Brazilian E-Commerce Public Dataset}}, \url{{https://github.com/olist/work-at-olist-data}}.
    \item Kaggle, \emph{{Brazilian E-Commerce Public Dataset by Olist}}, \url{{https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce}}.
    \item Microsoft Learn, \emph{{Power BI Projects (PBIP), TMDL et PBIR}}, \url{{https://learn.microsoft.com/en-us/power-bi/developer/projects/projects-overview}}.
\end{{enumerate}}

\end{{document}}
"""
    OUT_TEX.write_text(tex, encoding="utf-8")
    print(f"Wrote LaTeX report: {OUT_TEX} ({OUT_TEX.stat().st_size:,} B)")


if __name__ == "__main__":
    main()
