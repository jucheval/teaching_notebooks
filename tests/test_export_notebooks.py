from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.parse import quote

from notebooks.notebooks_utils import going_further
from scripts.export_notebooks import (
    Notebook,
    discover_notebooks,
    export_notebook,
    insert_html_head_file,
    read_notebook,
    render_index,
    rewrite_notebook_links,
    set_html_title,
)


def write_notebook(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "with app.setup:\n"
        '    NOTEBOOK_TITLE = "Example"\n'
        '    NOTEBOOK_LEVEL = "L3"\n'
        '    NOTEBOOK_THEMES = ("densité",)\n',
        encoding="utf-8",
    )


class ExportNotebooksTests(unittest.TestCase):
    def test_going_further_uses_editor_file_url_in_edit_mode(self) -> None:
        with (
            patch("notebooks.notebooks_utils.mo.app_meta") as app_meta,
            patch(
                "notebooks.notebooks_utils.mo.md",
                side_effect=lambda markdown: markdown,
            ),
        ):
            app_meta.return_value.mode = "edit"
            markdown = going_further({"Target": "transformations_va.py"})

        self.assertIn(
            "[Target](?file=notebooks%2Ftransformations_va.py)", markdown
        )

    def test_going_further_uses_source_path_outside_edit_mode(self) -> None:
        with (
            patch("notebooks.notebooks_utils.mo.app_meta") as app_meta,
            patch(
                "notebooks.notebooks_utils.mo.md",
                side_effect=lambda markdown: markdown,
            ),
        ):
            app_meta.return_value.mode = "run"
            markdown = going_further({"Target": "transformations_va.py"})

        self.assertIn("[Target](transformations_va.py)", markdown)

    def test_going_further_keeps_exported_slug_in_edit_mode(self) -> None:
        with (
            patch("notebooks.notebooks_utils.mo.app_meta") as app_meta,
            patch(
                "notebooks.notebooks_utils.mo.md",
                side_effect=lambda markdown: markdown,
            ),
        ):
            app_meta.return_value.mode = "edit"
            markdown = going_further({"Target": "../transformations_va/"})

        self.assertIn("[Target](../transformations_va/)", markdown)

    def test_discovers_nested_notebooks_and_excludes_utils(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            notebooks_dir = Path(temporary_directory) / "notebooks"
            write_notebook(notebooks_dir / "first.py")
            write_notebook(notebooks_dir / "nested" / "second.py")
            (notebooks_dir / "notebooks_utils.py").write_text(
                "not a notebook", encoding="utf-8"
            )

            notebooks = discover_notebooks(notebooks_dir)

            self.assertEqual(
                [notebook.source.name for notebook in notebooks],
                ["first.py", "second.py"],
            )

    def test_rejects_missing_metadata(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            source = Path(temporary_directory) / "notebook.py"
            source.write_text(
                "with app.setup:\n"
                '    NOTEBOOK_LEVEL = "L3"\n'
                '    NOTEBOOK_THEMES = ("densité",)\n',
                encoding="utf-8",
            )

            with self.assertRaisesRegex(
                ValueError, "NOTEBOOK_TITLE must be declared in app.setup"
            ):
                discover_notebooks(source.parent)

    def test_rejects_metadata_outside_app_setup(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            source = Path(temporary_directory) / "notebook.py"
            source.write_text(
                'NOTEBOOK_TITLE = "Example"\n'
                'NOTEBOOK_LEVEL = "L3"\n'
                'NOTEBOOK_THEMES = ("densité",)\n',
                encoding="utf-8",
            )

            with self.assertRaisesRegex(
                ValueError, "NOTEBOOK_TITLE must be declared in app.setup"
            ):
                read_notebook(source)

    def test_reads_metadata_from_app_setup(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            source = Path(temporary_directory) / "notebook.py"
            source.write_text(
                "with app.setup:\n"
                '    NOTEBOOK_TITLE = "Example"\n'
                '    NOTEBOOK_LEVEL = "L3"\n'
                '    NOTEBOOK_THEMES = ("densité",)\n',
                encoding="utf-8",
            )

            notebook = read_notebook(source)

            self.assertEqual(notebook.title, "Example")
            self.assertEqual(notebook.levels, ("L3",))
            self.assertEqual(notebook.themes, ("densité",))

    def test_reads_multiple_levels_from_metadata(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            source = Path(temporary_directory) / "notebook.py"
            source.write_text(
                "with app.setup:\n"
                '    NOTEBOOK_TITLE = "Example"\n'
                '    NOTEBOOK_LEVEL = ("L3", "M1")\n'
                '    NOTEBOOK_THEMES = ("densité",)\n',
                encoding="utf-8",
            )

            notebook = read_notebook(source)

            self.assertEqual(notebook.levels, ("L3", "M1"))

    def test_rejects_unknown_level_in_metadata(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            source = Path(temporary_directory) / "notebook.py"
            source.write_text(
                "with app.setup:\n"
                '    NOTEBOOK_TITLE = "Example"\n'
                '    NOTEBOOK_LEVEL = ("L3", "Doctorat")\n'
                '    NOTEBOOK_THEMES = ("densité",)\n',
                encoding="utf-8",
            )

            with self.assertRaisesRegex(ValueError, "every NOTEBOOK_LEVEL entry"):
                read_notebook(source)

    def test_export_forces_overwrite_and_sets_html_title(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            notebook = Notebook(
                source=root / "notebook.py",
                slug="notebook",
                title="A & B",
                levels=("L3",),
                themes=("densité",),
            )
            notebook.source.write_text("source", encoding="utf-8")

            def create_export(command: list[str], check: bool, cwd: Path) -> None:
                output = Path(command[command.index("-o") + 1])
                output.mkdir(parents=True)
                (output / "index.html").write_text(
                    "<html><head><title>Old</title></head><body></body></html>",
                    encoding="utf-8",
                )

            with patch(
                "scripts.export_notebooks.subprocess.run", side_effect=create_export
            ) as run:
                export_notebook(notebook, root / "site", root)

            command = run.call_args.args[0]
            self.assertIn("--force", command)
            exported_page = (root / "site" / "notebook" / "index.html").read_text(
                encoding="utf-8"
            )
            self.assertIn("<title>A &amp; B</title>", exported_page)
            self.assertIn('btn.id = "marimo-theme-toggle"', exported_page)
            self.assertIn("function synchronizeMarimoTheme(theme)", exported_page)
            self.assertIn('root.querySelectorAll(".marimo, .contents")', exported_page)
            self.assertIn(
                "if (element.shadowRoot) roots.push(element.shadowRoot)", exported_page
            )
            self.assertLess(
                exported_page.index("<title>"), exported_page.index("<style>")
            )
            self.assertIn("</script>\n</head>", exported_page)
            self.assertEqual(
                (root / "site" / "notebook.py").read_text(encoding="utf-8"),
                "source",
            )

    def test_inserts_html_title_when_missing(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            page = Path(temporary_directory) / "index.html"
            page.write_text("<html><head></head><body></body></html>", encoding="utf-8")

            set_html_title(page, "Example")

            self.assertIn("<head>  <title>Example</title>\n</head>", page.read_text())

    def test_inserts_html_head_file_before_head_end(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            page = root / "index.html"
            html_head_file = root / "preamble.html"
            page.write_text("<html><head></head><body></body></html>", encoding="utf-8")
            html_head_file.write_text(
                "<style>body { color: red; }</style>\n", encoding="utf-8"
            )

            insert_html_head_file(page, html_head_file)

            self.assertEqual(
                page.read_text(encoding="utf-8"),
                "<html><head>\n<style>body { color: red; }</style>\n</head>"
                "<body></body></html>",
            )

    def test_rejects_html_without_head_end(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            page = root / "index.html"
            html_head_file = root / "preamble.html"
            page.write_text("<html><body></body></html>", encoding="utf-8")
            html_head_file.write_text("<style></style>", encoding="utf-8")

            with self.assertRaisesRegex(ValueError, "no </head> element"):
                insert_html_head_file(page, html_head_file)

    def test_rewrites_links_to_exported_notebook_pages(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            notebooks_dir = root / "notebooks"
            current_source = notebooks_dir / "current.py"
            target_source = notebooks_dir / "densites_jointes.py"
            write_notebook(current_source)
            write_notebook(target_source)
            current = Notebook(
                source=current_source,
                slug="current",
                title="Current",
                levels=("L3",),
                themes=("densité",),
            )
            target = Notebook(
                source=target_source,
                slug="densites_jointes",
                title="Densités jointes",
                levels=("L3",),
                themes=("densité",),
            )
            page = root / "site" / "current" / "index.html"
            page.parent.mkdir(parents=True)
            page.write_text(
                '<a href="densites_jointes.py">Densités jointes</a>'
                '<a href="./densites_jointes.py?view=1#cell-2">With suffix</a>'
                '<a href="https://example.com/densites_jointes.py">External</a>'
                '<a href="missing.py">Missing</a>',
                encoding="utf-8",
            )

            rewrite_notebook_links(page, current, [current, target])

            self.assertEqual(
                page.read_text(encoding="utf-8"),
                '<a href="../densites_jointes/">Densités jointes</a>'
                '<a href="../densites_jointes/?view=1#cell-2">With suffix</a>'
                '<a href="https://example.com/densites_jointes.py">External</a>'
                '<a href="missing.py">Missing</a>',
            )

    def test_rewrites_links_in_marimo_embedded_source(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            notebooks_dir = root / "notebooks"
            current_source = notebooks_dir / "densites_jointes.py"
            target_source = notebooks_dir / "transformations_va.py"
            write_notebook(current_source)
            write_notebook(target_source)
            current = Notebook(
                source=current_source,
                slug="densites_jointes",
                title="Densités jointes",
                levels=("L3",),
                themes=("densité",),
            )
            target = Notebook(
                source=target_source,
                slug="transformations_va",
                title="Transformations",
                levels=("L3",),
                themes=("densité",),
            )
            escaped_source = r"\"transformations_va.py\""
            encoded_source = quote('"transformations_va.py"', safe="")
            page = root / "site" / "densites_jointes" / "index.html"
            page.parent.mkdir(parents=True)
            page.write_text(
                f"<script>{escaped_source}</script>"
                f'<div data-source="{encoded_source}"></div>',
                encoding="utf-8",
            )

            rewrite_notebook_links(page, current, [current, target])

            content = page.read_text(encoding="utf-8")
            self.assertIn(r"\"../transformations_va/\"", content)
            self.assertIn(quote('"../transformations_va/"', safe=""), content)

    def test_index_renders_metadata_and_filter_options(self) -> None:
        notebooks = [
            Notebook(
                source=Path("densites_jointes.py"),
                slug="densites_jointes",
                title="Densités & transformations",
                levels=("L3", "M1"),
                themes=("densité", "loi normale"),
            ),
            Notebook(
                source=Path("convergence.py"),
                slug="convergence",
                title="Convergence",
                levels=("M1",),
                themes=("convergence",),
            ),
        ]

        page = render_index(notebooks)

        self.assertIn("Densités &amp; transformations", page)
        self.assertIn('data-levels="L3 M1"', page)
        self.assertIn("Niveau : L3, M1", page)
        self.assertIn('name="level" value="L3"', page)
        self.assertIn('name="level" value="M1"', page)
        self.assertIn('name="theme" value="loi normale"', page)
        self.assertIn('<span class="tag-theme">densité</span>', page)
        self.assertIn("card.dataset.levels.split(/\\s+/)", page)
        self.assertIn(
            "[...selectedLevels].some(level => cardLevels.includes(level))", page
        )
        self.assertIn("[...selectedThemes].some", page)


if __name__ == "__main__":
    unittest.main()
