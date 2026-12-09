"""Explicit local root for retained CAD exports and render masters.

Set SMES_ASSET_ROOT to select another asset workspace; no source-tree fallback.
"""
import os
from pathlib import Path

ASSET_ROOT = Path(os.environ.get("SMES_ASSET_ROOT", Path.home() / "omega-data" / "smes" / "assets")).expanduser().resolve()
CAD_DIR = ASSET_ROOT / "cad"
RENDER_DIR = ASSET_ROOT / "render"


def writable_directory(path):
    """Refuse writes inside any retained campaign, including another campaign."""
    path = Path(path).expanduser().resolve()
    for parent in (path, *path.parents):
        if (parent / '.retained-campaign').exists():
            raise ValueError(f'Retained assets are read-only; select a fresh output directory: {path}')
    return path


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--writable-dir', required=True, type=Path)
    print(writable_directory(parser.parse_args().writable_dir))
