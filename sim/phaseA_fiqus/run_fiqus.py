"""Driver for FiQuS inside the smes/fiqus container.
Workaround: FiQuS' GmshUtils.initialize sets Geometry.ToleranceBoolean = 1e-6 m, which is
>= the 1 um HTS/silver/copper layer thicknesses, so OCC fuzzy booleans merge the whole tape
stack into one surface ("Unknown OpenCASCADE entity of dimension 2 with tag 1").
We clamp that option to 1e-10 m."""
import sys, gmsh
_orig = gmsh.option.setNumber
def _patched(name, value):
    if name == 'Geometry.ToleranceBoolean':
        value = min(value, 1e-10)
    return _orig(name, value)
gmsh.option.setNumber = _patched
from fiqus.MainFiQuS import MainFiQuS
from fiqus.data.DataSettings import DataSettings
MainFiQuS(input_file_path=sys.argv[1], model_folder=sys.argv[2],
          fds=DataSettings(GetDP_path='/usr/local/bin/getdp'))
