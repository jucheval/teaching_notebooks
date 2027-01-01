from __future__ import annotations

import ast
import os
import re
import subprocess
import sys
from dataclasses import dataclass
from html import escape, unescape
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit, urlunsplit

ROOT = Path(__file__).resolve().parents[1]
NOTEBOOKS_DIR = ROOT / "notebooks"
SITE_DIR = ROOT / "site"
PREAMBLE_FILE = Path(__file__).with_name("preamble.html")
LEVELS = {"L1", "L2", "L3", "M1", "M2"}
TITLE_ELEMENT = re.compile(r"<title\b[^>]*>.*?</title\s*>", re.IGNORECASE | re.DOTALL)
HEAD_END = re.compile(r"</head\s*>", re.IGNORECASE)
ANCHOR_TAG = re.compile(r"<a\b[^>]*>", re.IGNORECASE | re.DOTALL)
HREF_ATTRIBUTE = re.compile(
    r"""(?P<prefix>\bhref\s*=\s*)(?P<quote>["'])(?P<url>.*?)(?P=quote)""",
    re.IGNORECASE | re.DOTALL,
)


@dataclass(frozen=True)
class Notebook:
    source: Path
    slug: str
    title: str
    levels: tuple[str, ...]
    themes: tuple[str, ...]


def _read_notebook_constant(tree: ast.Module, source: Path, name: str) -> object:
    for setup_block in tree.body:
        if not (
            isinstance(setup_block, ast.With)
            and any(
                isinstance(item.context_expr, ast.Attribute)
                and item.context_expr.attr == "setup"
                and isinstance(item.context_expr.value, ast.Name)
                and item.context_expr.value.id == "app"
                for item in setup_block.items
            )
        ):
            continue

        for statement in setup_block.body:
            if isinstance(statement, ast.Assign):
                targets = statement.targets
                value = statement.value
            elif isinstance(statement, ast.AnnAssign):
                targets = [statement.target]
                value = statement.value
            else:
                continue

            if not any(
                isinstance(target, ast.Name) and target.id == name for target in targets
            ):
                continue
            try:
                return ast.literal_eval(value)
            except (ValueError, TypeError) as error:
                raise ValueError(f"{source}: {name} must be a literal value") from error

    raise ValueError(f"{source}: {name} must be declared in app.setup")


def read_notebook(source: Path) -> Notebook:
    try:
        tree = ast.parse(source.read_text(encoding="utf-8"), filename=str(source))
    except SyntaxError as error:
        raise ValueError(f"{source}: invalid Python syntax: {error}") from error

    title = _read_notebook_constant(tree, source, "NOTEBOOK_TITLE")
    if not isinstance(title, str) or not title.strip():
        raise ValueError(f"{source}: NOTEBOOK_TITLE must be a non-empty string")

    level_value = _read_notebook_constant(tree, source, "NOTEBOOK_LEVEL")
    if isinstance(level_value, str):
        levels = (level_value,)
    elif isinstance(level_value, (list, tuple)):
        levels = tuple(level_value)
    else:
        raise ValueError(
            f"{source}: NOTEBOOK_LEVEL must be a level or a non-empty list or tuple"
        )
    if not levels:
        raise ValueError(f"{source}: NOTEBOOK_LEVEL must not be empty")
    if any(not isinstance(level, str) or level not in LEVELS for level in levels):
        raise ValueError(
            f"{source}: every NOTEBOOK_LEVEL entry must be one of {sorted(LEVELS)}"
        )
    if len(set(levels)) != len(levels):
        raise ValueError(f"{source}: NOTEBOOK_LEVEL entries must be unique")

    themes = _read_notebook_constant(tree, source, "NOTEBOOK_THEMES")
    if not isinstance(themes, (list, tuple)) or not themes:
        raise ValueError(f"{source}: NOTEBOOK_THEMES must be a non-empty list or tuple")
    if any(not isinstance(theme, str) or not theme.strip() for theme in themes):
        raise ValueError(
            f"{source}: every NOTEBOOK_THEMES entry must be a non-empty string"
        )

    return Notebook(
        source=source,
        slug=source.stem,
        title=title,
        levels=levels,
        themes=tuple(themes),
    )


