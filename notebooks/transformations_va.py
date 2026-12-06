import marimo

__generated_with = "0.26.1"
app = marimo.App(width="medium")

with app.setup:
    NOTEBOOK_TITLE = "Transformations de couples de variables aléatoires"
    NOTEBOOK_LEVEL = ("L3",)
    NOTEBOOK_THEMES = ("probabilités", "densité")

    import itertools

    import altair as alt
    import marimo as mo
    import numpy as np
    from notebooks_utils import end_note

    SAMPLE_SIZES = [100, 250, 500, 1000, 2000]
    GRID_SIZE = 61
    SINGULAR_TOLERANCE = 1e-10
    GRAY = "#7f7f7f"
    ORANGE = "#ff7f0e"
    DARK_GRAY = "#444444"


@app.cell(hide_code=True)
def _():
    mo.md(r"""
    # Transformations de couples de variables aléatoires

    Soit $(X,Y)$ un couple de variables aléatoires et $\Phi : \mathbb{R}^2 \to \mathbb{R}^2$ la transformation étudiée.

    /// details | Rappels sur le changement de variables
        type: info

    Si $\Phi$ est un $\mathcal C^1$-difféomorphisme sur le support considéré,
    $$
    f_{U,V}(u,v)
    =
    f_{X,Y}(\Phi^{-1}(u,v))
    \left|\det J_{\Phi^{-1}}(u,v)\right|.
    $$

    Si la transformation envisagée n'est pas injective,
    il faut bien découper l'espace en portions où la transformation est injective.

    Comme le jacobien de $\Phi^{-1}$ est lié à l'inverse du jacobien de $\Phi$, on a l'interprétation suivante : un jacobien supérieur à 1 dilate localement les aires, il faut donc diviser la densité par ce facteur.
    ///
    """)


@app.function
def uniform_sample(n, seed, low=(0.0, 0.0), high=(1.0, 1.0)):
    rng = np.random.default_rng(seed)
    return rng.uniform(low=np.asarray(low), high=np.asarray(high), size=(n, 2))


@app.function
def affine_support(matrix):
    corners = np.asarray([[0.0, 0.0], [1.0, 0.0], [1.0, 1.0], [0.0, 1.0]])
    return corners @ matrix.T


@app.function
def affine_density(u, v, matrix):
    determinant = np.linalg.det(matrix)
    if abs(determinant) <= SINGULAR_TOLERANCE:
        return np.full(np.broadcast_shapes(np.shape(u), np.shape(v)), np.nan)
    inverse = np.linalg.inv(matrix)
    source_x = inverse[0, 0] * u + inverse[0, 1] * v
    source_y = inverse[1, 0] * u + inverse[1, 1] * v
    inside = (
        (source_x >= -SINGULAR_TOLERANCE)
        & (source_x <= 1 + SINGULAR_TOLERANCE)
        & (source_y >= -SINGULAR_TOLERANCE)
        & (source_y <= 1 + SINGULAR_TOLERANCE)
    )
    return np.where(inside, 1 / abs(determinant), 0.0)


@app.function
def polar_radius_limit(theta):
    return 1 / np.maximum(np.abs(np.cos(theta)), np.abs(np.sin(theta)))


@app.function
def polar_density(radius, theta):
    inside = (radius >= 0) & (radius <= polar_radius_limit(theta))
    return np.where(inside, radius / 4, 0.0)


@app.function
def transform_to_disk(points):
    radius = np.sqrt(points[:, 0])
    angle = 2 * np.pi * points[:, 1]
    return np.column_stack((radius * np.cos(angle), radius * np.sin(angle)))


@app.function
def point_records(points, prefix):
    return [
        {"id": index, f"{prefix}_x": float(x), f"{prefix}_y": float(y)}
        for index, (x, y) in enumerate(points)
    ]


