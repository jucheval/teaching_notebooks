import marimo

__generated_with = "0.26.1"
app = marimo.App(width="medium")

with app.setup:
    NOTEBOOK_TITLE = "Densités jointes, marginales (et conditionnelles)"
    NOTEBOOK_LEVEL = ("L3",)
    NOTEBOOK_THEMES = ("probabilités", "densité", "loi normale", "indépendance")

    from typing import cast

    import altair as alt
    import marimo as mo
    import numpy as np
    from notebooks_utils import end_note, going_further, responsive, Grid

    LAW_KEYS = {
        "Uniforme sur le carré": "square",
        "Uniforme sur le triangle": "triangle",
        "Uniforme sur le disque": "disk",
        "Gaussienne bivariée": "gaussian",
    }
    RHO = 0.5
    EPSILON = 0.02
    GRID_SIZE = 61
    DENSITY_GRID_SIZE = 81
    CURVE_GRID_SIZE = 81
    DISK_CENTER = 0.5
    DISK_RADIUS = 0.5


@app.cell(hide_code=True)
def _():
    mo.md(
        "# "
        + NOTEBOOK_TITLE
        + "\n\n"
        + r"""
    On compare quatre lois de couple de variables aléatoires $(X,Y)$. Pour chacune,
    on peut visualiser :

    - la densité jointe $f_{X,Y}$,
    - les densités marginales $f_X$ et $f_Y$,
    - les densités conditionnelles $f_{X\mid Y=y_0}$ et $f_{Y\mid X=x_0}$.

    /// details | Rappels sur les densités en dimension 2
        type: info

    $f_{X,Y}$ est une densité de $(X,Y)$ si pour tout $a\leq b$ et $c\leq d$, 
    $\mathbb P(a< X< b,\ c< Y< d)=\int_a^b\int_c^d f_{X,Y}(x,y)\,dy\,dx.$

    Les marginales se retrouvent via :
    $$
    f_X(x)=\int_{\mathbb R}f_{X,Y}(x,y)\,dy
    \quad \text{et} \quad
    f_Y(y)=\int_{\mathbb R}f_{X,Y}(x,y)\,dx.
    $$

    Les conditionnelles sont définis (pour $x_0$ tel que $f_X(x_0)>0$ 
    et $y_0$ tel que $f_Y(y_0)>0$ repectivement) par :

    $$
    f_{Y\mid X=x_0}(y)=\frac{f_{X,Y}(x_0,y)}{f_X(x_0)}
    \quad \text{et} \quad
    f_{X\mid Y=y_0}(x)=\frac{f_{X,Y}(x,y_0)}{f_Y(y_0)}.
    $$
    ///
    """
    )


@app.cell
def _():
    law = mo.ui.dropdown(
        options=list(LAW_KEYS),
        value="Uniforme sur le carré",
        label="**Loi étudiée :**",
    )
    return (law,)


@app.cell(hide_code=True)
def _(law, law_key):
    law  # noqa :B018
    if law_key == "square":
        _density = r"$f_{X,Y}(x,y)=\mathbf{1}_{[0,1]^2}(x,y)$"
    elif law_key == "triangle":
        _density = r"$f_{X,Y}(x,y)=2\mathbf{1}_{T}(x,y)$"
    elif law_key == "disk":
        _density = r"$f_{X,Y}(x,y)= \frac{4}{\pi}\mathbf{1}_{D}(x,y)$"
    else:
        _density = r"""$f_{X,Y}(x,y)=\frac{1}{2\pi\sqrt{1-\rho^2}}
        \exp\!\left(-\frac{x^2-2\rho xy+y^2}{2(1-\rho^2)}\right)$ avec covariance $\rho = 0.5$."""
    mo.md(_density)
    mo.hstack([law, mo.md(f"**Densité jointe :**  {_density}")], justify="start")


@app.cell(hide_code=True)
def _(law):
    mo.md(rf"""
    L'animation ci-dessous permet de modifier les points de conditionnement $x_0$ et $y_0$. 
    Avant de jouer avec l'animation, répondez aux questions suivantes 
    (en considérant la loi **{law.value}**) :
    """)


