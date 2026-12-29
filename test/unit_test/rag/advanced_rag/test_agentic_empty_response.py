import asyncio
import sys
from types import ModuleType, SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from rag.advanced_rag import agentic_rag_graph
from rag.advanced_rag.harness.config import resolve_mode


class FakeChatModel:
    """Provide deterministic streamed answers and count model invocations."""

    max_length = 8192

    def __init__(self):
        """Initialize the answer-generation call counter."""
        self.calls = 0
        self.system = ""
        self.messages = []

    async def async_chat_streamly_delta(self, system, messages, config):
        """Stream a fixed evidence-based answer while recording the call."""
        self.calls += 1
        self.system = system
        self.messages = messages
        yield "Answer from the retrieved evidence."


@pytest.fixture
def composition_dependencies(monkeypatch):
    """Isolate service dependencies while preserving real graph composition."""
    # Composition imports the retrieval/service integrations lazily. Keep those
    # boundaries isolated while exercising the real graph state and answer node.
    budget = ModuleType("rag.advanced_rag.agentic_rag")
    budget._EVIDENCE_BUDGET_TOKENS = 4096
    search = ModuleType("rag.advanced_rag.harness.tools.search")
    search._chunk_id = lambda chunk: chunk["chunk_id"]
    search._is_table_chunk = lambda chunk: False
    monkeypatch.setitem(sys.modules, budget.__name__, budget)
    monkeypatch.setitem(sys.modules, search.__name__, search)
    monkeypatch.setattr(agentic_rag_graph, "kb_prompt", lambda evidence, budget: ["Supporting passage."])
    monkeypatch.setattr(agentic_rag_graph, "num_tokens_from_string", len)
    monkeypatch.setattr(agentic_rag_graph, "message_fit_in", lambda messages, budget: (0, messages))


@pytest.mark.asyncio
@pytest.mark.parametrize("mode", ["low", "medium", "high", "ultra"])
@pytest.mark.parametrize(
    "has_evidence,abstain,empty_response,expected_calls",
    [
        (True, False, "No supporting evidence.", 1),
        (False, False, "No supporting evidence.", 0),
        (True, True, "No supporting evidence.", 0),
        (True, False, "", 1),
    ],
    ids=["evidence", "no-evidence", "abstain", "no-empty-response"],
)
async def test_compose_answer_after_graph_initialization(mode, has_evidence, abstain, empty_response, expected_calls, composition_dependencies):
    """Verify evidence and fallback responses after initialization in each mode."""
    model = FakeChatModel()
    tools = SimpleNamespace(
        thinking_mode=mode,
        formalize=AsyncMock(return_value=("What does the document say?", "document")),
        chat_mdl=model,
        empty_response=empty_response,
        user_defined_prompts={},
    )
    token_queue = asyncio.Queue()
    spec = resolve_mode(tools)
    if spec.agentic:
        graph = agentic_rag_graph.build_agentic_graph(tools, token_queue, enable_sca=spec.enable_sca, use_fanout=spec.use_fanout)
    else:
        graph = agentic_rag_graph.build_low_graph(tools, token_queue)

    # Stop at the actual initialization node, then supply the research outcome.
    # The successful case intentionally does not write the empty_result flag.
    state = await graph.ainvoke({"messages": [{"role": "user", "content": "What does the document say?"}]}, interrupt_after=["formalize_question"])
    state["kbinfos"] = {
        "chunks": [{"chunk_id": "chunk-1", "content_with_weight": "Supporting passage."}] if has_evidence else [],
        "doc_aggs": [],
    }
    state["abstain"] = abstain

    await agentic_rag_graph._compose_answer_from_evidence(state, tools, token_queue, {})

    assert model.calls == expected_calls
    assert token_queue.get_nowait() == ("Answer from the retrieved evidence." if expected_calls else empty_response)
    assert token_queue.empty()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "original,language_instruction",
    [
        ("安靠智能董事会组成情况?", "Write the entire answer in Chinese, following the script of the original question."),
        ("安靠智能董事會組成情況？", "Write the entire answer in Chinese, following the script of the original question."),
        ("安靠智能的董事会组成", "Write the entire answer in language code zh-cn."),
        ("安靠智能 이사회는 어떻게 구성돼 있나요?", "Write the entire answer in language code ko."),
        ("安靠智能の取締役会の構成は？", 'Use the language of the "Original question" for the entire answer.'),
    ],
)
async def test_high_answer_uses_original_question_language(composition_dependencies, original, language_instruction):
    rewritten = "What is the composition of the board of directors of Anrui Intelligent (安靠智能)?"
    model = FakeChatModel()
    tools = SimpleNamespace(
        thinking_mode="high",
        original_user_question=original,
        system_prompt='Use the dataset. If information is unavailable, say "The answer you are looking for is not found in the dataset!"',
        formalize=AsyncMock(return_value=(rewritten, "board of directors")),
        chat_mdl=model,
        user_defined_prompts={},
    )
    token_queue = asyncio.Queue()
    graph = agentic_rag_graph.build_agentic_graph(tools, token_queue, enable_sca=True, use_fanout=True)
    retrieval_messages = [{"role": "user", "content": rewritten}]
    state = await graph.ainvoke({"messages": retrieval_messages}, interrupt_after=["formalize_question"])
    tools.formalize.assert_awaited_once_with(retrieval_messages)
    assert state["question"] == rewritten
    state["kbinfos"] = {"chunks": [{"chunk_id": "chunk-1", "content_with_weight": "Supporting passage."}]}

    await agentic_rag_graph._compose_answer_from_evidence(state, tools, token_queue, {})

    assert 'The user\'s actual request is the "Original question"' in model.system
    assert model.system.endswith(f"Default answer language: {language_instruction}")
    content = model.messages[0]["content"]
    assert content.startswith(f"Question rewritten for retrieval:\n{rewritten}\n")
    assert content.endswith(f"Original question:\n{original}")