@app.function
def density_records(x_domain, y_domain, density, grid_size=GRID_SIZE):
    x_edges = np.linspace(*x_domain, grid_size + 1)
    y_edges = np.linspace(*y_domain, grid_size + 1)
    x_centers = (x_edges[:-1] + x_edges[1:]) / 2
    y_centers = (y_edges[:-1] + y_edges[1:]) / 2
    xx, yy = np.meshgrid(x_centers, y_centers)
    values = density(xx, yy)
    records = []
    for row in range(grid_size):
        for column in range(grid_size):
            records.append(
                {
                    "x": float(x_centers[column]),
                    "y": float(y_centers[row]),
                    "x_lo": float(x_edges[column]),
                    "x_hi": float(x_edges[column + 1]),
                    "y_lo": float(y_edges[row]),
                    "y_hi": float(y_edges[row + 1]),
                    "density": float(values[row, column]),
                }
            )
    return records


@app.function
def polygon_density_records(vertices, density):
    vertices = np.asarray(vertices, dtype=float)
    x_values = []
    for x in np.sort(vertices[:, 0]):
        if not x_values or not np.isclose(x, x_values[-1], atol=1e-12, rtol=0):
            x_values.append(float(x))
    records = []
    for x in x_values:
        intersections = []
        for start, end in zip(vertices, np.roll(vertices, -1, axis=0), strict=True):
            if np.isclose(start[0], end[0], atol=1e-12, rtol=0):
                if np.isclose(x, start[0], atol=1e-12, rtol=0):
                    intersections.extend((float(start[1]), float(end[1])))
            elif min(start[0], end[0]) <= x <= max(start[0], end[0]):
                ratio = (x - start[0]) / (end[0] - start[0])
                intersections.append(float(start[1] + ratio * (end[1] - start[1])))
        records.append(
            {
                "x": x,
                "y": max(intersections),
                "y2": min(intersections),
                "density": float(density),
            }
        )
    return records


@app.function
def polar_density_polygon_records(theta_edges, radius_edges):
    theta_limits = polar_radius_limit(theta_edges)
    records = []
    cell_id = 0
    for theta_0, theta_1, limit_0, limit_1 in zip(
        theta_edges[:-1],
        theta_edges[1:],
        theta_limits[:-1],
        theta_limits[1:],
        strict=True,
    ):

        def support_difference(
            point, theta_0=theta_0, theta_1=theta_1, limit_0=limit_0, limit_1=limit_1
        ):
            theta_fraction = (point[0] - theta_0) / (theta_1 - theta_0)
            radius_limit = limit_0 + theta_fraction * (limit_1 - limit_0)
            return point[1] - radius_limit

        for radius_0, radius_1 in itertools.pairwise(radius_edges):
            cell_id += 1
            vertices = np.array(
                [
                    [theta_0, radius_0],
                    [theta_1, radius_0],
                    [theta_1, radius_1],
                    [theta_0, radius_1],
                ]
            )
            clipped = []
            for start, end in zip(vertices, np.roll(vertices, -1, axis=0), strict=True):
                start_difference = support_difference(start)
                end_difference = support_difference(end)
                start_inside = start_difference <= 1e-12
                end_inside = end_difference <= 1e-12
                if start_inside:
                    clipped.append(start)
                if start_inside != end_inside:
                    fraction = start_difference / (start_difference - end_difference)
                    clipped.append(start + fraction * (end - start))
            if len(clipped) < 3:
                continue
            clipped = np.asarray(clipped)
            x, y = clipped.T
            area = 0.5 * abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))
            if area <= 1e-14:
                continue
            density = float((radius_0 + radius_1) / 8)
            for record in polygon_density_records(clipped, density):
                record["cell"] = cell_id
                records.append(record)
    return records


@app.function
def contour_records(vertices):
    closed = np.vstack((vertices, vertices[0]))
    return [
        {"x": float(x), "y": float(y), "order": order}
        for order, (x, y) in enumerate(closed)
    ]


