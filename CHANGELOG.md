# Journal des modifications

Format : [Keep a Changelog](https://keepachangelog.com/fr/1.1.0/).

## [0.1.0] — 2026-11-28

Première version.

### Ajouté

- Format `.manuel.zip`, version 1 : archive zip avec `manifest.json` en premier (titre, marque, modèle, codes, langue,
  source) et, pour chaque section, son fichier, son libellé, l'empreinte SHA-1 et le nom du PDF d'origine, et sa taille.
- Compression d'un PDF seulement si elle gagne au moins 5 %, pour lire une section sans décompresser les autres.
- API Python : `pack`, `Bundle` (`manifest`, `parts`, `open`, `read`, `verify`), `unpack`, `split_member_path`.
- Commandes `pdfbundle pack`, `info`, `verify` et `unpack`.

[0.1.0]: https://github.com/clacharm/pdfbundle/releases/tag/v0.1.0
