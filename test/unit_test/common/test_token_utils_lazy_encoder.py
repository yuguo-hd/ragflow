#
#  Copyright 2026 The InfiniFlow Authors. All Rights Reserved.
#
#  Licensed under the Apache License, Version 2.0 (the "License");
#  you may not use this file except in compliance with the License.
#  You may obtain a copy of the License at
#
#      http://www.apache.org/licenses/LICENSE-2.0
#
#  Unless required by applicable law or agreed to in writing, software
#  distributed under the License is distributed on an "AS IS" BASIS,
#  WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
#  See the License for the specific language governing permissions and
#  limitations under the License.
#

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from common import token_utils

_PROJECT_ROOT = Path(__file__).resolve().parents[3]
_VOCABULARY = Path("ragflow_deps", "cl100k_base.tiktoken")


def test_get_encoder_reads_the_local_vocabulary_without_creating_a_cache(tmp_path, monkeypatch):
    vocabulary = tmp_path / _VOCABULARY
    vocabulary.parent.mkdir()
    shutil.copyfile(_PROJECT_ROOT / _VOCABULARY, vocabulary)
    monkeypatch.setenv("RAG_PROJECT_BASE", str(tmp_path))
    monkeypatch.setenv("TIKTOKEN_CACHE_DIR", str(tmp_path))
    monkeypatch.setattr(token_utils, "_encoder", None)

    encoder = token_utils.get_encoder()
    assert encoder.encode("hello") == [15339]
    assert encoder.encode("<|endofprompt|>", allowed_special="all") == [100276]
    assert token_utils.get_encoder() is encoder
    assert sorted(path.relative_to(tmp_path) for path in tmp_path.rglob("*")) == [_VOCABULARY.parent, _VOCABULARY]


def test_missing_vocabulary_raises_and_can_be_retried(tmp_path, monkeypatch):
    monkeypatch.setenv("RAG_PROJECT_BASE", str(tmp_path))
    monkeypatch.setattr(token_utils, "_encoder", None)

    with pytest.raises(FileNotFoundError, match="cl100k_base.tiktoken"):
        token_utils.num_tokens_from_string("hello")

    vocabulary = tmp_path / _VOCABULARY
    vocabulary.parent.mkdir()
    shutil.copyfile(_PROJECT_ROOT / _VOCABULARY, vocabulary)
    assert token_utils.num_tokens_from_string("hello") == 1


def test_rag_nlp_and_rag_prompts_import_without_the_vocabulary(tmp_path):
    code = """
from pathlib import Path

import tiktoken.load


def unexpected_tiktoken_load(*args, **kwargs):
    raise AssertionError("tiktoken loaded a vocabulary during import")


read_bytes = Path.read_bytes


def guard_vocabulary_read(path):
    if path.name == "cl100k_base.tiktoken":
        raise AssertionError("RAGFlow loaded a vocabulary during import")
    return read_bytes(path)


tiktoken.load.load_tiktoken_bpe = unexpected_tiktoken_load
Path.read_bytes = guard_vocabulary_read

import rag.nlp
import rag.prompts
"""
    result = subprocess.run(
        [sys.executable, "-c", code],
        check=False,
        cwd=_PROJECT_ROOT,
        env={**os.environ, "TIKTOKEN_CACHE_DIR": str(tmp_path)},
        capture_output=True,
        text=True,
        timeout=120,
    )

    assert result.returncode == 0, result.stderr
    assert list(tmp_path.iterdir()) == []