@app.function
def panel_background(
    density,
    contour,
    title,
    x_domain,
    y_domain,
    density_domain,
    x_title,
    y_title,
    x_label=None,
    y_label=None,
):
    x_axis = (
        alt.Axis(title=x_title, labelExpr=x_label)
        if x_label
        else alt.Axis(title=x_title)
    )
    y_axis = (
        alt.Axis(title=y_title, labelExpr=y_label)
        if y_label
        else alt.Axis(title=y_title)
    )
    x_scale = alt.Scale(domain=list(x_domain))
    y_scale = alt.Scale(domain=list(y_domain))
    layers = []
    if density:
        density_chart = alt.Chart(alt.InlineData(values=density))
        density_color_scale = alt.Scale(
            scheme="blues", domain=density_domain, clamp=True
        )
        density_color = alt.Color(
            "density:Q",
            title="Densité",
            scale=density_color_scale,
        )
        if "y2" in density[0]:
            area_chart = density_chart.mark_area(interpolate="linear").encode(
                x=alt.X("x:Q", scale=x_scale, axis=x_axis),
                y=alt.Y("y:Q", scale=y_scale, axis=y_axis),
                y2=alt.Y2("y2:Q"),
                color=density_color,
            )
            if "cell" in density[0]:
                area_chart = area_chart.mark_area(
                    interpolate="linear", strokeWidth=0.5
                ).encode(
                    detail=alt.Detail("cell:N"),
                    stroke=alt.Stroke(
                        "density:Q", scale=density_color_scale, legend=None
                    ),
                )
            layers.append(area_chart)
        else:
            layers.append(
                density_chart.mark_rect().encode(
                    x=alt.X("x_lo:Q", scale=x_scale, axis=x_axis),
                    x2="x_hi:Q",
                    y=alt.Y("y_lo:Q", scale=y_scale, axis=y_axis),
                    y2="y_hi:Q",
                    color=density_color,
                )
            )
    else:
        layers.append(
            alt.Chart(alt.InlineData(values=[]))
            .mark_point(opacity=0)
            .encode(
                x=alt.X("x:Q", scale=x_scale, axis=x_axis),
                y=alt.Y("y:Q", scale=y_scale, axis=y_axis),
            )
        )
    if contour:
        layers.append(
            alt.Chart(alt.InlineData(values=contour))
            .mark_line(color=DARK_GRAY, strokeWidth=2)
            .encode(
                order="order:Q",
                x=alt.X("x:Q", scale=x_scale, title=x_title),
                y=alt.Y("y:Q", scale=y_scale, title=y_title),
            )
        )
    return (
        alt.layer(*layers)
        .properties(width=350, height=350, title=title)
        .resolve_scale(color="independent")
    )


@app.function
def linked_transform_chart(
    records,
    brush_name,
    density_domain,
    left_density,
    left_contour,
    left_title,
    left_x_domain,
    left_y_domain,
    left_x_title,
    left_y_title,
    right_density,
    right_contour,
    right_title,
    right_x_domain,
    right_y_domain,
    right_x_title,
    right_y_title,
    right_point_size=28,
):
    brush = alt.selection_interval(name=brush_name, encodings=["x", "y"], clear="click")
    point_data = alt.InlineData(name=f"{brush_name}_points", values=records)
    left_background = panel_background(
        left_density,
        left_contour,
        left_title,
        left_x_domain,
        left_y_domain,
        density_domain,
        left_x_title,
        left_y_title,
    )
    left_points = (
        alt.Chart(point_data)
        .mark_point(size=28 * np.sqrt(250) / np.sqrt(len(records)), filled=True)
        .encode(
            x=alt.X("source_x:Q", scale=alt.Scale(domain=list(left_x_domain))),
            y=alt.Y("source_y:Q", scale=alt.Scale(domain=list(left_y_domain))),
            color=alt.condition(brush, alt.ColorValue(ORANGE), alt.ColorValue(GRAY)),
            opacity=alt.condition(brush, alt.value(0.9), alt.value(0.35)),
            tooltip=[
                alt.Tooltip("id:Q", title="Identifiant"),
                alt.Tooltip("source_x:Q", title=left_x_title, format=".3f"),
                alt.Tooltip("source_y:Q", title=left_y_title, format=".3f"),
            ],
        )
        .add_params(brush)
    )
    right_background = panel_background(
        right_density,
        right_contour,
        right_title,
        right_x_domain,
        right_y_domain,
        density_domain,
        right_x_title,
        right_y_title,
    )
    right_points = (
        alt.Chart(point_data)
        .mark_point(
            size=right_point_size * np.sqrt(250) / np.sqrt(len(records)),
            filled=True,
        )
        .encode(
            x=alt.X("target_x:Q", scale=alt.Scale(domain=list(right_x_domain))),
            y=alt.Y("target_y:Q", scale=alt.Scale(domain=list(right_y_domain))),
            color=alt.condition(brush, alt.ColorValue(ORANGE), alt.ColorValue(GRAY)),
            opacity=alt.condition(brush, alt.value(0.9), alt.value(0.35)),
            tooltip=[
                alt.Tooltip("id:Q", title="Identifiant"),
                alt.Tooltip("target_x:Q", title=right_x_title, format=".3f"),
                alt.Tooltip("target_y:Q", title=right_y_title, format=".3f"),
            ],
        )
    )
    return alt.hconcat(
        alt.layer(left_background, left_points).resolve_scale(color="independent"),
        alt.layer(right_background, right_points).resolve_scale(color="independent"),
        spacing=20,
    )


