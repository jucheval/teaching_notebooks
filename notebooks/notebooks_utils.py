from __future__ import annotations

import json
import math
import warnings
from urllib.parse import quote

import altair as alt
import marimo as mo


## Text editing
def end_note(
    author: str, email: str, website: str | None = None, ai_assisted: bool = False
) -> mo.Html:
    author_link = email if website is None else website
    ai_str = " (assisté par IA)" if ai_assisted else ""
    return mo.vstack(
        [
            mo.md(f"<small>Auteur : [{author}]({author_link}){ai_str}.</small>"),
            mo.md(
                f"<small>Une remarque, une erreur ou une suggestion d'amélioration ? [N'hésitez pas à me contacter](mailto:{email})</small>"
            ),
        ],
        align="end",
        gap=0,
    )


def going_further(notebooks: dict[str, str]) -> mo.Html:
    is_edit_mode = mo.app_meta().mode == "edit"
    links = (
        (
            name,
            f"?file=notebooks%2F{quote(path, safe='')}"
            if is_edit_mode and path.endswith(".py")
            else path,
        )
        for name, path in notebooks.items()
    )
    return mo.md(
        "## Pour aller plus loin\n\n"
        + "\n".join(f"- [{name}]({path})" for name, path in links)
    )


## Altair Grid charts
def _check_weights(weights: tuple[float, ...] | None, n: int) -> tuple[float, ...]:
    if n < 1:
        raise ValueError("a grid must have at least one column and one row")
    if weights is None:
        return (1.0,) * n
    if len(weights) != n:
        raise ValueError(
            f"weights must contain exactly {n} entries; got {len(weights)}"
        )
    return weights


def _check_cells(cells):
    if not isinstance(cells, list) or len(cells) == 0:
        raise ValueError("cells must contain at least one non-empty row")
    if any(not isinstance(row, list) for row in cells):
        raise ValueError("cells must be a nested list (a sequence of rows)")

    ncols = len(cells[0])
    if ncols == 0:
        raise ValueError("a grid must have at least one column")
    if any(len(row) != ncols for row in cells):
        raise ValueError("cells must be a square matrix")

    for row in cells:
        for cell in row:
            if not (
                cell is None or isinstance(cell, (Grid, alt.Chart, alt.LayerChart))
            ):
                raise TypeError(
                    "each cell must be an Altair Chart, LayerChart, Grid, or None"
                )
    return cells


