Uninstall profile.

Removes the block AI registry records (blocks_ai_enabled) from the shared
GenAI controlpanel settings. The block knowledge utilities, agents and REST
services are ZCML registrations, so they disappear with the package instead
of needing cleanup here; no persistent content schema is created either.