@app.cell(hide_code=True)
def _():
    mo.md(r"""
    ## 1. Transformation linéaire du carré unité

    Le couple de départ est uniforme sur le carré unité, i.e. $(X,Y)\sim\mathcal{U}([0,1]^2), f_{X,Y}(x,y)=\mathbf 1_{[0,1]^2}(x,y).$

    On applique la transformation linéaire
    $$
    \begin{pmatrix}U\\V\end{pmatrix}
    =
    A\begin{pmatrix}X\\Y\end{pmatrix},
    \qquad A=\begin{pmatrix}a&b\\c&d\end{pmatrix}.
    $$
    **Question :** Quelle est la matrice jacobienne associée ?
    """)


@app.cell
def _():
    affine_q1 = mo.ui.radio(
        options=["Multipliée par 4", "Divisée par 4", "Inchangée"],
        value=None,
        label=r"Si $|\det(A)|$ est multiplié par 4, que devient la densité sur l'image ?",
    )
    affine_q2 = mo.ui.radio(
        options=[
            "Un segment ou un point",
            "Un carré agrandi",
            "Le plan tout entier",
        ],
        value=None,
        label=r"Que devient le support du couple d'arrivée $(U,V)$ si $\det(A)=0$ ?",
    )
    return affine_q1, affine_q2


@app.cell(hide_code=True)
def _(affine_det, affine_q1, affine_q2):
    affine_q1  # noqa :B018
    affine_q2  # noqa :B018
    if affine_q1.value is None:
        affine_feedback1 = "⏳ Attente de réponse."
    elif affine_q1.value == "Divisée par 4":
        affine_feedback1 = (
            "✅ **Exact.** Sur $A([0,1]^2)$, "
            "$f_{U,V}(u,v)=1/|\\det A|$ ; multiplier $|\\det A|$ par 4 "
            "divise la densité par 4."
        )
    else:
        affine_feedback1 = "❌ **Non.** La densité vaut $1/|\\det A|$ sur le support : elle est divisée par 4."

    if affine_q2.value is None:
        affine_feedback2 = "⏳ Attente de réponse."
    elif affine_q2.value == "Un segment ou un point":
        affine_feedback2 = (
            "✅ **Exact.** Il n'existe plus de densité 2D régulière : la masse "
            "est concentrée sur un segment ou un point."
        )
    else:
        affine_feedback2 = (
            "❌ **Non.** Une matrice singulière écrase une direction du carré, "
            "ce qui donne un segment ou un point, sans densité 2D."
        )
    current = (
        f" La valeur affichée vérifie $|\\det A|={abs(affine_det):.4g}$."
        if abs(affine_det) <= 0.1
        else ""
    )
    mo.vstack(
        [
            affine_q1,
            mo.md(affine_feedback1 + current),
            affine_q2,
            mo.md(affine_feedback2 + current),
        ]
    )


@app.cell
def _():
    affine_matrix = mo.ui.matrix(
        [[1.0, 0.0], [1.0, 1.0]],
        min_value=-1,
        max_value=1,
        step=0.1,
        precision=1,
        row_labels=["U", "V"],
        column_labels=["X", "Y"],
        label=r"**Matrice de transformation** $A$",
    )
    affine_n = mo.ui.slider(
        steps=SAMPLE_SIZES,
        value=500,
        label="Nombre de points simulés :",
        show_value=True,
        debounce=True,
    )
    mo.hstack(
        [affine_matrix, affine_n], wrap=True, justify="start", gap=3, align="center"
    )
    return affine_matrix, affine_n


