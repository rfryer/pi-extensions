#!/usr/bin/env python3
"""
   GitHub Comment Review Skill
   Fetches open PR comments from the current repository, evaluates suggestion
   quality, generates fix-plans for valid ones, and comments on/unmarks invalid
   ones. Fully automated via `gh` CLI.
"""

import os
import sys
import json
import subprocess
import re
import logging
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Tuple, Optional

# ================= CONFIGURATION ==================
REPO_DIR = Path.cwd()
FIX_PLANS_DIR = REPO_DIR / "comment-fix-plans"
RESOLVED_KEYWORD = "[RESOLVED] SKILL:"
FIXABLE_KEYWORD = "[FIX-PLANNED] SKILL:"
LOG_FILE = REPO_DIR / "gh-comment-review.log"

# Suggestion detection keywords
SUGGESTION_PATTERNS = [
    r"\bsuggest\b", r"\bsuggesting\b", r"\bwhy not\b", r"\bcould (?:improve|fix|add)\b",
    r"\bconsider\b", r"\bperhaps\b", r"\byou should\b", r"\bmight want\b",
    r"\bi'd recommend\b", r"\bwhat about\b", r"\balternatively\b",
]

# Dismissal keywords (low-value suggestions)
LOW_VALUE_PATTERNS = [
    r"\btrivial\b", r"\bnitpick\b", r"\bnit\b", r"\bstyle\s*(?:issue|preference)\b",
    r"\bcosmetic\b", r"\bsuper\s*(?:fluous|erfluous)\b", r"\bminor\s*(?:typo|format|doc)\b",
]

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE),
        logging.StreamHandler(sys.stdout)
    ]
)
log = logging.getLogger("GhCommentReview")


