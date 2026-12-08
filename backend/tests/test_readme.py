"""T21: o README não pode apontar para imagem inexistente."""

import re
from pathlib import Path

README = Path(__file__).resolve().parents[2] / "README.md"

# ![texto](caminho "título opcional")  e  <img src="caminho">
_MARKDOWN_IMAGE = re.compile(r"!\[[^\]]*\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)")
_HTML_IMAGE = re.compile(r"<img\s[^>]*src=[\"']([^\"']+)[\"']", re.IGNORECASE)


def image_paths(markdown: str) -> list[str]:
    """Caminhos locais de imagem citados no texto (ignora URLs externas)."""
    found = _MARKDOWN_IMAGE.findall(markdown) + _HTML_IMAGE.findall(markdown)
    return [p for p in found if not re.match(r"^[a-z][a-z0-9+.-]*:", p, re.IGNORECASE)]


def missing_images(readme: Path) -> list[str]:
    text = readme.read_text(encoding="utf-8")
    return [p for p in image_paths(text) if not (readme.parent / p.split("#")[0]).is_file()]


def test_readme_images_exist() -> None:
    paths = image_paths(README.read_text(encoding="utf-8"))

    assert paths, "O README deveria mostrar os prints do fluxo (SPEC §19)."
    assert missing_images(README) == []


def test_missing_image_is_detected(tmp_path: Path) -> None:
    (tmp_path / "img").mkdir()
    (tmp_path / "img" / "ok.png").write_bytes(b"png")
    readme = tmp_path / "README.md"
    readme.write_text(
        '![ok](img/ok.png)\n![falta](img/falta.png "título")\n'
        '<img src="img/outra.png" alt="x">\n![externa](https://exemplo.com/a.png)\n',
        encoding="utf-8",
    )

    assert missing_images(readme) == ["img/falta.png", "img/outra.png"]
