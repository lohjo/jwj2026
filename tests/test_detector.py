"""Tests for pipeline/detector.py, detect_misinformation()'s response parsing.

The LLM is asked for bare JSON and does not always comply. These assert what a
caller sees for each kind of reply, including the never-raise fallback.
"""

from unittest.mock import AsyncMock, patch

import pytest

FALLBACK = {
    "misinformation_detected": False,
    "misinformation_type": "none",
    "claims": [],
    "explanation": "Unavailable.",
}


def _llm(reply: str):
    """Patch the LLM gateway so detect_misinformation sees `reply`."""
    return patch(
        "pipeline.detector.call_llm",
        new=AsyncMock(return_value=(reply, "gemini")),
    )


async def _detect(reply: str, content: str = "A claim worth checking."):
    from pipeline.detector import detect_misinformation

    with _llm(reply):
        return await detect_misinformation(content)


@pytest.mark.asyncio
async def test_parses_bare_json():
    result = await _detect(
        '{"misinformation_detected": true, "misinformation_type": "false_statistic",'
        ' "claims": ["90% of cases"], "explanation": "The figure is invented."}'
    )
    assert result["misinformation_detected"] is True
    assert result["misinformation_type"] == "false_statistic"
    assert result["claims"] == ["90% of cases"]


@pytest.mark.asyncio
async def test_parses_json_inside_a_markdown_fence():
    result = await _detect(
        '```json\n{"misinformation_detected": false, "misinformation_type": "none",'
        ' "claims": [], "explanation": "Nothing suspicious."}\n```'
    )
    assert result["misinformation_detected"] is False
    assert result["explanation"] == "Nothing suspicious."


@pytest.mark.asyncio
async def test_parses_json_wrapped_in_prose():
    """The brace walk must find the object even with text on both sides."""
    result = await _detect(
        'Sure, here is my analysis.\n'
        '{"misinformation_detected": true, "misinformation_type": "fabricated_quote",'
        ' "claims": ["The minister never said this"],'
        ' "explanation": "The quote was never said."}\n'
        'Let me know if you need more detail.'
    )
    assert result["misinformation_detected"] is True
    assert result["misinformation_type"] == "fabricated_quote"
    assert result["claims"] == ["The minister never said this"]


@pytest.mark.asyncio
async def test_salvages_fields_from_unparseable_json():
    """Truncated or malformed JSON still yields the fields it can find."""
    result = await _detect(
        '{"misinformation_detected": true, "misinformation_type": "misleading_context",'
        ' "explanation": "Context was removed'
    )
    assert result["misinformation_detected"] is True
    assert result["misinformation_type"] == "misleading_context"
    assert result["explanation"].startswith("Context was removed")


@pytest.mark.asyncio
async def test_falls_back_when_the_reply_has_nothing_usable():
    result = await _detect("I am unable to help with that request.")
    assert result["misinformation_detected"] is False
    assert result["misinformation_type"] == "unknown"


@pytest.mark.asyncio
async def test_falls_back_on_an_empty_reply():
    assert await _detect("") == FALLBACK


@pytest.mark.asyncio
async def test_falls_back_without_raising_when_the_llm_errors():
    from pipeline.detector import detect_misinformation

    with patch(
        "pipeline.detector.call_llm",
        new=AsyncMock(side_effect=RuntimeError("upstream is down")),
    ):
        assert await detect_misinformation("A claim.") == FALLBACK


@pytest.mark.asyncio
@pytest.mark.parametrize("content", ["", None, 123])
async def test_rejects_content_that_is_not_text(content):
    from pipeline.detector import detect_misinformation

    with patch("pipeline.detector.call_llm", new=AsyncMock()) as llm:
        assert await detect_misinformation(content) == FALLBACK
        llm.assert_not_called()
