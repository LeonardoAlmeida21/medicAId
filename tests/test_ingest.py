import pytest

from scripts import ingest
from src import config
from src.errors import AppError


def test_chunks_keep_their_section_title(tmp_path):
    (tmp_path / "knee.md").write_text("# EMERGENCY\nObvious deformity.\n\n# SELF-CARE\nRest.\n", encoding="utf-8")
    texts, metadatas = ingest.load_chunks(tmp_path)
    assert len(texts) == 2
    assert "EMERGENCY" in texts[0] and "deformity" in texts[0]
    assert "SELF-CARE" in texts[1] and "Rest." in texts[1]
    assert metadatas == [{"source": "knee"}, {"source": "knee"}]


def test_empty_folder_is_explained(tmp_path):
    with pytest.raises(AppError, match="No .md files"):
        ingest.load_chunks(tmp_path)


def test_real_knowledge_base_keeps_every_section():
    texts, _ = ingest.load_chunks(config.KNOWLEDGE_DIR)
    joined = "\n".join(texts)
    for title in ("EMERGENCY", "URGENT CARE", "ROUTINE APPOINTMENT", "SELF-CARE"):
        assert title in joined
