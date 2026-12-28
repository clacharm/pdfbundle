# pdfbundle — manuels en sections dans un seul fichier

Un manuel découpé en plusieurs PDF (chapitres, sections d'un manuel d'atelier) rangé en **un fichier**
`<Titre>.manuel.zip`, lu directement par les applications **Garage** et **Bibliothèque**.

## Format (version 1)
- Une archive zip ordinaire (s'ouvre aussi d'un double-clic).
- `manifest.json` en premier : `format: "pdfbundle"`, `version: 1`, `title`, `make`, `model`, `codes`, `language`,
  `source`, `created`, `extra`, et `parts` dans l'ordre de lecture : `file` (nom dans l'archive), `label`, `sha1` et
  `origin` (empreinte et nom du PDF d'origine), `size`.
- Les PDF à plat, chacun compressé (deflate) s'il y gagne au moins 5 %, stocké tel quel sinon (scans) : on lit une
  section sans décompresser les autres.

## Utilisation
```bash
uv run pdfbundle pack <dossier> -o "<Titre>.manuel.zip" --title "<Titre>" --make Nissan --model "Note E11" --code E11 --lang EN
uv run pdfbundle info|verify <fichier.manuel.zip>
uv run pdfbundle unpack <fichier.manuel.zip> <dossier>
```
En Python : `pack(...)`, `Bundle(path)` (`.manifest`, `.parts`, `.open(name)`, `.read(name)`, `.verify()`),
`split_member_path("dir/X.manuel.zip/EC.pdf")`.

## Développement
`uv sync`, `uv run pytest` (couverture), `uv run ruff check .`. Aucune dépendance hors bibliothèque standard.

## Licence

GNU AGPL v3 ou ultérieure : voir [LICENSE](LICENSE).
