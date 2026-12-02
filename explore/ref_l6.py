"""L6 again with the industrial reference class (ref_class.json): same 4,000 paired samples as lim_uncert.py, the built-fit slope, the industrial level and spread."""
import json, math
src = open("lim_uncert.py").read(); L = json.load(open("ref_class.json"))["level"]
src = src.replace("import best, best_repair as R, lim_cicc as K, duty_map as D", "import best, best_repair as R, lim_cicc as K, duty_map as D\nD.a_ += %r; D.sd = %r" % (L["ln_ratio"], L["sd_ln"]))
assert src.count('"lim_uncert.json"') == 1; exec(compile(src.replace('"lim_uncert.json"', '"ref_l6.json"'), "lim_uncert_industrial", "exec"), {"__name__": "__main__"})
