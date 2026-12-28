"""Custom setup handlers."""

try:  # Plone 6+
    from plone.base.interfaces import INonInstallable
except ImportError:  # Plone 5.x
    from Products.CMFPlone.interfaces import INonInstallable

from zope.interface import implementer


@implementer(INonInstallable)
class HiddenProfiles(object):
    """Hide the uninstall profile from site-creation and quickinstaller."""

    def getNonInstallableProfiles(self):
        return [
            "eea.genai.blocks:uninstall",
        ]
