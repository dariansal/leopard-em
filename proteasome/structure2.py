#!/usr/bin/env python

from pathlib import Path

import mrcfile
import numpy as np
import pandas as pd

import matplotlib
matplotlib.use("Agg")  # headless / cluster-safe
import matplotlib.pyplot as plt

import torch
from scipy.signal import wiener

from leopard_em.utils.fourier_slice import get_real_space_projections_from_volume

plt.rcParams["figure.dpi"] = 120


def main():
    # -------- Paths --------
    micrograph_path = Path("/work/ngs11/562/138_Mar12_11.50.12_141_0.mrc")
    mip_path = Path(
        "/work/ngs11/562/leopard20s/out/match/138_Mar12_11.50.12_141_0/"
        "138_Mar12_11.50.12_141_0_mip.mrc"
    )
    scaled_mip_path = Path(
        "/work/ngs11/562/leopard20s/out/match/138_Mar12_11.50.12_141_0/"
        "138_Mar12_11.50.12_141_0_mip_scaled.mrc"
    )
    results_csv_path = Path(
        "/work/ngs11/562/leopard20s/out/match/138_Mar12_11.50.12_141_0/"
        "138_Mar12_11.50.12_141_0_peaks.csv"
    )
    template_volume_path = Path(
        "/work/ngs11/562/leopard20s/data/20S_1RYP_1p059A_384.mrc"
    )

    out_base = micrograph_path.with_suffix("")

    # -------- Load micrograph --------
    print("Loading micrograph...", flush=True)
    with mrcfile.open(micrograph_path, mode="r") as m:
        micrograph = m.data.astype(np.float32)

    if micrograph.ndim == 3 and micrograph.shape[0] == 1:
        micrograph = micrograph[0]

    print("Micrograph shape:", micrograph.shape, flush=True)

    # -------- Load MIP & scaled MIP --------
    print("Loading MIP and scaled MIP...", flush=True)
    with mrcfile.open(mip_path, mode="r") as m:
        mip = m.data.copy()
    with mrcfile.open(scaled_mip_path, mode="r") as m:
        scaled_mip = m.data.copy()

    print("MIP shape:", mip.shape)
    print("Scaled MIP shape:", scaled_mip.shape)
    print("Scaled MIP stats: min =", scaled_mip.min(), "max =", scaled_mip.max())

    # -------- Region of interest (same as your MIP script) --------
    region_pos_x = 750
    region_pos_y = 270
    region_width = 400  # in pixels

    # Clip ROI to image bounds just in case
    H, W = scaled_mip.shape
    region_pos_x = max(0, min(region_pos_x, W - region_width))
    region_pos_y = max(0, min(region_pos_y, H - region_width))

    region_scaled_mip = scaled_mip[
        region_pos_y : region_pos_y + region_width,
        region_pos_x : region_pos_x + region_width,
    ]

    # -------- Figure 1: full + zoomed scaled MIP --------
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
    out_mip = out_base.with_name(out_base.name + "_scaled_mip_full_and_zoom.png")
    plt.savefig(out_mip, dpi=200)
    plt.close(fig)
    print("Saved", out_mip)

    # -------- Load Leopard results --------
    print("Loading Leopard CSV...", flush=True)
    df = pd.read_csv(results_csv_path)
    print("Number of peaks:", len(df), flush=True)

    # -------- Find a matched particle inside the ROI --------
    # df columns expected: 'pos_x_img', 'pos_y_img'
    in_roi = df[
        (df["pos_x_img"] >= region_pos_x)
        & (df["pos_x_img"] < region_pos_x + region_width)
        & (df["pos_y_img"] >= region_pos_y)
        & (df["pos_y_img"] < region_pos_y + region_width)
    ]

    if len(in_roi) > 0:
        match_idx = in_roi.index[0]
        print(f"Using match index {match_idx} inside ROI.", flush=True)
    else:
        # Fallback: use first peak and recenter ROI around it
        match_idx = df.index[0]
        print("No peak in the fixed ROI; recentering ROI around first peak.", flush=True)
        cx = float(df.loc[match_idx, "pos_x_img"])
        cy = float(df.loc[match_idx, "pos_y_img"])

        region_width = min(region_width, H, W)
        region_pos_x = int(np.clip(cx - region_width / 2, 0, W - region_width))
        region_pos_y = int(np.clip(cy - region_width / 2, 0, H - region_width))

    # Center of the chosen match (in full-image pixel coords)
    dx = float(df.loc[match_idx, "pos_x_img"])
    dy = float(df.loc[match_idx, "pos_y_img"])
    print(f"Match coordinates (pixels): x={dx}, y={dy}", flush=True)

    # -------- Load template volume --------
    print("Loading template volume...", flush=True)
    with mrcfile.open(template_volume_path, mode="r") as m:
        template_volume = m.data.astype(np.float32)
    template_volume = torch.from_numpy(template_volume)
    print("Template volume shape:", template_volume.shape, flush=True)

    # -------- Compute ONE projection for this match --------
    print("Computing projection for selected match...", flush=True)
    phi = torch.tensor([df.loc[match_idx, "phi"]], dtype=torch.float32)
    theta = torch.tensor([df.loc[match_idx, "theta"]], dtype=torch.float32)
    psi = torch.tensor([df.loc[match_idx, "psi"]], dtype=torch.float32)

    proj = get_real_space_projections_from_volume(
        volume=template_volume,
        phi=phi,
        theta=theta,
        psi=psi,
        degrees=True,
    )[0]  # shape (H_proj, W_proj)
    projection = proj.detach().cpu().numpy()
    print("Projection shape:", projection.shape, flush=True)

    # -------- Zoomed region in the micrograph --------
    # Apply light filtering if you like
    apply_wiener = False  # change to True if you want
    if apply_wiener:
        micro_for_zoom = wiener(micrograph, mysize=20)
    else:
        micro_for_zoom = micrograph

    # Crop same ROI from micrograph
    region_micro = scaled_mip[
        region_pos_y : region_pos_y + region_width,
        region_pos_x : region_pos_x + region_width,
    ]

    # Match position in ROI coordinates
    dx_roi = dx - region_pos_x
    dy_roi = dy - region_pos_y

    # Projection extent relative to ROI
    h_proj, w_proj = projection.shape
    half_w = w_proj // 2
    half_h = h_proj // 2
    extent_roi = [
        dx_roi - half_w,
        dx_roi + half_w,
        dy_roi - half_h,
        dy_roi + half_h,
    ]

    # -------- Prepare masked, colored projection --------
    # Circular mask
    mask = np.zeros_like(projection, dtype=np.float32)
    h, w = mask.shape
    yy, xx = np.ogrid[:h, :w]
    r = np.sqrt((xx - w // 2) ** 2 + (yy - h // 2) ** 2)
    mask_area = r < 0.33 * min(h, w)
    mask[mask_area] = 1.0

    # Normalize projection to [0, 1]
    projection_norm = projection - projection.min()
    if projection_norm.max() > 0:
        projection_norm = projection_norm / projection_norm.max()
    normed_projection = 1.0 - projection_norm  # for alpha

    rgba = plt.cm.Blues(projection_norm)
    rgba[..., 3] = normed_projection * 0.8  # alpha
    rgba_masked = rgba * mask[..., None]

    # -------- Figure 2: zoomed micrograph w/ and w/o template --------
    fig, axes = plt.subplots(1, 2, figsize=(10, 5))

    # Left: just zoomed micrograph
    axes[0].imshow(region_micro, cmap="gray")
    axes[0].set_title("Zoomed region (micrograph only)")
    axes[0].set_xlabel("x / pixels")
    axes[0].set_ylabel("y / pixels")
    # Mark center of the match
    axes[0].scatter([dx_roi], [dy_roi], s=30, edgecolor="red", facecolor="none")

    # Right: zoomed micrograph + template overlay
    axes[1].imshow(region_micro, cmap="gray")
    axes[1].imshow(rgba_masked, extent=extent_roi)
    axes[1].set_title("Zoomed region + template overlay")
    axes[1].set_xlabel("x / pixels")
    axes[1].set_ylabel("y / pixels")
    axes[1].scatter([dx_roi], [dy_roi], s=30, edgecolor="red", facecolor="none")

    for ax in axes:
        ax.set_xlim(0, region_width)
        ax.set_ylim(region_width, 0)  # keep image-style orientation

    plt.tight_layout()
    out_zoom = out_base.with_name(out_base.name + "_zoom_micro_with_and_without_template.png")
    plt.savefig(out_zoom, dpi=300)
    plt.close(fig)
    print("Saved", out_zoom)


if __name__ == "__main__":
    main()
