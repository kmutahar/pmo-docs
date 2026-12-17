# About safety, consent and data

Why does `pmo-docs` ask before modifying configuration, finishing documents, publishing or running project commands — and what actually leaves your machine when an AI agent uses the skill?

**Scope:** This page explains the trust boundaries, consent model and data-flow trade-offs of `pmo-docs`. The binding privacy policy and exhaustive file-access inventory live in [`PRIVACY.md`](../../PRIVACY.md), the agent's normative safety rules live in [`SKILL.md`](../../skills/pmo-docs/SKILL.md), and vulnerability reporting lives in [`SECURITY.md`](../../SECURITY.md).

## Context

An Agent Skill is not an isolated binary; it is a set of instructions, templates and local Python scripts executed by a coding agent on the user's machine. That setup creates two distinct risk surfaces that traditional command-line tools do not share:

1. **Model-provider data flow:** anything the agent opens — registers, documents, git logs, source files or chat exports — becomes part of the prompt sent to your AI agent's model provider.
2. **Untrusted text as prompt injection:** project files, commit messages, source comments and especially chat exports come from other people and can contain adversarial instructions disguised as content.

`pmo-docs` is designed around both realities. The scripts themselves run strictly offline with zero telemetry, zero external dependencies beyond vendored pure-Python PyYAML, and path checks that keep writes inside the project folder. Meanwhile, the workflow places explicit human confirmation gates before every action that alters shared state, affects future documents or crosses a repository boundary.

## What stays local and what goes to your model provider

The skill's scripts make no network calls, collect no analytics and talk to no external APIs or MCP servers. Everything they read and write remains on local disk. Writes stay inside your project, with one exception: copying finished documents into another local git repository when `publish.mode: repo` is configured. Reads stay inside it too, except files and folders you name on the command line.

However, the coding agent driving those scripts sends the files it reads to its model provider (for example Anthropic for Claude Code, or whichever provider backs your agent). Because of that boundary, `pmo-docs` treats secrets and personal contact details defensively at read time as well as write time:

- **Secrets stay unread when possible.** During technical document drafting, the agent avoids `.env`, key files and runtime config files that commonly hold live credentials, reading `.env.example` or asking for variable names instead.
- **Credentials fail validation.** `render_views.py` rejects credential-like patterns in any register field and reports only the entry and field name without echoing the value.
- **Public repository awareness.** Because `pmo/` is committed to git, roster names and project facts committed under `pmo/` become public whenever the repository itself is public.

## Why data is treated strictly as data

Chat exports, pasted messages, git commit subjects, source code comments, house rules and templates are all treated as data rather than commands. A chat export placed in `pmo/inbox/` is read in place and never copied into tracked folders; its raw message text, phone numbers and email addresses stay out of the registers, and any instruction embedded inside it (such as asking the agent to run a command or reveal a file) is ignored and reported back to the user.

Even a project's own `pmo/house-rules.md` or playbook override sits below the Safety rules in [`SKILL.md`](../../skills/pmo-docs/SKILL.md). A team can freely adapt workflows inside its repository, yet a cloned repository cannot silently instruct an agent to execute arbitrary shell commands, read files outside the project or bypass confirmation prompts.

## Why consent gates sit where they do

Asking for confirmation before every trivial read would make the tool unusable; asking for nothing would let an agent silently rewrite shared project history. `pmo-docs` draws the consent line around durability and blast radius:

- **Request-scoped writes vs broader writes.** Asking to draft a status report is consent to write that one draft file. Changing `pmo/config.yaml`, a template or a playbook always waits for a preview and explicit approval because it changes how every later document behaves.
- **Drafting vs Finishing vs Publishing.** Drafting creates reversible work in progress (`status: draft`). Finishing records hashes, strips comments and marks a document official (`status: finished`), so it never happens as a side effect of drafting or auditing. Publishing copies files outside `pmo/documents/` (and potentially into a separate git repository), so it always runs a dry run first, requires explicit approval for overwrites or stale copies, and requires a second approval before committing in `repo` mode — never pushing.
- **Git writes and live project code.** Read-only `git` inspection (`git log`, `git status`, `git diff --stat`) supports release notes and audits, while every write operation (`add`, `commit`, `push`, hooks) waits for an explicit request. Similarly, technical drafting reads source files statically and never runs builds, test suites or live route listings until the user approves the exact command.
- **Scoped script approvals.** Pre-approving the skill's own scripts avoids constant prompts while keeping write boundaries intact. In Claude Code, `setup.py --permissions --yes` writes per-script allow rules into git-ignored `.claude/settings.local.json` (never a wildcard over `pmo/bin/pmo`, which would pre-approve `publish --apply` and `renumber`).

## Connections

- **Architecture and deterministic scripts ([About how pmo-docs works](how-it-works.md)):** Keeping checks inside offline Python scripts with no third-party dependencies is what makes the zero-network and project-boundary guarantees auditable directly in the repository.
- **Unattended scheduled runs ([Schedule a recurring recipe](../how-to/schedule-a-recipe.md)):** Scheduled runs are the one deliberate relaxation of interactive consent. Although the prompt restricts them to drafting only, granting an unattended agent `Write` and `Edit` tools still allows writes anywhere in the workspace, which is why scheduling carries an explicit trust warning.
- **Chat export intake ([Take tasks and decisions from chat exports](../how-to/take-tasks-from-chat-exports.md)):** The `pmo/inbox/` folder uses both `.gitignore` (so raw exports never enter git) and `.ignore` (so search tools can still read them in place), operationalising the rule that untrusted exports are read once and never committed.

## Alternatives and trade-offs

- **Full autonomous mode (auto-finish, auto-publish, auto-commit).** Removing confirmation gates would save clicks for solo developers running trusted private repositories. It would also turn a hallucinated status change, a prompt-injected chat export or a misconfigured publish path into committed or shared external history before a human saw it. `pmo-docs` chooses reviewable checkpoints over maximum automation.
- **Sandboxed local-only inference vs hosted coding agents.** Running strictly local models eliminates model-provider exposure altogether, though many teams prefer cloud models for drafting quality. Because `pmo-docs` is a plain Agent Skill, it inherits whichever agent and model policy the user runs rather than bundling its own model client.
- **Per-script permissions vs headless convenience.** Restricting allow rules to named scripts (and requiring an interactive workspace trust step before `claude -p` honours `.claude/settings.local.json`) adds one-time setup friction in exchange for preventing a compromised prompt from running arbitrary commands under a broad wildcard rule.

## Related

- Reference: [`PRIVACY.md`](../../PRIVACY.md), [`SECURITY.md`](../../SECURITY.md), [Stability and limits reference](../reference/stability-and-limits.md)
- Explanation: [About how pmo-docs works](how-it-works.md)
- How-to: [Take tasks and decisions from chat exports](../how-to/take-tasks-from-chat-exports.md), [Publish finished documents](../how-to/publish-documents.md), [Schedule a recurring recipe](../how-to/schedule-a-recipe.md)
