"""Analyze one selected run into a new, complete output edition."""
import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from power_campaign import analyze
from geom3 import load_geometry
from paths import arguments

if __name__ == "__main__":
    args = arguments(analysis=True, tag=True)
    result = analyze(args.run_dir, args.output_dir, load_geometry, 'B6 deep-pack', args.tag)
    print(json.dumps(result, indent=1))
