#!/usr/bin/env python3
"""Generate docs/rapport.tex aligned directly with CAHIER-DES-CHARGES-DU-PROJET-POWER-BI.docx."""

from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from generate_charts import load_data

OUT_TEX = ROOT / "docs" / "rapport.tex"


def tex_esc(s: str) -> str:
    return (
        str(s)
        .replace("\\", "\\textbackslash{}")
        .replace("&", "\\&")
        .replace("%", "\\%")
        .replace("_", "\\_")
        .replace("#", "\\#")
    )


def fr_num(val: float | int, dec: int = 0) -> str:
    fmt = f"{val:,.{dec}f}"
    return fmt.replace(",", "\\,").replace(".", ",")


def build_tex() -> str:
    s = load_data()

    raw_cols = {
        "olist_orders_dataset.csv": "order\\_id, customer\\_id, order\\_status, dates d'achat/livraison",
        "olist_order_items_dataset.csv": "order\\_id, order\\_item\\_id, product\\_id, seller\\_id, price, freight\\_value",
        "olist_customers_dataset.csv": "customer\\_id, customer\\_unique\\_id, zip, city, state",
        "olist_products_dataset.csv": "product\\_id, category\\_name, photos, weight, dimensions",
        "olist_sellers_dataset.csv": "seller\\_id, zip, city, state",
        "olist_order_payments_dataset.csv": "order\\_id, sequential, payment\\_type, installments, value",
        "olist_order_reviews_dataset.csv": "review\\_id, order\\_id, review\\_score, title, message, dates",
        "olist_geolocation_dataset.csv": "zip, lat, lng, city, state (exclu de l'import)",
        "product_category_name_translation.csv": "category\\_name (PT), category\\_name\\_english (EN)",
    }
    src_rows_tex = "\n".join(
        f"\\texttt{{{tex_esc(r['file'])}}} & {fr_num(r['rows'])} & {r['cols']} & {raw_cols[r['file']]} \\\\"
        for r in s["source_stats"]
    )

    bucket_rows_tex = "\n".join(
        f"{tex_esc(b)} & {fr_num(cnt)} & {fr_num(score, 2)} / 5 \\\\"
        for b, (cnt, score) in s["bucket_scores"].items()
    )

    top_cat_tex = "\n".join(
        f"{tex_esc(name.replace('_', ' '))} & {fr_num(val, 2)} \\\\"
        for name, val in s["top_categories"][:5]
    )

    state_top_tex = "\n".join(
        f"{r['state']} & {fr_num(r['orders'])} & {fr_num(r['avg_days'], 1)} j & {fr_num(r['late_pct'], 2)}\\% \\\\"
        for r in s["state_logistics"][:8]
    )

    pay_labels = {
        "credit_card": "Carte de credit",
        "boleto": "Boleto bancaire",
        "voucher": "Bon d'achat",
        "debit_card": "Carte de debit",
        "not_defined": "Non defini",
    }
    pay_rows_tex = "\n".join(
        f"{pay_labels.get(k, k)} & {fr_num(v, 2)} & {fr_num(100 * v / s['total_payments_brl'], 2)}\\% \\\\"
        for k, v in s["pay_by_type"].items()
    )

    return r"""\documentclass[10pt,a4paper]{article}
\usepackage[utf8]{inputenc}
\usepackage[T1]{fontenc}
\usepackage[french]{babel}
\usepackage{geometry}
\usepackage{graphicx}
\usepackage{booktabs}
\usepackage{longtable}
\usepackage{array}
\usepackage{xcolor}
\usepackage{hyperref}
\usepackage{listings}
\usepackage{float}
\usepackage{caption}

\geometry{margin=2.1cm}
\definecolor{navy}{HTML}{0F4C81}
\definecolor{teal}{HTML}{2B7A78}
\definecolor{codebg}{HTML}{F5F7FA}

\hypersetup{
    colorlinks=true,
    linkcolor=navy,
    urlcolor=teal,
    pdftitle={Projet Power BI - Olist E-Commerce}
}

\lstset{
    basicstyle=\ttfamily\small,
    backgroundcolor=\color{codebg},
    frame=single,
    rulecolor=\color{gray!40},
    breaklines=true,
    columns=fullflexible,
    showstringspaces=false
}

\newcommand{\capturebox}[1]{
    \begin{center}
    \fcolorbox{navy}{codebg}{\parbox{0.92\textwidth}{\centering\vspace{0.55em}\textbf{[Capture Power BI Desktop a inserer]}\\[0.25em]\small #1\vspace{0.55em}}}
    \end{center}
}

\begin{document}

% Page de garde
\begin{titlepage}
    \centering
    \vspace*{2.2cm}
    {\Large \textbf{Licence 3 Business Intelligence --- 2026--2027}\par}
    \vspace{1.2cm}
    {\color{navy}\rule{\textwidth}{1.5pt}\par}
    \vspace{0.6cm}
    {\Huge \textbf{Projet Power BI : Analyse decisionnelle\\du commerce electronique Olist}\par}
    \vspace{0.5cm}
    {\color{navy}\rule{\textwidth}{1.5pt}\par}
    \vspace{1.4cm}
    {\large De l'extraction des donnees CSV brutes avec Power Query\\jusqu'aux tableaux de bord interactifs et a l'interpretation des KPI\par}
    \vspace{2.5cm}
    {\large \textbf{Realise par :}\par}
    \vspace{0.4cm}
    {\Large Aziz Tabakh \quad|\quad Wissal Jaaref \quad|\quad Ikbel Matmati\par}
    \vfill
    {\normalsize Donnees sources : Olist Brazilian E-Commerce (2016--2018)\\Decembre 2026\par}
\end{titlepage}

\tableofcontents
\newpage

% =========================================================================
\section{Introduction generale et presentation du domaine}
% =========================================================================

\subsection{Contexte et domaine d'etude}
Ce projet porte sur le \textbf{commerce electronique (E-Commerce)} a partir du jeu de donnees public de la marketplace bresilienne \textbf{Olist}, couvrant les commandes enregistrees entre septembre 2016 et octobre 2018. Olist met en relation des vendeurs locaux et des acheteurs repartis dans les 27 Etats du Bresil.

\subsection{Problematique}
Une place de marche doit suivre simultanement ses ventes, ses clients, ses vendeurs et sa logistique. Les donnees brutes sont reparties dans plusieurs fichiers CSV lies entre eux. Sans modele decisionnel adapte, les jointures directes creent des doublons et faussent le chiffre d'affaires, les delais et les avis.

\subsection{Objectifs et besoins des utilisateurs}
La solution Power BI doit repondre a cinq questions simples pour la direction et les equipes operationnelles :
\begin{enumerate}
    \item Quelle est l'evolution du chiffre d'affaires, des commandes et du panier moyen dans le temps ?
    \item Quels modes de paiement sont les plus utilises par les clients ?
    \item Ou se situent les clients et quelle est la part des clients qui rachetent ?
    \item Quelles categories de produits et quels vendeurs generent le plus de ventes et de frais de port ?
    \item Quel est le taux de retard de livraison et comment les retards influencent-ils la note client ?
\end{enumerate}

% =========================================================================
\section{Description des sources de donnees et definition des KPI}
% =========================================================================

\subsection{Sources de donnees}
Les donnees proviennent des 9 fichiers CSV officiels publies par Olist (total : \textbf{""" + fr_num(s["total_raw_rows"]) + r""" lignes brutes}) :
\begin{itemize}
    \item Depot officiel GitHub : \url{https://github.com/olist/work-at-olist-data/tree/master/datasets}
    \item Miroir Kaggle : \url{https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce}
\end{itemize}

\begin{table}[H]
\centering
\small
\begin{tabular}{p{4.6cm}rrp{5.5cm}}
\toprule
\textbf{Fichier CSV (\texttt{data/raw/})} & \textbf{Lignes} & \textbf{Col.} & \textbf{Principales colonnes} \\
\midrule
""" + src_rows_tex + r"""
\midrule
\textbf{Total brut} & \textbf{""" + fr_num(s["total_raw_rows"]) + r"""} & --- & --- \\
\bottomrule
\end{tabular}
\caption{Volumetrie et principales colonnes des 9 fichiers sources Olist.}
\end{table}

\textbf{Choix sur les fichiers :}
\begin{itemize}
    \item \texttt{product\_category\_name\_translation.csv} est fusionne dans \texttt{Dim\_Product} dans Power Query pour traduire les categories du portugais vers l'anglais.
    \item \texttt{olist\_geolocation\_dataset.csv} (plus d'un million de lignes) est exclu de l'import Power BI pour garder le rapport leger et rapide. La ville et l'Etat figurent deja dans les tables clients et vendeurs, et 158 codes postaux clients ne sont pas presents dans ce fichier.
\end{itemize}

\subsection{Tableau des indicateurs cles de performance (KPI)}
Le projet definit \textbf{18 mesures DAX} correspondant directement au tableau suivant :

\begin{table}[H]
\centering
\small
\begin{tabular}{p{3.0cm}p{5.1cm}p{3.9cm}p{2.4cm}}
\toprule
\textbf{KPI} & \textbf{Definition / Formule} & \textbf{Objectif d'analyse} & \textbf{Visualisation} \\
\midrule
Chiffre d'affaires & Somme des prix sur commandes livrees & Suivre les ventes hors fret & Carte / Courbe \\
Commandes livrees & Nombre distinct de commandes livrees & Mesurer le volume traite & Carte / Barres \\
Panier moyen (AOV) & CA livre / Commandes livrees & Evaluer la valeur par commande & Carte \\
Valeur brute & CA livre + Fret livre & Mesurer le cout total acheteur & Carte \\
Taux d'annulation & Commandes annulees / Total commandes & Suivre les pertes de commandes & Carte \\
CA mois precedent & CA decale de -1 mois (DATEADD) & Base de comparaison mensuelle & Calcul interne \\
Croissance MoM (\%) & (CA - CA M-1) / CA M-1 & Suivre la dynamique mensuelle & Carte / Courbe \\
Croissance YoY (\%) & (CA - CA N-1) / CA N-1 & Comparer deux annees & Carte \\
Clients uniques & Nombre distinct de \texttt{customer\_unique\_id} livres & Mesurer la base clients & Carte / Barres \\
Taux clients recurrents & Clients (>1 commande livree) / Clients uniques & Evaluer la fidelite & Carte \\
CA par client & CA livre / Clients uniques & Estimer la valeur client & Carte \\
Articles vendus & Nombre de lignes articles livrees & Suivre les volumes vendus & Carte / Tableau \\
Vendeurs actifs & Nombre distinct de vendeurs livres & Suivre la taille du catalogue & Carte \\
Total paiements & Somme de \texttt{payment\_value} & Repartir les modes de paiement & Anneau \\
Cout total du fret & Somme de \texttt{freight\_value} livree & Suivre le cout logistique & Carte / Tableau \\
Delai moyen (j) & Moyenne de \texttt{delivery\_days} livrees avec date & Mesurer la rapidite logistique & Carte / Barres \\
Taux de retard (\%) & Commandes en retard / Livrees avec date & Suivre le respect des delais & Carte / Barres \\
Note moyenne (/5) & Moyenne de \texttt{review\_score} & Mesurer la satisfaction client & Carte / Colonnes \\
\bottomrule
\end{tabular}
\caption{Liste des 18 KPI du projet.}
\end{table}

% =========================================================================
\section{Conception et modelisation dimensionnelle}
% =========================================================================

\subsection{Identification des tables}
Le modele comprend \textbf{5 tables de dimensions} et \textbf{4 tables de faits} :

\begin{table}[H]
\centering
\small
\begin{tabular}{p{3.0cm}p{1.6cm}p{3.3cm}p{5.5cm}}
\toprule
\textbf{Table} & \textbf{Type} & \textbf{Cle primaire (PK)} & \textbf{Role et mesures principales} \\
\midrule
\texttt{Dim\_Date} & Dimension & \texttt{date\_key} & Calendrier 2016--2018 (annee, trimestre, mois). \\
\texttt{Dim\_Customer} & Dimension & \texttt{customer\_id} & Clients, code postal 5 car., ville, Etat, region. \\
\texttt{Dim\_Product} & Dimension & \texttt{product\_id} & Produits, categories PT/EN, poids, volume cm$^3$. \\
\texttt{Dim\_Seller} & Dimension & \texttt{seller\_id} & Vendeurs, code postal 5 car., ville, Etat, region. \\
\texttt{Dim\_Payment\_Type} & Dimension & \texttt{payment\_type} & Modes de paiement et libelles francais. \\
\texttt{Fact\_Orders} & Fait & \texttt{order\_id} & FK : \texttt{customer\_id}, \texttt{purchase\_date}. Statut, dates, delais, retard. \\
\texttt{Fact\_Order\_Items} & Fait & \texttt{order\_id + item\_id} & FK : \texttt{order\_id}, \texttt{product\_id}, \texttt{seller\_id}. Mesures : \texttt{price}, \texttt{freight\_value}. \\
\texttt{Fact\_Payments} & Fait & \texttt{order\_id + sequential} & FK : \texttt{order\_id}, \texttt{payment\_type}. Mesures : \texttt{installments}, \texttt{payment\_value}. \\
\texttt{Fact\_Reviews} & Fait & \texttt{review\_id + order\_id} & FK : \texttt{order\_id}. Mesure : \texttt{review\_score} (1--5), \texttt{has\_comment}. \\
\bottomrule
\end{tabular}
\caption{Tables de dimensions et de faits du modele.}
\end{table}

\subsection{Schema en constellation et justification}
Nous avons choisi un \textbf{schema en constellation (Fact Constellation)}. Une meme commande peut contenir plusieurs articles (\texttt{Fact\_Order\_Items}), plusieurs paiements (\texttt{Fact\_Payments}) et un avis (\texttt{Fact\_Reviews}). Regrouper ces tables dans une seule table de faits en etoile dupliquerait les lignes et gonflerait artificiellement le chiffre d'affaires.

\begin{figure}[H]
    \centering
    \includegraphics[width=0.96\textwidth]{../assets/figures/schema_constellation.png}
    \caption{Schema dimensionnel en constellation (5 dimensions, 4 faits, 8 relations 1:*).}
\end{figure}

% =========================================================================
\section{Extraction, nettoyage et transformation avec Power Query}
% =========================================================================

\subsection{Extraction des donnees}
Power BI se connecte directement aux fichiers bruts du dossier \texttt{data/raw/} via un parametre Power Query nomme \texttt{Source Folder} (exemple Windows : \texttt{C:\textbackslash olist\_powerbi\textbackslash data\textbackslash raw}). Chaque requete est sauvegardee dans \texttt{powerbi/power\_query/*.pq} et integree dans le modele Power BI.

\subsection{Operations de nettoyage realisees}
Les transformations suivantes sont appliquees directement en langage M dans Power Query :
\begin{itemize}
    \item \textbf{Suppression des doublons :} \texttt{Table.Distinct} applique sur la cle primaire de chaque table (\texttt{order\_id}, \texttt{customer\_id}, \texttt{product\_id}, \texttt{seller\_id}, \texttt{(order\_id, order\_item\_id)}, \texttt{(order\_id, payment\_sequential)}, \texttt{(review\_id, order\_id)}).
    \item \textbf{Correction des types :} conversion explicite avec la culture \texttt{en-US} pour les decimaux (point) et les dates.
    \item \textbf{Traitement des valeurs manquantes :} """ + fr_num(s["null_cat"]) + r""" categories produits vides remplacees par \texttt{"unknown"} ; dimensions numeriques nulles mises a \texttt{0} ; """ + fr_num(s["delivered_missing_date"]) + r""" commandes au statut \texttt{delivered} sans date de livraison isolees via \texttt{is\_delivered\_with\_date = 0} pour ne pas fausser les delais.
    \item \textbf{Renommage et standardisation :} correction des deux fautes de frappe d'origine (\texttt{product\_name\_lenght} et \texttt{product\_description\_lenght}) ; ajout des zeros devant les codes postaux pour obtenir 5 caracteres ; mise en majuscules des Etats et en nom propre des villes ; traduction des categories produits (ajout des 2 categories absentes du fichier de traduction : \texttt{pc\_gamer} et \texttt{small\_kitchen\_appliances}).
    \item \textbf{Suppression des colonnes inutiles :} retrait des textes libres volumineux des avis (""" + fr_num(s["null_title"]) + r""" titres vides et """ + fr_num(s["null_msg"]) + r""" messages vides) remplaces par un indicateur binaire \texttt{has\_comment}, et retrait de \texttt{shipping\_limit\_date} et des horodatages intermediaires non utilises.
    \item \textbf{Colonnes calculees :} \texttt{macro\_region}, \texttt{product\_volume\_cm3}, \texttt{item\_total}, \texttt{delivery\_days}, \texttt{estimated\_days}, \texttt{delay\_days}, \texttt{is\_late}, \texttt{delay\_bucket} et \texttt{delay\_bucket\_sort}.
\end{itemize}

\begin{lstlisting}[caption={Extrait Power Query M --- nettoyage de Dim\_Product (fusion traduction et valeurs nulles).}]
RenamedTypos = Table.RenameColumns(PromotedHeaders, {
    {"product_name_lenght", "product_name_length"},
    {"product_description_lenght", "product_description_length"}
}),
ReplacedEmptyCat = Table.ReplaceValue(RenamedTypos, "", "unknown", Replacer.ReplaceValue, {"product_category_name"}),
Merged = Table.NestedJoin(ReplacedNullNums, {"product_category_name"}, TransClean, {"product_category_name"}, "Trans", JoinKind.LeftOuter),
AddVolume = Table.AddColumn(AddCategoryEn, "product_volume_cm3", each [product_length_cm] * [product_height_cm] * [product_width_cm], type number),
Deduplicated = Table.Distinct(RemovedUnused, {"product_id"})
\end{lstlisting}

\capturebox{Editeur Power Query montrant les etapes appliquees de \texttt{Fact\_Orders} et \texttt{Dim\_Product}.}

% =========================================================================
\section{Chargement et modelisation dans Power BI}
% =========================================================================

Apres actualisation, les 9 tables (plus la table de mesures \texttt{\_Measures}) sont chargees en mode Import dans Power BI. L'option \emph{Auto Date/Time} est desactivee et \texttt{Dim\_Date} est marquee comme table de dates (\texttt{dataCategory: Time}). Les colonnes de tri (\texttt{month\_name} trie par \texttt{month}, \texttt{year\_month} par \texttt{year\_month\_sort}, \texttt{delay\_bucket} par \texttt{delay\_bucket\_sort}) assurent un ordre logique sur les graphiques.

\begin{table}[H]
\centering
\small
\begin{tabular}{llcc}
\toprule
\textbf{Table source (cote *)} & \textbf{Table cible (cote 1)} & \textbf{Cardinalite} & \textbf{Filtrage} \\
\midrule
\texttt{Fact\_Orders[purchase\_date]} & \texttt{Dim\_Date[date\_key]} & * : 1 & Unidirectionnel \\
\texttt{Fact\_Orders[customer\_id]} & \texttt{Dim\_Customer[customer\_id]} & * : 1 & Unidirectionnel \\
\texttt{Fact\_Order\_Items[order\_id]} & \texttt{Fact\_Orders[order\_id]} & * : 1 & Unidirectionnel \\
\texttt{Fact\_Order\_Items[product\_id]} & \texttt{Dim\_Product[product\_id]} & * : 1 & Unidirectionnel \\
\texttt{Fact\_Order\_Items[seller\_id]} & \texttt{Dim\_Seller[seller\_id]} & * : 1 & Unidirectionnel \\
\texttt{Fact\_Payments[order\_id]} & \texttt{Fact\_Orders[order\_id]} & * : 1 & Unidirectionnel \\
\texttt{Fact\_Payments[payment\_type]} & \texttt{Dim\_Payment\_Type[payment\_type]} & * : 1 & Unidirectionnel \\
\texttt{Fact\_Reviews[order\_id]} & \texttt{Fact\_Orders[order\_id]} & * : 1 & Unidirectionnel \\
\bottomrule
\end{tabular}
\caption{Relations actives du modele Power BI (aucun cycle, aucune ambiguite).}
\end{table}

\capturebox{Vue Modele et Vue Donnees dans Power BI Desktop apres actualisation.}

% =========================================================================
\section{Creation des mesures avec DAX}
% =========================================================================

Toutes les mesures sont regroupees dans la table \texttt{\_Measures} (fichier de reference : \texttt{powerbi/dax/olist\_measures.dax}). Elles utilisent les quatre familles demandees : agregation (\texttt{SUM}, \texttt{AVERAGE}, \texttt{COUNTROWS}, \texttt{DISTINCTCOUNT}), filtrage (\texttt{CALCULATE}, \texttt{CROSSFILTER}), indicateurs calcules (\texttt{DIVIDE}) et fonctions temporelles (\texttt{DATEADD}, \texttt{SAMEPERIODLASTYEAR}).

{\small
\begin{longtable}{p{2.9cm}p{6.9cm}p{4.7cm}}
\toprule
\textbf{Mesure DAX} & \textbf{Formule simplifiee} & \textbf{Explication et KPI} \\
\midrule
\endhead
\texttt{Total Revenue} & \texttt{CALCULATE(SUM('Fact\_Order\_Items'[price]),}\newline\texttt{'Fact\_Orders'[order\_status]="delivered")} & CA HT des commandes livrees. KPI : Chiffre d'affaires. \\
\texttt{Total Orders} & \texttt{CALCULATE(DISTINCTCOUNT(}\newline\texttt{'Fact\_Orders'[order\_id]), 'Fact\_Orders'[order\_status]="delivered")} & Commandes livrees distinctes. KPI : Commandes. \\
\texttt{Average Order Value} & \texttt{DIVIDE([Total Revenue], [Total Orders], BLANK())} & Valeur moyenne d'une commande livree. KPI : Panier moyen. \\
\texttt{Gross Order Value} & \texttt{[Total Revenue] + [Total Freight]} & Montant total article plus port. KPI : Valeur brute. \\
\texttt{Cancellation Rate \%} & \texttt{DIVIDE(CALCULATE(DISTINCTCOUNT(...),}\newline\texttt{"canceled"), DISTINCTCOUNT(...), BLANK())} & Part des commandes annulees. KPI : Taux d'annulation. \\
\texttt{Revenue PM} & \texttt{CALCULATE([Total Revenue],}\newline\texttt{DATEADD('Dim\_Date'[date\_key], -1, MONTH))} & CA du mois precedent. Base du MoM. \\
\texttt{Revenue MoM \%} & \texttt{DIVIDE([Total Revenue]-[Revenue PM],}\newline\texttt{[Revenue PM], BLANK())} & Variation mensuelle en pourcentage. KPI : Croissance MoM. \\
\texttt{Revenue YoY \%} & \texttt{VAR \_py = CALCULATE([Total Revenue],}\newline\texttt{SAMEPERIODLASTYEAR(...)) RETURN DIVIDE(...)} & Variation annuelle a periode comparable. KPI : Croissance YoY. \\
\texttt{Unique Customers} & \texttt{CALCULATE(DISTINCTCOUNT(}\newline\texttt{'Dim\_Customer'[customer\_unique\_id]),}\newline\texttt{CROSSFILTER(..., BOTH), "delivered")} & Clients reels distincts ayant recu une commande. KPI : Clients uniques. \\
\texttt{Repeat Customer Rate \%} & \texttt{VAR \_repeat = SUMX(VALUES(...),}\newline\texttt{IF(\_cnt>1,1,0)) RETURN DIVIDE(\_repeat, ...)} & Part des clients ayant commande au moins deux fois. KPI : Recurrence. \\
\texttt{Revenue per Customer} & \texttt{DIVIDE([Total Revenue], [Unique Customers],}\newline\texttt{BLANK())} & CA moyen genere par client unique. KPI : CA par client. \\
\texttt{Total Items Sold} & \texttt{CALCULATE(COUNTROWS('Fact\_Order\_Items'),}\newline\texttt{'Fact\_Orders'[order\_status]="delivered")} & Volume d'articles expedies et livres. KPI : Articles vendus. \\
\texttt{Active Sellers} & \texttt{CALCULATE(DISTINCTCOUNT(}\newline\texttt{'Fact\_Order\_Items'[seller\_id]),}\newline\texttt{'Fact\_Orders'[order\_status]="delivered")} & Nombre de vendeurs ayant au moins une livraison. KPI : Vendeurs actifs. \\
\texttt{Total Payments Value} & \texttt{SUM('Fact\_Payments'[payment\_value])} & Total encaisse tous modes confondus. KPI : Total paiements. \\
\texttt{Total Freight} & \texttt{CALCULATE(SUM('Fact\_Order\_Items'[freight\_value]),}\newline\texttt{'Fact\_Orders'[order\_status]="delivered")} & Cout cumule du transport sur livraisons. KPI : Cout du fret. \\
\texttt{Avg Delivery Days} & \texttt{CALCULATE(AVERAGE('Fact\_Orders'[delivery\_days]),}\newline\texttt{'Fact\_Orders'[is\_delivered\_with\_date]=1)} & Duree moyenne entre achat et livraison. KPI : Delai moyen. \\
\texttt{Late Delivery Rate \%} & \texttt{DIVIDE(CALCULATE(..., is\_late=1),}\newline\texttt{CALCULATE(..., is\_delivered\_with\_date=1))} & Part des commandes livrees apres la date prevue. KPI : Taux de retard. \\
\texttt{Avg Review Score} & \texttt{AVERAGE('Fact\_Reviews'[review\_score])} & Moyenne des notes de 1 a 5 etoiles. KPI : Satisfaction client. \\
\bottomrule
\caption{Catalogue complet des 18 mesures DAX.}
\end{longtable}
}

% =========================================================================
\section{Realisation des tableaux de bord et interpretation}
% =========================================================================

\subsection{Architecture des 4 pages Power BI}
Le rapport \texttt{powerbi/Olist\_BI.pbip} contient 4 pages interactives avec des titres clairs, des segments (Annee, Region, Etat, Categorie) et une palette sobre (bleu marine \texttt{\#0F4C81}, sarcelle \texttt{\#2B7A78}, corail \texttt{\#D9534F}) :
\begin{enumerate}
    \item \textbf{Vue d'ensemble :} 4 cartes KPI, courbe du CA mensuel, anneau des paiements, barres du CA par macro-region et par Etat.
    \item \textbf{Clients :} 4 cartes KPI (clients uniques, recurrence, CA par client, commandes), barres par Etat, anneau par macro-region et tableau detaille par ville.
    \item \textbf{Produits et Vendeurs :} 4 cartes KPI (articles, vendeurs actifs, CA, fret), top categories, CA par Etat vendeur et tableau des vendeurs.
    \item \textbf{Logistique et Avis :} 4 cartes KPI (delai moyen, taux de retard, fret, note moyenne), note selon la tranche de retard, taux de retard par Etat, delai moyen par Etat et tableau logistique.
\end{enumerate}

\textbf{Justification des types de graphiques :} les \emph{cartes} affichent les KPI globaux en un coup d'oeil ; la \emph{courbe} suit l'evolution mensuelle du chiffre d'affaires ; l'\emph{anneau} montre la part de chaque mode de paiement et de chaque macro-region ; les \emph{barres et colonnes} comparent les Etats, les categories et les tranches de retard ordonnees ; les \emph{tableaux} permettent la consultation detaillee par ville, vendeur ou Etat.

\capturebox{Captures des 4 pages finales du rapport dans Power BI Desktop.}

\subsection{Chiffres cles et interpretation des resultats}

\begin{table}[H]
\centering
\small
\begin{tabular}{lr}
\toprule
\textbf{Indicateur} & \textbf{Valeur verifiee} \\
\midrule
Commandes totales / livrees & """ + fr_num(s["total_orders_all"]) + " / " + fr_num(s["delivered_orders"]) + r""" \\
Commandes livrees avec date (calcul delais) & """ + fr_num(s["delivered_with_date"]) + r""" (""" + str(s["delivered_missing_date"]) + r""" sans date isolees) \\
Chiffre d'affaires livre (hors fret) & """ + fr_num(s["revenue_brl"], 2) + r""" BRL \\
Cout total du fret livre & """ + fr_num(s["freight_brl"], 2) + r""" BRL (""" + fr_num(s["freight_share_pct"], 2) + r"""\% du total brut) \\
Panier moyen (AOV) & """ + fr_num(s["aov_brl"], 2) + r""" BRL \\
Taux d'annulation & """ + fr_num(s["cancellation_rate_pct"], 2) + r"""\% (""" + fr_num(s["canceled_orders"]) + r""" commandes) \\
Croissance YoY (janv.--aout 2018 vs 2017) & +""" + fr_num(s["yoy_jan_aug_pct"], 2) + r"""\% \\
Clients uniques / recurrents & """ + fr_num(s["unique_customers"]) + " / " + fr_num(s["repeat_customers"]) + r""" (""" + fr_num(s["repeat_rate_pct"], 2) + r"""\%) \\
Delai moyen de livraison & """ + fr_num(s["avg_delivery_days"], 2) + r""" jours \\
Taux de retard de livraison & """ + fr_num(s["late_rate_pct"], 2) + r"""\% (""" + fr_num(s["late_orders"]) + r""" commandes, +""" + fr_num(s["avg_delay_when_late"], 1) + r""" j) \\
Note moyenne des avis & """ + fr_num(s["avg_review_score"], 2) + r""" / 5 (""" + fr_num(s["total_reviews"]) + r""" avis) \\
\bottomrule
\end{tabular}
\caption{Synthese des resultats calcules sur les donnees sources Olist.}
\end{table}

\subsubsection*{Ventes dans le temps et modes de paiement}
\begin{figure}[H]
    \centering
    \includegraphics[width=0.92\textwidth]{../assets/figures/fig01_monthly_revenue.png}
    \caption{Evolution mensuelle du chiffre d'affaires livre (janv. 2017 -- aout 2018).}
\end{figure}
Le chiffre d'affaires progresse fortement entre janvier 2017 et aout 2018 (+""" + fr_num(s["yoy_jan_aug_pct"], 2) + r"""\% en comparant janvier--aout 2018 a la meme periode en 2017). Un pic net apparait en novembre 2017 (Black Friday, pres de 988 k BRL).

\begin{figure}[H]
    \centering
    \includegraphics[width=0.94\textwidth]{../assets/figures/fig05_payments_reviews.png}
    \caption{Repartition des paiements par mode et distribution des notes clients.}
\end{figure}
\begin{table}[H]
\centering
\small
\begin{tabular}{lrr}
\toprule
\textbf{Mode de paiement} & \textbf{Montant (BRL)} & \textbf{Part} \\
\midrule
""" + pay_rows_tex + r"""
\bottomrule
\end{tabular}
\caption{Repartition exacte des paiements (tous statuts).}
\end{table}
La carte de credit domine largement les paiements, suivie du \emph{boleto bancaire}. Les avis sont majoritairement positifs (forte part de notes 5 etoiles), mais la part de notes 1 etoile reste notable et s'explique principalement par la logistique.

\subsubsection*{Categories de produits et clientele}
\begin{figure}[H]
    \centering
    \includegraphics[width=0.90\textwidth]{../assets/figures/fig02_top_categories.png}
    \caption{Top 10 categories de produits par chiffre d'affaires livre.}
\end{figure}
Les cinq premieres categories (en BRL) sont :
\begin{table}[H]
\centering
\small
\begin{tabular}{lr}
\toprule
\textbf{Categorie (EN)} & \textbf{CA livre (BRL)} \\
\midrule
""" + top_cat_tex + r"""
\bottomrule
\end{tabular}
\caption{Top 5 des categories par chiffre d'affaires livre.}
\end{table}
Du cote des clients, seulement """ + fr_num(s["repeat_rate_pct"], 2) + r"""\% passent plus d'une commande livree. La croissance repose donc presque entierement sur l'acquisition de nouveaux acheteurs.

\subsubsection*{Logistique, retards et satisfaction}
\begin{figure}[H]
    \centering
    \includegraphics[width=0.90\textwidth]{../assets/figures/fig03_delay_vs_review.png}
    \caption{Note moyenne des avis selon le delai de livraison.}
\end{figure}

\begin{table}[H]
\centering
\small
\begin{tabular}{lrr}
\toprule
\textbf{Tranche de delai} & \textbf{Nombre d'avis} & \textbf{Note moyenne} \\
\midrule
""" + bucket_rows_tex + r"""
\bottomrule
\end{tabular}
\caption{Impact direct des retards de livraison sur la note client.}
\end{table}

La relation est nette : tant que la commande arrive en avance ou a l'heure, la note reste superieure a 4/5. Des 1 a 3 jours de retard, la note chute fortement, puis passe sous 2/5 apres 8 jours de retard.

\begin{figure}[H]
    \centering
    \includegraphics[width=0.90\textwidth]{../assets/figures/fig04_states_logistics.png}
    \caption{Taux de retard de livraison des 12 principaux Etats.}
\end{figure}

\begin{table}[H]
\centering
\small
\begin{tabular}{lrrr}
\toprule
\textbf{Etat} & \textbf{Commandes} & \textbf{Delai moyen} & \textbf{Taux retard} \\
\midrule
""" + state_top_tex + r"""
\bottomrule
\end{tabular}
\caption{Performance logistique des 8 Etats les plus volumineux.}
\end{table}

\subsection{Decisions et recommandations}
\begin{enumerate}
    \item \textbf{Priorite logistique sur les Etats en retard :} mettre en place des alertes preventives des qu'un colis depasse le delai d'expedition prevu, en particulier vers les Etats du Nord et du Nord-Est.
    \item \textbf{Fidelisation client :} lancer une campagne de relance apres livraison (email ou bon de reduction) pour augmenter le taux de re-achat, aujourd'hui limite a """ + fr_num(s["repeat_rate_pct"], 2) + r"""\%.
    \item \textbf{Suivi des vendeurs :} suivre le taux de retard et les frais de port par vendeur pour renegocier les contrats transporteurs sur les categories lourdes.
    \item \textbf{Fiabilisation de la saisie :} corriger a la source les """ + str(s["delivered_missing_date"]) + r""" commandes marquees livrees sans date de livraison et les categories produits manquantes.
\end{enumerate}

% =========================================================================
\section{Conclusion generale}
% =========================================================================

Ce projet a permis de mettre en oeuvre toutes les etapes d'une demarche Business Intelligence avec Microsoft Power BI : choix et description des 9 fichiers CSV sources d'Olist, definition de 18 KPI, conception d'un schema en constellation justifie (5 dimensions et 4 faits), nettoyage complet directement dans Power Query M, modelisation relationnelle propre sans cycle, ecriture de 18 mesures DAX et creation de 4 pages de tableaux de bord interactifs.

L'analyse met en evidence une forte croissance des ventes entre 2017 et 2018, une dependance importante aux nouveaux clients (re-achat faible) et un lien direct entre le respect des delais de livraison et la satisfaction client.

% =========================================================================
\section{Bonus : Publication sur Power BI Service}
% =========================================================================

Cette partie est facultative et correspond a la Partie 7 du cahier des charges. Une fois le fichier \texttt{Olist\_BI.pbix} enregistre sous Windows :
\begin{enumerate}
    \item Cliquer sur \textbf{Publier} dans le ruban Accueil de Power BI Desktop.
    \item Choisir son espace de travail universitaire sur Power BI Service.
    \item Verifier l'affichage des 4 pages et l'interactivite des segments dans le navigateur.
    \item Utiliser les options de partage (lien de lecture ou integration dans Teams) pour consulter le tableau de bord avec l'equipe.
\end{enumerate}

\capturebox{Espace de travail Power BI Service et rapport publie (optionnel).}

\end{document}
"""


def main() -> None:
    OUT_TEX.parent.mkdir(parents=True, exist_ok=True)
    OUT_TEX.write_text(build_tex(), encoding="utf-8")
    print(f"Wrote {OUT_TEX}")


if __name__ == "__main__":
    main()
