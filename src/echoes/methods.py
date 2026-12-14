"""Render the cleaning and sampling audit from the same database as the plot."""

import json
from collections import Counter
from importlib.resources import files
from urllib.parse import quote

CLEANING_COUNTS = (
    ("invalid_schema", "Poems missing an author or text excluded"),
    ("anonymous_author", "Poems with unknown author excluded"),
    ("damage_marker", "Poems with unknown characters excluded"),
    ("duplicate_records", "Duplicate poems removed"),
    ("conflicting_attribution_records", "Poems with conflicting author attributions excluded"),
    ("retained_poems", "Poems left in the end"),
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

    counts = report["counts"]
    template = files("echoes").joinpath("data_cleaning.html").read_text(encoding="utf-8")
    return template.format(
        plot_href=quote(plot_name, safe=""),
        cleaning_rows="".join(
            f'<tr><th scope="row">{label}</th><td>{counts.get(key, 0):,}</td></tr>'
            for key, label in CLEANING_COUNTS
        ),
        eligibility_rows="".join(eligibility),
    )
