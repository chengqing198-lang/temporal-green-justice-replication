"""Compare the canonical renderers' plotted coordinates and thematic values in data space."""
import importlib.util
import json
import sys

import build_paper2b_figures_pro as current
import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Circle, Polygon, Rectangle

# The old module normally selects an upstream Matplotlib cache. Matplotlib is
# already initialized locally, and only that environment assignment is omitted.
def load_original():
    path = current.ROOT / "scripts/build_v2_figures.py"
    source = path.read_text(encoding="utf8")
    old_cache = "os.environ['MPLCONFIGDIR'] = str(OUT/'mpl_cache')"
    assert source.count(old_cache) == 1
    spec = importlib.util.spec_from_file_location("original_figure_recipes", path)
    module = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(path.parent))
    try:
        exec(compile(source.replace(old_cache, ""), str(path), "exec"), module.__dict__)
    finally:
        sys.path.pop(0)
    return module


def plot_arrays(figure):
    """Include data lines, intervals, bins, locator geometry, dots and thematic fills."""
    for index, ax in enumerate(figure.axes):
        prefix = f"axes/{index}"
        for j, line in enumerate(ax.lines):
            yield f"{prefix}/line/{j}", line.get_xydata()
        for j, patch in enumerate(ax.patches):
            key = f"{prefix}/patch/{j}"
            if isinstance(patch, Rectangle):
                yield key, np.array(patch.get_bbox().bounds)
            elif isinstance(patch, Circle):
                yield key, np.array([*patch.center, patch.radius])
            elif isinstance(patch, Polygon):
                yield key, patch.get_xy()
            else:
                yield key, patch.get_path().vertices
            yield key + "/fill", np.asarray(patch.get_facecolor())[:3]
        for j, collection in enumerate(ax.collections):
            key = f"{prefix}/collection/{j}"
            for attr in ("get_offsets", "get_array", "get_sizes"):
                if hasattr(collection, attr):
                    values = getattr(collection, attr)()
                    if values is not None:
                        yield key + "/" + attr, np.asarray(values)
            if hasattr(collection, "get_facecolors"):
                yield key + "/rgb", collection.get_facecolors()[:, :3]
            for k, path in enumerate(collection.get_paths()):
                yield key + f"/path/{k}", path.vertices
                if path.codes is not None:
                    yield key + f"/codes/{k}", path.codes


def recipes(module):
    return (module.fig1, module.fig2, lambda: module.atlas("B3"), module.fig4,
            module.fig5, module.fig6, module.ed1, module.ed2)


def compare_figures():
    with mpl.rc_context():
        original = load_original()
        reports = []
        for name, before, after in zip(current.NAMES, recipes(original), recipes(current)):
            reference = before()
            candidate = after()
            current.finish(candidate)
            count = elements = 0
            maximum = 0.0
            for (left_key, left), (right_key, right) in zip(
                plot_arrays(reference), plot_arrays(candidate), strict=True
            ):
                assert left_key == right_key and left.shape == right.shape, (name, left_key)
                a, b = np.asarray(left, dtype=float), np.asarray(right, dtype=float)
                assert np.array_equal(np.isnan(a), np.isnan(b))
                if a.size and np.isfinite(a).any():
                    delta = np.nanmax(np.abs(a - b))
                    maximum = max(maximum, float(delta))
                    assert delta == 0, (name, left_key, delta)
                count += 1
                elements += a.size
            reports.append(dict(figure=name, arrays=count, values=elements, max_abs_data_diff=maximum))
            plt.close(reference)
            plt.close(candidate)
    result = dict(method="Paired upstream and local artist arrays in data coordinates, including collection paths, sizes, mapped values, RGB fills, line points and patch bounds. Page placement, stroke weights and typography are presentation properties.", figures=reports, max_abs_data_diff=max(r["max_abs_data_diff"] for r in reports))
    (current.PROJECT / "audit/figure_data_comparison.json").write_text(json.dumps(result, indent=2), encoding="utf8")


if __name__ == "__main__":
    compare_figures()
