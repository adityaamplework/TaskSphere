import unittest
from langchain_core.messages import HumanMessage, AIMessage

from src.utils.nodes.nodes import _parse_json_response, _get_conversation_context


class TestNodesHelpers(unittest.TestCase):
    def test_parse_json_plain(self):
        data = _parse_json_response('{"intent": "assign_task", "confidence": 0.9}')
        self.assertEqual(data["intent"], "assign_task")

    def test_parse_json_markdown_fence(self):
        raw = 'Here is the parsed output:\n```json\n{"intent": "chat"}\n```'
        data = _parse_json_response(raw)
        self.assertEqual(data["intent"], "chat")

    def test_parse_json_invalid_falls_back(self):
        data = _parse_json_response("not valid json at all")
        self.assertIn("error", data)

    def test_get_conversation_context_limits_and_formats(self):
        msgs = [HumanMessage(content="Hi"), AIMessage(content="Hello!")]
        ctx = _get_conversation_context({"messages": msgs})
        self.assertIn("User: Hi", ctx)
        self.assertIn("Assistant: Hello!", ctx)


if __name__ == "__main__":
    unittest.main()
