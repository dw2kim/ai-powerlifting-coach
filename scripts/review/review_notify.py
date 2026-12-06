"""The block review's summary: check it's there, and send it to Telegram.

Rule `review-summary` (FB 2026-12-05): every block review opens with a `## Summary` of short bullets
under six fixed parts. He reads it on the phone before tonight's draft, so the parts are fixed and
the check is mechanical:

    🔧 Improve · ✅ Did well · ➡️ Continue · ❓ Questions for you · 📌 Worth mentioning ·
    🎯 Where this is going

Rule `coach-thinking` (FB 2026-12-06): 🎯 carries the projection (`brain/roadmap.md`) and a last bullet
that starts "Coach:", one line to him. The review body must also have a `## Coach's thinking` section:
he asked to learn the program, not just be audited on it.

Two uses:

  --check   The noon review session runs this before it commits. Exit 1 if the summary or any
            of its six parts is missing, a part has no bullet, 🎯's last bullet doesn't start
            "Coach:", or the review has no `## Coach's thinking` section.
  (default) Send the summary to Telegram. Run by the `review-ready` Action, which the noon session
            dispatches once (`review-before-the-draft`). The session has no Telegram token.

    python -m scripts.review.review_notify --check
    python -m scripts.review.review_notify --pr-url https://github.com/... [--dry-run]
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
from pathlib import Path

from ..hevy.block_report import REPO_ROOT

REVIEWS = REPO_ROOT / "reviews"
CURRENT_BLOCK = REPO_ROOT / "brain" / "current-block.json"

# (key, emoji, heading words). A heading matches on its words, so the emoji is optional in the file.
PARTS = (
    ("improve", "🔧", "Improve"),
    ("did_well", "✅", "Did well"),
    ("continue", "➡️", "Continue"),
    ("questions", "❓", "Questions for you"),
    ("mention", "📌", "Worth mentioning"),
    ("going", "🎯", "Where this is going"),
)

_SUMMARY_HEADING = re.compile(r"^##\s+(?:\d+\.\s*)?Summary\b", re.IGNORECASE)
_THINKING_HEADING = re.compile(r"^##\s+(?:\d+\.\s*)?Coach['’]s thinking\b", re.IGNORECASE | re.MULTILINE)
_PART_HEADING = re.compile(r"^(?:#{3,4}\s+|\*\*)(?P<text>.+?)(?:\*\*)?\s*:?\s*$")
_BULLET = re.compile(r"^\s*[-*]\s+")
_COACH_LINE = re.compile(r"^[*_\s]*coach[*_\s]*:", re.IGNORECASE)


def summary_block(text: str) -> str | None:
    """The `## Summary` section of a review, without its heading. None if it has none."""
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if _SUMMARY_HEADING.match(line):
            body = []
            for nxt in lines[i + 1:]:
                if nxt.startswith("## ") or nxt.strip() == "---":
                    break
                body.append(nxt)
            return "\n".join(body).strip()
    return None


def _part_of(line: str) -> str | None:
    m = _PART_HEADING.match(line.strip())
    if not m or _BULLET.match(line):
        return None
    words = re.sub(r"[^\w\s]", "", m.group("text")).strip().lower()
    for key, _, heading in PARTS:
        if words.startswith(heading.lower()):
            return key
    return None


def parts(summary: str) -> dict[str, list[str]]:
    """{part key: [bullet text, ...]} for the parts present, in file order."""
    out: dict[str, list[str]] = {}
    current = None
    for line in summary.splitlines():
        key = _part_of(line)
        if key:
            current = key
            out.setdefault(key, [])
        elif current and _BULLET.match(line):
            out[current].append(_BULLET.sub("", line).strip())
        elif current and line.startswith("  ") and out[current]:
            out[current][-1] += " " + line.strip()   # wrapped bullet
    return out


def problems(text: str) -> list[str]:
    summary = summary_block(text)
    if summary is None:
        return ["no `## Summary` section (rule review-summary)"]
    found = parts(summary)
    issues = []
    for key, emoji, heading in PARTS:
        if key not in found:
            issues.append(f"Summary is missing {emoji} {heading}")
        elif not found[key]:
            issues.append(f"Summary's {emoji} {heading} has no bullet")
    going = found.get("going")
    if going and not _COACH_LINE.match(going[-1]):
        issues.append("Summary's 🎯 Where this is going needs a last bullet starting \"Coach:\" (rule coach-thinking)")
    if not _THINKING_HEADING.search(text):
        issues.append("no `## Coach's thinking` section (rule coach-thinking)")
    return issues


def _inline(text: str) -> str:
    """Markdown inline → Telegram HTML: escape, then **bold**, *italic*, `code`."""
    t = html.escape(text, quote=False)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<i>\1</i>", t)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    return t


def verdict(text: str) -> str | None:
    """The review's one-sentence verdict, if it has one (a blockquote line naming it)."""
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if "verdict" in line.lower() and line.startswith(">"):
            chunk = [line.lstrip("> ").strip()]
            for nxt in lines[i + 1:]:
                if not nxt.startswith(">"):
                    break
                chunk.append(nxt.lstrip("> ").strip())
            v = " ".join(chunk)
            v = re.sub(r"^\*\*[^*]*verdict:?\*\*:?\s*", "", v, flags=re.IGNORECASE)
            return v[:1].upper() + v[1:]
    return None


def message(block_id: str, text: str, pr_url: str | None = None) -> str:
    provisional = "PROVISIONAL REVIEW" in (text.splitlines() or [""])[0]
    head = (f"📝 <b>Block review ready</b> — {html.escape(block_id)}"
            + (" (W1–W4, provisional)" if provisional else ""))
    out = [head]
    if provisional:
        out.append("<i>Read it before tonight's draft: the draft is built from it.</i>")
    v = verdict(text)
    if v:
        out += ["", _inline(v)]
    found = parts(summary_block(text) or "")
    for key, emoji, heading in PARTS:
        bullets = found.get(key)
        if not bullets:
            continue
        out += ["", f"<b>{emoji} {heading}</b>"] + [f"• {_inline(b)}" for b in bullets]
    out += ["", f"Full review: reviews/{html.escape(block_id)}.md"]
    if pr_url:
        out.append(f"PR: {html.escape(pr_url)}")
    return "\n".join(out)


def _block_id(arg: str | None) -> str:
    return arg or json.loads(CURRENT_BLOCK.read_text())["block_id"]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--block-id", help="Default: the running block (brain/current-block.json).")
    ap.add_argument("--check", action="store_true", help="Validate the summary; send nothing.")
    ap.add_argument("--pr-url")
    ap.add_argument("--dry-run", action="store_true", help="Print the Telegram text instead of sending.")
    args = ap.parse_args()

    bid = _block_id(args.block_id)
    path = REVIEWS / f"{bid}.md"
    if not path.exists():
        sys.exit(f"✗ no review at {path.relative_to(REPO_ROOT)}")
    text = path.read_text()
    issues = problems(text)
    if args.check:
        for i in issues:
            print(f"✗ {i}")
        if issues:
            sys.exit(1)
        print(f"✓ {bid} review has its summary (improve, did well, continue, questions, worth mentioning, "
              f"where this is going + Coach: line) and its Coach's thinking section")
        return
    for i in issues:
        print(f"⚠️ {i} (sending what there is)")
    msg = message(bid, text, args.pr_url)
    if args.dry_run:
        print(msg)
        return
    from ..notifications import telegram
    telegram.send_message(msg)
    print("Sent Telegram review summary.")


if __name__ == "__main__":
    main()
