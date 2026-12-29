#!/usr/bin/env python3
"""Assemble the two paper figures from the PNGs in results/."""
from pathlib import Path

from analyse_cvlab import setup_style
import matplotlib.pyplot as plt
from PIL import Image

RESULTS = Path(__file__).resolve().parent / "results"
MATERIALS = [
    ("ferricyanade", "Ferricyanide"),
    ("vit_c", "Vitamin C"),
    ("pedot_pss", "PEDOT:PSS"),
    ("carbon", "Carbon"),
]


def grid(width, headings, rows, heights):
    """Lay out panels in millimetres, keeping printed text sizes independent of width."""
    left, right, gap, top, bottom = 5, 1, 1, 6, 1
    cell = (width - left - right - gap * (len(headings) - 1)) / len(headings)
    height = top + sum(heights) + gap * (len(rows) - 1) + bottom
    fig = plt.figure(figsize=(width / 25.4, height / 25.4))
    panels = []
    for col, heading in enumerate(headings):
        x = left + col * (cell + gap)
        fig.text((x + cell / 2) / width, 1 - top / (2 * height), heading,
                 ha="center", va="center", fontsize=8, fontweight="semibold")
    y = height - top
    for label, h in zip(rows, heights):
        y -= h
        fig.text(left / (2 * width), (y + h / 2) / height, label, rotation=90,
                 ha="center", va="center", fontsize=8, fontweight="semibold")
        row = []
        for col in range(len(headings)):
            x = left + col * (cell + gap)
            ax = fig.add_axes([x / width, y / height, cell / width, h / height])
            ax.set_xticks([])
            ax.set_yticks([])
            row.append(ax)
        panels.append(row)
        y -= gap
    return fig, panels


def panel_image(ax, path):
    ax.set_axis_off()
    # The electrode files have PNG names but contain JPEG data.
    with Image.open(path) as image:
        ax.imshow(image, interpolation="none")


def save(fig, stem):
    for fmt in ("pdf", "png"):
        directory = RESULTS / "generated" / fmt
        directory.mkdir(parents=True, exist_ok=True)
        fig.savefig(directory / f"{stem}.{fmt}", dpi=600)
    plt.close(fig)


def voltammograms():
    fig, panels = grid(180, [label for _, label in MATERIALS],
                       ["Last cycle", "CV analysis"], [28.5, 32.1])
    for col, (folder, _) in enumerate(MATERIALS):
        source = RESULTS / "cvs_imgs" / folder
        panel_image(panels[0][col], source / "CV_last_cycle.png")
        ax = panels[1][col]
        if folder == "carbon":
            ax.set_box_aspect(1)
            ax.spines[:].set_visible(True)
            ax.text(.5, .5, "No peaks\ndetected", ha="center", va="center",
                    fontsize=9, fontweight="semibold")
        else:
            panel_image(ax, source / "cv_analysis.png")
    save(fig, "cvlab_cvs")


def electrodes():
    stages = [("Before CV", "before"), ("After CV", "after"),
              ("After Polishing", "after_polishing")]
    fig, panels = grid(85, [label for label, _ in stages],
                       [label for _, label in MATERIALS], [19.25] * 4)
    for row, (folder, _) in enumerate(MATERIALS):
        for col, (_, stage) in enumerate(stages):
            path = RESULTS / "electrodes_imgs" / folder / f"electrode_{stage}.png"
            panel_image(panels[row][col], path)
    save(fig, "cvlab_electrodes")


if __name__ == "__main__":
    setup_style()
    voltammograms()
    electrodes()