def discover_notebooks(notebooks_dir: Path) -> list[Notebook]:
    sources = sorted(
        source
        for source in notebooks_dir.rglob("*.py")
        if source != notebooks_dir / "notebooks_utils.py"
    )
    notebooks = [read_notebook(source) for source in sources]

    slugs: dict[str, Path] = {}
    for notebook in notebooks:
        if notebook.slug in slugs:
            raise ValueError(
                f"duplicate notebook slug {notebook.slug!r}: "
                f"{slugs[notebook.slug]} and {notebook.source}"
            )
        slugs[notebook.slug] = notebook.source

    if not notebooks:
        raise ValueError(f"no notebook .py files found in {notebooks_dir}")

    return notebooks


def set_html_title(page: Path, title: str) -> None:
    content = page.read_text(encoding="utf-8")
    title_element = f"<title>{escape(title)}</title>"
    updated_content, count = TITLE_ELEMENT.subn(
        lambda _: title_element, content, count=1
    )
    if count == 0:
        head_end = HEAD_END.search(content)
        if head_end is None:
            raise ValueError(f"{page}: exported HTML has no </head> element")
        updated_content = (
            content[: head_end.start()]
            + f"  {title_element}\n"
            + content[head_end.start() :]
        )

    page.write_text(updated_content, encoding="utf-8")


def insert_html_head_file(page: Path, html_head_file: Path) -> None:
    content = page.read_text(encoding="utf-8")
    head_end = HEAD_END.search(content)
    if head_end is None:
        raise ValueError(f"{page}: exported HTML has no </head> element")

    html_head = html_head_file.read_text(encoding="utf-8").rstrip()
    updated_content = (
        content[: head_end.start()]
        + "\n"
        + html_head
        + "\n"
        + content[head_end.start() :]
    )
    page.write_text(updated_content, encoding="utf-8")


def rewrite_notebook_links(
    page: Path, notebook: Notebook, notebooks: list[Notebook]
) -> None:
    notebooks_by_source = {
        candidate.source.resolve(): candidate for candidate in notebooks
    }

    def rewrite_anchor(match: re.Match[str]) -> str:
        def rewrite_href(href_match: re.Match[str]) -> str:
            original_href = href_match.group("url")
            parsed = urlsplit(unescape(original_href))
            if (
                parsed.scheme
                or parsed.netloc
                or not parsed.path.endswith(".py")
                or parsed.path.startswith("/")
            ):
                return href_match.group(0)

            source = (notebook.source.parent / unquote(parsed.path)).resolve()
            target = notebooks_by_source.get(source)
            if target is None:
                return href_match.group(0)

            target_path = f"../{quote(target.slug, safe='')}/"
            href = urlunsplit(("", "", target_path, parsed.query, parsed.fragment))
            return (
                f"{href_match.group('prefix')}{href_match.group('quote')}"
                f"{escape(href, quote=True)}{href_match.group('quote')}"
            )

        return HREF_ATTRIBUTE.sub(rewrite_href, match.group(0), count=1)

    content = page.read_text(encoding="utf-8")
    content = ANCHOR_TAG.sub(rewrite_anchor, content)

    for target in notebooks:
        if target.source.resolve() == notebook.source.resolve():
            continue
        relative_source = Path(
            os.path.relpath(target.source.resolve(), notebook.source.resolve().parent)
        ).as_posix()
        target_path = f"../{quote(target.slug, safe='')}.py"
        for original_path in (relative_source, f"./{relative_source}"):
            for delimiter in ("'", '"', r"\'", r"\""):
                original = f"{delimiter}{original_path}{delimiter}"
                replacement = f"{delimiter}{target_path}{delimiter}"
                content = content.replace(
                    quote(original, safe=""), quote(replacement, safe="")
                )
                content = content.replace(original, replacement)

    page.write_text(content, encoding="utf-8")


def export_notebook(notebook: Notebook, site_dir: Path, root: Path) -> None:
    output = site_dir / notebook.slug
    subprocess.run(
        [
            sys.executable,
            "-m",
            "marimo",
            "export",
            "html-wasm",
            str(notebook.source),
            "-o",
            str(output),
            "--mode",
            "run",
            "--force",
        ],
        check=True,
        cwd=root,
    )

    page = output / "index.html"
    if not page.is_file():
        raise FileNotFoundError(f"marimo did not create the expected page: {page}")
    set_html_title(page, notebook.title)
    insert_html_head_file(page, PREAMBLE_FILE)
    site_dir.mkdir(parents=True, exist_ok=True)
    (site_dir / f"{notebook.slug}.py").write_bytes(notebook.source.read_bytes())


