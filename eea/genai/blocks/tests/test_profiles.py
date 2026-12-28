"""Profile contracts: the add-on installs and uninstalls its settings records."""

import unittest
from pathlib import Path
from xml.etree import ElementTree

import eea.genai.blocks
from eea.genai.blocks.setuphandlers import HiddenProfiles


class TestProfiles(unittest.TestCase):
    def setUp(self):
        self.package = Path(eea.genai.blocks.__file__).parent

    def test_profiles_zcml_registers_default_and_uninstall(self):
        text = (self.package / "profiles.zcml").read_text()
        self.assertIn('name="default"', text)
        self.assertIn('name="uninstall"', text)

    def test_uninstall_profile_is_not_offered_for_installation(self):
        self.assertIn(
            "eea.genai.blocks:uninstall",
            HiddenProfiles().getNonInstallableProfiles(),
        )

    def test_install_profile_ships_the_settings_records(self):
        records = (
            ElementTree.parse(self.package / "profiles/default/registry.xml")
            .getroot()
            .find("records")
        )
        self.assertEqual(
            records.get("interface"), "eea.genai.blocks.settings.IBlocksAISettings"
        )
        self.assertEqual(
            records.get("prefix"), "eea.genai.core.interfaces.IGenAISettings"
        )
        self.assertIsNone(records.get("remove"))

    def test_uninstall_profile_removes_the_settings_records(self):
        records = (
            ElementTree.parse(self.package / "profiles/uninstall/registry.xml")
            .getroot()
            .find("records")
        )
        self.assertEqual(
            records.get("interface"), "eea.genai.blocks.settings.IBlocksAISettings"
        )
        self.assertEqual(
            records.get("prefix"), "eea.genai.core.interfaces.IGenAISettings"
        )
        # plone.app.registry requires an empty records node when removing.
        self.assertEqual(records.get("remove"), "true")
        self.assertEqual(len(list(records)), 0)
