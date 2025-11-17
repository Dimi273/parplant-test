import re

from gitlint.rules import CommitRule, RuleViolation


class ConventionalCommitRule(CommitRule):
    """Rule that enforces conventional commit format with specified types and scopes"""

    # Rule id, title and description
    id = "UC1"
    name = "conventional-commit-format"
    description = "Commit title does not follow Conventional Commits format"

    def validate(self, commit):
        """Validate whether the commit title follows conventional commit format."""
        violations = []
        types = ["feat", "fix", "docs", "style", "refactor", "perf", "test", "build", "chore", "ci", "revert"]
        pattern = re.compile(r"^(?P<type>" + "|".join(types) + r")\[(?P<scope>[^\]]+)\]: (?P<description>.+)$")
        # Check if commit title matches the pattern
        if not re.match(pattern, commit.message.title):
            violations.append(
                RuleViolation(
                    self.id,
                    "Commit title does not follow Conventional Commits format: <type>[scope]: <description>",
                    line_nr=1,
                )
            )

        return violations