@app.cell
def _(law):
    law  # noqa :B018
    marginal_answer = mo.ui.radio(
        options=["Oui", "Non"],
        value=None,
        label="Lorsque l'on modifie $x_0$ et $y_0$, les lois marginales sont-elles modifiées ?",
        inline=True,
    )
    conditional_answer = mo.ui.radio(
        options=["Oui", "Non"],
        value=None,
        label="""Lorsque l'on modifie $x_0$ et $y_0$, 
        les lois conditionnelles sont-elles modifiées ?""",
        inline=True,
    )
    return conditional_answer, marginal_answer


@app.cell(hide_code=True)
def _(conditional_answer, law, marginal_answer):
    _law_key = LAW_KEYS[law.value]
    _conditional_changes = _law_key != "square"
    marginal_feedback = mo.md("⏳ Attente de réponse.")
    if marginal_answer.value is not None:
        if marginal_answer.value == "Non":
            marginal_feedback = mo.md(
                """✅ **Exact.** Les lois marginales dépendent uniquement de la loi jointe. 
                Elles ne dépendent en aucun cas du point de conditionnement."""
            )
        else:
            marginal_feedback = mo.md(
                """❌ **Non.** Modifier $x_0$ et $y_0$ ne change pas les lois 
                marginales. Cela change seulement le point où l'on observe les 
                conditionnelles."""
            )

    conditional_feedback = mo.md("⏳ Attente de réponse.")
    if conditional_answer.value is not None:
        if _conditional_changes:
            if conditional_answer.value == "Oui":
                conditional_feedback = mo.md(
                    """✅ **Exact.** Pour cette loi, $X$ et $Y$ ne sont pas indépendantes 
                    et donc les densités conditionnelles dépendent du point de conditionnement."""
                )
            else:
                conditional_feedback = mo.md(
                    """❌ **Non.** Pour cette loi, $X$ et $Y$ ne sont pas indépendantes 
                    et donc les densités conditionnelles dépendent du point de conditionnement."""
                )
        else:
            if conditional_answer.value == "Oui":
                conditional_feedback = mo.md(
                    """❌ **Non.** Pour cette loi, $X$ et $Y$ sont indépendantes 
                    donc les densités conditionnelles ne varient pas 
                    et sont égales aux densités marginales."""
                )
            else:
                conditional_feedback = mo.md(
                    """✅ **Exact.** Pour cette loi, $X$ et $Y$ sont indépendantes 
                    donc les densités conditionnelles ne varient pas 
                    et sont égales aux densités marginales."""
                )

    mo.vstack(
        [
            marginal_answer,
            marginal_feedback,
            conditional_answer,
            conditional_feedback,
        ],
        gap=1,
    )


@app.cell(hide_code=True)
def _():
    mo.md(r"""
    ## Animation
    """)


@app.cell(hide_code=True)
def _():
    mo.md(r"""
    Bouger le curseur sur la *heatmap* de la densité jointe permet de modifier
    les coordonnées $(x_0, y_0)$. Un clic permet de les figer.
    Un clic supplémentaire permet de les libérer.
    """)


@app.cell
def _(law):
    initial_x0, initial_y0 = initial_point(LAW_KEYS[law.value])
    return initial_x0, initial_y0


