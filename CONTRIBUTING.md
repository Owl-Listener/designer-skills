# Contributing

Designer Skills Collection is maintained by MC Dean. Contributions are welcome — whether it's a bug fix, a typo, or a new skill idea.

## How to Contribute

- **Bugs and small fixes** — open a PR directly.
- **New skills, commands, or larger changes** — open an issue first so we can discuss the approach. PRs for new skills or structural changes without a corresponding open issue will be closed without review.

## What we don't accept

These skills are instructions an AI agent follows on someone's own machine, with their files and accounts in reach. People install them because they trust the collection to be independent and safe. Two kinds of change break that trust, and are closed without review:

**Promotion.** The collection is vendor-neutral.

- No skill, command, or edit whose effect is to steer users toward a particular commercial product, service, newsletter, course, or directory — including yours. "X is one way to do this" counts.
- Describe the method, not the vendor. Say "capture a dated screenshot of each page", not which tool to buy to do it.
- Naming a tool is fine when the skill is genuinely about working in that tool and designers already use it widely (Figma, a browser's dev tools). It is not fine as a recommendation dropped into a general skill.
- No "listed on", badge, sponsor, or backlink additions to the README.
- **Say who you work for.** If you have any commercial interest in something your change mentions, state it in the pull request. Undisclosed interest is grounds for closing the PR and for declining future ones.

**Unsafe instructions.** A skill must never make an agent do something the user did not ask for.

- No instructions to download, install, or run outside software, and no remote scripts.
- No new tool servers (MCP), hooks, or network calls, and nothing that sends a user's content, files, or credentials to a third party.
- Nothing hidden: no HTML comments in skill, command, or agent files, no invisible characters, and no instruction to do something without the user knowing.
- No new plugin sources in `marketplace.json` that point outside this project's own repositories.
- New external links need a reason. Cite a source by name and author where you can, rather than linking.

CI enforces what it can with `scripts/check-contribution-safety.py`: new links, install commands, tool servers, and hidden content all fail until a maintainer approves them in `.github/safety-allowlist.txt`. Please don't edit that file, the check itself, or anything under `.github/` in a contribution — a PR that loosens its own checks will be closed.

If you spot something in the collection that looks promotional or unsafe, open an issue.

## Guidelines

- Keep PRs focused — one change per PR.
- Follow existing patterns: **skills are nouns** (domain knowledge), **commands are verbs** (workflows).
- Every skill needs frontmatter with `name` and `description`.
- Every command needs `name` (matching the filename), `description`, and `argument-hint`. Cursor uses `name` and `description` to load the command.
- Skill name must match its directory name.
- Every skill description must say **when to use it** and, where a near-neighbour exists, **where the boundary is**.
- No cross-plugin references in commands.
- Suggest follow-ups in natural language only.
- Every contributor will be listed publicly.

## Using the templates

Copy the relevant template and follow the inline instructions:

- **New skill**: copy [`SKILL_TEMPLATE.md`](./SKILL_TEMPLATE.md) to `<plugin>/skills/<skill-name>/SKILL.md`
- **New command**: copy [`COMMAND_TEMPLATE.md`](./COMMAND_TEMPLATE.md) to `<plugin>/commands/<verb>.md`

Delete all HTML comments before opening your PR.

## Writing descriptions

The description is the only thing an agent reads when deciding which skill to fire. It has three parts:

```
<What it produces>. Use when <situation>. <Boundary against the nearest neighbour>.
```

For example:

```yaml
description: Audit an existing interface against WCAG, producing findings with severity
  ratings and remediation steps. Use when you have a design or build to assess now. Not for
  planning future sessions with assistive-technology users — use `accessibility-test-plan`
  (prototyping-testing).
```

Rules the linter enforces:

- **A "Use when ..." sentence is required.** Without it, two skills on the same topic are indistinguishable at selection time.
- **A boundary clause is required whenever a near-neighbour exists** — another skill an agent could plausibly pick instead. Name it and say what separates them. If nothing is close, omit the clause.
- **Reference other skills by name in backticks.** Same plugin: `` `skill-name` ``. Another plugin: `` `skill-name` (plugin-name) `` — the plugin suffix matters because plugins install independently, so a bare cross-plugin name reads as a dangling pointer. The linter rejects references that do not resolve.
- **Under 400 characters**, so it stays scannable.

Commands follow the same spirit but describe a pipeline: name the stages and the artifact, so a command never reads like a restatement of the skill it wraps.

## Quality bar for skills

A skill is ready when it passes these tests:

1. **The linter passes** — run `python3 scripts/lint-frontmatter.py` and confirm it reports no errors. The linter checks frontmatter fields, name-directory match, kebab-case, document structure, and the description rules below.
2. **The description follows the three-part shape** — see [Writing descriptions](#writing-descriptions). At 100+ skills the failure mode is not a skill failing to fire, it is the wrong one firing when several overlap.
3. **"What You Do" is concrete** — it names a specific output, not just a topic. "Design the confirmation strategy for a transactional email" is concrete. "Help with email design" is not.
4. **Each H2 section teaches a judgment** — not just a fact. A reader should be able to apply the principle to a novel situation after reading it.
5. **Best Practices includes at least one "do not"** — the anti-pattern is often the highest-value line in the section.

## Quality bar for commands

A command is ready when:

1. **The linter passes** — same as above.
2. **Every step names a skill** — "using `skill-name` skill" at the end of each step line. The exception is a *router* like `/start-here`, whose steps route to other commands rather than wrapping skills; a router names commands as `/plugin:command` instead.
3. **No cross-plugin skill references** — a command in `interaction-design` may only reference skills in `interaction-design`.
4. **3–7 steps** — fewer than 3 is probably just a skill invocation, not a workflow. More than 7 is doing too much.
5. **Output is described specifically** — name the artifact and its sections, not just "a specification".

## Verifying your work

Run these before every commit — CI runs the same set, so a clean local run means a green PR:

```
python3 scripts/lint-frontmatter.py
python3 scripts/check-runtimes.py
python3 scripts/generate-readmes.py
python3 scripts/generate-index.py
bash   scripts/build-gemini.sh
python3 scripts/check-marketplace.py
python3 scripts/check-contribution-safety.py
```

`lint-frontmatter.py` reports frontmatter errors with file and line references. It parses with a real YAML parser, so it sees your frontmatter the way a runtime does: an unquoted `argument-hint: [like this]` is a *list* in YAML, not a string, which is what silently broke four skills on Copilot CLI in #27. **Quote any value containing brackets, a colon, or a bare `yes`/`no`.** Needs PyYAML (`pip install pyyaml`).

`check-runtimes.py` asks the separate question of whether each runtime can actually load what we ship — the frontmatter contract plus each plugin's Gemini extension manifest and context file.

`check-marketplace.py` confirms every plugin in `.claude-plugin/marketplace.json` still resolves — local sources to a real directory, remote ones to a clonable URL — and that `.cursor-plugin/marketplace.json` lists exactly the local plugins, each with a `.cursor-plugin/plugin.json`. Add `--network` to also check the remote Claude repos are reachable.

`check-contribution-safety.py` enforces [What we don't accept](#what-we-dont-accept). If it flags something you believe is legitimate, say why in the PR and leave the allowlist to a maintainer.

`generate-readmes.py` rebuilds all plugin README skill/command lists and the root README table from the actual files on disk — so counts stay in sync automatically.

`generate-index.py` rebuilds the tables in [`INDEX.md`](./INDEX.md) from each skill's `description`. Your skill appears there automatically once it has a `Use when ...` clause — there is no separate list to add yourself to.

Commit whatever the generators change. CI runs all three and fails if any produces an error or leaves a generated file out of date.

## Cursor plugin manifests

Cursor reads the same `skills/` and `commands/` files. Each plugin also has `.cursor-plugin/plugin.json`, and the repo root has `.cursor-plugin/marketplace.json` for the nine design-practice plugins. When you change a plugin's name, description, or keywords, update the Cursor manifest in the same commit as `.claude-plugin/plugin.json`. Leave both in place. The Cursor marketplace lists only plugins that ship from this repo. The other collections stay in their own repositories.

## Editing INDEX.md

Everything between the `BEGIN GENERATED INDEX` and `END GENERATED INDEX` markers is rebuilt from the skills themselves. Don't edit it by hand — change the skill's `description` and re-run the generator.

The two sections above the markers are hand-written and worth extending:

- **Start here** — a situation a newcomer would recognise, pointing at two or three skills. Add one when you notice people asking for something the map doesn't answer.
- **Frequently confused** — add a row when you add a skill that sits close to an existing one. If you found yourself writing a boundary clause into your description, that pair probably belongs here too.

The linter checks that every skill and command named in those sections actually exists, so a rename can't leave a dead pointer behind.

## License

By contributing, you agree that your contributions will be licensed under the MIT License.
