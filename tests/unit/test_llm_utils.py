"""Offline regressions for mixed-content Anthropic responses."""

from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock

from api.app.lib.llm_utils import call_llm_sync


class TestAnthropicDispatch(TestCase):
    def call_with_content(self, *blocks):
        create = Mock(return_value=SimpleNamespace(content=list(blocks)))
        provider = SimpleNamespace(
            get_provider_name=lambda: "anthropic",
            extraction_model="fixture-model",
            client=SimpleNamespace(messages=SimpleNamespace(create=create)),
        )
        result = call_llm_sync(provider, "Classify this pair")
        create.assert_called_once()
        return result

    def test_single_text_block_is_stripped(self):
        self.assertEqual(
            self.call_with_content(SimpleNamespace(type="text", text="  {}\n")),
            "{}",
        )

    def test_thinking_blocks_are_skipped_and_text_blocks_are_joined(self):
        self.assertEqual(
            self.call_with_content(
                SimpleNamespace(type="thinking", thinking="not the answer"),
                SimpleNamespace(type="text", text=' {"match":'),
                SimpleNamespace(type="redacted_thinking", data="opaque"),
                SimpleNamespace(type="text", text=" true} "),
            ),
            '{"match": true}',
        )

    def test_no_text_blocks_reports_missing_response(self):
        with self.assertRaisesRegex(ValueError, "Anthropic response contained no text"):
            self.call_with_content(SimpleNamespace(type="thinking", thinking="not the answer"))
