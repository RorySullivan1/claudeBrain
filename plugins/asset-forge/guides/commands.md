# commands — authoring guide

A command is a saved single-shot prompt you would otherwise retype, invoked as `/<name>` (a
plugin command as `/<plugin>:<name>`, or `/<name>` when unambiguous).

## Format

One markdown file per command: `<name>.md`, the filename is the command name. The body is the
prompt; use `$ARGUMENTS` / `$1`, `$2`, … for parameters. Optional frontmatter (`description`,
`argument-hint`) makes the command self-documenting. In a plugin command body,
`${CLAUDE_PLUGIN_ROOT}` is substituted with the plugin's installed path, so a command can name
its plugin's scripts directly.

## The add-* family (this plugin)

One scaffolder per layer. Each takes a name and a target (a plugin, or a project path), consults
the matching meta-skill or guide, scaffolds the file(s), and confirms placement:

- `/add-skill`, `/add-agent`, `/add-command`, `/add-hook`, `/add-workflow`, `/add-context`.

Ideas not built: `/validate-asset` (one asset against the conventions); for a whole plugin,
`claude plugin validate --strict` already covers manifest, frontmatter and hooks.
