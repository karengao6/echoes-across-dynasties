# Echoes Across Dynasties

Hi! This is my website project comparing Tang and Song poets' uses of phrases (images) using poems
taken from the [chinese-poetry Github repo](https://github.com/chinese-poetry/chinese-poetry).

## To build the website:
(You will need to have uv installed)

```bash
uv sync
git clone --depth 1 https://github.com/chinese-poetry/chinese-poetry.git data/raw/chinese-poetry
git -C data/raw/chinese-poetry rev-parse HEAD
```

That last command prints a commit ID, and use that commit ID to replace REVISION in the following command.
These next commands will build the db and pages of the site:
```bash
uv run echoes ingest --source data/raw/chinese-poetry --revision REVISION
uv run echoes sample --config configs/corpus.toml
uv run echoes pca
```

## To run the site:

```bash
uv run echoes serve
```
