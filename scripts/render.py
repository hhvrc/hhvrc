"""Refresh the HeavenVR profile using the authenticated GitHub CLI."""
import json
import subprocess
from pathlib import Path
from string import Template

ROOT = Path(__file__).resolve().parents[1]
QUERY = """
query {
  user(login: "hhvrc") {
    contributionsCollection {
      totalCommitContributions totalPullRequestContributions
      contributionCalendar {
        totalContributions
        weeks { contributionDays { contributionCount } }
      }
    }
  }
}
"""


def render(activity):
    calendar = activity["contributionCalendar"]
    weeks = [sum(day["contributionCount"] for day in week["contributionDays"])
             for week in calendar["weeks"]]
    if len(weeks) < 26 or sum(weeks) != calendar["totalContributions"]:
        raise ValueError("Incomplete contribution calendar")
    recent = weeks[-26:]
    peak = max(recent)
    bars = []
    for index, value in enumerate(recent):
        height = max(1, 41 * value / peak) if value else 0
        color = "#f9f3e6" if value == peak else "#ff7236"
        bars.append(f'<rect x="{409 + 11 * index}" y="{149 - height:.2f}" '
                    f'width="8" height="{height:.2f}" rx="1" fill="{color}"/>')
    template = Template((ROOT / "scripts/traces.svg.in").read_text(encoding="utf8"))
    return template.substitute(
        contributions=f'{calendar["totalContributions"]:,}',
        commits=f'{activity["totalCommitContributions"]:,}',
        prs=f'{activity["totalPullRequestContributions"]:,}',
        bars="\n".join(bars),
    )


if __name__ == "__main__":
    response = subprocess.check_output(["gh", "api", "graphql", "-f", "query=" + QUERY])
    activity = json.loads(response)["data"]["user"]["contributionsCollection"]
    (ROOT / "assets/traces.svg").write_text(render(activity), encoding="utf8", newline="\n")
