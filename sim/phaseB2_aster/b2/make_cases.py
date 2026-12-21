from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from smes.campaigns.aster_paths import validate_working_directory


def main():
    validate_working_directory(Path.cwd().resolve())
    import sys, json
    from geom import load_geometry
    globals().update(load_geometry(Path.cwd() / "params.json"))
    json.dump({"R": R, "a": a, "pr": pr, "pa": pa, "ct": ct, "r_bo": r_bo}, open("geom.json", "w"))
    t = open(Path(__file__).with_name("template.comm")).read()
    for case, contact, orient in [(c, k, False) for c in ("cool", "lorentz", "comb") for k in (True, False)] + [("cool", False, True)]:
        tag = f"{case}_{'contact' if contact else 'bonded'}{'_orient' if orient else ''}"
        open(f"{tag}.comm", "w").write(t.replace("@CASE@", case).replace("@CONTACT@", str(contact)).replace("@ORIENT@", str(orient)))
        open(f"{tag}.export", "w").write(f"""P time_limit 7200
P memory_limit 6000
P ncpus 4
P mpi_nbcpu 1
F comm /work/b2/{tag}.comm D 1
F msh /work/b2/b2.msh D 19
F mess /work/b2/{tag}.mess R 6
    """)
        print(tag)


if __name__ == "__main__":
    main()
