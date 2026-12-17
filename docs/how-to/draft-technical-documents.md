# Draft technical documents from code

Use this guide to draft code-derived technical documents — `api-reference`, `integration-guide`, `architecture-overview`, `user-guide` or `entity-lifecycle` — directly from your repository and technical registers. It produces a cited draft grounded in real files and lines, with `code_ref` set to the commit read.

**Prerequisites:** An initialised `pmo/` folder in a code repository. For shipped stack names, see the [stacks reference](../reference/stacks.md). For config keys (`domain`, `technical`, `subprojects`), see the [configuration reference](../reference/configuration.md).

## 1. Set required domain and technical config

Check which config keys your target doc type requires before drafting:

- **`entity-lifecycle`:** set `domain.lifecycle_entity` (for example `order`) and `domain.roles`.
- **`integration-guide`:** set `technical.consumers` (names of systems or teams calling the API).
- **`user-guide`:** set `domain.roles` (product permission role names as written in code).
- **`api-reference` and `architecture-overview`:** set `technical.stacks` (or let the agent detect the stack in step 2).

If your repository has separate apps or services (for example `api`, `web`, `mobile`), declare them under `subprojects` in `pmo/config.yaml` and, for each doc type you want split per sub-project, set `per_subproject: true` and include `{subproject}` in `name` (for example `"{subproject} - {title}.md"`).

## 2. Confirm the stack file

Ask your agent to draft the document (for example `"draft the API reference"` or `"draft the architecture overview"`).

- **If `technical.stacks` is set:** the agent opens `<paths.playbooks>/stacks/<stack>.md` if you overrode it, otherwise the shipped stack file in `skills/pmo-docs/references/stacks/<stack>.md`.
- **If `technical.stacks` is empty:** the agent checks your repository manifests against `Detected by:` lines across the 16 shipped stacks and asks you to confirm the match before reading further.
- **If your framework is not in the 16 shipped stacks:** confirm when the agent asks to create `pmo/playbooks/stacks/<stack>.md`. If it needs public framework docs to write the stack file, review and approve the specific web pages it lists before it fetches them (see [Override templates, playbooks and extend pmo-docs](override-templates-and-extend-pmo.md)).

## 3. Review the code inventory and proposed register entries

The agent locates routes, models, permissions, config and tests using the stack file's `Look in` hints, reads the source files (fanning out across folders when there are more than ~15 files), and records `code_ref` from read-only `git rev-parse HEAD`.

> **Warning:** The agent must never open secret files (`.env`, `appsettings*.json`, `application.properties`, `application.yaml`, key or credential files). Keep example config files (`.env.example`, `appsettings.example.json`) up to date so setting names can be documented safely without exposing values.

- Every technical claim in `api-reference`, `integration-guide`, `architecture-overview` and `entity-lifecycle` carries a `path:line` citation; `user-guide` keeps `path:line` out of the body and lists read files in the agent's reply.
- When the agent discovers new roles, environments, permissions or requirements in the code, review the proposed entries it shows and confirm which ones to write to `pmo/registers/` with `origin: proposed`.

## 4. Optionally compare against a live API listing

By default, the agent reads source code only and marks runtime behaviour as `"read from the code, not run"`.

> **Warning:** Running a live route listing, build or local server executes project code on your machine. Review the exact command before approving or run it yourself.

To cross-check routes against the running framework:

1. Review the command the agent shows from the stack file's `## List the API live` section.
2. Either run it yourself and paste the output back to the agent, or confirm for the agent to run it.
3. Resolve any differences the agent reports between static code readings and the live listing.

## 5. Review and finish the draft

Inspect the draft under `pmo/documents/`, resolve any `not recorded` items listed under `## Open questions`, and follow [Draft and finish a document](draft-and-finish-a-document.md) to Finish it when ready.

## Verify the result

Confirm the draft passes structure checks and carries a valid `code_ref`:

```sh
pmo/bin/pmo structure_check "pmo/documents/API reference.md"
```

Expect `0 file(s) with structure errors`, a quoted git commit SHA in front-matter `code_ref` (or `not set` outside git), `path:line` citations on technical entries (except `user-guide`), and zero secret values in the document or registers.

## Troubleshooting

- **Missing endpoints or models in the draft:** Check whether your project stores routes or models in non-standard folders; override the stack file under `pmo/playbooks/stacks/<stack>.md` with your folder paths and redraft.
- **Agent stops asking for setting names:** Your project lacks an `.env.example` or example config file. Add one with variable names only (no values), or provide the names in chat.
- **Audit reports commits behind `code_ref`:** Code has changed since the document was drafted. Run `git log <code_ref>..HEAD --oneline` to inspect whether endpoints, roles or components changed, then refresh and re-finish the document.

## Related

- Reference: [Stacks reference](../reference/stacks.md), [Configuration reference](../reference/configuration.md), [Document types reference](../reference/document-types.md)
- Explanation: [About safety, consent and data](../explanation/safety-and-data.md)
- Next step: [Draft and finish a document](draft-and-finish-a-document.md), [Audit your documents and fix findings](audit-your-documents.md)
