"""
Tests for ``LegacyXmlMixin.parse_xml``: values read from OLX get the type of the field they set.

The platform's runtime mixes typed fields such as ``start`` (a Date) into every block. OLX stores them as
strings, so ``parse_xml`` must convert them with ``from_json``, as the platform's ``XmlMixin`` does.
Before that, an imported block with ``start="..."`` failed to save ("Cannot convert '...' to json"), and
the course import dropped it.
"""

import datetime
from unittest import mock

import ddt
from django.test import TestCase
from lxml import etree
from xblock.core import XBlockMixin
from xblock.field_data import DictFieldData
from xblock.fields import Boolean, Date, Scope, ScopeIds, Timedelta
from xblock.runtime import Mixologist, Runtime

from xblocks_contrib.annotatable import AnnotatableBlock
from xblocks_contrib.html import HtmlBlock
from xblocks_contrib.lti import LTIBlock
from xblocks_contrib.poll import PollBlock
from xblocks_contrib.word_cloud import WordCloudBlock

UTC = datetime.UTC


class PlatformFieldsMixin(XBlockMixin):
    """Some of the typed fields the platform's runtime adds to every block (see ``InheritanceMixin``)."""

    start = Date(scope=Scope.settings)
    due = Date(scope=Scope.settings)
    graceperiod = Timedelta(scope=Scope.settings)
    visible_to_staff_only = Boolean(scope=Scope.settings, default=False)


OLX_ATTRIBUTES = (
    'start="2021-01-01T00:00:00Z" due="2021-02-01T12:30:00Z" graceperiod="1 day" visible_to_staff_only="true"'
)


@ddt.ddt
class LegacyXmlParseTypesTest(TestCase):
    """Parse inline OLX for each block that uses ``LegacyXmlMixin.parse_xml``."""

    def parse(self, block_class, olx, policy=None):
        """Parse ``olx`` as ``block_class`` mixed with the platform's typed fields."""
        mixed_class = Mixologist([PlatformFieldsMixin]).mix(block_class)
        runtime = mock.Mock(spec=Runtime)
        runtime.id_generator = mock.Mock()
        runtime.construct_xblock_from_class = mock.Mock(
            side_effect=lambda cls, keys: cls(runtime, scope_ids=keys, field_data=DictFieldData({}))
        )
        runtime.get_policy = mock.Mock(return_value=policy or {})
        node = etree.fromstring(olx)
        keys = ScopeIds("user", node.tag, "def_id", "usage_id")
        return mixed_class.parse_xml(node, runtime, keys)

    @ddt.data(
        (HtmlBlock, f"<html {OLX_ATTRIBUTES}><p>Some text</p></html>"),
        (PollBlock, f'<poll_question {OLX_ATTRIBUTES}><answer id="yes">Yes</answer></poll_question>'),
        (WordCloudBlock, f"<word_cloud {OLX_ATTRIBUTES}/>"),
        (AnnotatableBlock, f"<annotatable {OLX_ATTRIBUTES}><p>Some text</p></annotatable>"),
        (LTIBlock, f'<lti {OLX_ATTRIBUTES} launch_url="http://tool.example.org/launch"/>'),
    )
    @ddt.unpack
    def test_olx_values_get_field_types(self, block_class, olx):
        """Dates, time deltas and booleans from OLX are converted, and the block can be saved."""
        block = self.parse(block_class, olx)

        assert block.start == datetime.datetime(2021, 1, 1, tzinfo=UTC)
        assert block.due == datetime.datetime(2021, 2, 1, 12, 30, tzinfo=UTC)
        assert block.graceperiod == datetime.timedelta(days=1)
        assert block.visible_to_staff_only is True
        block.save()  # Raised "TypeError: Cannot convert '2021-01-01T00:00:00Z' to json".

    def test_policy_values_get_field_types(self):
        """Values from policy.json are converted too, and override the OLX attributes."""
        block = self.parse(
            WordCloudBlock,
            f"<word_cloud {OLX_ATTRIBUTES}/>",
            policy={"start": "2022-03-04T05:06:07Z", "visible_to_staff_only": "false"},
        )

        assert block.start == datetime.datetime(2022, 3, 4, 5, 6, 7, tzinfo=UTC)
        assert block.visible_to_staff_only is False
        block.save()