@app.cell(hide_code=True)
def _():
    mo.md(r"""
    Vous pouvez modifier les coefficients de la matrice $A$ par clic/déplacement. Observez la modification du parallélogramme ci-dessous.

    Glissez un rectangle dans le carré de gauche. Les <span style="color: crimson;">points associés</span> restent visibles dans le plan $(u,v)$.
    """)


@app.cell
def _(affine_matrix, affine_n):
    affine_matrix  # noqa :B018
    affine_a = np.asarray(affine_matrix.value, dtype=float)
    affine_det = float(np.linalg.det(affine_a))
    affine_vertices = affine_support(affine_a)
    affine_source = uniform_sample(affine_n.value, 1)
    affine_image = affine_source @ affine_a.T
    affine_records = [
        {
            "id": index,
            "source_x": float(source[0]),
            "source_y": float(source[1]),
            "target_x": float(target[0]),
            "target_y": float(target[1]),
        }
        for index, (source, target) in enumerate(
            zip(affine_source, affine_image, strict=True)
        )
    ]
    affine_square_vertices = np.array([[0, 0], [1, 0], [1, 1], [0, 1]])
    affine_left_density = polygon_density_records(affine_square_vertices, 1.0)
    affine_square = contour_records(affine_square_vertices)
    affine_right_density = (
        polygon_density_records(affine_vertices, 1.0 / abs(affine_det))
        if abs(affine_det) > SINGULAR_TOLERANCE
        else []
    )
    affine_right_title = "Arrivée"
    if abs(affine_det) <= SINGULAR_TOLERANCE:
        affine_right_title += " — densité 2D absente"
    affine_chart = linked_transform_chart(
        affine_records,
        "affine_brush",
        [0, 5],
        affine_left_density,
        affine_square,
        "Départ",
        [-0.1, 1.1],
        [-0.1, 1.1],
        "x",
        "y",
        affine_right_density,
        contour_records(affine_vertices),
        affine_right_title,
        [-2.2, 2.2],
        [-2.2, 2.2],
        "u",
        "v",
        right_point_size=28 * abs(affine_det) / 4,
    )
    mo.ui.altair_chart(
        affine_chart,
        chart_selection=False,
        legend_selection=False,
    )
    return (affine_det,)


@app.cell(hide_code=True)
def _():
    mo.md(r"""
    ## 2. Coordonnées polaires d'un carré

    Partons maintenant de $(X,Y)\sim\mathcal{U}([-1,1]^2), f_{X,Y}(x,y)=\frac14\mathbf 1_{[-1,1]^2}(x,y)$.
    On définit
    $$
    R=\sqrt{X^2+Y^2},\qquad \Theta=\operatorname{atan2}(Y,X)\in(-\pi,\pi],
    $$
    où la fonction [$\operatorname{atan2}$](https://fr.wikipedia.org/wiki/Atan2) est liée à la fonction argument complexe.

    **Exercice :** Déterminer le support et la densité de $(R,\Theta)$.
    """)


@app.cell
def _():
    polar_q2 = mo.ui.radio(
        options=[
            "À cause du jacobien",
            "À cause d'une normalisation uniforme",
        ],
        value=None,
        label=(
            r"Pourquoi la densité dans les coordonnées $(R,\Theta)$ "
            r"contient-elle un facteur $R$ ?"
        ),
    )
    polar_q1 = mo.ui.radio(
        options=["Non", "Oui"],
        value=None,
        label="Est-ce que le support est un rectangle ?",
    )
    return polar_q1, polar_q2


@app.cell(hide_code=True)
def _(polar_q1, polar_q2):
    if polar_q2.value is None:
        polar_feedback2 = "⏳ Attente de réponse."
    elif polar_q2.value.startswith("À cause du"):
        polar_feedback2 = (
            "✅ **Exact.** Le déterminant de la jacobienne inverse est "
            "$r$, donc $f_{R,\\Theta}=r/4$."
        )
    else:
        polar_feedback2 = "❌ **Non.** Le facteur $r$ provient précisément de $|\\det J_{\\Phi^{-1}}|=r$."
    if polar_q1.value is None:
        polar_feedback1 = "⏳ Attente de réponse."
    elif polar_q1.value == "Non":
        polar_feedback1 = (
            r"✅ **Exact.** Le rayon maximal dépend de la valeur de $\Theta$ : il est égal à 1 "
            "sur les axes et à $\\sqrt2$ dans les directions diagonales."
        )
    else:
        polar_feedback1 = "❌ **Non.** La longueur du segment entre l'origine et la bordure du carré dépend de l'angle considéré."
    mo.vstack([polar_q1, mo.md(polar_feedback1), polar_q2, mo.md(polar_feedback2)])


