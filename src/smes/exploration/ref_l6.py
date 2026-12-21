"""L6 with the measured industrial reference-class level and spread."""

import json
from smes.exploration import duty_map, lim_uncert
from smes.exploration.files import open_input

def main():
    with open_input('ref_class.json') as stream:
            level = json.load(stream)['level']
    lim_uncert.main(output_name='ref_l6.json',
                        built_fit=(duty_map.a_ + level['ln_ratio'], level['sd_ln']))

if __name__ == '__main__':
    main()
