# Olist E-Commerce Business Intelligence

Equipe (L3 BI, 2026-2027) : Aziz Tabakh, Wissal Jaaref, Ikbel Matmati.
Donnees : 9 CSV officiels Olist (1 550 922 lignes brutes, 99 441 commandes, 2016-2018).
Parite verifiee : CSV = SQLite = DAX (0,00 BRL d'ecart, 0 doublon PK, 0 orphelin FK).

## Chiffres cles

| KPI | Valeur | Note |
|---|---|---|
| CA livre (GMV) | 13 221 498,11 BRL | +141,13 % YoY (janv.-aout 2018 vs 2017) |
| Commandes livrees | 96 478 | 96 470 avec date, 8 sans date isolees |
| Panier moyen (AOV) | 137,04 BRL | HT hors fret |
| Fret livre | 2 202 965,54 BRL | 14,28 % de la valeur brute |
| Clients uniques | 93 358 | 2 801 recurrents (3,00 %) |
| Delai reel vs estime | 12,56 j vs 23,74 j | Marge moyenne 11,18 j |
| Taux de retard | 6,77 % | 6 534 commandes (+10,62 j moyen) |
| Score moyen d'avis | 4,09 / 5 | 99 224 avis dedoublonnes |
| Prevision 6 mois (sans fuite) | Test hold-out : Naive 4,71 %, SES 5,22 %, Theta 9,13 % WAPE | Ensemble_Top3_Val : 5,14 % Val / 14,86 % Test |

## Structure du depot

```
data/raw/                      9 CSV officiels Olist (source brute)
data/warehouse/                11 CSV UTF-8 propres + olist_dw.sqlite + JSON qualite/KPI/forecast
powerbi/Olist_BI.pbip          Projet Power BI (TMDL v4.2 + PBIR v4.0 + theme IBCS)
powerbi/Olist_BI.SemanticModel 11 tables + _Measures (47 mesures DAX, 0 warning lint)
powerbi/Olist_BI.Report        5 pages, 41 visuels titres, couleurs conditionnelles IBCS
powerbi/power_query/           Scripts Power Query (M) de reference
powerbi/dax/olist_measures.dax Catalogue DAX complet
sql/validation_queries.sql     Requetes SQL de controle independant (zero fan-out)
src/                           Pipeline Python reproductible (ETL, forecast, charts, docs)
tests/                         Suite unittest automatisee (ETL, SQL, KPI, forecast, MCP)
ai_agent/                      Bonus : 8 outils FastMCP types (Pydantic + SQLite lecture seule)
dashboard/index.html           Bonus : apercu web clair (6 onglets dont Qualite des Donnees)
presentation/index.html        Soutenance 14 slides (16:9 frontend-slides)
docs/rapport.tex + rapport.pdf Rapport universitaire LaTeX (avec matrice de tracabilite)
docs/*_AUDIT.md / *_REVIEW.md  Audits techniques complets (DQ, modele, ETL, DAX, forecast, MCP, tests)
GUIDE_WINDOWS_ET_BILAN.txt     Guide Windows (.pbip -> .pbix) + audit cahier des charges
EXPLICATION_EQUIPE.txt         Synthese complete pour Aziz, Wissal et Ikbel
```

## Lancer le pipeline complet

```bash
python3 src/etl_pipeline.py
python3 src/forecasting.py
python3 src/validate_dw.py
python3 ai_agent/test_mcp_server.py
python3 -m unittest discover -s tests -v
python3 src/generate_charts.py
python3 src/build_pbip.py
python3 src/build_dashboard.py
python3 src/build_latex_report.py
tectonic docs/rapport.tex
```

## Finaliser le fichier `.pbix` sur Windows (10 min)

1. Copier le dossier dans `C:\olist_powerbi`.
2. Ouvrir `C:\olist_powerbi\powerbi\Olist_BI.pbip` dans Power BI Desktop.
3. Modifier le parametre Power Query `Source Folder` vers `C:\olist_powerbi\data\warehouse`.
4. Cliquer `Actualiser`.
5. Prendre les captures Power Query, Vue Donnees, Vue Modele et pages de rapport.
6. `Fichier -> Enregistrer sous -> Olist_BI.pbix`.
7. Bonus : `Publier` vers Power BI Service.

## Sources

- Olist officiel : https://github.com/olist/work-at-olist-data/tree/master/datasets
- Kaggle : https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce
- Microsoft PBIP/TMDL/PBIR : https://learn.microsoft.com/en-us/power-bi/developer/projects/projects-overview
