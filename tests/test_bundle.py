import json
import os
import zipfile
from pathlib import Path

import pytest

from pdfbundle import Bundle, BundleError, Manifest, pack, split_member_path, unpack
from pdfbundle.cli import main

# Text-like PDF (compresses well) and scan-like PDF (random bytes: does not compress).
TEXT_PDF = b"%PDF-1.4\n" + b"BT /F1 12 Tf (Torque the cylinder head bolts) Tj ET\n" * 2000 + b"%%EOF\n"
SCAN_PDF = b"%PDF-1.4\n" + os.urandom(200_000) + b"%%EOF\n"


@pytest.fixture
def chapters(tmp_path) -> Path:
    src = tmp_path / "Nissan-E11"
    src.mkdir()
    (src / "EM.pdf").write_bytes(TEXT_PDF)
    (src / "GI 2.pdf").write_bytes(TEXT_PDF + b"gi2")
    (src / "GI 10.pdf").write_bytes(TEXT_PDF + b"gi10")
    (src / "BR.pdf").write_bytes(SCAN_PDF)
    (src / "notes.txt").write_text("not a pdf")
    return src


def test_pack_writes_one_zip_with_manifest_first(chapters, tmp_path):
    target = tmp_path / "Nissan Note E11.manuel.zip"
    manifest = pack(sorted(chapters.glob("*.pdf")), target, title="Nissan Note E11", make="Nissan", model="Note E11")
    with zipfile.ZipFile(target) as zf:
        names = zf.namelist()
        assert names[0] == "manifest.json"
        assert set(names[1:]) == {"BR.pdf", "EM.pdf", "GI 2.pdf", "GI 10.pdf"}
        assert zf.getinfo("EM.pdf").compress_type == zipfile.ZIP_DEFLATED
        assert zf.getinfo("BR.pdf").compress_type == zipfile.ZIP_STORED  # no gain: stored as is
        stored = json.loads(zf.read("manifest.json"))
    assert stored["format"] == "pdfbundle" and stored["version"] == 1
    assert stored["title"] == "Nissan Note E11"
    assert stored["make"] == "Nissan" and stored["model"] == "Note E11"
    assert manifest.parts[0].sha1 == stored["parts"][0]["sha1"]
    assert not list(tmp_path.glob("*.partial"))


def test_pack_keeps_the_given_order_and_labels(chapters, tmp_path):
    target = tmp_path / "m.manuel.zip"
    pack([(chapters / "GI 2.pdf", "Généralités"), chapters / "EM.pdf"], target, title="M")
    with Bundle(target) as bundle:
        assert [(p.file, p.label) for p in bundle.parts] == [("GI 2.pdf", "Généralités"), ("EM.pdf", "EM")]
        assert bundle.parts[1].origin == "EM.pdf"
        assert bundle.parts[1].size == len(TEXT_PDF)


def test_pack_renames_parts_with_the_same_name(tmp_path):
    for sub in ("a", "b"):
        (tmp_path / sub).mkdir()
        (tmp_path / sub / "EC.pdf").write_bytes(TEXT_PDF + sub.encode())
    target = tmp_path / "m.manuel.zip"
    pack([tmp_path / "a" / "EC.pdf", tmp_path / "b" / "EC.pdf"], target, title="M")
    with Bundle(target) as bundle:
        assert [p.file for p in bundle.parts] == ["EC.pdf", "002_EC.pdf"]
        assert bundle.read("002_EC.pdf").endswith(b"b")


def test_pack_refuses_bad_input(chapters, tmp_path):
    target = tmp_path / "m.manuel.zip"
    with pytest.raises(BundleError, match="aucun PDF"):
        pack([], target, title="M")
    with pytest.raises(BundleError, match="pas un PDF"):
        pack([chapters / "notes.txt"], target, title="M")
    with pytest.raises(BundleError, match=r"\.manuel\.zip"):
        pack([chapters / "EM.pdf"], tmp_path / "m.zip", title="M")
    pack([chapters / "EM.pdf"], target, title="M")
    with pytest.raises(BundleError, match="existe déjà"):
        pack([chapters / "EM.pdf"], target, title="M")
    pack([chapters / "BR.pdf"], target, title="M2", overwrite=True)
    with Bundle(target) as bundle:
        assert bundle.manifest.title == "M2"


def test_bundle_reads_parts_and_verifies(chapters, tmp_path):
    target = tmp_path / "m.manuel.zip"
    pack(sorted(chapters.glob("*.pdf")), target, title="M", codes=["E11"], language="EN", source="meca.cazevieille")
    with Bundle(target) as bundle:
        assert bundle.manifest.codes == ["E11"]
        assert bundle.manifest.language == "EN"
        assert bundle.read("EM.pdf") == TEXT_PDF
        with bundle.open("BR.pdf") as fh:
            assert fh.read(8) == b"%PDF-1.4"
        assert bundle.part("GI 10.pdf").label == "GI 10"
        assert bundle.verify() == []
        with pytest.raises(BundleError, match="pas dans le manuel"):
            bundle.read("manifest.json")
        with pytest.raises(BundleError, match="pas dans le manuel"):
            bundle.part("../etc/passwd")


