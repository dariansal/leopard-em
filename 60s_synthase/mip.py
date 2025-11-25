import mrcfile
import numpy as np
import matplotlib.pyplot as plt

# -------------------------------------------------------
# Input files and ROI parameters
# -------------------------------------------------------
num = 5
# mrc_paths = [
#     f"yeastcell/mature60S/{num}.mrc",  # ground truth
#     f"results/cropped_scaled_mip_intro{num}.mrc",      # leopard EM
# ]

# mrc_paths = [
#     f"yeastcell/mature60S/{num}.mrc",  # ground truth
#     f"scaled_mip_intro3bad.mrc",      # leopard EM
# ]

mrc_paths = [
    f"yeastcell/mature60S/{num}.mrc",  # ground truth
    f"synthase_results/cropped_scaled_mip_intro{num}.mrc",      # leopard EM
]


region_width = 400

# ROI offsets (same or different per image)
offsets = [
    (1500, 1900),   # for ground truth
    (1500, 1900),   # for Leopard EM
]

titles_left = [
    "Ground Truth MIP",
    "Leopard EM MIP"
]

titles_right = [
    "Ground Truth ROI",
    "Leopard EM ROI"
]
# -------------------------------------------------------


def load_mrc(path):
    with mrcfile.open(path, mode="r") as mrc:
        return np.squeeze(mrc.data)


def extract_roi(micrograph, offset_x, offset_y, w):
    return micrograph[
        offset_y : offset_y + w,
        offset_x : offset_x + w,
    ]


def match_shape_by_crop_pad(ref_img, img):
    """
    Make `img` the same (height, width) as `ref_img` by
    symmetric cropping or padding (no interpolation).
    """
    ref_h, ref_w = ref_img.shape
    h, w = img.shape

    # --- match height (y) ---
    if h > ref_h:
        # crop vertically (center crop)
        start = (h - ref_h) // 2
        img = img[start:start + ref_h, :]
    elif h < ref_h:
        # pad vertically
        pad_top = (ref_h - h) // 2
        pad_bottom = ref_h - h - pad_top
        img = np.pad(img, ((pad_top, pad_bottom), (0, 0)), mode="edge")

    # --- match width (x) ---
    h, w = img.shape
    if w > ref_w:
        # crop horizontally (center crop)
        start = (w - ref_w) // 2
        img = img[:, start:start + ref_w]
    elif w < ref_w:
        # pad horizontally
        pad_left = (ref_w - w) // 2
        pad_right = ref_w - w - pad_left
        img = np.pad(img, ((0, 0), (pad_left, pad_right)), mode="edge")

    return img


# <<< NEW
def count_high_z_pixels(img, threshold=7.5):
    """
    Count pixels with z-score > threshold for a given 2D image.
    z = (x - mean) / std, computed over the whole image.
    Returns (count, mean, std).
    """
    data = img.astype(np.float64)
    mu = data.mean()
    sigma = data.std()

    if sigma == 0:
        return 0, mu, sigma

    z = (data - mu) / sigma
    count = np.count_nonzero(z > threshold)
    return count, mu, sigma
# >>> NEW


# ---------------------- LOAD & SHAPE-MATCH -------------------------
gt_img = load_mrc(mrc_paths[0])
leo_img = load_mrc(mrc_paths[1])

# Make leopard EM same HxW as GT, no interpolation
leo_img_resized = match_shape_by_crop_pad(gt_img, leo_img)

micrographs = [gt_img, leo_img_resized]
names = ["Ground Truth", "Leopard EM"]  # <<< NEW
# ------------------------------------------------------------------


# ---------------------- Z-SCORE COUNTS ----------------------------  # <<< NEW
z_thresh = 7.5
for name, img in zip(names, micrographs):
    count, mu, sigma = count_high_z_pixels(img, threshold=z_thresh)
    print(
        f"{name}: mean={mu:.4g}, std={sigma:.4g}, "
        f"#pixels with z>{z_thresh} = {count}"
    )
# ------------------------------------------------------------------


# ---------------------- FIGURE -------------------------
fig, ax = plt.subplots(
    2, 2, figsize=(11, 10),
    gridspec_kw={"width_ratios": [0.55, 0.45]}
)

for i, (micrograph, (ox, oy)) in enumerate(zip(micrographs, offsets)):

    region_mip = extract_roi(micrograph, ox, oy, region_width)

    # ------------- Full MIP (left column) -------------
    im = ax[i, 0].imshow(micrograph, cmap="gray")
    plt.colorbar(im, ax=ax[i, 0])
    ax[i, 0].set_title(titles_left[i])
    ax[i, 0].set_xlabel("x (px)")
    ax[i, 0].set_ylabel("y (px)")

    # ROI box
    rect = plt.Rectangle(
        (ox, oy), region_width, region_width,
        linewidth=1.5, edgecolor="red", facecolor="none"
    )
    ax[i, 0].add_patch(rect)

    # ------------- Zoomed ROI (right column) -------------
    ax[i, 1].imshow(region_mip, cmap="gray")
    ax[i, 1].set_title(titles_right[i])
    ax[i, 1].set_xlabel("x (px)")
    ax[i, 1].set_ylabel("y (px)")

    # Red border
    for spine in ax[i, 1].spines.values():
        spine.set_edgecolor("red")
        spine.set_linewidth(1.5)

plt.tight_layout()
plt.savefig(f"figures/mipmicrograph{num}synthase.png", dpi=300)
plt.close()
