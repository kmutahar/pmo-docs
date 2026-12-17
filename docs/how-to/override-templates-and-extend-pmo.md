# Override templates, playbooks and extend pmo-docs

Use this guide to adapt `pmo-docs` to your project without editing the installed skill: adding house rules, creating whole-file template or playbook overrides, resolving override drift, adding custom stack files, adding fields or registers, or configuring sub-projects.

**Prerequisites:** An initialised `pmo/` folder. For config merge semantics (`maps merge, lists replace, null removes`), see the [configuration reference](../reference/configuration.md#merge-and-validation-rules).

> **Warning:** Never edit files inside the installed `pmo-docs` skill folder — updates overwrite them. Put every project-specific rule, override and extension inside `pmo/`.

## 1. Add project house rules

Edit `pmo/house-rules.md` to add conventions for your project (for example naming conventions, domain terminology, or routing to a custom recipe).

- House rules layer over the skill's working rules and win over them, **except** they cannot weaken or remove the Safety rules or the Definition of done (see [`SKILL.md`](../../skills/pmo-docs/SKILL.md)).
- To register a custom recipe playbook, add a line to `pmo/house-rules.md` such as: `"For sprint-handoff, follow pmo/playbooks/sprint-handoff.md."`

## 2. Override a template (or add a new doc type)

Overrides replace the skill's default file as a whole.

1. Preview the override (copies the skill's default template, localized to `languages.draft`, with `based_on: <type>@<version>` already set):
   ```sh
   pmo/bin/pmo scaffold --override <type>
   ```
   Pass `--apply` to write `pmo/templates/<type>.md` (never overwrites an existing file).
2. Edit the headings, table columns, comments or `checks:`. If you change headings or table columns, increment `template_version` by `1` (existing documents made from the older version will warn until refreshed).
3. Confirm the project override wins:
   ```sh
   pmo/bin/pmo where <type>
   ```
   Expect `template_source: project`.

To add a brand-new doc type instead of overriding an existing one, run `pmo/bin/pmo scaffold --doc-type <new-id>` (then `--apply` to write `pmo/templates/<new-id>.md` with `template_version: 1`, `checks:`, one `#` heading and `## Open questions` last) and paste the printed `doc_types` snippet into `pmo/config.yaml`.

## 3. Override a playbook or add a custom stack file

- **Playbook override:** copy `<skill>/references/<name>.md` to `pmo/playbooks/<name>.md`, keep its `playbook_version`, and add `based_on: <name>@<version>`. The agent announces `"using pmo/playbooks/<name>.md"` whenever it loads an override.
- **Custom stack file:** run `pmo/bin/pmo scaffold --stack <stack>` (then `--apply`) to create `pmo/playbooks/stacks/<stack>.md` with `playbook_version: 1`, `Detected by:` and `Checked against:` lines, a `#` heading, and the six required `##` headings listed in the [stacks reference](../reference/stacks.md#project-stack-files-and-overrides) (or, for a shipped stack, a copy with `based_on: stacks/<stack>@<version>`). Then add `<stack>` to `technical.stacks` in `pmo/config.yaml`.

## 4. Resolve override drift after a skill update

When a newer `pmo-docs` release updates a default template, playbook or stack file, `docs_audit` reports **Override drift** because your override's `based_on` version is older than the skill default:

1. Compare your file in `pmo/templates/` or `pmo/playbooks/` against the skill's updated default.
2. Merge any new sections, checks or rules you want to keep.
3. Update `based_on: <name>@<new-version>` in your override's front matter.

## 5. Add a field to an existing register (or add a new register)

> **Warning:** `registers.<name>.fields` is a YAML **list**, and lists **replace** defaults rather than merging. If you list only your new field, validation will reject every built-in field on existing entries.

To add a field (for example `question` on `tasks`):

1. Read the full default `fields` list for that register from [`config.default.yaml`](../../skills/pmo-docs/assets/config.default.yaml).
2. In `pmo/config.yaml`, write the complete list (every default field plus your new field).
   ```yaml
   registers:
     tasks:
       fields: [id, title, wbs, team, group, priority, goal, parent, depends_on, dependency, owner, status, start, due, done_on, period, notes, related_change, origin, tests, tags, subproject, estimate_days, question]
   ```
3. `enums`, `refs` and `defaults` are maps and merge, so add only your new entries there. `dates`, `months` and `numbers` are lists and replace the default, like `fields`.

A register whose `fields` list you override does not get fields that later releases add (such as `parent` or `start`) until you add them to your list.

To add an entirely new register, create `pmo/registers/<name>.yaml` containing a top-level `<name>: []` list, define `registers.<name>` (`file`, `view`, `prefix`, `fields`, and optional `enums`, `dates`, `closed`) in `pmo/config.yaml`, add any new vocabulary list under `vocab:`, and run `pmo/bin/pmo render_views`.

## 6. Configure sub-projects (multi-app repositories)

For a repository holding separate apps or services (for example `api` and `web`):

1. Declare them under `subprojects` in `pmo/config.yaml`:
   ```yaml
   subprojects:
     api: { name: API, kind: backend, stack: fastapi, docs_dir: docs/api }
     web: { name: Web, kind: frontend, stack: nextjs, docs_dir: docs/web }
   ```
2. `tasks`, `issues` and `requirements` already have an optional `subproject` field bound to `subprojects`. For another register, add `subproject` to its `fields` list (full list from `config.default.yaml` plus `subproject`) and bind `enums: { subproject: subprojects }` (or `{ from: subprojects, extra: [shared] }`).
3. For doc types that should be one document per sub-project, set `per_subproject: true` and include `{subproject}` in `name` (for example `"{subproject} - {title}.md"`). Pass `--subproject <id>` to `where.py` and `generate.py`.

## Verify the result

Run all three mechanical checks after any config, template, playbook or register change:

```sh
pmo/bin/pmo render_views
pmo/bin/pmo structure_check
pmo/bin/pmo docs_audit
```

Expect `registers valid; wrote ... views` (exit `0`), `0 file(s) with structure errors` (exit `0`), and zero `Override drift` or `Registry integrity` findings in `docs_audit`.

## Troubleshooting

- **Validation rejects built-in fields after editing `registers.<name>.fields`:** You omitted the default fields when overriding the list. Copy the full default list from [`config.default.yaml`](../../skills/pmo-docs/assets/config.default.yaml) and append your custom field.
- **Custom template is ignored by `where.py`:** Check that the filename in `pmo/templates/` matches `doc_types.<type>.template` exactly.
- **`docs_audit` reports an orphan template in `pmo/templates/`:** Every file in `pmo/templates/` must match an active doc type in `doc_types`. Remove unused files or wire them under `doc_types` in `pmo/config.yaml`.

## Related

- Reference: [Configuration reference](../reference/configuration.md), [Registers reference](../reference/registers.md), [Stacks reference](../reference/stacks.md)
- Explanation: [About how pmo-docs works](../explanation/how-it-works.md)
- Next step: [Audit your documents and fix findings](audit-your-documents.md)