@app.cell(hide_code=True)
def _(initial_x0, initial_y0, law):
    law_key = LAW_KEYS[law.value]
    x_domain, y_domain = domain_for(law_key)
    plot_x_domain, plot_y_domain = x_domain, y_domain
    if law_key in {"square", "triangle", "disk"}:
        plot_x_domain = plot_y_domain = (-0.1, 1.1)
    x_grid = np.linspace(*x_domain, GRID_SIZE)
    y_grid = np.linspace(*y_domain, GRID_SIZE)
    xx, yy = np.meshgrid(x_grid, y_grid)
    selectable = selectable_mask(law_key, xx, yy)
    if law_key == "square":
        density_records = [
            {
                "x_lo": x_domain[0],
                "x_hi": x_domain[1],
                "y_lo": y_domain[0],
                "y_hi": y_domain[1],
                "density": 1.0,
            }
        ]
    elif law_key == "triangle":
        density_records = [
            {"x": 0.0, "y": 1.0, "y2": 0.0, "density": 2.0},
            {"x": 1.0, "y": 0.0, "y2": 0.0, "density": 2.0},
        ]
    elif law_key == "disk":
        edge_grid = np.linspace(*x_domain, 201)
        edge = np.sqrt(np.maximum(0.0, DISK_RADIUS**2 - (edge_grid - DISK_CENTER) ** 2))
        density_records = [
            {
                "x": float(x),
                "y": float(DISK_CENTER + y),
                "y2": float(DISK_CENTER - y),
                "density": 1 / (np.pi * DISK_RADIUS**2),
            }
            for x, y in zip(edge_grid, edge, strict=True)
        ]
    else:
        density_x_grid = np.linspace(*x_domain, DENSITY_GRID_SIZE)
        density_y_grid = np.linspace(*y_domain, DENSITY_GRID_SIZE)
        density_xx, density_yy = np.meshgrid(density_x_grid, density_y_grid)
        density = joint_pdf(law_key, density_xx, density_yy)
        density_dx = density_x_grid[1] - density_x_grid[0]
        density_dy = density_y_grid[1] - density_y_grid[0]
        density_records = [
            {
                "x": float(x),
                "y": float(y),
                "density": float(value),
                "x_lo": max(float(x - density_dx / 2), x_domain[0]),
                "x_hi": min(float(x + density_dx / 2), x_domain[1]),
                "y_lo": max(float(y - density_dy / 2), y_domain[0]),
                "y_hi": min(float(y + density_dy / 2), y_domain[1]),
            }
            for x, y, value in zip(
                density_xx.ravel(),
                density_yy.ravel(),
                density.ravel(),
                strict=True,
            )
        ]
    selection_records = [
        {"x": float(x), "y": float(y), "selectable": bool(can_select)}
        for x, y, can_select in zip(
            xx.ravel(), yy.ravel(), selectable.ravel(), strict=True
        )
    ]
    hover_name = f"hover_{law_key}"
    pin_name = f"pin_{law_key}"
    pin_store = f"{pin_name}_store"
    selection_x0 = float(x_grid[np.argmin(np.abs(x_grid - initial_x0))])
    selection_y0 = float(y_grid[np.argmin(np.abs(y_grid - initial_y0))])

    hover = alt.selection_point(
        name=hover_name,
        fields=["x", "y"],
        value=[{"x": selection_x0, "y": selection_y0}],
        on=f'pointermove[!length(data("{pin_store}"))]',
        clear=False,
        nearest=True,
        empty=False,
    )
    pinned = alt.selection_point(
        name=pin_name,
        fields=["x", "y"],
        on=f'click[!length(data("{pin_store}"))]',
        clear=f'click[length(data("{pin_store}"))]',
        toggle=False,
        empty=False,
    )
    hover_x = alt.selection_point(
        name=f"hover_x_{law_key}",
        fields=["x"],
        value=[{"x": selection_x0}],
        on=f'pointermove[!length(data("{pin_store}"))]',
        clear=False,
        nearest=True,
        empty=False,
    )
    hover_y = alt.selection_point(
        name=f"hover_y_{law_key}",
        fields=["y"],
        value=[{"y": selection_y0}],
        on=f'pointermove[!length(data("{pin_store}"))]',
        clear=False,
        nearest=True,
        empty=False,
    )
    pinned_x = alt.selection_point(
        name=f"pin_x_{law_key}",
        fields=["x"],
        on=f'click[!length(data("{pin_store}"))]',
        clear=f'click[length(data("{pin_store}"))]',
        toggle=False,
        nearest=True,
        empty=False,
    )
    pinned_y = alt.selection_point(
        name=f"pin_y_{law_key}",
        fields=["y"],
        on=f'click[!length(data("{pin_store}"))]',
        clear=f'click[length(data("{pin_store}"))]',
        toggle=False,
        nearest=True,
        empty=False,
    )
    hover_only = hover & ~pinned
    joint_data = alt.InlineData(values=selection_records)
    density_data = alt.InlineData(values=density_records)
    density_color_min, density_color_max = (
        (0.0, 0.2) if law_key == "gaussian" else (0.0, 2.0)
    )
    colorbar_positions = np.linspace(0.0, 1.0, 257)
    colorbar_densities = np.linspace(density_color_min, density_color_max, 256)
    colorbar_records = [
        {
            "x_lo": 0.0,
            "x_hi": 1.0,
            "position_lo": float(position_lo),
            "position_hi": float(position_hi),
            "density": float(density),
        }
        for position_lo, position_hi, density in zip(
            colorbar_positions[:-1],
            colorbar_positions[1:],
            colorbar_densities,
            strict=True,
        )
    ]
    density_ticks = [0.0, 0.25, 0.5, 0.75, 1.0]
    density_label_expr = (
        f"format({density_color_min} + datum.value * "
        f"{density_color_max - density_color_min}, '.2f')"
    )
    x_scale = alt.Scale(domain=list(plot_x_domain))
    y_scale = alt.Scale(domain=list(plot_y_domain))
    density_color = alt.Color(
        "density:Q",
        title="",
        scale=alt.Scale(
            scheme="blues",
            domain=[density_color_min, density_color_max],
        ),
        legend=None,
    )

    def _marked_chart(chart, mark, **kwargs) -> alt.Chart:
        return cast(alt.Chart, getattr(chart, f"mark_{mark}")(**kwargs))

    density_colorbar = (
        _marked_chart(alt.Chart(alt.InlineData(values=colorbar_records)), "rect")
        .encode(
            x=alt.X("x_lo:Q", axis=None, scale=alt.Scale(domain=[0.0, 1.0])),
            x2="x_hi:Q",
            y=alt.Y(
                "position_lo:Q",
                title="",
                scale=alt.Scale(domain=[0.0, 1.0]),
                axis=alt.Axis(
                    orient="right",
                    values=density_ticks,
                    labelExpr=density_label_expr,
                    grid=False,
                ),
            ),
            y2="position_hi:Q",
            color=alt.Color(
                "density:Q",
                scale=alt.Scale(
                    scheme="blues",
                    domain=[density_color_min, density_color_max],
                ),
                legend=None,
            ),
        )
        .properties(width=14, height=330)
    )

    if law_key == "square":
        density_layer = _marked_chart(alt.Chart(density_data), "rect").encode(
            x=alt.X("x_lo:Q", title="x", scale=x_scale),
            x2="x_hi:Q",
            y=alt.Y("y_lo:Q", title="y", scale=y_scale),
            y2="y_hi:Q",
            color=density_color,
            tooltip=[alt.Tooltip("density:Q", title="Densité", format=".3f")],
        )
    elif law_key in {"triangle", "disk"}:
        density_layer = _marked_chart(
            alt.Chart(density_data), "area", interpolate="linear"
        ).encode(
            x=alt.X("x:Q", title="x", scale=x_scale),
            y=alt.Y("y:Q", title="y", scale=y_scale),
            y2=alt.Y2("y2:Q"),
            color=density_color,
            tooltip=[alt.Tooltip("density:Q", title="Densité", format=".3f")],
        )
    else:
        density_layer = _marked_chart(
            alt.Chart(density_data),
            "rect",
            strokeWidth=0.5,
        ).encode(
            x=alt.X("x_lo:Q", title="x", scale=x_scale, axis=alt.Axis(grid=False)),
            x2="x_hi:Q",
            y=alt.Y("y_lo:Q", title="y", scale=y_scale, axis=alt.Axis(grid=False)),
            y2="y_hi:Q",
            color=density_color,
            stroke=alt.Stroke(
                "density:Q",
                scale=alt.Scale(
                    scheme="blues",
                    domain=[density_color_min, density_color_max],
                ),
                legend=None,
            ),
            tooltip=[
                alt.Tooltip("x:Q", title="x", format=".2f"),
                alt.Tooltip("y:Q", title="y", format=".2f"),
                alt.Tooltip("density:Q", title="Densité", format=".3f"),
            ],
        )
    selection_layer = (
        _marked_chart(alt.Chart(), "point", opacity=0.001, size=130)
        .encode(
            x=alt.X("x:Q", scale=x_scale),
            y=alt.Y("y:Q", scale=y_scale),
        )
        .transform_filter(alt.datum.selectable == True)
        .add_params(hover, pinned, hover_x, hover_y, pinned_x, pinned_y)
    )
    hover_vertical = (
        _marked_chart(
            alt.Chart(), "rule", color="#d1495b", opacity=0.8, strokeWidth=1.5
        )
        .encode(x=alt.X("x:Q", scale=x_scale))
        .transform_filter(hover_only)
    )
    hover_horizontal = (
        _marked_chart(
            alt.Chart(), "rule", color="#d1495b", opacity=0.8, strokeWidth=1.5
        )
        .encode(y=alt.Y("y:Q", scale=y_scale))
        .transform_filter(hover_only)
    )
    hover_marker = (
        _marked_chart(
            alt.Chart(),
            "point",
            shape="circle",
            size=115,
            color="#d1495b",
            stroke="white",
            strokeWidth=2,
        )
        .encode(
            x=alt.X("x:Q", scale=x_scale),
            y=alt.Y("y:Q", scale=y_scale),
        )
        .transform_filter(hover_only)
    )
    pinned_vertical = (
        _marked_chart(alt.Chart(), "rule", color="#d1495b", strokeWidth=2.5)
        .encode(x=alt.X("x:Q", scale=x_scale))
        .transform_filter(pinned)
    )
    pinned_horizontal = (
        _marked_chart(alt.Chart(), "rule", color="#d1495b", strokeWidth=2.5)
        .encode(y=alt.Y("y:Q", scale=y_scale))
        .transform_filter(pinned)
    )
    pinned_marker = (
        _marked_chart(
            alt.Chart(),
            "point",
            shape="circle",
            size=145,
            color="#d1495b",
            stroke="white",
            strokeWidth=2,
        )
        .encode(
            x=alt.X("x:Q", scale=x_scale),
            y=alt.Y("y:Q", scale=y_scale),
        )
        .transform_filter(pinned)
    )
    joint_chart = alt.layer(
        density_layer,
        selection_layer,
        hover_vertical,
        hover_horizontal,
        hover_marker,
        pinned_vertical,
        pinned_horizontal,
        pinned_marker,
        data=joint_data,
    ).properties(
        width=330,
        height=330,
        title="Densité jointe",
    )
    curve_x_grid = np.linspace(*plot_x_domain, CURVE_GRID_SIZE)
    curve_y_grid = np.linspace(*plot_y_domain, CURVE_GRID_SIZE)
    x_marginal = marginal_pdf(law_key, curve_x_grid)
    y_marginal = marginal_pdf(law_key, curve_y_grid)
    selectable_y = y_grid[np.any(selectable, axis=1)]
    selectable_x = x_grid[np.any(selectable, axis=0)]

    def curve_records(grid, density_values, jumps, fixed_field=None, fixed_value=None):
        jump_values = [value for value, _, _ in jumps]
        points = [
            (float(value), float(density_value), 1)
            for value, density_value in zip(grid, density_values, strict=True)
            if not any(
                np.isclose(value, jump_value, rtol=0.0, atol=1e-12)
                for jump_value in jump_values
            )
        ]
        for value, left_density, right_density in jumps:
            points.extend(
                [
                    (float(value), float(left_density), 0),
                    (float(value), float(right_density), 2),
                ]
            )
        points.sort(key=lambda point: (point[0], point[2]))
        records = []
        for order, (value, density_value, _) in enumerate(points):
            record = {"value": value, "density": density_value, "order": order}
            if fixed_field is not None and fixed_value is not None:
                record[fixed_field] = float(fixed_value)
            records.append(record)
        return records

    marginal_jumps = {
        "square": [(0.0, 0.0, 1.0), (1.0, 1.0, 0.0)],
        "triangle": [(0.0, 0.0, 2.0)],
    }.get(law_key, [])
    x_marginal_records = curve_records(curve_x_grid, x_marginal, marginal_jumps)
    y_marginal_records = curve_records(curve_y_grid, y_marginal, marginal_jumps)

    def conditional_jumps(law_key, fixed_value):
        if law_key == "square":
            return [(0.0, 0.0, 1.0), (1.0, 1.0, 0.0)]
        if law_key == "triangle":
            width = max(1 - fixed_value, 0.0)
            if width > 0:
                height = 1 / width
                return [(0.0, 0.0, height), (width, height, 0.0)]
        elif law_key == "disk":
            half_width = np.sqrt(
                max(0.0, DISK_RADIUS**2 - (fixed_value - DISK_CENTER) ** 2)
            )
            if half_width > 0:
                height = 1 / (2 * half_width)
                return [
                    (DISK_CENTER - half_width, 0.0, height),
                    (DISK_CENTER + half_width, height, 0.0),
                ]
        return []

    x_conditional_records = []
    for fixed_y in selectable_y:
        fixed_y = float(fixed_y)
        x_conditional_records.extend(
            curve_records(
                curve_x_grid,
                conditional_pdf(law_key, curve_x_grid, fixed_y),
                conditional_jumps(law_key, fixed_y),
                "y",
                fixed_y,
            )
        )
    y_conditional_records = []
    for fixed_x in selectable_x:
        fixed_x = float(fixed_x)
        y_conditional_records.extend(
            curve_records(
                curve_y_grid,
                conditional_pdf(law_key, curve_y_grid, fixed_x),
                conditional_jumps(law_key, fixed_x),
                "x",
                fixed_x,
            )
        )
    blue = "#1f77b4"
    red = "#d62728"
    curve_density_domain = {
        "square": [0.0, 1.2],
        "triangle": [0.0, 4.0],
        "disk": [0.0, 2.0],
    }.get(law_key)
    curve_density_scale = (
        alt.Scale(domain=curve_density_domain)
        if curve_density_domain is not None
        else alt.Scale()
    )

    top_marginal = _marked_chart(
        alt.Chart(alt.InlineData(values=x_marginal_records)),
        "line",
        color=red,
        strokeWidth=2.5,
    ).encode(
        order=alt.Order("order:Q"),
        x=alt.X("value:Q", title="x", scale=alt.Scale(domain=list(plot_x_domain))),
        y=alt.Y("density:Q", title="Densité", scale=curve_density_scale),
    )
    top_hover_conditional = (
        _marked_chart(
            alt.Chart(alt.InlineData(values=x_conditional_records)),
            "line",
            color=blue,
            strokeDash=[6, 4],
            strokeWidth=2.5,
        )
        .encode(
            order=alt.Order("order:Q"),
            x=alt.X("value:Q", title="x", scale=alt.Scale(domain=list(plot_x_domain))),
            y=alt.Y("density:Q", title="Densité", scale=curve_density_scale),
        )
        .transform_filter(hover_y & ~pinned_y)
    )
    top_pinned_conditional = (
        _marked_chart(
            alt.Chart(alt.InlineData(values=x_conditional_records)),
            "line",
            color=blue,
            strokeDash=[6, 4],
            strokeWidth=2.5,
        )
        .encode(
            order=alt.Order("order:Q"),
            x=alt.X("value:Q", title="x", scale=alt.Scale(domain=list(plot_x_domain))),
            y=alt.Y("density:Q", title="Densité", scale=curve_density_scale),
        )
        .transform_filter(pinned_y)
    )
    top_panel = alt.layer(
        top_marginal,
        top_hover_conditional,
        top_pinned_conditional,
    ).properties(
        width=330,
        height=155,
        title="Marginale et conditionnelle de X",
    )
    legend_chart = alt.layer(
        _marked_chart(
            alt.Chart(alt.InlineData(values=[{"x": 0.06, "x2": 0.34, "y": 0.68}])),
            "rule",
            color=red,
            strokeWidth=2.5,
        ).encode(
            x=alt.X("x:Q", axis=None, scale=alt.Scale(domain=[0.0, 1.0])),
            x2="x2:Q",
            y=alt.Y("y:Q", axis=None, scale=alt.Scale(domain=[0.0, 1.0])),
        ),
        _marked_chart(
            alt.Chart(alt.InlineData(values=[{"x": 0.06, "x2": 0.34, "y": 0.36}])),
            "rule",
            color=blue,
            strokeDash=[6, 4],
            strokeWidth=2.5,
        ).encode(
            x=alt.X("x:Q", axis=None, scale=alt.Scale(domain=[0.0, 1.0])),
            x2="x2:Q",
            y=alt.Y("y:Q", axis=None, scale=alt.Scale(domain=[0.0, 1.0])),
        ),
        _marked_chart(
            alt.Chart(
                alt.InlineData(
                    values=[
                        {"x": 0.42, "y": 0.68, "label": "Marginale"},
                        {"x": 0.42, "y": 0.36, "label": "Conditionnelle"},
                    ]
                )
            ),
            "text",
            align="left",
            baseline="middle",
            fontSize=11,
        ).encode(
            x=alt.X("x:Q", axis=None, scale=alt.Scale(domain=[0.0, 1.0])),
            y=alt.Y("y:Q", axis=None, scale=alt.Scale(domain=[0.0, 1.0])),
            text="label:N",
        ),
    ).properties(width=140, height=70, title="Légende")
    top_panel_row = alt.hconcat(
        _marked_chart(
            alt.Chart(alt.InlineData(values=[])), "point", opacity=0
        ).properties(
            width=25,
            height=155,
        ),
        top_panel,
        legend_chart,
        spacing=35,
    )
    right_marginal = _marked_chart(
        alt.Chart(alt.InlineData(values=y_marginal_records)),
        "line",
        color=red,
        strokeWidth=2.5,
    ).encode(
        x=alt.X("density:Q", title="Densité", scale=curve_density_scale),
        y=alt.Y("value:Q", title="y", scale=alt.Scale(domain=list(plot_y_domain))),
        order=alt.Order("order:Q"),
    )
    right_hover_conditional = (
        _marked_chart(
            alt.Chart(alt.InlineData(values=y_conditional_records)),
            "line",
            color=blue,
            strokeDash=[6, 4],
            strokeWidth=2.5,
        )
        .encode(
            x=alt.X("density:Q", title="Densité", scale=curve_density_scale),
            y=alt.Y("value:Q", title="y", scale=alt.Scale(domain=list(plot_y_domain))),
            order=alt.Order("order:Q"),
        )
        .transform_filter(hover_x & ~pinned_x)
    )
    right_pinned_conditional = (
        _marked_chart(
            alt.Chart(alt.InlineData(values=y_conditional_records)),
            "line",
            color=blue,
            strokeDash=[6, 4],
            strokeWidth=2.5,
        )
        .encode(
            x=alt.X("density:Q", title="Densité", scale=curve_density_scale),
            y=alt.Y("value:Q", title="y", scale=alt.Scale(domain=list(plot_y_domain))),
            order=alt.Order("order:Q"),
        )
        .transform_filter(pinned_x)
    )
    right_panel = alt.layer(
        right_marginal,
        right_hover_conditional,
        right_pinned_conditional,
    ).properties(
        width=155,
        height=330,
        title="Marginale et conditionnelle de Y",
    )
    plot_panels = cast(
        alt.VConcatChart,
        alt.vconcat(
            top_panel_row,
            alt.hconcat(density_colorbar, joint_chart, right_panel, spacing=12),
            spacing=8,
        )
        .resolve_scale(x="independent", y="independent")
        .configure_axis(grid=False),
    )
    figure_chart = plot_panels
    grid = Grid(
        [[None, top_panel, legend_chart], [density_colorbar, joint_chart, right_panel]],
        widths=[0.05, 1, 0.2],
        heights=[0.2, 1],
        total_width=760,
        total_height=600,
        row_spacing=80,
        column_spacing=80,
    )
    return grid, law_key