@app.cell
def _():
    polar_n = mo.ui.slider(
        steps=SAMPLE_SIZES,
        value=500,
        label="Nombre de points simulés :",
        show_value=True,
        debounce=True,
    )
    polar_n  # noqa :B018
    return (polar_n,)


@app.cell(hide_code=True)
def _():
    mo.md(r"""
    Glissez un rectangle dans le carré de gauche. Les <span style="color: crimson;">points associés</span> restent visibles dans le plan $(\theta,r)$.
    """)


@app.cell
def _():
    _polar_square = np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]])
    polar_left_density = polygon_density_records(_polar_square, 0.25)
    polar_left_contour = contour_records(_polar_square)
    polar_theta_grid = np.linspace(-np.pi, np.pi, 361)
    polar_limit = polar_radius_limit(polar_theta_grid)
    polar_contour = [
        {"x": float(theta), "y": float(radius), "order": order}
        for order, (theta, radius) in enumerate(
            zip(polar_theta_grid, polar_limit, strict=True)
        )
    ]
    polar_right_density = polar_density_polygon_records(
        np.linspace(-np.pi, np.pi, 181),
        np.linspace(0.0, np.sqrt(2), 25),
    )
    return (
        polar_contour,
        polar_left_contour,
        polar_left_density,
        polar_right_density,
    )


@app.cell
def _(
    polar_contour,
    polar_left_contour,
    polar_left_density,
    polar_n,
    polar_right_density,
):
    polar_source = uniform_sample(polar_n.value, 2, low=(-1.0, -1.0), high=(1.0, 1.0))
    polar_image = np.column_stack(
        (
            np.arctan2(polar_source[:, 1], polar_source[:, 0]),
            np.linalg.norm(polar_source, axis=1),
        )
    )
    polar_records = [
        {
            "id": index,
            "source_x": float(source[0]),
            "source_y": float(source[1]),
            "target_x": float(target[0]),
            "target_y": float(target[1]),
        }
        for index, (source, target) in enumerate(
            zip(polar_source, polar_image, strict=True)
        )
    ]
    polar_chart = linked_transform_chart(
        polar_records,
        "polar_brush",
        [0, 0.4],
        polar_left_density,
        polar_left_contour,
        "Départ",
        [-1.1, 1.1],
        [-1.1, 1.1],
        "x",
        "y",
        polar_right_density,
        polar_contour,
        "Arrivée",
        [-3.5, 3.5],
        [0.0, np.sqrt(2) + 0.1],
        "θ (rad)",
        "r",
    )
    mo.ui.altair_chart(
        polar_chart,
        chart_selection=False,
        legend_selection=False,
    )


@app.cell(hide_code=True)
def _():
    mo.md(r"""
    ## 3. Du carré unité vers un disque uniforme

    Le couple de départ est uniforme sur le carré unité, i.e. $(X,Y)\sim\mathcal{U}([0,1]^2), f_{X,Y}(x,y)=\mathbf 1_{[0,1]^2}(x,y).$

    On applique la transformation
    $$
    (U,V)=\Phi(X,Y)
    =
    \left(\sqrt X\cos(2\pi Y),\sqrt X\sin(2\pi Y)\right).
    $$

    **Exercice :** Déterminer le support et la densité de $(U,V)$.
    """)


@app.cell
def _():
    disk_q1 = mo.ui.radio(
        options=["Oui", "Non"],
        value=None,
        label=r"On a $U=\sqrt X$. La loi de $U$ est-elle uniforme sur $[0,1]$ ?",
    )
    disk_q2 = mo.ui.radio(
        options=[
            "Uniforme de densité 1/π",
            "Uniforme de densité 1",
            "Proportionnelle au rayon",
        ],
        value=None,
        label="Quelle densité attend-on sur le disque ?",
    )
    return disk_q1, disk_q2


