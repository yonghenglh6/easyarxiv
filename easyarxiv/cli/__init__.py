"""CLI package for easyarxiv.

Provides back-compat names and lazy wrappers to the real implementation in
`easyarxiv.cli.app`, allowing tests to patch attributes here.
"""

from easyarxiv.api.paper import EasyArxivPaper  # re-export for patching
from easyarxiv.utils import setup_logging  # re-export for patching


def create_parser():  # pragma: no cover - thin wrapper
    from .app import create_parser as _create_parser
    return _create_parser()


def setup_config(args):  # pragma: no cover - thin wrapper
    from .app import setup_config as _setup_config
    return _setup_config(args)


def main():  # pragma: no cover - thin wrapper
    from .app import main as _main
    return _main()


__all__ = ["create_parser", "setup_config", "main", "EasyArxivPaper", "setup_logging"]
