# Reference

Neutral specifications for looking up `pmo-docs` scripts, configuration keys, registers, document types, stacks, folder layout and compatibility guarantees while you work.

## Tools and configuration

Consult these pages for command names, launcher behaviour, configuration keys and the `pmo/` folder layout.

- [Scripts, launcher, commands and recipes reference](scripts.md): all 14 CLI scripts, migration scripts, `pmo/bin/pmo`, Claude Code slash commands and the 8 named recipes.
- [Configuration reference (`pmo/config.yaml`)](configuration.md): top-level sections, merge rules, keys and publish modes (linking to [`config.default.yaml`](../../skills/pmo-docs/assets/config.default.yaml) for default values).
- [Project folder reference (`pmo/`)](project-folder.md): complete directory tree, what to commit to git and what stays local.

## Data model, document types and stacks

Consult these pages for built-in registers, document types, shipped framework stacks and `1.x` stability rules.

- [Registers reference](registers.md): every core and optional register, filenames, id prefixes and validation rules.
- [Document types reference](document-types.md): all 56 built-in doc types by stage, filename tokens and the 14 generator types.
- [Stacks reference](stacks.md): all 16 shipped stack names, detection rules and the six-heading custom stack file contract.
- [Stability and limits reference](stability-and-limits.md): `1.x` compatibility promise, runtime requirements and known functional limits.

## Where to go next

- [Glossary](../../GLOSSARY.md): canonical definitions for every domain term.
- [How-to guides](../how-to/README.md): put these tools and settings into practice.
- [Explanation](../explanation/README.md): understand the reasons behind these design choices.