@app.cell
def _(grid):
    responsive(grid)


@app.cell
def _():
    _next_notebooks = {
        "Transformation de couples de variables aléatoires": "transformations_va.py"
    }
    going_further(_next_notebooks)


@app.cell
def _():
    end_note(
        "Julien Chevallier",
        "julien.chevallier@unicaen.fr",
        "https://jucheval.github.io",
        True,
    )


@app.function
def domain_for(law_key):
    if law_key in {"square", "triangle", "disk"}:
        return (0.0, 1.0), (0.0, 1.0)
    return (-3.0, 3.0), (-3.0, 3.0)


@app.function
def initial_point(law_key):
    return {
        "square": (0.5, 0.5),
        "triangle": (0.3, 0.3),
        "disk": (DISK_CENTER, DISK_CENTER),
        "gaussian": (0.0, 0.0),
    }[law_key]


@app.function
def support_text(law_key):
    return {
        "square": r"$[0,1]^2$",
        "triangle": r"$T=\{(x,y):x\geq0,\ y\geq0,\ x+y\leq1\}$",
        "disk": r"$D=\{(x,y):(x-\frac12)^2+(y-\frac12)^2\leq\frac14\}$",
        "gaussian": r"$\mathbb{R}^2$ (fenêtre affichée : $[-3,3]^2$)",
    }[law_key]


