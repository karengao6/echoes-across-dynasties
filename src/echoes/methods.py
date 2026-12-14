"""Render the cleaning and sampling audit from the same database as the plot."""

import json
from collections import Counter
from html import escape
from importlib.resources import files
from urllib.parse import quote

from .stylometry import FEATURES

CLEANING_COUNTS = (
    ("invalid_schema", "Poems missing an author or text excluded"),
    ("anonymous_author", "Poems with unknown author excluded"),
    ("damage_marker", "Poems with unknown characters excluded"),
    ("duplicate_records", "Duplicate poems removed"),
    ("conflicting_attribution_records", "Poems with conflicting author attributions excluded"),
    ("retained_poems", "Poems left in the end"),
)

FEATURE_REASONS = (
    "Share of all lines with five characters, the line length of five-character shi.",
    "Share of lines with seven characters. Lines of other lengths make up the rest.",
    "Average number of characters per line.",
    "How much line lengths vary. Separates poets who mix line lengths from those who keep to one.",
    "Average poem length in lines. Short forms such as four-line quatrains lower it.",
    "Share of characters in a poem that repeat an earlier character in the same poem "
    "(1 − unique characters ÷ total characters).",
    "The same measure for whole lines, which picks up refrains and repeated lines.",
)


def render_methods(con, manifest, plot_name):
    """Count eligible poet identities under the active form filter at several cutoffs."""
    report = json.loads(
        con.execute("SELECT value FROM metadata WHERE key='ingestion'").fetchone()[0]
    )
    form = manifest["form"]
    poem_counts = con.execute(
        """
        SELECT dynasty, COUNT(*) FROM poems
        WHERE (? = '' OR form = ?)
        GROUP BY dynasty, poet_id
        """,
        (form, form),
    ).fetchall()

    cutoff = manifest["poems_per_poet"]
    eligibility = []
    for minimum in sorted({25, 50, 100, 200, cutoff}):
        counts = Counter(dynasty for dynasty, size in poem_counts if size >= minimum)
        label = f"{minimum:,}" + (" (used)" if minimum == cutoff else "")
        eligibility.append(
            f'<tr><th scope="row">{label}</th><td>{counts["tang"]:,}</td>'
            f'<td>{counts["song"]:,}</td><td>{sum(counts.values()):,}</td></tr>'
        )

    sample = Counter(poet["dynasty"] for poet in manifest["poets"])
    counts = report["counts"]
    scheme = (
        'Poems come from the <a href="https://github.com/chinese-poetry/chinese-poetry">'
        "chinese-poetry</a> dataset: the Tang and Song shi files (poet.tang.*.json and "
        "poet.song.*.json) in its 全唐诗 folder. Ci, other collections, and the error and "
        "strains subfolders are not included."
        if report.get("source_selection") == "main_shards" else
        'Poems come from the <a href="https://github.com/chinese-poetry/chinese-poetry">'
        "chinese-poetry</a> dataset. This database was built before the importer was "
        "limited to the main Tang and Song shi files, so it may include files from "
        "subfolders."
    )
    template = files("echoes").joinpath("data_cleaning.html").read_text(encoding="utf-8")
    return template.format(
        plot_href=quote(plot_name, safe=""),
        source_selection=scheme,
        revision=escape(report["dataset_revision"]),
        file_count=f'{len(report["sources"]):,}',
        cleaning_rows="".join(
            f'<tr><th scope="row">{label}</th><td>{counts.get(key, 0):,}</td></tr>'
            for key, label in CLEANING_COUNTS
        ),
        eligibility_rows="".join(eligibility),
        feature_rows="".join(
            f"<dt>{feature.capitalize()}</dt><dd>{reason}</dd>"
            for feature, reason in zip(FEATURES, FEATURE_REASONS, strict=True)
        ),
        form=escape(form or "all observed line forms"),
        seed=manifest["seed"],
        cutoff=f"{cutoff:,}",
        tang=sample["tang"],
        song=sample["song"],
        sampled_poems=f'{sum(len(p["poem_ids"]) for p in manifest["poets"]):,}',
    )
