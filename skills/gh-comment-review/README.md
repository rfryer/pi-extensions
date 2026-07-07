# gh-comment-review Skill

Automated GitHub PR comment evaluation and fix-planning skill for the pi coding agent.

## Features

- Fetches and evaluates all open PR comments
- Classifies suggestions as: fixable, resolvable, or review-needed
- Auto-comments on PRs explaining decisions and reasoning
- Generates structured Markdown fix-plans in comment-fix-plans/
- Fully automated via gh CLI with heuristic evaluation
- Uses parseable log tags: [FIX-PLAN], [RESOLVED], [INFO], [ERR]

## Skill Layout

skills/gh-comment-review/
  gh_comment_review.py         Main executable
  requirements.txt             Dependencies: PyGithub, python-dotenv
  .env.example                 Required env vars
  comment-fix-plans/           Output directory for fix plans
  README.md                    Documentation

## Usage

    cd skills/gh-comment-review
    python gh_comment_review.py

The skill will:
  1. Scan all open PRs in the current repository
  2. Evaluate each comment against heuristic rules
  3. Post replies on PRs with decisions and reasoning
  4. Save fix-plans to comment-fix-plans/ with actionable TODOs
  5. Output a JSON summary for the agent to process

## Configuration

Create .env from .env.example:
  GITHUB_TOKEN   GitHub PAT (scopes: repo, read:org)
  GITHUB_REPO    Target repository slug (e.g., rfryer/TradeBooker6)

## Requirements

    pip install -r requirements.txt

## Output

  comment-fix-plans/plan-prN-suggestion-key.md   Fix plan files
  gh-comment-review.log                          Execution logs
  PR comments                                    Auto-reply decisions

## License

MIT
