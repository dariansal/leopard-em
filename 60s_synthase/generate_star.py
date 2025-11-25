#!/usr/bin/env python3
"""
Convert 60S-{1..28}.csv template-matching outputs into a RELION-style
coordinate STAR file (for particle extraction).

This DOES NOT make an extracted-particle STAR (no rlnImageName).
You will still need to run relion_preprocess to extract particles.

Assumptions:
- CSVs are named: 60S-1.csv, 60S-2.csv, ..., 60S-28.csv
- Each CSV has columns like:
    particle_index, mip, scaled_mip, correlation_mean, correlation_variance,
    total_correlations, pos_x, pos_y, pos_x_img, pos_y_img,
    pos_x_img_angstrom, pos_y_img_angstrom,
    phi, theta, psi,
    relative_defocus, defocus_u, defocus_v, astigmatism_angle,
    pixel_size, refined_pixel_size,
    voltage, spherical_aberration, amplitude_contrast_ratio, phase_shift,
    ctf_B_factor,
    micrograph_path, template_path, ...
- First unnamed column is just an index and can be dropped.

Output:
- coords_from_template.star: RELION 2.x-style STAR with:
  rlnMicrographName, rlnCoordinateX/Y, angles, CTF, etc.
"""

import argparse
from glob import glob
import os
import sys

import pandas as pd


def parse_args():
    p = argparse.ArgumentParser(
        description="Merge 60S-*.csv files and export a RELION-style coordinate STAR file."
    )
    p.add_argument(
        "--pattern",
        default="60S-*.csv",
        help="Glob pattern for input CSV files (default: '60S-*.csv').",
    )
    p.add_argument(
        "--out",
        default="coords_from_template.star",
        help="Output STAR filename (default: coords_from_template.star).",
    )
    p.add_argument(
        "--relative-mic-paths",
        action="store_true",
        help="Store micrograph paths as basenames only (e.g. '2.mrc').",
    )
    return p.parse_args()


def load_all_csv(pattern: str) -> pd.DataFrame:
    files = sorted(glob(pattern))
    if not files:
        print(f"No files matched pattern: {pattern}", file=sys.stderr)
        sys.exit(1)

    print("Found CSV files:")
    for f in files:
        print("  ", f)

    dfs = []
    for f in files:
        # Your example CSV has a leading empty column, so index_col=0 is convenient.
        df = pd.read_csv(f, index_col=0)
        df["source_csv"] = os.path.basename(f)
        dfs.append(df)

    all_df = pd.concat(dfs, ignore_index=True)
    print(f"\nTotal particles loaded: {len(all_df)}")
    return all_df


def build_star_dataframe(df: pd.DataFrame, relative_mic_paths: bool) -> pd.DataFrame:
    """
    Map your CSV columns to RELION-style column names.

    This produces a coordinate-like STAR table (no rlnImageName).
    It is meant for RELION particle extraction.
    """

    # Micrograph name
    if "micrograph_path" not in df.columns:
        raise KeyError("CSV does not contain 'micrograph_path' column.")

    if relative_mic_paths:
        mic_names = df["micrograph_path"].apply(os.path.basename)
    else:
        mic_names = df["micrograph_path"]

    # Required coordinate columns
    for col in ["pos_x_img", "pos_y_img"]:
        if col not in df.columns:
            raise KeyError(f"CSV does not contain '{col}' column.")

    # Helper for optional columns
    def col_or_default(col, default=0.0):
        if col in df.columns:
            return df[col]
        else:
            return pd.Series([default] * len(df))

    star = pd.DataFrame()

    # RELION coordinate + micrograph columns
    star["rlnMicrographName"] = mic_names
    star["rlnCoordinateX"] = df["pos_x_img"].astype(float)
    star["rlnCoordinateY"] = df["pos_y_img"].astype(float)

    # Euler angles (in degrees)
    star["rlnAngleRot"] = col_or_default("phi").astype(float)
    star["rlnAngleTilt"] = col_or_default("theta").astype(float)
    star["rlnAnglePsi"] = col_or_default("psi").astype(float)

    # CTF parameters (Å, degrees)
    star["rlnDefocusU"] = col_or_default("defocus_u").astype(float)
    star["rlnDefocusV"] = col_or_default("defocus_v").astype(float)
    star["rlnDefocusAngle"] = col_or_default("astigmatism_angle").astype(float)
    star["rlnPhaseShift"] = col_or_default("phase_shift").astype(float)

    # Microscope parameters
    star["rlnVoltage"] = col_or_default("voltage", 300.0).astype(float)
    star["rlnSphericalAberration"] = col_or_default("spherical_aberration", 2.7).astype(
        float
    )
    star["rlnAmplitudeContrast"] = col_or_default("amplitude_contrast_ratio", 0.07).astype(
        float
    )

    # Use correlation_mean as autopick FOM if present
    if "correlation_mean" in df.columns:
        star["rlnAutopickFigureOfMerit"] = df["correlation_mean"].astype(float)

    # Track which CSV each particle came from (optional)
    if "source_csv" in df.columns:
        star["rlnClassNumber"] = df["source_csv"].astype("category").cat.codes + 1

    return star


def write_relion_star(star_df: pd.DataFrame, out_path: str):
    """
    Write a RELION 2.x-style STAR file without optics group.

    Format:

    data_

    loop_
    _rlnMicrographName #1
    _rlnCoordinateX    #2
    ...
    """

    headers = list(star_df.columns)

    with open(out_path, "w") as f:
        f.write("data_\n\n")
        f.write("loop_\n")
        for idx, h in enumerate(headers, start=1):
            f.write(f"_{h} #{idx}\n")
        for _, row in star_df.iterrows():
            values = [row[h] for h in headers]
            str_values = []
            for v in values:
                if isinstance(v, str):
                    str_values.append(v)
                else:
                    str_values.append(f"{float(v):.6f}")
            f.write(" ".join(str_values) + "\n")

    print(f"\nWrote STAR file: {out_path}")
    print("Use this as coordinates for extraction (relion_preprocess).")


def main():
    args = parse_args()
    df = load_all_csv(args.pattern)
    star_df = build_star_dataframe(df, args.relative_mic_paths)
    write_relion_star(star_df, args.out)


if __name__ == "__main__":
    main()