class Grid:
    """A weighted, recursively nestable grid of Altair charts and Grid objects."""

    def __init__(
        self,
        cells,
        *,
        widths=None,
        heights=None,
        total_width=None,
        total_height=None,
        row_spacing=None,
        column_spacing: float | None = None,
    ):
        cells = _check_cells(cells)
        nrows = len(cells)
        ncols = len(cells[0])
        self._cells = cells
        self._nrows, self._ncols = nrows, ncols
        self._width_weights = _check_weights(widths, ncols)
        self._height_weights = _check_weights(heights, nrows)
        self._requested_width = total_width
        self._requested_height = total_height
        self._root_width = total_width
        self._root_height = total_height
        self.row_spacing = 10 if row_spacing is None else row_spacing
        self.column_spacing = 10 if column_spacing is None else column_spacing
        # boolean flags to know if they should be overridden
        self._row_spacing_explicit = row_spacing is not None
        self._column_spacing_explicit = column_spacing is not None

    def _render_cell(self, cell, width, height, row_spacing, column_spacing, payload):
        if cell is None:
            return (
                alt.Chart(alt.Data(values=[]))
                .properties(width=width, height=height)
                .mark_point()
            )
        if isinstance(cell, Grid):
            if cell._requested_width is not None or cell._requested_height is not None:
                warnings.warn(
                    "total_width/total_height on a nested Grid are ignored; "
                    "the parent cell determines its allocated dimensions",
                    UserWarning,
                    stacklevel=3,
                )
            return cell._render(
                width,
                height,
                row_spacing=row_spacing,
                column_spacing=column_spacing,
                _payload=payload,
            )

        return _fit_spec(cell, width, height, payload)

    def _render(
        self, width, height, *, row_spacing=None, column_spacing=None, _payload=None
    ):
        rs = (
            self.row_spacing
            if self._row_spacing_explicit or row_spacing is None
            else row_spacing
        )
        cs = (
            self.column_spacing
            if self._column_spacing_explicit or column_spacing is None
            else column_spacing
        )
        cell_widths = allocate(width, self._ncols, cs, self._width_weights)
        cell_heights = allocate(height, self._nrows, rs, self._height_weights)

        # _payload is the payload inherited from parent charts
        # It is None for the root chart only
        is_root = _payload is None
        payload = {"config": {}, "datasets": {}} if is_root else _payload
        flat = []
        for i, row in enumerate(self._cells):
            for j, cell in enumerate(row):
                flat.append(
                    self._render_cell(
                        cell, cell_widths[j], cell_heights[i], rs, cs, payload
                    )
                )
        result = alt.concat(*flat, columns=self._ncols).properties(
            align="each",
            bounds="flush",  # use flush bounds to ensure alignment
            spacing={"row": rs, "column": cs},
        )
        if is_root:
            result = result.configure(**payload["config"])
            if payload["datasets"]:
                result = result.properties(datasets=payload["datasets"])
        return result

    @property
    def geometry(self):
        """Return affine width and height coefficients for every leaf cell."""
        return self._geometry((1.0, 0.0), (1.0, 0.0))

    @property
    def total_width(self):
        """Reference width when this grid is rendered as the root."""
        return self._root_width

    @property
    def total_height(self):
        """Reference height when this grid is rendered as the root."""
        return self._root_height

    def _geometry(self, width, height, *, row_spacing=None, column_spacing=None):
        rs = (
            self.row_spacing
            if self._row_spacing_explicit or row_spacing is None
            else row_spacing
        )
        cs = (
            self.column_spacing
            if self._column_spacing_explicit or column_spacing is None
            else column_spacing
        )
        cell_widths = _allocate_affine(width, self._ncols, cs, self._width_weights)
        cell_heights = _allocate_affine(height, self._nrows, rs, self._height_weights)

        leaves = []
        for i, row in enumerate(self._cells):
            for j, cell in enumerate(row):
                if isinstance(cell, Grid):
                    leaves.extend(
                        cell._geometry(
                            cell_widths[j],
                            cell_heights[i],
                            row_spacing=rs,
                            column_spacing=cs,
                        )
                    )
                else:
                    leaves.append({"width": cell_widths[j], "height": cell_heights[i]})
        return leaves

    def to_chart(self):
        """Render the root grid. Root total_width and total_height are required."""
        if self._root_width is None or self._root_height is None:
            raise ValueError(
                "total_width and total_height are mandatory for the root grid"
            )
        width = self._root_width
        height = self._root_height
        return self._render(width, height)


def _fit_spec(cell, width, height, payload):
    spec = cell.to_dict()
    # Remove top-level-only keys from the child specification
    for key in ("$schema", "usermeta"):
        spec.pop(key, None)

    # Hoist the datasets to the root grid
    payload["datasets"].update(spec.pop("datasets", {}))

    # Merge the `config` keys of all children specifications
    chart_config = spec.pop("config", None)
    if chart_config:
        _merge_config(payload["config"], chart_config)

    # Enforce children chart dimensions
    spec["width"] = width
    spec["height"] = height
    return type(cell).from_dict(spec)


def _merge_config(target, incoming, path="config"):
    """Merge chart configs; reject incompatible settings instead of guessing."""
    for key, value in incoming.items():
        if key not in target:
            target[key] = value
        elif isinstance(target[key], dict) and isinstance(value, dict):
            _merge_config(target[key], value, f"{path}.{key}")
        elif target[key] != value:
            raise ValueError(
                f"Conflicting Altair configurations at {path}.{key}: "
                f"{target[key]!r} versus {value!r}. Configure the grid globally "
                "or make the chart configurations consistent."
            )


