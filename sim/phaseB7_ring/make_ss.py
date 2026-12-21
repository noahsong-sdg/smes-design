from pathlib import Path


def main():
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from smes.campaigns.aster_paths import validate_working_directory
    run_dir = validate_working_directory(Path.cwd())
    """Write the seam-submodel cases: python make_ss.py -> ss_*.comm / .export"""
    t = open(Path(__file__).with_name("ss.comm")).read()
    for tag, mu, kt, algo in [("ss_mu03", 0.3, "1e13", "PENALISATION"), ("ss_mu02", 0.2, "1e13", "PENALISATION"), ("ss_mu03_k12", 0.3, "1e12", "PENALISATION"), ("ss_stick", 10.0, "1e13", "PENALISATION"), ("ss_diag0", 0.0, "1e14", "PENALISATION")]:
        open(f"{tag}.comm", "w").write(t.replace("@TAG@", tag).replace("@MU@", str(mu)).replace("@KT@", kt).replace("@ALGO@", algo).replace("@TEND@", "1" if "diag" in tag else "7"))
        open(f"{tag}.export", "w").write(f"P time_limit 30000\nP memory_limit 1200\nP ncpus 1\nP mpi_nbcpu 1\nF comm /work/{tag}.comm D 1\nF msh /work/ss.msh D 19\nF mess /work/{tag}.mess R 6\n")


if __name__ == "__main__":
    main()
