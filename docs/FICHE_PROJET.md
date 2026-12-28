---
nom: pdfbundle
resume: Bibliothèque et commande Python qui rangent un manuel découpé en plusieurs PDF dans un seul fichier .manuel.zip.
categorie: outil
etat: utilisé
niveau: 2
version: 0.1.0
prochaine_etape: Ajouter pre-commit et une CI.
verifie_le: 2026-12-28
---

# pdfbundle : fiche d'état

## À quoi il sert

Un manuel d'atelier est souvent livré en dizaines de PDF. pdfbundle les réunit dans une archive zip ordinaire, avec un
fichier `manifest.json` qui donne le titre, l'ordre des sections et l'empreinte de chaque PDF. On peut lire une section
sans tout décompresser, vérifier l'archive et retrouver les PDF d'origine.

Deux applications s'en servent : [Garage](https://github.com/clacharm/garage) et
[Bibliothèque](https://github.com/clacharm/bibliotheque). Il ne fusionne pas les PDF et ne les modifie pas.

## Où il en est

**Fait** : version 0.1.0, format version 1. Commandes `pack`, `info`, `verify` et `unpack`, et API Python. Le message du
commit annonce 17 tests et 96 % de couverture ; ces chiffres n'ont pas été vérifiés pour cette fiche.

**En cours** : rien. Un seul commit, le 28 novembre 2026.

**Reste à faire** : aucun plan écrit.

## Technique

Python 3.12 ou plus, bibliothèque standard seulement. Environ 410 lignes.

| Fichier | Rôle |
|---|---|
| `src/pdfbundle/bundle.py` | format, lecture, écriture, vérification |
| `src/pdfbundle/cli.py` | commande `pdfbundle` |
| `tests/test_bundle.py` | tests |

## Lancer et tester

```bash
uv sync
uv run pdfbundle pack <dossier> -o "<Titre>.manuel.zip" --title "<Titre>"
uv run pdfbundle verify <fichier.manuel.zip>
uv run pytest
uv run ruff check .
```

## Dépôts et mise en service

`origin` (GitHub, public) : seul dépôt, branche `master`, étiquette `v0.1.0`. Pas de version GitHub ni de paquet PyPI :
Garage et Bibliothèque l'installent directement depuis l'étiquette Git.

## Documents

| Document | Présent |
|---|---|
| README | oui, [README.md](../README.md) |
| CHANGELOG | oui, [CHANGELOG.md](../CHANGELOG.md) |
| CONTRIBUTING | oui, [CONTRIBUTING.md](../CONTRIBUTING.md) |
| LICENSE | oui, AGPL v3 ou ultérieure, [LICENSE](../LICENSE) |

## Points à surveiller

- Ni pre-commit ni CI.
- Déplacer ou supprimer l'étiquette `v0.1.0` casserait l'installation de Garage et de Bibliothèque.
- Changer le format demande de mettre à jour les deux applications.

## Historique de la fiche

- 2026-12-28 : création.
- 2026-12-28 : licence AGPL v3 ou ultérieure, choisie par Cédric.