def _allocate_affine(
    dimension: tuple[float, float],
    n: int,
    spacing: float,
    weights: tuple[float, ...],
) -> tuple[tuple[float, float], ...]:
    available = (dimension[0], dimension[1] - (n - 1) * spacing)
    denom = math.fsum(weights)
    sizes = tuple((available[0] * x / denom, available[1] * x / denom) for x in weights)
    return sizes[:-1] + (
        (
            available[0] - math.fsum(size[0] for size in sizes[:-1]),
            available[1] - math.fsum(size[1] for size in sizes[:-1]),
        ),
    )


def allocate(
    total: float,
    n: int,
    spacing: float,
    weights: tuple[float, ...],
) -> tuple[float, ...]:
    """Allocate a total dimension among n cells, excluding inter-cell gaps."""
    if n < 1:
        raise ValueError("a grid must have at least one row and one column")
    available = total - (n - 1) * spacing
    if available <= 0:
        raise ValueError("spacing leaves no positive space for the cells")
    denom = math.fsum(weights)
    sizes = tuple(available * x / denom for x in weights)
    # Correct last element for summation errors.
    return sizes[:-1] + (available - math.fsum(sizes[:-1]),)


## Responsive Grid dimensions

_RESPONSIVE_TEMPLATE = """<!doctype html>
<meta charset="utf-8">
<style>
  body { margin: 0; overflow-x: auto; overflow-y: hidden; }
  #chart { width: max-content; }
</style>
<div id="chart"></div>
<script src="https://cdn.jsdelivr.net/npm/vega@6"></script>
<script src="https://cdn.jsdelivr.net/npm/vega-lite@6"></script>
<script>
const { spec, geometry, rootWidth, rootHeight } = __PAYLOAD__;
const parentWindow = window.parent;
const parentDocument = parentWindow.document;

function readTheme() {
  let dark;
  for (const element of [parentDocument.body, parentDocument.documentElement]) {
    const classes = element.classList;
    if (
      classes.contains("dark") ||
      classes.contains("dark-theme") ||
      element.dataset.theme === "dark" ||
      element.dataset.mode === "dark"
    ) {
      dark = true;
      break;
    }
    if (
      classes.contains("light") ||
      classes.contains("light-theme") ||
      element.dataset.theme === "light" ||
      element.dataset.mode === "light"
    ) {
      dark = false;
      break;
    }
  }
  if (dark === undefined) {
    dark = parentWindow.matchMedia("(prefers-color-scheme: dark)").matches;
  }

  const themeElement = window.frameElement ?? parentDocument.body;
  const style = parentWindow.getComputedStyle(themeElement);
  const color = (name, fallback) =>
    style.getPropertyValue(name).trim() || fallback;
  return {
    dark,
    background: color("--background", dark ? "#181c1a" : "#ffffff"),
    foreground: color("--foreground", dark ? "#eceeed" : "#0f172a"),
    axis: color("--muted-foreground", dark ? "#aab2af" : "#64748b"),
    grid: color("--border", dark ? "#3b403e" : "#e2e8f0"),
  };
}

function sameTheme(left, right) {
  return (
    left.dark === right.dark &&
    left.background === right.background &&
    left.foreground === right.foreground &&
    left.axis === right.axis &&
    left.grid === right.grid
  );
}

let activeTheme = readTheme();

function setPageBackground(color) {
  document.documentElement.style.backgroundColor = color;
  document.body.style.backgroundColor = color;
}
setPageBackground(activeTheme.background);

const vgSpec = vegaLite.compile(spec).spec;

function findSignal(node, name) {
  const signal = node.signals?.find((item) => item.name === name);
  if (signal) return signal;
  for (const mark of node.marks ?? []) {
    const found = findSignal(mark, name);
    if (found) return found;
  }
}

function setThemeEncoding(node, group, property, signal) {
  node.encode ??= {};
  const encoding = node.encode[group] ?? {};
  node.encode[group] = {
    ...encoding,
    update: {
      ...encoding.update,
      [property]: { signal },
    },
  };
}

function applyThemeEncodings(node) {
  for (const axis of node.axes ?? []) {
    setThemeEncoding(axis, "labels", "fill", "gridThemeForeground");
    setThemeEncoding(axis, "title", "fill", "gridThemeForeground");
    setThemeEncoding(axis, "domain", "stroke", "gridThemeAxis");
    setThemeEncoding(axis, "ticks", "stroke", "gridThemeAxis");
    setThemeEncoding(axis, "grid", "stroke", "gridThemeGrid");
  }
  for (const legend of node.legends ?? []) {
    setThemeEncoding(legend, "labels", "fill", "gridThemeForeground");
    setThemeEncoding(legend, "title", "fill", "gridThemeForeground");
  }
  if (node.title && typeof node.title === "object") {
    setThemeEncoding(node.title, "title", "fill", "gridThemeForeground");
    setThemeEncoding(node.title, "subtitle", "fill", "gridThemeForeground");
  }
  for (const mark of node.marks ?? []) applyThemeEncodings(mark);
}

const cells = [];
function collectCells(node, ancestors = []) {
  for (const mark of node.marks ?? []) {
    if (mark.type !== "group") continue;
    if ((mark.marks ?? []).some((child) => child.type === "group")) {
      collectCells(mark, [...ancestors, mark]);
    } else {
      cells.push({ mark, ancestors });
    }
  }
}
collectCells(vgSpec);
if (cells.length !== geometry.length) {
  throw new Error(
    `Grid has ${geometry.length} leaves but Vega has ${cells.length} cells`,
  );
}
applyThemeEncodings(vgSpec);

const assigned = new Map();
for (const [index, { mark: cell, ancestors }] of cells.entries()) {
  for (const dimension of ["width", "height"]) {
    let signalName = cell.encode?.update?.[dimension]?.signal;
    const [a, b] = geometry[index][dimension];
    const expression = dimension === "width"
      ? `max(1, rootWidth * ${a} + (${b}))`
      : `max(1, rootHeight * ${a} + (${b}))`;
    if (signalName === undefined) {
      const ancestor = ancestors.slice().reverse().find(
        (item) => item.encode?.update?.[dimension]?.signal,
      );
      if (ancestor) {
        signalName = ancestor.encode.update[dimension].signal;
      } else {
        cell.encode ??= {};
        cell.encode.update ??= {};
        cell.encode.update[dimension] = { signal: expression };
        continue;
      }
    }
    const signal = findSignal(vgSpec, signalName);
    if (!signal && signalName === dimension) {
      vgSpec[dimension] = { signal: expression };
      continue;
    }
    if (!signal) {
      throw new Error(`Missing Vega ${dimension} signal: ${signalName}`);
    }
    if (assigned.has(signalName) && assigned.get(signalName) !== expression) {
      throw new Error(
        `Vega reused ${dimension} signal ${signalName} for different Grid cells`,
      );
    }
    assigned.set(signalName, expression);
    signal.update = expression;
    delete signal.value;
  }
}
(vgSpec.signals ??= []).unshift(
  { name: "rootWidth", value: rootWidth },
  { name: "rootHeight", value: rootHeight },
  { name: "gridThemeForeground", value: activeTheme.foreground },
  { name: "gridThemeAxis", value: activeTheme.axis },
  { name: "gridThemeGrid", value: activeTheme.grid },
);

const el = document.getElementById("chart");
const view = new vega.View(vega.parse(vgSpec), {
  renderer: "canvas", container: el, hover: true,
}).background(activeTheme.background);

async function fit() {
  if (typeof countResizeCounter === "function") countResizeCounter("fitRuns");
  const theme = readTheme();
  if (!sameTheme(theme, activeTheme)) {
    activeTheme = theme;
    setPageBackground(theme.background);
    view.background(theme.background)
      .signal("gridThemeForeground", theme.foreground)
      .signal("gridThemeAxis", theme.axis)
      .signal("gridThemeGrid", theme.grid);
  }
  const availableWidth = document.documentElement.clientWidth - 2;
  const availableHeight = window.parent.visualViewport.height * 0.85;
  let scale = Math.min(
    1,
    availableWidth / rootWidth,
    availableHeight / rootHeight,
  );
  for (let i = 0; i < 3; i++) {
    await view.signal("rootWidth", rootWidth * scale)
      .signal("rootHeight", rootHeight * scale)
      .resize()
      .runAsync();
    const overflow = el.getBoundingClientRect().width - availableWidth;
    const heightOverflow = el.getBoundingClientRect().height - availableHeight;
    const correction = Math.max(
      overflow / rootWidth,
      heightOverflow / rootHeight,
    );
    if (correction <= 0 || scale <= 0) break;
    scale = Math.max(0, scale - correction);
  }
  const renderedWidth = el.getBoundingClientRect().width;
  const left = renderedWidth < availableWidth
    ? (availableWidth - renderedWidth) / 2
    : 0;
  el.style.marginLeft = `${left}px`;
  const frame = window.frameElement;
  if (frame) {
    frame.style.height = Math.ceil(el.getBoundingClientRect().height) + 16 + "px";
  }
}

let busy = false, again = false, lastWidth = -1, lastHeight = -1;
async function schedule() {
  if (busy) {
    again = true;
    return;
  }
  busy = true;
  try {
    do { again = false; await fit(); } while (again);
  } finally { busy = false; }
}

function viewportChanged() {
  const w = document.documentElement.clientWidth;
  const h = window.parent.visualViewport.height;
  if ((w > 0 && w !== lastWidth) || h !== lastHeight) {
    lastWidth = w;
    lastHeight = h;
    schedule();
  }
}

new ResizeObserver(viewportChanged).observe(document.documentElement);
parentWindow.addEventListener("resize", viewportChanged);
function themeChanged() {
  if (!sameTheme(readTheme(), activeTheme)) schedule();
}
const themeObserver = new MutationObserver(themeChanged);
for (const element of [parentDocument.body, parentDocument.documentElement]) {
  themeObserver.observe(element, {
    attributes: true,
    attributeFilter: ["class", "data-theme", "data-mode", "style"],
  });
}
const themeMedia = parentWindow.matchMedia("(prefers-color-scheme: dark)");
themeMedia.addEventListener("change", themeChanged);
window.addEventListener(
  "pagehide",
  () => {
    parentWindow.removeEventListener("resize", viewportChanged);
    themeObserver.disconnect();
    themeMedia.removeEventListener("change", themeChanged);
  },
  { once: true },
);
</script>
"""


def responsive(
    grid: Grid,
    *,
    height: int = 650,
) -> mo.Html:
    """Display a Grid whose leaf dimensions follow its root-size signals.

    The signals start at `grid.total_width` and `grid.total_height`.
    `height` is the iframe's initial height; it is adjusted to the rendered content.
    """
    with alt.data_transformers.enable("default", max_rows=None):
        spec = grid.to_chart().to_dict()
    payload = json.dumps(
        {
            "spec": spec,
            "geometry": grid.geometry,
            "rootWidth": grid.total_width,
            "rootHeight": grid.total_height,
        },
        separators=(",", ":"),
    ).replace("</", "<\\/")
    return mo.iframe(
        _RESPONSIVE_TEMPLATE.replace("__PAYLOAD__", payload), height=f"{height}px"
    )
