import pandas as pd
import mrcfile
import matplotlib.pyplot as plt
import numpy as np

# ----------------- Load micrograph -----------------
num = 5
micrograph_path = f"micrographs/{num}.mrc"
with mrcfile.open(micrograph_path, mode="r") as mrc:
    micrograph = np.squeeze(mrc.data)

# ----------------- Load particle table -----------------
#results_csv_path = f"60S-{num}.csv"
results_csv_path = f"synthase-{num}.csv"
df = pd.read_csv(results_csv_path)

print("Number of particles:", len(df))
print(df[["pos_x_img", "pos_y_img"]].head())

# ----------------- Create combined figure -----------------
fig, ax = plt.subplots(
    1, 2, figsize=(12, 6),
    gridspec_kw={"width_ratios": [1, 1]}
)

# ---- Left = raw micrograph ----
ax[0].imshow(micrograph, cmap="gray")
ax[0].set_title(f"Micrograph {num} (Raw)")
ax[0].set_xlabel("x / pixels")
ax[0].set_ylabel("y / pixels")

# ---- Right = micrograph with particle picks ----
ax[1].imshow(micrograph, cmap="gray")

ax[1].scatter(
    df["pos_x_img"],
    df["pos_y_img"],
    s=10,
    color="red",
    alpha=0.8
)

ax[1].set_title(f"Symthase Micrograph {num} (Particles Overlaid)")
ax[1].set_xlabel("x / pixels")
ax[1].set_ylabel("y / pixels")

plt.tight_layout()
plt.savefig(f"figures/{num}synthase_micrograph_with_particles_side_by_side.png", dpi=300)
plt.close()
