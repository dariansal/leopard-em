import mrcfile
with mrcfile.open("20S_1RYP_1p059A_384.mrc") as m:
    print(m.header.cella)  # should be ~[406.7, 406.7, 406.7]
    print(m.data.shape)    # should be (384, 384, 384)
