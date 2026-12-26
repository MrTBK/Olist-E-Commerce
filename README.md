# Olist E-Commerce Business Intelligence (Power BI)

Equipe (L3 BI, 2026-2027) : Aziz Tabakh, Wissal Jaaref, Ikbel Matmati.
Cahier des charges suivi : `CAHIER-DES-CHARGES-DU-PROJET-POWER-BI.docx`.

## Contenu du projet

```
data/raw/                      9 CSV officiels Olist (source brute)
powerbi/Olist_BI.pbip          Projet Power BI (TMDL + PBIR, 4 pages, 18 mesures DAX)
powerbi/power_query/           9 scripts Power Query M (nettoyage direct sur data/raw/)
powerbi/dax/olist_measures.dax Catalogue des 18 mesures DAX
assets/figures/                Schema en constellation + 5 graphiques du rapport
docs/rapport.tex + rapport.pdf Rapport numerique (8 sections + bonus Power BI Service)
presentation/index.html        Presentation de soutenance (10 slides)
src/                           Scripts de generation (Power BI, graphiques, rapport, slides)
tests/                         Test automatise des donnees, du modele et des livrables
GUIDE_WINDOWS_ET_BILAN.txt     Etapes Windows pour exporter Olist_BI.pbix
EXPLICATION_EQUIPE.txt         Resume simple pour la soutenance a 3
```

## Chiffres cles (calcules sur `data/raw/`)

- Commandes totales : 99 441 (96 478 livrees, 8 sans date de livraison isolees)
- CA livre (hors fret) : 13 221 498,11 BRL (+141,13 % YoY janv.-aout 2018 vs 2017)
- Fret livre : 2 202 965,54 BRL
- Panier moyen : 137,04 BRL
- Clients uniques livres : 93 358 (3,00 % recurrents)
- Delai moyen de livraison : 12,56 jours
- Taux de retard : 6,77 % (6 534 commandes)
- Note moyenne : 4,09 / 5 (99 224 avis)

## Finaliser le fichier `.pbix` sur Windows (10 minutes)

1. Copier ce dossier dans `C:\olist_powerbi`.
2. Ouvrir `C:\olist_powerbi\powerbi\Olist_BI.pbip` dans Power BI Desktop.
3. Aller dans `Transformer les donnees -> Modifier les parametres`.
4. Regler `Source Folder` sur `C:\olist_powerbi\data\raw`.
5. Cliquer `Actualiser`.
6. Faire les captures : Power Query, Vue Donnees, Vue Modele, et les 4 pages.
7. Enregistrer via `Fichier -> Enregistrer sous -> Olist_BI.pbix`.
8. Bonus (facultatif) : `Publier` sur Power BI Service.

## Reconstruire les fichiers generes

```bash
python3 src/build_pbip.py
python3 src/generate_charts.py
python3 src/build_latex_report.py
tectonic docs/rapport.tex
python3 src/build_presentation.py
python3 -m unittest discover -s tests -v
```

## Sources

- Olist officiel : https://github.com/olist/work-at-olist-data/tree/master/datasets
- Kaggle : https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce
