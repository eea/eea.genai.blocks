"""Contracts for the block AI controlpanel section and its public flags."""

import unittest

from plone.registry import Registry
from plone.registry.fieldfactory import (
    choicePersistentFieldAdapter,
    persistentFieldAdapter,
)
from plone.registry.interfaces import IRegistry
from zope.component import getGlobalSiteManager, provideAdapter
from zope.component.testing import setUp, tearDown

from eea.genai.blocks.interfaces import IBlockKnowledge
from eea.genai.blocks.knowledge import (
    ColumnsBlockKnowledge,
    ImageBlockKnowledge,
    SlateBlockKnowledge,
    TabsBlockKnowledge,
)
from eea.genai.blocks.settings import (
    BlocksAISettingsSection,
    IBlocksAISettings,
    get_compatible_block_types,
    is_blocks_ai_enabled,
    require_blocks_ai_enabled,
    settings_installed,
)
from eea.genai.core.errors import AgentDisabled
from eea.genai.core.interfaces import IGenAISettings, IGenAISettingsSection
from eea.genai.core.settings import (
    GENAI_SETTINGS_PREFIX,
    get_controlpanel_schema,
    get_public_settings,
)

KNOWLEDGE = {
    "slate": SlateBlockKnowledge,
    "image": ImageBlockKnowledge,
    "columnsBlock": ColumnsBlockKnowledge,
    "tabs_block": TabsBlockKnowledge,
}


class TestBlocksAISettings(unittest.TestCase):
    def setUp(self):
        setUp()
        self.addCleanup(tearDown)
        provideAdapter(persistentFieldAdapter)
        provideAdapter(choicePersistentFieldAdapter)
        self.sm = getGlobalSiteManager()
        self.registry = Registry()
        self.registry.registerInterface(IGenAISettings)
        self.registry.registerInterface(
            IBlocksAISettings, prefix=GENAI_SETTINGS_PREFIX
        )
        self.sm.registerUtility(self.registry, IRegistry)
        self.addCleanup(self.sm.unregisterUtility, self.registry, IRegistry)
        self.section = BlocksAISettingsSection()
        self.sm.registerUtility(self.section, IGenAISettingsSection, "blocks")
        self.addCleanup(
            self.sm.unregisterUtility,
            self.section,
            IGenAISettingsSection,
            "blocks",
        )
        for block_type, klass in KNOWLEDGE.items():
            utility = klass(block_type=block_type, title=block_type)
            self.sm.registerUtility(utility, IBlockKnowledge, block_type)
            self.addCleanup(
                self.sm.unregisterUtility, utility, IBlockKnowledge, block_type
            )

    def _settings(self):
        return self.registry.forInterface(
            get_controlpanel_schema(), prefix=GENAI_SETTINGS_PREFIX
        )

    def test_compatible_block_types_come_from_the_registered_knowledge(self):
        # Image blocks can be rewritten but not generated.
        self.assertEqual(
            get_compatible_block_types(),
            ["columnsBlock", "slate", "tabs_block"],
        )

    def test_section_is_part_of_the_shared_controlpanel(self):
        self.assertIn("blocks_ai_enabled", get_controlpanel_schema())
        # No fieldset: the toggle belongs to the default fields, not a group.
        self.assertFalse(
            get_controlpanel_schema().queryTaggedValue(
                "plone.supermodel.fieldsets", []
            )
        )

    def test_toggle_sits_in_the_default_fieldset_after_the_master_switch(self):
        from plone.restapi.types.utils import get_fieldset_infos, get_fieldsets
        from zope.publisher.browser import TestRequest

        fieldsets = get_fieldset_infos(
            get_fieldsets(None, TestRequest(), get_controlpanel_schema())
        )
        default_fields = fieldsets[0]["fields"]
        self.assertIn("blocks_ai_enabled", default_fields)
        self.assertLess(
            default_fields.index("enabled"),
            default_fields.index("blocks_ai_enabled"),
        )

    def test_toggle_defaults_to_on_once_installed(self):
        self.assertTrue(settings_installed())
        self.assertIs(self._settings().blocks_ai_enabled, True)

    def test_public_settings_expose_the_flag_and_the_block_types(self):
        self.assertEqual(
            get_public_settings()["features"]["blocks"],
            {
                "enabled": True,
                "compatible_block_types": [
                    "columnsBlock",
                    "slate",
                    "tabs_block",
                ],
            },
        )

    def test_master_switch_wins_over_the_block_toggle(self):
        settings = self._settings()
        settings.enabled = False
        settings.blocks_ai_enabled = True
        self.assertFalse(is_blocks_ai_enabled())
        with self.assertRaises(AgentDisabled):
            require_blocks_ai_enabled()

    def test_both_switches_enable_generation(self):
        settings = self._settings()
        settings.enabled = True
        settings.blocks_ai_enabled = True
        self.assertTrue(is_blocks_ai_enabled())
        require_blocks_ai_enabled()

    def test_installing_the_addon_enables_block_ai(self):
        self.assertTrue(is_blocks_ai_enabled())
        require_blocks_ai_enabled()

    def test_missing_records_keep_the_feature_off(self):
        # Package imported, profile never applied: the toggle defaults to on,
        # so the section must not report itself enabled without its records.
        del self.registry.records[f"{GENAI_SETTINGS_PREFIX}.blocks_ai_enabled"]
        self.assertFalse(settings_installed())
        self.assertFalse(is_blocks_ai_enabled())
        self.assertFalse(BlocksAISettingsSection().get_public_settings()["enabled"])
        with self.assertRaises(AgentDisabled):
            require_blocks_ai_enabled()
