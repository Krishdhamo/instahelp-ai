import os
import time
from rag import retriever


def test_get_retriever_returns_policy_and_faq_content():
    ret = retriever.get_retriever()

    policy_docs = ret.invoke("return policy conditions and how to initiate return")
    policy_text = "\n".join(d.page_content for d in policy_docs)
    assert "30 days" in policy_text
    assert "Final Sale" in policy_text

    faq_docs = ret.invoke("payment methods and warranty")
    faq_text = "\n".join(d.page_content for d in faq_docs)
    assert "PayPal" in faq_text or "1-year manufacturer warranty" in faq_text


def test_create_and_rebuild_retriever_in_temp_dir(tmp_path, monkeypatch):
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    (data_dir / "faq.txt").write_text("Q: Support hours?\nA: 24/7 online support.", encoding="utf-8")
    (data_dir / "return_policy.txt").write_text("Returns accepted within 14 days.", encoding="utf-8")
    vector_dir = data_dir / "faiss_index"

    monkeypatch.setattr(retriever, "DATA_DIR", str(data_dir))
    monkeypatch.setattr(retriever, "VECTOR_DB_PATH", str(vector_dir))

    ret = retriever.get_retriever()
    assert os.path.isfile(vector_dir / "index.faiss")
    assert os.path.isfile(vector_dir / "index.pkl")
    assert retriever._index_is_valid()

    docs = ret.invoke("support hours")
    assert any("24/7" in d.page_content for d in docs)

    # Touch source doc with newer mtime so _index_is_valid detects staleness and rebuilds
    time.sleep(0.05)
    (data_dir / "faq.txt").write_text("Q: Support hours?\nA: Monday to Friday 9-5.", encoding="utf-8")
    assert not retriever._index_is_valid()

    rebuilt = retriever.get_retriever()
    rebuilt_docs = rebuilt.invoke("support hours")
    assert any("Monday to Friday" in d.page_content for d in rebuilt_docs)
