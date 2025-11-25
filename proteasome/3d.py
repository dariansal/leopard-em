#!/usr/bin/env python

import argparse
from pathlib import Path

import mrcfile
import numpy as np
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401


def main():
    parser = argparse.ArgumentParser(
        description="Plot a MIP as a 3D surface with pixel intensity as height."
    )
    parser.add_argument("mip_mrc", help="Path to MIP .mrc file")
    parser.add_argument(
        "-o", "--out",
        help="Output PNG filename (default: <stem>_surface.png)",
        default=None,
    )
    parser.add_argument(
        "--downsample",
        type=int,
        default=0,
        help="Optional fixed downsample factor. If 0, auto-choose to keep <=512x512."
    )
    parser.add_argument(
        "--max-size",
        type=int,
        default=512,
        help="Max width/height for auto-downsample (default: 512)."
    )
    args = parser.parse_args()

    mip_path = Path(args.mip_mrc)

    with mrcfile.open(mip_path, permissive=True) as m:
        mip = m.data.astype(np.float32)

    if mip.ndim == 3:
        mip = mip[0]

    ny, nx = mip.shape
    print(f"Loaded MIP: shape = {nx} x {ny}")

    if args.downsample > 0:
        ds = args.downsample
    else:
        # auto choose ds so that max(nx,ny)/ds <= max_size
        max_dim = max(nx, ny)
        ds = max(1, int(np.ceil(max_dim / args.max_size)))
    print(f"Using downsample factor {ds}")

    mip_ds = mip[::ds, ::ds]
    ny_ds, nx_ds = mip_ds.shape
    print(f"Plotted shape = {nx_ds} x {ny_ds}")

    # clip intensities for nicer surface
    z = mip_ds.copy()
    lo, hi = np.percentile(z, [1, 99])
    z = np.clip(z, lo, hi)

    x = np.arange(nx_ds) * ds
    y = np.arange(ny_ds) * ds
    X, Y = np.meshgrid(x, y)

    fig = plt.figure(figsize=(12, 6))

    ax2d = fig.add_subplot(1, 2, 1)
    ax2d.imshow(mip, cmap="gray", origin="upper")
    ax2d.set_title("MIP (2D view)")
    ax2d.set_xlabel("x (pixels)")
    ax2d.set_ylabel("y (pixels)")

    ax3d = fig.add_subplot(1, 2, 2, projection="3d")
    surf = ax3d.plot_surface(
        X, Y, z,
        cmap="viridis",
        linewidth=0,
        antialiased=False,
        rstride=1,
        cstride=1,
    )
    ax3d.set_title("MIP as 3D surface")
    ax3d.set_xlabel("x (pixels)")
    ax3d.set_ylabel("y (pixels)")
    ax3d.set_zlabel("intensity")
    fig.colorbar(surf, ax=ax3d, shrink=0.6, label="intensity")
    ax3d.view_init(elev=45, azim=-60)

    plt.tight_layout()

    out_png = Path(args.out) if args.out else mip_path.with_name(f"{mip_path.stem}_surface.png")
    fig.savefig(out_png, dpi=200)
    print(f"Saved surface plot to {out_png}")


if __name__ == "__main__":
    main()
