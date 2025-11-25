#!/usr/bin/env python

from pathlib import Path

import mrcfile
import numpy as np
import matplotlib.pyplot as plt


def main():
    # Adjust these if your filenames are slightly different
    mip_path = Path("/work/ngs11/562/leopard20s/out/match_theta_defocus_sweep/150_Mar12_12.28.45_165_0_th2p5_df600st100/150_Mar12_12.28.45_165_0_mip_scaled.mrc")
    scaled_mip_path = Path("/work/ngs11/562/leopard20s/out/match_theta_defocus_sweep/150_Mar12_12.28.45_165_0_th2p5_df600st100/150_Mar12_12.28.45_165_0_mip_scaled.mrc")

    # Load maps
    with mrcfile.open(mip_path, mode="r") as m:
        mip = m.data.copy()

    with mrcfile.open(scaled_mip_path, mode="r") as m:
        scaled_mip = m.data.copy()

    print("MIP shape:", mip.shape)
    print("Scaled MIP shape:", scaled_mip.shape)
    print("Scaled MIP stats: min =", scaled_mip.min(), "max =", scaled_mip.max())

    # Region of interest (same as Leopard tutorial)
    region_pos_x = 750
    region_pos_y = 270
    region_width = 400

    region_scaled_mip = scaled_mip[
        region_pos_y : region_pos_y + region_width,
        region_pos_x : region_pos_x + region_width,
    ]

    # -------- Plot 1: full + zoomed scaled MIP --------
    fig, ax = plt.subplots(1, 2, figsize=(10, 5))

    im = ax[0].imshow(scaled_mip, cmap="gray")
    plt.colorbar(im, ax=ax[0], orientation="vertical")
    ax[0].set_title("Scaled MIP (z-score)")
    ax[0].set_xlabel("x / pixels")
    ax[0].set_ylabel("y / pixels")

    rect = plt.Rectangle(
        (region_pos_x, region_pos_y),
        region_width,
        region_width,
        linewidth=1,
        edgecolor="r",
        facecolor="none",
    )
    ax[0].add_patch(rect)

    ax[1].imshow(region_scaled_mip, cmap="gray")
    ax[1].set_title("Zoomed Region (Scaled MIP)")
    ax[1].set_xlabel("x / pixels")
    ax[1].set_ylabel("y / pixels")

    for spine in ax[1].spines.values():
        spine.set_edgecolor("red")
        spine.set_linewidth(1.5)

    plt.tight_layout()
    out1 = "138_scaled_mip_full_and_zoom.png"
    plt.savefig(out1, dpi=200)
    plt.close()
    print("Saved", out1)

    # -------- Plot 2: histogram of z-scores --------
    bins = np.linspace(4, 13, 100)
    fig, ax = plt.subplots(1, 1, figsize=(5, 5))
    ax.hist(scaled_mip.flatten(), bins=bins)
    ax.set_xlabel("Z-score")
    ax.set_ylabel("Counts")
    ax.set_yscale("log")
    ax.set_title("Scaled MIP Z-score Histogram")
    plt.tight_layout()
    out2 = "138_scaled_mip_hist.png"
    plt.savefig(out2, dpi=200)
    plt.close()
    print("Saved", out2)


if __name__ == "__main__":
    main()
