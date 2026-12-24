from turboai import __version__, config


def test_la_fiche_donne_la_version_du_code():
    text = (config.ROOT / "docs" / "model_card.md").read_text(encoding="utf-8")
    assert f"Version : {__version__}" in text
