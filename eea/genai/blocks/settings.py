"""Block AI settings; the shared GenAI controlpanel section contract."""

from plone.autoform import directives
from plone.registry.interfaces import IRegistry
from plone.supermodel import model
from zope import schema
from zope.component import getUtilitiesFor, queryUtility
from zope.interface import implementer

from eea.genai.blocks import EEAMessageFactory as _
from eea.genai.blocks.interfaces import IBlockKnowledge
from eea.genai.core.errors import AgentDisabled
from eea.genai.core.interfaces import IGenAISettingsSection
from eea.genai.core.settings import (
    GENAI_SETTINGS_PREFIX,
    get_settings_value,
    is_enabled,
)


class IBlocksAISettings(model.Schema):
    """Block AI settings contributed to the shared GenAI controlpanel."""

    # No fieldset on purpose: unassigned fields land in the default one.
    directives.order_after(blocks_ai_enabled="enabled")

    blocks_ai_enabled = schema.Bool(
        title=_("Enable block AI features"),
        description=_(
            "Allow generating and rewriting Volto blocks from the block editor. "
            "On by default once this add-on is installed; the global GenAI "
            "switch must also be enabled."
        ),
        default=True,
        required=False,
    )


def settings_installed():
    """False while the profile records are missing, e.g. a dev checkout."""
    registry = queryUtility(IRegistry)
    return registry is not None and (
        f"{GENAI_SETTINGS_PREFIX}.blocks_ai_enabled" in registry.records
    )


def is_blocks_ai_enabled():
    """The master and the block switch must both allow generation."""
    return (
        is_enabled()
        and settings_installed()
        and bool(get_settings_value(IBlocksAISettings, "blocks_ai_enabled"))
    )


def require_blocks_ai_enabled():
    """Reject direct calls as well as REST requests when block AI is disabled."""
    if not is_blocks_ai_enabled():
        raise AgentDisabled("Block AI features are disabled in the controlpanel")


def get_compatible_block_types():
    """Block types the editor offers AI for; image generation is the Image AI feature's job."""
    return sorted(
        name
        for name, knowledge in getUtilitiesFor(IBlockKnowledge)
        if getattr(knowledge, "include_in_generation", True)
    )


@implementer(IGenAISettingsSection)
class BlocksAISettingsSection:
    """ZCML-registered controlpanel field and public block feature payload."""

    schema = IBlocksAISettings

    def get_public_settings(self):
        return {
            "enabled": is_blocks_ai_enabled(),
            "compatible_block_types": get_compatible_block_types(),
        }
