from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from smes.campaigns.aster_paths import validate_working_directory


def main():
    validate_working_directory(Path.cwd().resolve())
    # Quarter thick-walled cylinder, plane strain slab (uz=0 both faces). a=0.1, b=0.2, h=0.02 m
    import gmsh, math
    gmsh.initialize(); gmsh.option.setNumber("General.Terminal",0)
    a,b,h=0.1,0.2,0.02
    o=gmsh.model.occ
    c1=o.addCylinder(0,0,0,0,0,h,b,angle=math.pi/2); c2=o.addCylinder(0,0,0,0,0,h,a,angle=math.pi/2)
    v,_=o.cut([(3,c1)],[(3,c2)]); o.synchronize()
    tag=v[0][1]
    def faces(f):
        out=[]
        for d,t in gmsh.model.getBoundary([(3,tag)],oriented=False):
            x,y,z=o.getCenterOfMass(2,t)
            if f(x,y,z): out.append(t)
        return out
    g=gmsh.model.addPhysicalGroup
    g(3,[tag],1,"VOL")
    g(2,faces(lambda x,y,z:abs(math.hypot(x,y)-a*0.9)<0.02 and z>0 and abs(z-h/2)<1e-6 and math.hypot(x,y)<0.15),2,"INNER")
    g(2,faces(lambda x,y,z:abs(y)<1e-9),3,"SYMY")
    g(2,faces(lambda x,y,z:abs(x)<1e-9),4,"SYMX")
    g(2,faces(lambda x,y,z:abs(z)<1e-9 or abs(z-h)<1e-9),5,"ZF")
    gmsh.option.setNumber("Mesh.MeshSizeMax",0.006); gmsh.model.mesh.generate(3); gmsh.model.mesh.setOrder(2)
    gmsh.option.setNumber("Mesh.MshFileVersion",2.2); gmsh.write("bench.msh")
    print({k:len(gmsh.model.mesh.getElementsByType(11)[0]) for k in ["tet10"]})
    gmsh.finalize()


if __name__ == "__main__":
    main()
