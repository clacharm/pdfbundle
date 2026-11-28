"""Command line: `pdfbundle pack | info | verify | unpack`."""

import argparse
import re
import sys
from pathlib import Path

from pdfbundle.bundle import Bundle, BundleError, pack, unpack


def natural_key(path: Path) -> list:
    """`GI 2` before `GI 10`: numbers compared as numbers."""
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", path.as_posix())]


def pdfs_in(folder: Path) -> list[Path]:
    found = [
        p
        for p in folder.rglob("*")
        if p.is_file()
        and p.suffix.lower() == ".pdf"
        and not any(s.startswith(".") for s in p.relative_to(folder).parts)
    ]
    return sorted(found, key=lambda p: natural_key(p.relative_to(folder)))


def cmd_pack(args: argparse.Namespace) -> None:
    sources = pdfs_in(args.folder)
    manifest = pack(
        sources,
        args.output,
        title=args.title or args.folder.name,
        make=args.make,
        model=args.model,
        codes=args.code,
        language=args.lang,
        source=args.source,
        overwrite=args.force,
    )
    print(f"{args.output} : {len(manifest.parts)} sections")


def cmd_info(args: argparse.Namespace) -> None:
    with Bundle(args.bundle) as bundle:
        m = bundle.manifest
        print(m.title)
        for key, value in (("Marque", m.make), ("Modèle", m.model), ("Langue", m.language), ("Source", m.source)):
            if value:
                print(f"  {key} : {value}")
        if m.codes:
            print(f"  Codes : {', '.join(m.codes)}")
        print(f"  {len(m.parts)} sections, {sum(p.size for p in m.parts) / 1048576:.1f} Mo une fois extraites")
        for part in m.parts:
            print(f"    {part.file}  ({part.label})")


def cmd_verify(args: argparse.Namespace) -> None:
    with Bundle(args.bundle) as bundle:
        problems = bundle.verify()
    if problems:
        raise BundleError("\n".join(problems))
    print(f"{args.bundle} : intact")


def cmd_unpack(args: argparse.Namespace) -> None:
    written = unpack(args.bundle, args.dest)
    print(f"{len(written)} PDF écrits dans {args.dest}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="pdfbundle", description="Manuels en plusieurs PDF réunis en un .manuel.zip")
    sub = parser.add_subparsers(required=True)
    p = sub.add_parser("pack", help="réunir les PDF d'un dossier (ordre naturel des noms)")
    p.add_argument("folder", type=Path)
    p.add_argument("-o", "--output", type=Path, required=True, help="fichier .manuel.zip à écrire")
    p.add_argument("--title")
    p.add_argument("--make")
    p.add_argument("--model")
    p.add_argument("--code", action="append", default=[], help="code modèle/châssis (répétable)")
    p.add_argument("--lang")
    p.add_argument("--source")
    p.add_argument("--force", action="store_true", help="remplacer l'archive si elle existe")
    p.set_defaults(func=cmd_pack)
    for name, func, text in (("info", cmd_info, "afficher le manifeste"), ("verify", cmd_verify, "vérifier")):
        q = sub.add_parser(name, help=text)
        q.add_argument("bundle", type=Path)
        q.set_defaults(func=func)
    u = sub.add_parser("unpack", help="extraire les PDF")
    u.add_argument("bundle", type=Path)
    u.add_argument("dest", type=Path)
    u.set_defaults(func=cmd_unpack)
    args = parser.parse_args(argv)
    try:
        args.func(args)
    except BundleError as exc:
        print(exc, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
