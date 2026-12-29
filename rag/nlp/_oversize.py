#
#  Copyright 2025 The InfiniFlow Authors. All Rights Reserved.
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

import re
from bisect import bisect_left
from decimal import Decimal

from common.token_utils import get_encoder

_POSITION_TAG = re.compile(r"@@[0-9-]+\t[-0-9.\t]+##")
_SENTENCE_END = re.compile(r"[.!?;。！？；]")
_WHITESPACE = re.compile(r"\s")


def split_oversize_paragraph(text, position, window_size, trigger_factor, overlap_ratio):
    """Return bounded, overlapping source slices for a long delimiter-free run."""
    if window_size <= 0 or not text.strip():
        return []

    tags = dict.fromkeys(_POSITION_TAG.findall(text))
    body = _POSITION_TAG.sub("", text)
    if position:
        tags[position] = None

    encoder = get_encoder()
    tokens = encoder.encode_ordinary(body)
    # Decimal factors keep exact threshold and overlap counts at integer boundaries.
    if len(tokens) <= window_size or len(tokens) < window_size * Decimal(str(trigger_factor)):
        return []

    # Offsets refer to Python characters, including when a character uses
    # multiple tokens. Slice the source to avoid decoding partial UTF-8.
    _, offsets = encoder.decode_with_offsets(tokens)
    offsets.append(len(body))
    overlap = int(window_size * Decimal(str(overlap_ratio)))
    suffix = "".join(tags)
    windows = []
    start = 0
    while start < len(body):
        first_token = bisect_left(offsets, start)
        limit_token = min(first_token + window_size, len(tokens))
        end = offsets[limit_token]
        while end > start + 1 and len(encoder.encode_ordinary(body[start:end])) > window_size:
            end -= 1
        # A whole character can itself exceed a very small window.
        end = max(start + 1, end)

        if end < len(body):
            search_start = max(start, offsets[min(first_token + window_size * 3 // 4, limit_token)])
            for boundary in (_SENTENCE_END, _WHITESPACE):
                cut = max((match.end() for match in boundary.finditer(body, search_start, end)), default=start)
                if cut > start and len(encoder.encode_ordinary(body[start:cut])) <= window_size:
                    end = cut
                    break

        window = body[start:end]
        windows.append(window + suffix)
        if end == len(body):
            break

        if overlap:
            window_tokens = encoder.encode_ordinary(window)
            _, window_offsets = encoder.decode_with_offsets(window_tokens)
            next_start = start + window_offsets[max(0, len(window_tokens) - overlap)]
            next_start = max(start + 1, next_start)
            while next_start < end and len(encoder.encode_ordinary(body[next_start:end])) > overlap:
                next_start += 1
            start = next_start
        else:
            start = end

    return windows
