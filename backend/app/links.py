"""Map a URL to the ticker id it refers to, so mentions anywhere attach to the same ticker."""
import re

GH = re.compile(r"^https?://(?:www\.)?github\.com/([\w.-]+)/([\w.-]+)", re.I)
HF = re.compile(r"^https?://(?:www\.)?huggingface\.co/((?:datasets/|spaces/)?[\w.-]+/[\w.-]+)", re.I)
NOT_REPOS = {"orgs", "topics", "sponsors", "settings", "marketplace", "features", "collections", "blog", "docs",
             "papers", "models", "learn", "tasks"}


def ticker_for(url):
    if not url:
        return None
    m = GH.match(url)
    if m and m.group(1).lower() not in NOT_REPOS:
        return f"gh:{m.group(1)}/{m.group(2).removesuffix('.git')}"
    m = HF.match(url)
    if m and m.group(1).split("/")[0].lower() not in NOT_REPOS:
        return f"hf:{m.group(1)}"
    return None
