"""Driver for FiQuS inside the smes/fiqus container: passes GetDP path directly
(the image has no site-packages/tests/settings.SYSTEM.yaml)."""
import sys
from fiqus.MainFiQuS import MainFiQuS
from fiqus.data.DataSettings import DataSettings
MainFiQuS(input_file_path=sys.argv[1], model_folder=sys.argv[2],
          fds=DataSettings(GetDP_path='/usr/local/bin/getdp'))
