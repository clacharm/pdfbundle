# Contribuer à pdfbundle

## Préparer le poste

Il faut Python 3.12 ou plus, [uv](https://docs.astral.sh/uv/) et Git.

```bash
git clone https://github.com/clacharm/pdfbundle.git
cd pdfbundle
uv sync
```

## Contrôles

Il n'y a ni CI ni pre-commit. Lancer à la main avant chaque commit :

```bash
uv run pytest          # tests et couverture
uv run ruff check .    # dont les règles de sécurité « S »
```

## Règles du projet

- Aucune dépendance hors de la bibliothèque standard.
- Garage et Bibliothèque lisent ce format. Un changement qui empêche de lire une archive existante demande un nouveau
  numéro de version du format.
- Noter tout changement visible dans [CHANGELOG.md](CHANGELOG.md).

## Branches et commits

La branche principale est `master`. Pour une contribution extérieure, ouvrir une *pull request* vers `master`.
Les versions sont étiquetées `vX.Y.Z` ; les deux applications s'installent à partir de ces étiquettes, qu'il ne faut
donc ni déplacer ni supprimer.
