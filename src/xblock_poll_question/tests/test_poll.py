"""
Tests for PollBlock
"""

import json
import re
from importlib import resources

from django.test import TestCase
from lxml import html as lxml_html
from opaque_keys.edx.keys import CourseKey
from webob import Request
from xblock.field_data import DictFieldData
from xblock.fields import ScopeIds
from xblock.test.tools import TestRuntime

from xblock_poll_question import PollBlock


class PollBlockTest(TestCase):
    """Logic tests for Poll Xmodule."""

    raw_field_data = {"poll_answers": {"Yes": 1, "Dont_know": 0, "No": 0}, "voted": False, "poll_answer": "Yes"}

    def setUp(self):
        super().setUp()
        course_key = CourseKey.from_string("org/course/run")
        self.system = TestRuntime()

        # ScopeIds: (user_id, block_type, def_id, usage_id)
        usage_key = course_key.make_usage_key("block_type", "test_loc")
        self.scope_ids = ScopeIds(1, "block_type", usage_key, usage_key)
        self.xblock = PollBlock(self.system, DictFieldData(self.raw_field_data), self.scope_ids)

    def test_poll_block_construction(self):
        """Test to ensure that the PollBlock is constructed properly and data is imported"""

        # Check if the xblock object is an instance of PollBlock
        self.assertIsInstance(self.xblock, PollBlock)

        # Verify that the imported data is correctly assigned to the PollBlock's fields
        self.assertEqual(self.xblock.poll_answers, {"Yes": 1, "Dont_know": 0, "No": 0})
        self.assertEqual(self.xblock.voted, False)
        self.assertEqual(self.xblock.poll_answer, "Yes")

        # Verify the scope_ids to ensure the PollBlock is using the correct context
        self.assertEqual(self.xblock.scope_ids.user_id, 1)
        self.assertEqual(self.xblock.scope_ids.block_type, "block_type")

        # You can also verify some other behavior if necessary
        # For example, check that the `poll_answers` field is being correctly updated.
        self.xblock.poll_answers["Maybe"] = 1
        self.assertEqual(self.xblock.poll_answers["Maybe"], 1)

    def test_vote_success(self):
        response = self.xblock.submit_answer("No")
        assert response["poll_answers"]["No"] == 1
        assert response["total"] == 2
        assert self.xblock.voted is True
        assert self.xblock.poll_answer == "No"


class PollBlockViewTest(TestCase):
    """Student view, reset handler and static assets. These cover gaps against the built-in Poll block."""

    def make_block(self, **field_data):
        """Return a PollBlock with two answers and the given field data."""
        course_key = CourseKey.from_string("course-v1:org+course+run")
        usage_key = course_key.make_usage_key("poll_question", "poll")
        data = {
            "question": '<p>Read <a href="https://example.org/x">this</a> first</p>',
            "answers": [{"id": "Yes", "text": "<b>Yes</b> & x<y"}, {"id": "No", "text": "No"}],
            "poll_answers": {"Yes": 0, "No": 0},
            **field_data,
        }
        return PollBlock(TestRuntime(), DictFieldData(data), ScopeIds(1, "poll_question", usage_key, usage_key))

    @staticmethod
    def call_reset(block):
        """Call the reset handler the way the JS does."""
        request = Request.blank("/", method="POST", body=b"null")
        return json.loads(block.handle_reset_state(request).body)

    def test_configuration_json_survives_html(self):
        """
        The hidden configuration JSON reads back intact as the div's text, even when the question or an
        answer contains HTML attributes, "<" or "&". Before, it was inserted unescaped, so the browser parsed
        it as markup and poll.js failed to parse the JSON: the poll rendered empty.
        """
        block = self.make_block()
        page = lxml_html.fromstring(block.student_view({}).content)
        config_div = page.xpath("//div[@class='poll_question_div']")[0]

        config = json.loads(config_div.text_content())  # What poll.js reads with .text().

        assert config["question"] == '<p>Read <a href="https://example.org/x">this</a> first</p>'
        assert config["answers"] == {"Yes": "<b>Yes</b> & x<y", "No": "No"}
        assert config["reset"] == "true"

    def test_reset_after_vote(self):
        """A learner who voted can reset: the vote is removed from the counts."""
        block = self.make_block()
        block.submit_answer("Yes")

        assert self.call_reset(block) == {"status": "success"}
        assert block.voted is False
        assert block.poll_answer == ""
        assert block.poll_answers == {"Yes": 0, "No": 0}

    def test_reset_without_vote(self):
        """Resetting before voting is refused and changes nothing (before, it raised a KeyError)."""
        block = self.make_block()

        assert self.call_reset(block) == {"error": "Unknown Command!"}
        assert block.poll_answers == {"Yes": 0, "No": 0}

    def test_reset_disabled(self):
        """With reset="false" in the OLX, a learner can't change their vote."""
        block = self.make_block(xml_attributes={"reset": "false"})
        block.submit_answer("Yes")

        assert self.call_reset(block) == {"error": "Unknown Command!"}
        assert block.voted is True
        assert block.poll_answers == {"Yes": 1, "No": 0}


class PollStaticAssetsTest(TestCase):
    """Checks on the block's static JS and CSS."""

    @staticmethod
    def read(path):
        return resources.files("xblock_poll_question").joinpath(path).read_text(encoding="utf-8")

    def test_js_reads_configuration_as_text(self):
        """poll.js reads and writes the HTML-escaped configuration JSON as text, not as HTML."""
        js = self.read("static/js/src/poll.js")
        assert "children('.poll_question_div').text(" in js
        assert "children('.poll_question_div').html(" not in js

    def test_css_rules_are_scoped_to_the_block(self):
        """Every CSS rule is scoped to the block's root element, so it can't restyle other blocks."""
        css = re.sub(r"/\*.*?\*/", "", self.read("static/css/poll.css"), flags=re.S)
        css = re.sub(r"@import[^;]*;", "", css)
        selectors = [s.strip() for s in re.findall(r"([^{}]+)\{", css) if not s.strip().startswith("@media")]
        assert selectors
        for selector in selectors:
            for part in selector.split(","):
                assert part.strip().startswith("div.poll_question"), part
