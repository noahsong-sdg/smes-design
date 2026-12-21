"""Explicit local root for retained CAD exports and render masters.

Set SMES_ASSET_ROOT to select another asset workspace; no source-tree fallback.
"""
import os
from pathlib import Path

def project_root():
    """Use this checkout, or one explicitly selected resource checkout for a wheel."""
    selected = os.environ.get('SMES_PROJECT_ROOT')
    candidate = Path(selected).expanduser().resolve() if selected else Path(__file__).resolve().parents[2]
    owned_source = candidate / 'src/smes/paths.py'
    checkout = owned_source.is_file() and owned_source.samefile(Path(__file__))
    if not selected and not checkout:
        raise RuntimeError('Installed SMES requires --project-root /absolute/resource-checkout or SMES_PROJECT_ROOT; no site-packages data fallback')
    if not all((candidate / name).exists() for name in ('pyproject.toml', 'studies', 'sim', 'releases')):
        raise RuntimeError(f'SMES project root is missing its study, campaign or release resources: {candidate}')
    return candidate


PROJECT_ROOT = project_root()

ASSET_ROOT = Path(os.environ.get("SMES_ASSET_ROOT", Path.home() / "omega-data" / "smes" / "assets")).expanduser().resolve()
CAD_DIR = ASSET_ROOT / "cad"
RENDER_DIR = ASSET_ROOT / "render"


def writable_directory(path):
    """Select an output outside scientific source and all retained evidence."""
    path = Path(path).expanduser()
    if '..' in path.parts:
        raise ValueError('Output paths must not contain parent traversal')
    path = path.resolve()
    retained = tuple((Path.home() / name).resolve() for name in ('omega-data', 'omega-evidence'))
    ancestors = (path, *path.parents)
    for protected in (PROJECT_ROOT, *retained):
        if path == protected or protected in path.parents:
            raise ValueError(f'Select a fresh output outside source and retained evidence: {path}')
        if protected.exists():
            for parent in ancestors:
                if parent.exists() and parent.samefile(protected):
                    raise ValueError(f'Select a fresh output outside source and retained evidence: {path}')
    for parent in ancestors:
        if (parent / '.retained-campaign').exists():
            raise ValueError(f'Retained assets are read-only (retained evidence); select a fresh output directory: {path}')
    return path


def writable_file(path):
    """Preflight a report file without creating parents or following file aliases."""
    path = Path(path).expanduser()
    writable_directory(path.parent)
    if path.is_symlink():
        raise ValueError('Report output must not be a symlink')
    output = writable_directory(path)
    if output.exists() and output.stat().st_nlink != 1:
        raise ValueError('Report output must not alias an existing file')
    if not output.parent.is_dir():
        raise ValueError('Report output parent must be an existing directory')
    return output


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--writable-dir', required=True, type=Path)
    print(writable_directory(parser.parse_args().writable_dir))