@app.cell(hide_code=True)
def _(disk_q1, disk_q2):
    disk_q1  # noqa :B018
    disk_q2  # noqa :B018
    if disk_q1.value is None:
        disk_feedback1 = "⏳ Attente de réponse."
    elif disk_q1.value == "Non":
        disk_feedback1 = (
            "✅ **Exact.** Pour $x\\in[0,1]$, "
            "$\\mathbb P(\\sqrt U\\le x)=x^2$ : la croissance radiale "
            "est quadratique, exactement comme celle d'une aire."
        )
    else:
        disk_feedback1 = (
            "❌ **Non.** La CDF de $\\sqrt U$ vaut $x^2$, pas $x$ ; "
            "cette correction produit la bonne masse sur le disque."
        )
    if disk_q2.value is None:
        disk_feedback2 = "⏳ Attente de réponse."
    elif disk_q2.value == "Uniforme de densité 1/π":
        disk_feedback2 = (
            "✅ **Exact.** Le jacobien absolu est constant égal à $\\pi$ ; "
            "la densité est donc $1/\\pi$ dans le disque."
        )
    elif disk_q2.value == "Uniforme de densité 1":
        disk_feedback2 = "❌ **Non.** L'image est bien uniforme mais sa densité vaut $1/\\pi$, l'inverse de l'aire du disque."
    else:
        disk_feedback2 = (
            "❌ **Non.** L'image est uniforme : sa densité vaut $1/\\pi$ "
            "à l'intérieur du disque unité."
        )
    mo.vstack([disk_q1, mo.md(disk_feedback1), disk_q2, mo.md(disk_feedback2)])


@app.cell
def _():
    disk_n = mo.ui.slider(
        steps=SAMPLE_SIZES,
        value=500,
        label="Nombre de points simulés :",
        show_value=True,
        debounce=True,
    )
    disk_n  # noqa :B018
    return (disk_n,)


@app.cell(hide_code=True)
def _():
    mo.md(r"""
    Glissez un rectangle dans le carré de gauche. Les <span style="color: crimson;">points associés</span> restent visibles dans le plan $(u,v)$.
    """)


@app.cell
def _():
    disk_square = np.array([[0, 0], [1, 0], [1, 1], [0, 1]])
    disk_left_density = polygon_density_records(disk_square, 1.0)
    disk_left_contour = contour_records(disk_square)
    disk_angles = np.linspace(0, 2 * np.pi, 361)
    disk_vertices = np.column_stack((np.cos(disk_angles), np.sin(disk_angles)))[:-1]
    disk_contour = contour_records(disk_vertices)
    disk_right_density = polygon_density_records(disk_vertices, 1.0 / np.pi)
    return (
        disk_contour,
        disk_left_contour,
        disk_left_density,
        disk_right_density,
    )


@app.cell
def _(
    disk_contour,
    disk_left_contour,
    disk_left_density,
    disk_n,
    disk_right_density,
):
    disk_source = uniform_sample(disk_n.value, 3)
    disk_image = transform_to_disk(disk_source)
    disk_records = [
        {
            "id": index,
            "source_x": float(source[0]),
            "source_y": float(source[1]),
            "target_x": float(target[0]),
            "target_y": float(target[1]),
        }
        for index, (source, target) in enumerate(
            zip(disk_source, disk_image, strict=True)
        )
    ]
    disk_chart = linked_transform_chart(
        disk_records,
        "disk_brush",
        [0, 1],
        disk_left_density,
        disk_left_contour,
        "Départ",
        [-0.1, 1.1],
        [-0.1, 1.1],
        "x",
        "y",
        disk_right_density,
        disk_contour,
        "Arrivée",
        [-1.1, 1.1],
        [-1.1, 1.1],
        "u",
        "v",
    )
    mo.ui.altair_chart(
        disk_chart,
        chart_selection=False,
        legend_selection=False,
    )


@app.cell
def _():
    end_note(
        "Julien Chevallier",
        "julien.chevallier@unicaen.fr",
        "https://jucheval.github.io",
        True,
    )


@app.cell
def _():
    return


if __name__ == "__main__":
    app.run()
