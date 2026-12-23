from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from rag.advanced_rag.agentic_rag import RAGTools
from rag.advanced_rag.harness.tools import search


@pytest.mark.asyncio
@pytest.mark.parametrize("retrieve", [search.bm25_search, search.vector_search, search.hybrid_search, search.grep_search])
async def test_search_preserves_ranked_chunks_without_keyword_overlap(monkeypatch, retrieve):
    chunks = [
        {"chunk_id": "1", "content_with_weight": "公司现有八名董事。"},
        {"chunk_id": "2", "content_with_weight": "<table><tr><td>安靠智能</td></tr></table>"},
        {"chunk_id": "3", "content_with_weight": "公司现有八名董事。"},
    ]
    retrieval = AsyncMock(return_value={"chunks": deepcopy(chunks)})
    retriever = SimpleNamespace(retrieval=retrieval, retrieval_by_children=lambda rows, tenants: rows)
    monkeypatch.setattr(search.settings, "retriever", retriever)
    tools = SimpleNamespace(tenant_ids=["tenant"], kb_ids=["kb"], sql_kbs=[], embed_mdl=object())
    result = await retrieve(tools, "安靠智能 2019", keywords="安靠智能", top_n=3)
    assert result["chunks"] == chunks
    assert retrieval.call_args.args[5] == 3


class FakeChatModel:
    max_length = 8192

    def clone(self):
        return self


@pytest.mark.asyncio
async def test_rag_tool_adds_text_attachment_to_user_question(monkeypatch):
    captured = {}

    async def fake_run_agentic_rag(tools, messages):
        captured["messages"] = messages
        yield "answer"

    monkeypatch.setattr("rag.advanced_rag.agentic_rag_graph.run_agentic_rag", fake_run_agentic_rag)

    tools = RAGTools([], FakeChatModel(), text_attachments_content="attached facts")

    assert await tools.rag("What is attached?") == "answer"
    assert captured["messages"] == [{"role": "user", "content": "What is attached?attached facts"}]
