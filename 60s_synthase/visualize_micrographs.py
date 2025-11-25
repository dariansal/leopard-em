import pandas as pd
import mrcfile
import matplotlib.pyplot as plt
import numpy as np

for num in range(1, 29):
    micrograph_path = f"micrographs/{num}.mrc"

    # Load micrograph and squeeze extra dimensions
    with mrcfile.open(micrograph_path, mode="r") as mrc:
        micrograph = np.squeeze(mrc.data)

    print(num, micrograph.shape)  # optional debug print

    plt.figure(figsize=(5, 5))
    plt.imshow(micrograph, cmap="gray")
    plt.xlabel("x / pixels")
    plt.ylabel("y / pixels")
    plt.title(f"Micrograph {num}")
    plt.tight_layout()

    output_path = f"figures/micrograph_{num}.png"
    plt.savefig(output_path, dpi=300)
    plt.close()

    print(f"Saved: {output_path}")





# Load particle data
results_csv_path = "results60S-optimizedtemplate.csv"
df = pd.read_csv(results_csv_path)

print(len(df))
print(df[["pos_x_img", "pos_y_img"]].head())
print(df[["pos_x_img", "pos_y_img"]].isna().sum())

# Scatter plot of particle positions on micrograph
plt.figure(figsize=(5, 5))
plt.imshow(micrograph, cmap="gray")
plt.scatter(
    df["pos_x_img"],
    df["pos_y_img"],
    s=10,
    color="red"
)

plt.xlabel("x / pixels")
plt.ylabel("y / pixels")
plt.title("Scatter Plot of Particle Positions on Micrograph")
plt.tight_layout()
plt.savefig("micrograph_with_particles.png", dpi=300)
plt.close()
