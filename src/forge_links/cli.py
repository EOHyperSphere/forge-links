"""Procodile CLI for the Forge-LINKS process registry."""

from procodile.cli import new_cli

from . import __version__

cli = new_cli(
    registry="forge_links.processors.sentinel2_l1c:registry",
    name="forge-links",
    version=__version__,
)
