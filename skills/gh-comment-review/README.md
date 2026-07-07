# GH Comment Review Skill

Automated GitHub PR comment evaluation & fix-planning skill for the pi coding agent.

## Features
- Fetches & evaluates all open PR comments
- Classifies suggestions as fixable, resolvable, or review-needed
- Auto-comments on PRs explaining decisions
- Generates structured Markdown fix-plans in `comment-fix-plans/`
- Fully automated via `gh` CLI

## Usage

Run the skill:
```bash
python skills/gh-comment-review/gh_comment_review.py
```

The skill will:
1. Scan all open PRs in the current repository
2. Evaluate comments for actionable suggestions
3. Comment back on each PR with decisions
4. Save fix-plans to `comment-fix-plans/`

## Configuration

Create `.env` from `.env.example` and set:
- `GITHUB_TOKEN`: GitHub Personal Access Token (scopes: `repo`, `read:org`)
- `GITHUB_REPO`: Target repository (e.g., `rfryer/TradeBooker6`)

## Output
- `comment-fix-plans/plan-pr*-*.md` → Detailed fix plans for valid suggestions
- `gh-comment-review.log` → Execution logs
- PR comments → Auto-reply decisions

## License
MIT
