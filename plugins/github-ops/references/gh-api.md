# GitHub MCP tools and their `gh api` equivalents

The one table every github-ops skill, command and agent uses when the GitHub MCP tools aren't
connected. Use `gh api` (REST) rather than `gh pr` / `gh issue` porcelain: some sessions refuse
porcelain and GraphQL, and REST works everywhere `gh` is signed in.

`{o}/{r}` is the repo. `-f` sends a string, and `-F` sends a number, boolean or `@file`, so use
`-F body=@body.md` for any long body. Page lists with `per_page=100&page=N`, because
`--paginate` can stop after the first page.

| MCP tool | `gh api` equivalent |
|---|---|
| `create_pull_request` | `gh api repos/{o}/{r}/pulls -f title=… -f head=BRANCH -f base=main -F body=@body.md -F draft=true` |
| `update_pull_request` | `gh api -X PATCH repos/{o}/{r}/pulls/{n} -f title=… -F body=@body.md` (`-f state=closed` closes) |
| `pull_request_read` | `gh api repos/{o}/{r}/pulls/{n}`, plus `/files`, `/reviews` and `/comments`; the diff with `-H "Accept: application/vnd.github.diff"` |
| `list_pull_requests` | `gh api "repos/{o}/{r}/pulls?state=open&per_page=100"` |
| `merge_pull_request` | `gh api -X PUT repos/{o}/{r}/pulls/{n}/merge -f merge_method=squash` |
| `pull_request_review_write` | `gh api repos/{o}/{r}/pulls/{n}/reviews --input review.json`, with `body`, `event` (`COMMENT`, `APPROVE` or `REQUEST_CHANGES`) and `comments` |
| `add_comment_to_pending_review` | REST has no pending-review step: put every inline comment (`path`, `line`, `side`, `body`) in the one `review.json` above |
| `add_reply_to_pull_request_comment` | `gh api repos/{o}/{r}/pulls/{n}/comments/{comment_id}/replies -f body=…` |
| `resolve_review_thread`, `unresolve_review_thread` | GraphQL only (`resolveReviewThread`). Without it, say which threads are left for the caller |
| `issue_read` | `gh api repos/{o}/{r}/issues/{n}`, plus `/comments` |
| `issue_write` | create: `gh api repos/{o}/{r}/issues -f title=… -F body=@body.md -f "labels[]=bug"`; update: `gh api -X PATCH repos/{o}/{r}/issues/{n} -f state=closed -f state_reason=not_planned` |
| `list_issues` | `gh api "repos/{o}/{r}/issues?state=open&per_page=100"` (it lists PRs too: drop items that have `pull_request`) |
| `search_issues` | `gh api -X GET search/issues -f q='repo:{o}/{r} is:issue is:open …'` |
| `sub_issue_write` | `gh api repos/{o}/{r}/issues/{n}/sub_issues -F sub_issue_id=ID`, where ID is the child's `id` from `issue_read`, not its number |
| `add_issue_comment` | `gh api repos/{o}/{r}/issues/{n}/comments -F body=@comment.md` (PR conversation comments too) |
| `get_label` | `gh api repos/{o}/{r}/labels/{name}`; all of them with `labels?per_page=100` |
| `list_releases`, `get_latest_release`, `get_release_by_tag` | `gh api repos/{o}/{r}/releases`, `…/releases/latest`, `…/releases/tags/{tag}` |
| `list_tags`, `get_tag` | `gh api repos/{o}/{r}/tags`; `gh api repos/{o}/{r}/git/ref/tags/{tag}` (an annotated tag's object is then at `git/tags/{sha}`) |

Notes the table can't hold:

- **Create a sub-issue in REST** with two calls. Create the child (`issues`), then attach it
  with `sub_issues -F sub_issue_id=ID`. REST's create has no `parent_issue_number`; only the
  MCP `issue_write` does.
- **Issue types:** `gh api orgs/{o}/issue-types` is organization-scoped. A personal account's
  repo has none, so use a label.
- **Create a release:** the MCP side is read-only. Use `gh api repos/{o}/{r}/releases
  -f tag_name=v1.2.0 -f name=v1.2.0 -F body=@notes.md -F draft=true`.
- **Delete an issue:** GraphQL `deleteIssue` only, and only with a repo admin's token. Close it
  instead unless the user asked for deletion.
