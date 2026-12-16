# License contract templates

One Typst template renders every tier. `templates/license/v1/contract.typ` switches the clauses that
differ for Exclusive on `license.is_exclusive`.

## How a render works

`contracts/render.py` validates the payload (`contracts/models.py`), checks that every name can be
printed with the bundled fonts, builds a context (`data` is the payload, `display` holds formatted
dates, money and limits), and passes it to Typst as `sys.inputs.context`. The template folder
picked is the tier's `contract_template_version`, so a purchase always renders with the version
its buyer agreed to.

## Editing the wording

1. Open `v1/contract.typ` in the Typst web app (typst.app, free plan is enough) or with the Typst
   CLI. With no inputs, the template loads `sample-basic.json`, so it previews on its own.
   Change line 6 to `sample-exclusive.json` to preview the Exclusive wording.
2. Run `pytest --update-golden`, then read the diff in `tests/golden/*.txt`. That diff is the
   wording change, line by line.
3. Run `pytest` to check everything else still passes.

## Versions

A version that real buyers have accepted is never edited, because old contracts must re-render
exactly as accepted. To change the wording after that:

1. Copy `v1/` to `v2/` and edit `v2/contract.typ`.
2. Add an entry to `../CHANGELOG.md`.
3. Point the tiers at it in the store (`license_tiers.contract_template_version = 'v2'`).

`v1` is still a draft (`#let draft = true` prints "DRAFT, pending legal review" under the title).
Set it to `false` once a lawyer has reviewed the wording, before the first real sale.

## Sample files

`v1/sample-basic.json` and `v1/sample-exclusive.json` are the exact context built from
`tests/payloads/*.json`. A test fails if they drift. To rebuild them after changing a payload or
`build_context`, regenerate them from the payloads with `build_context` and `json.dumps(...,
ensure_ascii=False, sort_keys=True, indent=2)`.
