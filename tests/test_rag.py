import pytest
from ai_engine.rag.knowledge_base import LightweightKnowledgeBase


@pytest.mark.implemented
def test_relevant_document_retrieval():
    knowledge = LightweightKnowledgeBase()
    result = knowledge.retrieve("fraud investigation risk")
    assert result


@pytest.mark.implemented
def test_empty_query_returns_a_document_set():
    knowledge = LightweightKnowledgeBase()
    assert knowledge.retrieve("")[:3]


@pytest.mark.not_implemented
def test_vector_database_not_implemented():
    pytest.skip("FAISS/Chroma vector database is not implemented")
