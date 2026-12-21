"""Explicit output ownership for B7 analysis entrypoints."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from smes.campaigns.aster_paths import analysis_publication