def test_verify_reports_a_damaged_part(chapters, tmp_path):
    target = tmp_path / "m.manuel.zip"
    pack([chapters / "EM.pdf"], target, title="M")
    with zipfile.ZipFile(target) as zf:
        stored = json.loads(zf.read("manifest.json"))
    stored["parts"][0]["sha1"] = "0" * 40
    rewritten = tmp_path / "bad.manuel.zip"
    with zipfile.ZipFile(rewritten, "w") as zf:
        zf.writestr("manifest.json", json.dumps(stored))
        zf.writestr("EM.pdf", TEXT_PDF)
    with Bundle(rewritten) as bundle:
        assert bundle.verify() == ["EM.pdf : empreinte différente (fichier modifié ou abîmé)"]


@pytest.mark.parametrize(
    "manifest",
    [
        None,  # no manifest at all
        "not json",
        {"format": "other", "version": 1, "title": "M", "parts": []},
        {"format": "pdfbundle", "version": 99, "title": "M", "parts": []},
        {"format": "pdfbundle", "version": 1, "title": "M", "parts": [{"file": "../x.pdf", "sha1": "a", "size": 1}]},
        {"format": "pdfbundle", "version": 1, "title": "M", "parts": [{"file": "missing.pdf", "sha1": "a", "size": 1}]},
    ],
)
def test_bundle_refuses_an_invalid_archive(tmp_path, manifest):
    path = tmp_path / "bad.manuel.zip"
    with zipfile.ZipFile(path, "w") as zf:
        if manifest is not None:
            zf.writestr("manifest.json", manifest if isinstance(manifest, str) else json.dumps(manifest))
    with pytest.raises(BundleError):
        Bundle(path)


def test_bundle_refuses_a_file_that_is_not_a_zip(tmp_path):
    path = tmp_path / "x.manuel.zip"
    path.write_bytes(b"nope")
    with pytest.raises(BundleError, match="pas une archive"):
        Bundle(path)


def test_unpack_restores_the_original_files(chapters, tmp_path):
    target = tmp_path / "m.manuel.zip"
    pack(sorted(chapters.glob("*.pdf")), target, title="M")
    out = unpack(target, tmp_path / "out")
    assert sorted(p.name for p in out) == ["BR.pdf", "EM.pdf", "GI 10.pdf", "GI 2.pdf"]
    assert (tmp_path / "out" / "BR.pdf").read_bytes() == SCAN_PDF


def test_split_member_path():
    assert split_member_path("02_Engine/Turbo.manuel.zip/EC.pdf") == ("02_Engine/Turbo.manuel.zip", "EC.pdf")
    assert split_member_path("Turbo.MANUEL.ZIP/EC.pdf") == ("Turbo.MANUEL.ZIP", "EC.pdf")
    assert split_member_path("02_Engine/Turbo.pdf") is None
    assert split_member_path("a.manuel.zip/sub/EC.pdf") is None
    assert split_member_path("a.manuel.zip/") is None


def test_manifest_round_trip():
    data = {
        "format": "pdfbundle",
        "version": 1,
        "title": "T",
        "parts": [{"file": "a.pdf", "label": "A", "sha1": "x", "size": 3, "origin": "a.pdf"}],
        "extra": {"isbn": "978"},
    }
    manifest = Manifest.from_dict(data)
    assert manifest.extra == {"isbn": "978"}
    assert Manifest.from_dict(manifest.to_dict()) == manifest


def test_cli_pack_info_verify_unpack(chapters, tmp_path, capsys):
    target = tmp_path / "m.manuel.zip"
    assert main(["pack", str(chapters), "-o", str(target), "--title", "Note E11", "--make", "Nissan"]) == 0
    with Bundle(target) as bundle:  # natural order: GI 2 before GI 10
        assert [p.file for p in bundle.parts] == ["BR.pdf", "EM.pdf", "GI 2.pdf", "GI 10.pdf"]
    assert main(["info", str(target)]) == 0
    out = capsys.readouterr().out
    assert "Note E11" in out and "4 sections" in out
    assert main(["verify", str(target)]) == 0
    assert main(["unpack", str(target), str(tmp_path / "out")]) == 0
    assert (tmp_path / "out" / "EM.pdf").is_file()
    assert main(["info", str(tmp_path / "missing.manuel.zip")]) == 1
