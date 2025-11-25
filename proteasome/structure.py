#!/usr/bin/env python

from pathlib import Path

import mrcfile
import matplotlib.pyplot as plt
import pandas as pd
import numpy as np


def load_micrograph(micrograph_path: Path) -> np.ndarray:
    """Load and squeeze the micrograph to a 2D array."""
    with mrcfile.open(micrograph_path, mode="r") as m:
        img = m.data.copy()

    print("Raw img shape:", img.shape)
    img = np.squeeze(img)
    print("Squeezed img shape:", img.shape)

    if img.ndim != 2:
        raise ValueError(f"Expected 2D image after squeeze, got shape {img.shape}")

    return img


def plot_micrograph_with_peaks(img: np.ndarray, csv_path: Path, out_png: Path) -> None:
    """Make a scatter plot of particle positions for a single CSV."""
    df = pd.read_csv(csv_path)
    print(f"  Loaded {len(df)} picked particles from: {csv_path}")

    fig, ax = plt.subplots(figsize=(6, 6))
    ax.imshow(img, cmap="gray", origin="upper")
    ax.scatter(df["pos_x_img"], df["pos_y_img"], s=10, color="red")

    ax.set_title(f"Leopard-EM particle positions\n{csv_path.parent.name}")
    ax.set_xlabel("x / pixels")
    ax.set_ylabel("y / pixels")

    plt.tight_layout()
    plt.savefig(out_png, dpi=200)
    plt.close()
    print(f"  Saved {out_png}")


def main():
    # Micrograph is the same for all runs
    micrograph_path = Path(
        "/work/ngs11/562/leopard20s/new/Micrographs/150_Mar12_12.28.45_165_0.mrc"
    )

    # Parent folder containing all the subfolders with *_peaks.csv
    base_results_dir = Path(
        "/work/ngs11/562/leopard20s/out/match_theta_defocus_sweep"
    )

    print(f"Loaded micrograph: {micrograph_path}")
    img = load_micrograph(micrograph_path)

    # Loop over each subfolder in the base directory
    for subdir in sorted(base_results_dir.iterdir()):
        if not subdir.is_dir():
            continue

        # Look for any *_peaks.csv in this subfolder
        csv_files = sorted(subdir.glob("*_peaks.csv"))
        if not csv_files:
            print(f"No peaks CSV found in {subdir}, skipping.")
            continue

        for csv_path in csv_files:
            # e.g. 150_Mar12_12.28.45_165_0_peaks.png
            out_png = csv_path.with_suffix("").with_name(
                csv_path.stem + "_micrograph_scatter.png"
            )
            plot_micrograph_with_peaks(img, csv_path, out_png)


if __name__ == "__main__":
    main()
