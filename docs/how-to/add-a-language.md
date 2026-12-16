# Add a language strings file

Use this guide to draft or translate documents in a language `pmo-docs` does not ship yet, or to override shipped wording for a single project or region.

**Prerequisites:** An initialised `pmo/` folder (for a project strings file) or a local clone of `pmo-docs` (to contribute a shipped language). For the `languages` config keys, see the [configuration reference](../reference/configuration.md#languages).

## 1. Choose project-local or shipped

- **One project only (or wording overrides for a shipped language):** scaffold a YAML file inside your project with `pmo/bin/pmo scaffold --strings <code>` (pass `--apply` to write `pmo/i18n/<code>.yaml`, pre-filled with every English key and any shipped translations) and point `languages.<code>.strings` at it in `pmo/config.yaml`. Project strings merge key by key over the shipped file for that code, if one exists.
- **Shipped with `pmo-docs`:** add `skills/pmo-docs/assets/i18n/<code>.yaml` in the `pmo-docs` repository (using `skills/pmo-docs/assets/i18n/ar.yaml` as the model).

## 2. Set `meta:`, `strings:` and optional `enums:`

A strings file has three top-level maps:

```yaml
meta:
  label: FR
  dir: ltr
  decimal: ","
  separators: ",."
  complete: true

strings:
  "Status report": "Rapport d'avancement"
  "not set": "non défini"
  # ... one entry per English key

enums:
  rag:
    Green: Vert
    Amber: Ambre
    Red: Rouge
```

- **`meta:`** supplies the language's defaults (`label`, `dir`, and optional `digits`, `decimal`, `separators`, `complete`). A project strings file's `meta:` overrides the shipped file's `meta:`, and keys in `pmo/config.yaml` under `languages.<code>` override both.
- **`strings:`** maps each English heading, table column header, field label, empty word (`not set`, `not provided`, `not recorded`, `None`) and script message to the target language. Sentences with values keep their named `{placeholders}` unchanged. An empty value (`""`) counts as not translated yet, so that key is written in English.
- **`enums:`** (optional) translates vocabulary values for display in generated documents and views while register files keep their English values.

## 3. Use region files when needed (`<lang>-<region>.yaml`)

For a regional variant (such as `ar-EG` or `fr-CA`), create `<lang>-<region>.yaml` containing only the `meta:` or `strings:` keys that differ from `<lang>.yaml`. For shipped files, `pmo-docs` loads the base `<lang>.yaml` first and merges `<lang>-<region>.yaml` on top of it. In a project, point `languages.<lang>-<region>.strings` at your own file; without that key, the region uses the base language's project file.

## 4. Mark partial translations with `complete: false`

- **`complete: true` (default):** the sync test requires every shipped file to translate every English key. It does not check project files: a missing key is written in English with no notice, so set `complete: false` while yours is partial.
- **`complete: false`:** the language is partial. Scripts fall back to English per missing key and print a notice on stderr listing the keys that fell back. Before a release, `dev/release` lists missing translations for every partial language.

## 5. Point your project at the language

In `pmo/config.yaml`:

```yaml
languages:
  draft: fr
  fr:
    strings: pmo/i18n/fr.yaml
```

For a shipped language (such as `ar`), `languages: { draft: ar }` is enough — `meta:` supplies `label` and `dir` automatically.

## 6. Verify and review

- **In a project:** run `pmo/bin/pmo docs_audit` (it flags any unused key in a project strings file, such as a reworded heading) and `pmo/bin/pmo where <type> --template` to inspect the localized template.
- **In the `pmo-docs` repository (shipped language):** run the sync test and have a native speaker review the wording before merging:
  ```sh
  python3 -m unittest tests.test_i18n_generators
  ```

## Related

- How-to: [Translate documents with a glossary](translate-documents.md)
- Reference: [Configuration reference](../reference/configuration.md), [Scripts reference](../reference/scripts.md)
- Explanation: [About how pmo-docs works](../explanation/how-it-works.md)
