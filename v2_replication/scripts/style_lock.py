"""Physical typography, canvas and stroke settings for all Paper 2B plates."""
from pathlib import Path

import matplotlib as mpl
from matplotlib import font_manager
from matplotlib.text import Text

WIDTH_MM = 159.20
FONT = "Times New Roman"
TICK_PT = 8.0
LABEL_PT = 9.0
TAG_PT = 11.5
MICRO_PT = 7.6
SPINE_COLOR = "#2B3236"
SPINE_LW = 0.75
GRID_LW = 0.45
DATA_LW = 1.25


def apply_style():
    for name in ("times.ttf", "timesbd.ttf", "timesi.ttf", "timesbi.ttf"):
        if not (Path(__import__("os").environ.get("WINDIR","/Windows")) / "Fonts" / name).is_file():continue
        font_manager.fontManager.addfont(str(Path(__import__("os").environ.get("WINDIR","/Windows")) / "Fonts" / name))
    mpl.rcParams.update({
        "font.family": FONT, "font.size": TICK_PT, "pdf.fonttype": 42,
        "pdf.compression": 9, "mathtext.fontset": "stix", "axes.labelsize": LABEL_PT,
        "xtick.labelsize": TICK_PT, "ytick.labelsize": TICK_PT,
        "axes.linewidth": SPINE_LW, "axes.edgecolor": SPINE_COLOR,
        "grid.linewidth": GRID_LW, "lines.linewidth": DATA_LW,
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.unicode_minus": True, "savefig.bbox": None, "figure.facecolor": "white",
        "axes.facecolor": "white", "savefig.facecolor": "white",
    })


def finish(figure):
    """Apply the physical floor also to artists produced by frozen cartographic helpers."""
    assert abs(figure.get_figwidth() * 25.4 - WIDTH_MM) < 1e-8
    for text in figure.findobj(Text):
        text.set_fontfamily(FONT)
        text.set_fontsize(max(MICRO_PT, text.get_fontsize()))
    for axes in figure.axes:
        axes.tick_params(axis="both", labelsize=TICK_PT)
        for spine in axes.spines.values():
            spine.set_color(SPINE_COLOR)
            spine.set_linewidth(SPINE_LW)
