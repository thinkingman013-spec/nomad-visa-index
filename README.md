# Nomad Visa Index

Every digital nomad visa, compared in one place: income requirements, costs, length of stay, renewals and tax rules, kept up to date.

Live site: https://thinkingman013-spec.github.io/nomad-visa-index/

## Data

- `data/visas.json` and `data/changes.json` are the committed source files, exported from the verified master workbook tabs `visas` and `changes`.
- The site shows only rows with status `active`, and it excludes visitor promotions and Anguilla.
- Blank values stay blank and are shown as “not officially stated”.

To refresh the JSON from a local copy of the workbook:

```bash
python3 scripts/export_data.py path/to/master-data.xlsx
```

## Build

```bash
python3 scripts/build.py
python3 scripts/check_counts.py
```

GitHub Pages serves the generated files from the `main` branch root. The workflow in `.github/workflows/build.yml` rebuilds the site and checks that the committed output still matches the data. After a successful Pages build, `.github/workflows/indexnow.yml` pings IndexNow with changed sitemap URLs.

`data/site-config.json` holds the Google verification token, IndexNow key, and newsletter URLs. `googleSiteVerification` is a list of Search Console HTML-tag tokens. Each token is emitted as its own meta tag.

This site is not legal, tax, or immigration advice.