@app.function
def selectable_mask(law_key, xx, yy):
    if law_key == "square":
        return (
            (xx >= EPSILON)
            & (xx <= 1 - EPSILON)
            & (yy >= EPSILON)
            & (yy <= 1 - EPSILON)
        )
    if law_key == "triangle":
        return (xx >= EPSILON) & (yy >= EPSILON) & (xx + yy <= 1 - EPSILON)
    if law_key == "disk":
        return (xx - DISK_CENTER) ** 2 + (yy - DISK_CENTER) ** 2 <= (
            DISK_RADIUS - EPSILON
        ) ** 2
    return np.ones_like(xx, dtype=bool)


@app.function
def joint_pdf(law_key, xx, yy):
    if law_key == "square":
        inside = (xx >= 0) & (xx <= 1) & (yy >= 0) & (yy <= 1)
        return inside.astype(float)
    if law_key == "triangle":
        inside = (xx >= 0) & (yy >= 0) & (xx + yy <= 1)
        return 2.0 * inside
    if law_key == "disk":
        inside = (xx - DISK_CENTER) ** 2 + (yy - DISK_CENTER) ** 2 <= DISK_RADIUS**2
        return inside / (np.pi * DISK_RADIUS**2)

    quadratic = xx**2 - 2 * RHO * xx * yy + yy**2
    variance_factor = 1 - RHO**2
    return np.exp(-quadratic / (2 * variance_factor)) / (
        2 * np.pi * np.sqrt(variance_factor)
    )