class GhCommentReview:
    def __init__(self):
        self.repo = self._get_current_repo()
        self.pr_comments: Dict[int, List[Dict]] = {}
        self.fix_plans: Dict[int, List[Dict]] = {}
        self.marked_resolved: Dict[int, List[int]] = {}  # pr_num -> [comment_ids]

    def _run_gh(self, args: List[str], capture: bool = True) -> Tuple[int, str, str]:
        """Execute a gh CLI command."""
        cmd = ["gh"] + args
        result = subprocess.run(cmd, capture_output=capture, text=True, timeout=30)
        return result.returncode, result.stdout.strip(), result.stderr.strip()

    def _get_current_repo(self) -> str:
        """Get the current GitHub repository slug (owner/repo)."""
        code, out, _ = self._run_gh(["repo", "view", "--json", "owner,full_name", "-q", ".full_name"])
        if code == 0:
            return out
        log.warning("Could not auto-detect repo. Assuming current directory is remote-aware.")
        return os.getenv("GITHUB_REPO", "OWNER/REPLACE_ME")

    def _get_open_prs(self) -> List[Dict]:
        """Fetch all open PRs for the current repo."""
        code, out, err = self._run_gh(["pr", "list", "--state", "open", "--json",
                                        "number,title,url,labels,createdAt"])
        if code != 0:
            log.error(f"Failed to fetch PRs: {err}")
            return []
        return json.loads(out) if out else []

    def _get_pr_comments(self, pr_num: int) -> List[Dict]:
        """Fetch comments for a specific PR."""
        code, out, err = self._run_gh(["pr", "view", str(pr_num), "--json", "comments"])
        if code != 0:
            log.error(f"Failed to fetch comments for PR #{pr_num}: {err}")
            return []
        data = json.loads(out)
        return data.get("comments", [])

    def _is_suggestion(self, body: str) -> bool:
        """Detect if a comment is making a suggestion."""
        body_lower = body.lower()
        return any(re.search(p, body_lower) for p in SUGGESTION_PATTERNS)

    def _is_low_value(self, body: str) -> bool:
        """Detect low-value/nitpick suggestions."""
        body_lower = body.lower()
        return any(re.search(p, body_lower) for p in LOW_VALUE_PATTERNS)

    def _evaluate_suggestion(self, comment: Dict) -> Dict:
        """
        Evaluate a suggestion and return classification & reasoning.
        Returns: {"valid": bool, "reason": str, "action": "fix" | "resolve" | "review"}
        """
        body = comment["body"]
        # Check if already resolved
        if RESOLVED_KEYWORD in body or FIXABLE_KEYWORD in body:
            return {"valid": False, "reason": "Already processed by skill.", "action": "skip"}

        # Check for already-implemented fixes
        if "/fixed by commit" in body.lower() or "superseded by" in body.lower():
            return {"valid": False, "reason": "Already addressed in PR.", "action": "resolve"}

        # Heuristic evaluation
        is_low = self._is_low_value(body)
        has_code = "```" in body
        is_specific = len(body) > 50 and any(c.isdigit() for c in body)

        if is_low:
            return {
                "valid": False,
                "reason": "Low-value/nitpick suggestion. Not worth diverging PR for.",
                "action": "resolve"
            }

        if has_code and not is_specific:
            return {
                "valid": True,
                "reason": "Provides concrete code improvement. Worth fixing.",
                "action": "fix"
            }

        if is_specific:
            return {
                "valid": True,
                "reason": "Specific, actionable suggestion. Worth addressing.",
                "action": "fix"
            }

        # Ambiguous but plausible
        return {
            "valid": True,
            "reason": "Plausible suggestion warranting further review. Added to fix-plan queue.",
            "action": "review"
        }

    def _create_fix_plan(self, pr_num: int, comment_id: int, comment_body: str, evaluation: Dict, pr_title: str = "PR") -> str:
        """Generate a markdown fix plan and save it."""
        FIX_PLANS_DIR.mkdir(parents=True, exist_ok=True)
        safe_title = re.sub(r"[^\w\s-]", "", pr_title).strip()[:50]
        first_line = comment_body.split('\n')[0].strip().replace('"', '').replace("'", "").replace(",", "")[:60]
        plan_name = f"plan-pr{pr_num}-{first_line.replace(' ', '-').lower()}.md"
        plan_path = FIX_PLANS_DIR / plan_name

        plan_content = f"""# Fix Plan: PR #{pr_num} - {pr_title_short.replace('plan-pr', 'PR')}

Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}
Source Comment ID: {comment_id}
Original Suggestion:
```
{comment_body[:500]}
```

## Evaluation Summary
- **Decision**: {"✅ Fix / Review" if evaluation['valid'] else "❌ Resolve"}
- **Reasoning**: {evaluation['reason']}

## Proposed Fix (if marked valid)
```markdown
<!-- TODO: Agent to implement the specific code changes here -->
- [ ] Analyze suggested change
- [ ] Draft implementation
- [ ] Add/update tests if applicable
- [ ] Self-review for edge cases
```

## Notes
- Review original PR context before proceeding
- Ensure change aligns with PR scope
- Mark original comment as resolved upon completion
"""
        plan_path.write_text(plan_content)
        log.info(f"📄 Saved fix plan: {plan_path}")
        return str(plan_path)

    def _respond_on_pr(self, pr_num: int, response_body: str, keyword: str = "") -> bool:
        """Post a comment on the PR."""
        tag = f"{keyword} " if keyword else ""
        code, out, err = self._run_gh(
            ["pr", "comment", str(pr_num), "--body", f"{tag}{response_body}"]
        )
        if code == 0:
            log.info(f"✅ Commented on PR #{pr_num}")
            return True
        else:
            log.error(f"Failed to comment on PR #{pr_num}: {err}")
            return False

    def _mark_resolved(self, pr_num: int, comment_id: int) -> None:
        """Add resolved marker and optionally close PR if suggestion is finalized."""
        self.marked_resolved.setdefault(pr_num, []).append(comment_id)
        response = (
            f"[RESOLVED] SKILL: This suggestion is superseded by current PR state / "
            f"already addressed / or intentionally out of scope. Marking as resolved.\n"
            f"**Resolved by**: Auto-review skill on {datetime.now().strftime('%Y-%m-%d')}"
        )
        self._respond_on_pr(pr_num, response)
        log.info(f"🏁 Marked comment #{comment_id} as resolved.")

    def run(self) -> Dict:
        """Main orchestration method."""
        log.info("🤖 Initializing GitHub Comment Review Skill...")
        log.info(f"📦 Working repo: {self.repo}")
        
        # Ensure fix-plans directory exists
        FIX_PLANS_DIR.mkdir(parents=True, exist_ok=True)

        # 1. Get open PRs
        prs = self._get_open_prs()
        if not prs:
            log.info("No open PRs found.")
            return {"status": "completed", "prs_processed": 0}

        log.info(f"📊 Found {len(prs)} open PR(s) to review.")

        # 2. Process each PR
        fix_plans_created = []
        for pr in prs:
            pr_num = pr["number"]
            pr_title = pr["title"][:50]
            log.info(f"\n🔍 Processing PR #{pr_num}: {pr_title}")
            
            # Get branch if possible
            branch = pr.get("head", {}).get("ref", "unknown")
            
            comments = self._get_pr_comments(pr_num)
            if not comments:
                log.info(f"  ⏭️  No comments on PR #{pr_num}.")
                continue

            valid_actions = 0
            resolved_actions = 0
            
            for comment in comments:
                body = comment.get("body") or ""
                if not body.strip():
                    continue

                # Skip if already processed
                if any(kw in body for kw in [RESOLVED_KEYWORD, FIXABLE_KEYWORD]):
                    log.debug(f"  ⏭️  Comment #{comment.get('id', '?')} already processed.")
                    continue

                # Check if it's a suggestion
                if not self._is_suggestion(body):
                    continue

                log.debug(f"  📝 Evaluating comment #{comment.get('id', '?')}...")

                # Evaluate
                evaluation = self._evaluate_suggestion(comment)
                
                if evaluation["action"] == "skip":
                    continue
                elif evaluation["action"] == "resolve":
                    self._mark_resolved(pr_num, comment.get("id", 0))
                    resolved_actions += 1
                    log.info(f"  🏁 Resolved comment #{comment.get('id', '?')} on PR #{pr_num}")
                elif evaluation["action"] == "fix":
                    plan_path = self._create_fix_plan(pr_num, comment.get('id',0), body, evaluation, pr.get('title', 'PR'))
                    fix_plans_created.append(plan_path)
                    
                    response = (
                        f"[FIX-PLANNED] SKILL: Valid suggestion identified.\n\n"
                        f"Action: Code changes will be developed and merged.\n"
                        f"Plan File: `{plan_path}`\n\n"
                        f"Details:\n```markdown\n{evaluation['reason']}\n```\n\n"
                        f"**Next Steps**: Agent to implement fix per plan file."
                    )
                    self._respond_on_pr(pr_num, response)
                    valid_actions += 1
                    log.info(f"  ✨ Planned fix for comment #{comment.get('id', '?')} on PR #{pr_num}")
                elif evaluation["action"] == "review":
                    # Add to fix plan but flag for manual review
                    plan_path = self._create_fix_plan(pr_num, comment.get('id',0), body, evaluation)
                    fix_plans_created.append(plan_path)
                    response = (
                        f"[REVIEW-NEEDED] SKILL: Plausible suggestion added to fix-plan queue.\n\n"
                        f"Please review before implementing.\n"
                        f"Plan: `{plan_path}`"
                    )
                    self._respond_on_pr(pr_num, response)
                    valid_actions += 1
                    log.info(f"  📋 Queued review for comment #{comment.get('id', '?')} on PR #{pr_num}")

            log.info(f"  📊 PR #{pr_num} summary: {valid_actions} planned/resolved, {resolved_actions} auto-resolved.")

        # Final summary
        result = {
            "status": "completed",
            "prs_processed": len(prs),
            "fix_plans_created": len(fix_plans_created),
            "fix_plan_files": fix_plans_created,
            "total_resolved": sum(len(v) for v in self.marked_resolved.values()),
            "fix_plans_dir": str(FIX_PLANS_DIR),
            "log_file": str(LOG_FILE)
        }
        
        log.info("✅ Skill execution complete.")
        log.info(f"📈 Summary:\n"
                 f"   - PRs: {result['prs_processed']}\n"
                 f"   - Fix Plans: {result['fix_plans_created']}\n"
                 f"   - Auto-Resolved: {result['total_resolved']}")
        
        return result


if __name__ == "__main__":
    skill = GhCommentReview()
    result = skill.run()
    # Output JSON summary for agent consumption
    print("\n" + json.dumps(result, indent=2))