def main() -> None:
    notebooks = discover_notebooks(NOTEBOOKS_DIR)
    SITE_DIR.mkdir(parents=True, exist_ok=True)

    for notebook in notebooks:
        export_notebook(notebook, SITE_DIR, ROOT)
        rewrite_notebook_links(
            SITE_DIR / notebook.slug / "index.html", notebook, notebooks
        )

    (SITE_DIR / ".nojekyll").write_text("", encoding="utf-8")
    (SITE_DIR / "index.html").write_text(render_index(notebooks), encoding="utf-8")


def render_notebook_entry(notebook: Notebook) -> str:
    levels = ", ".join(notebook.levels)
    themes = ", ".join(
        f'<span class="tag-theme">{escape(theme)}</span>' for theme in notebook.themes
    )
    return (
        f'<li data-levels="{escape(" ".join(notebook.levels), quote=True)}">'
        f'<a href="{quote(notebook.slug, safe="")}/">{escape(notebook.title)}</a>'
        f'<p class="tags">Niveau : {escape(levels)}; thèmes : {themes}</p></li>'
    )


def render_index(notebooks: list[Notebook]) -> str:
    levels = sorted({level for notebook in notebooks for level in notebook.levels})
    themes = sorted({theme for notebook in notebooks for theme in notebook.themes})
    level_filters = "\n".join(
        f'<label><input type="checkbox" name="level" value="{escape(level, quote=True)}"> '
        f"{escape(level)}</label>"
        for level in levels
    )
    theme_filters = "\n".join(
        f'<label><input type="checkbox" name="theme" value="{escape(theme, quote=True)}"> '
        f"{escape(theme)}</label>"
        for theme in themes
    )
    entries = "\n".join(render_notebook_entry(notebook) for notebook in notebooks)
    return f"""<!doctype html>
<html lang="fr">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Notebooks interactifs</title>
  <style>
    body {{ max-width: 850px; margin: 4rem auto; padding: 0 1.2rem;
           font: 1.05rem/1.6 system-ui, sans-serif; color: #202124; }}
    li {{ margin: .8rem 0; }}
    a {{ color: #1558a6; }}
    fieldset {{ margin: 1rem 0; }}
    fieldset label {{ display: inline-block; margin: .3rem 1rem .3rem 0; }}
    .tags {{ margin: .2rem 0; color: #555; font-size: .9rem; }}
    [hidden] {{ display: none !important; }}
  </style>
</head>
<body>
  <h1>Notebooks interactifs</h1>
  <p>Notebooks interactifs, principalement pour l'enseignement des probabilités et statistique.
  L'exécution se fait dans le navigateur. Le filtrage correspond à l'intersection entre 
  l'union des niveaux et l'union des thèmes sélectionnés.</p>
  <div id="filters">
    <fieldset>
      <legend>Filtrer par niveau</legend>
      {level_filters}
    </fieldset>
    <fieldset>
      <legend>Filtrer par thème</legend>
      {theme_filters}
    </fieldset>
    <p id="result-count" aria-live="polite"></p>
  </div>
  <ol>{entries}</ol>
  <script>
    const cards = [...document.querySelectorAll("ol > li")];
    const updateResults = () => {{
      const selectedLevels = new Set(
        [...document.querySelectorAll('input[name="level"]:checked')].map(input => input.value)
      );
      const selectedThemes = new Set(
        [...document.querySelectorAll('input[name="theme"]:checked')].map(input => input.value)
      );
      let visibleCount = 0;
      for (const card of cards) {{
        const cardLevels = card.dataset.levels.split(/\\s+/);
        const cardThemes = [...card.querySelectorAll(".tag-theme")].map(tag => tag.textContent);
        const matches =
          (!selectedLevels.size
            || [...selectedLevels].some(level => cardLevels.includes(level)))
          && (!selectedThemes.size
            || [...selectedThemes].some(theme => cardThemes.includes(theme)));
        card.hidden = !matches;
        if (matches) visibleCount++;
      }}
      document.getElementById("result-count").textContent =
        `${{visibleCount}} notebook(s) affiché(s) sur ${{cards.length}}`;
    }};
    document.getElementById("filters").addEventListener("change", updateResults);
    updateResults();
  </script>
</body>
</html>
"""


if __name__ == "__main__":
    main()
