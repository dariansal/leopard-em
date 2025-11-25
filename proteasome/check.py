import sys
import mrcfile

path = sys.argv[1]
with mrcfile.open(path, permissive=True) as m:
    print("File:", path)
    print("nx, ny, nz:", m.header.nx, m.header.ny, m.header.nz)
    print("cella (Å):", m.header.cella.x, m.header.cella.y, m.header.cella.z)
    print("voxel_size (Å/px):", m.voxel_size)