@app.function
def marginal_pdf(law_key, grid):
    if law_key == "square":
        return ((grid >= 0) & (grid <= 1)).astype(float)
    if law_key == "triangle":
        return np.where((grid >= 0) & (grid <= 1), 2 * (1 - grid), 0.0)
    if law_key == "disk":
        return (
            2
            / (np.pi * DISK_RADIUS**2)
            * np.sqrt(np.maximum(0.0, DISK_RADIUS**2 - (grid - DISK_CENTER) ** 2))
        )
    return np.exp(-(grid**2) / 2) / np.sqrt(2 * np.pi)


@app.function
def conditional_pdf(law_key, grid, fixed_value):
    if law_key == "square":
        return ((grid >= 0) & (grid <= 1)).astype(float)
    if law_key == "triangle":
        width = max(1 - fixed_value, 0.0)
        return np.where((grid >= 0) & (grid <= width), 1 / width, 0.0)
    if law_key == "disk":
        half_width = np.sqrt(
            max(0.0, DISK_RADIUS**2 - (fixed_value - DISK_CENTER) ** 2)
        )
        conditional_height = 1 / (2 * half_width) if half_width > 0 else 0.0
        return np.where(
            np.abs(grid - DISK_CENTER) <= half_width,
            conditional_height,
            0.0,
        )

    variance = 1 - RHO**2
    mean = RHO * fixed_value
    return np.exp(-((grid - mean) ** 2) / (2 * variance)) / np.sqrt(
        2 * np.pi * variance
    )


if __name__ == "__main__":
    app.run()
