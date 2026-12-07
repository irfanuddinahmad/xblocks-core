"""
Tests for the LTI block's student view: rendered strings, translations, JS and CSS.

These cover the gaps listed in openedx/xblocks-core#359, where the extracted block differed from
the built-in LTI block that openedx/openedx-platform#38747 removes.
"""

import gettext
import re
from importlib import resources
from unittest.mock import Mock

from django.test import TestCase, override_settings
from xblock.field_data import DictFieldData

from xblock_lti import block as lti_block
from xblock_lti.block import LTIBlock

from .helpers import get_test_system


class StubBlockCatalog(gettext.NullTranslations):
    """
    A minimal stand-in for the block's i18n service, backed by a fixed catalog.

    It works both for ``ugettext`` calls in Python and for the ``{% trans %}`` tags in the
    template, which merge the service's ``_catalog`` into Django's active translation.
    """

    def __init__(self, catalog, js_catalog_url=None):
        super().__init__()
        self._catalog = dict(catalog)
        self._info = {}
        self.plural = lambda n: int(n != 1)
        self.js_catalog_url = js_catalog_url

    def get_javascript_i18n_catalog_url(self, _block):
        """Like the platform's i18n service: the URL of the block's JS catalog, if any."""
        return self.js_catalog_url

    def gettext(self, message):
        return self._catalog.get(message, message)

    ugettext = gettext


@override_settings(LMS_BASE="edx.org")
class LTIStudentViewTest(TestCase):
    """Render ``student_view`` and check what learners see."""

    def setUp(self):
        super().setUp()
        self.runtime = get_test_system()
        course = Mock(name="course", lti_passports=["lti_id:test_client:test_secret"])
        self.runtime.modulestore = Mock(name="modulestore")
        self.runtime.modulestore.get_course.return_value = course
        self.xblock = LTIBlock(self.runtime, DictFieldData({}), Mock())
        self.xblock.lti_id = "lti_id"
        self.xblock.launch_url = "http://tool.example.org/launch"
        self.xblock.has_score = True
        self.xblock.weight = 1.0

    def render(self):
        """Return the student view HTML."""
        return self.xblock.student_view().content

    def use_catalog(self, catalog):
        """Make the runtime's i18n service return translations from ``catalog``."""
        self.runtime._services["i18n"] = StubBlockCatalog(catalog)  # pylint: disable=protected-access

    def test_grader_feedback_label_renders(self):
        """The label above grader comments renders as text, not as a literal template expression."""
        self.xblock.score_comment = "Nice work"
        html = self.render()
        assert "Feedback on your work from the grader:" in html
        assert "${" not in html

    def test_points_possible_text(self):
        """Without a score, the block shows how many points are possible, as the built-in block did."""
        html = self.render()
        assert "(1.0 points possible)" in html
        assert "total_points" not in html

    def test_score_text(self):
        """With a score, the block shows the learner's points out of the total."""
        self.xblock.module_score = 0.5
        html = self.render()
        assert "(0.5 / 1.0 points)" in html

    def test_score_text_uses_block_catalog(self):
        """The score strings are translated with the block's catalog."""
        self.use_catalog(
            {
                "{total_points} points possible": "{total_points} points possibles",
                "{points} / {total_points} points": "{points} sur {total_points} points",
            }
        )
        assert "(1.0 points possibles)" in self.render()
        self.xblock.module_score = 0.5
        assert "(0.5 sur 1.0 points)" in self.render()

    def test_new_window_link_uses_block_catalog(self):
        """The default "View resource in a new window" link text comes from the block's catalog."""
        self.xblock.open_in_a_new_page = True
        self.use_catalog({"View resource in a new window": "Voir la ressource dans une nouvelle fenêtre"})
        assert "Voir la ressource dans une nouvelle fenêtre" in self.render()

    def test_missing_launch_url_message_uses_block_catalog(self):
        """The missing-launch_url error comes from the block's catalog."""
        self.xblock.launch_url = ""
        message = 'Please provide launch_url. Click "Edit", and fill in the required fields.'
        self.use_catalog({message: "Indiquez launch_url."})
        assert "Indiquez launch_url." in self.render()

    def test_student_view_adds_js_catalog_before_block_js(self):
        """The block's JS translation catalog, when available, loads before lti.js."""
        self.runtime._services["i18n"] = StubBlockCatalog({}, js_catalog_url="/i18n/lti.js")  # pylint: disable=protected-access
        resources_list = self.xblock.student_view().resources
        urls = [r.data for r in resources_list if r.kind == "url"]
        assert urls == ["/i18n/lti.js"]
        assert resources_list.index(next(r for r in resources_list if r.kind == "url")) < resources_list.index(
            next(r for r in resources_list if r.kind == "text" and r.mimetype == "application/javascript")
        )

    def test_i18n_js_namespace(self):
        """The JS catalog namespace matches the one lti.js reads."""
        assert LTIBlock.i18n_js_namespace == "XBlockLTII18N"


class LTIStaticAssetsTest(TestCase):
    """Checks on the block's static JS and CSS."""

    @staticmethod
    def read(path):
        return resources.files("xblock_lti").joinpath(path).read_text(encoding="utf-8")

    def test_confirm_prompts_are_translatable(self):
        """Each confirm() prompt goes through gettext(), as in the built-in block."""
        js = self.read("static/js/src/lti.js")
        assert js.count("confirm(") == 3
        assert js.count("confirm(gettext(") == 3
        assert "window.XBlockLTII18N" in js

    def test_css_rules_are_scoped_to_the_block(self):
        """Every CSS rule is scoped to the block's root element, so it can't restyle other blocks."""
        css = re.sub(r"/\*.*?\*/", "", self.read("static/css/lti.css"), flags=re.S)
        selectors = [s.strip() for s in re.findall(r"([^{}@;]+)\{", css)]
        assert selectors
        for selector in selectors:
            assert selector.startswith(".lti-wrapper "), selector

    def test_docs_link(self):
        """The Studio help text links to docs.openedx.org (openedx/openedx-platform#36461)."""
        assert "https://docs.openedx.org/" in lti_block.DOCS_ANCHOR_TAG_OPEN
        assert "readthedocs" not in lti_block.DOCS_ANCHOR_TAG_OPEN
