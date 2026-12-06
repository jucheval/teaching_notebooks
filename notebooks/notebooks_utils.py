import marimo as mo


def end_note(
    author: str, email: str, website: str | None = None, ai_assisted: bool = False
) -> mo.Html:
    author_link = email if website is None else website
    ai_str = " (assisté par IA)" if ai_assisted else ""
    return mo.vstack(
        [
            mo.md(f"<small>Auteur : [{author}](mailto:{author_link}){ai_str}.</small>"),
            mo.md(
                f"<small>Une remarque, une erreur ou une suggestion d'amélioration ? [N'hésitez pas à me contacter](mailto:{email})</small>"
            ),
        ],
        align="end",
        gap=0,
    )


def going_further(notebooks: dict) -> mo.Html:
    return mo.md(
        "## Pour aller plus loin\n\n"
        + "\n".join(f"- [{name}](/{path})" for name, path in notebooks.items())
    )
