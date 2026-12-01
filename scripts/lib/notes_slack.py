"""notes_slack.py — ノートを Slack incoming webhook の payload にする (notes.sh から呼ぶ。stdlib のみ)。

  python3 notes_slack.py note  <date> <url> <file>      1 行 = 1 通の JSON。url が空ならリンクを付けない
  python3 notes_slack.py links <date> <origin> <path>...  リンクだけの 1 通 (全文を送れなかったノート用)
  python3 notes_slack.py url   <origin> <path>          GitHub の URL (github.com でなければ空行)

本文は markdown block に入れる。1 payload の markdown block は計 12,000 字まで
(https://docs.slack.dev/reference/block-kit/blocks/markdown-block/ 、2026-12-02 確認)。
"""

import json
import re
import sys
from pathlib import Path
from urllib.parse import quote

MAX_MARKDOWN = 11_500

GITHUB_ORIGIN = re.compile(
    r"(?:https://github\.com/|git@github\.com:)([\w.-]+?)/([\w.-]+?)(?:\.git)?/?"
)


def github_url(origin: str, path: str) -> str:
    m = GITHUB_ORIGIN.fullmatch(origin)
    return f"https://github.com/{m[1]}/{m[2]}/blob/main/{quote(path)}" if m else ""


def strip_frontmatter(text: str) -> str:
    return re.sub(r"\A---\n.*?\n---\n", "", text, count=1, flags=re.DOTALL).strip()


def split_text(text: str, limit: int = MAX_MARKDOWN) -> list[str]:
    """limit 字以下に割る。切れ目は段落 > 行 > 文字の順に選ぶ。"""
    parts = []
    while len(text) > limit:
        cut = text.rfind("\n\n", 1, limit)
        if cut == -1:
            cut = text.rfind("\n", 1, limit)
        if cut == -1:
            cut = limit
        parts.append(text[:cut].rstrip())
        text = text[cut:].lstrip("\n")
    if text:
        parts.append(text)
    return parts


def escape_mrkdwn(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def defuse_mentions(text: str) -> str:
    """本文の <!channel>・<@U…> を Slack の通知にしない (ノートは web 由来の文字列を含む)。"""
    return re.sub(r"<(?=[!@])", "<\u200b", text)


def payload_of(text: str, blocks: list[dict] | None = None) -> dict:
    # unfurl を切る: ノートの URL は web 由来で、プレビューのために Slack に取得させない
    payload: dict = {"text": text, "unfurl_links": False, "unfurl_media": False}
    return {**payload, "blocks": blocks} if blocks else payload


def note_payloads(date: str, url: str, name: str, raw: str) -> list[dict]:
    """ノート 1 本の payload の列。text は通知の文面 (blocks があるとき本文には出ない)。"""
    parts = split_text(defuse_mentions(strip_frontmatter(raw)))
    payloads = []
    for i, part in enumerate(parts, 1):
        label = f"Daily Research {date}: {name}" + (
            f" ({i}/{len(parts)})" if len(parts) > 1 else ""
        )
        blocks: list[dict] = [{"type": "markdown", "text": part}]
        if url and i == len(parts):
            link = f"<{url}|{escape_mrkdwn(name)}>"
            blocks.append({"type": "context", "elements": [{"type": "mrkdwn", "text": link}]})
        payloads.append(payload_of(escape_mrkdwn(label), blocks))
    return payloads


def links_payload(date: str, origin: str, paths: list[str]) -> dict:
    lines = [f"*Daily Research {date}*"]
    for p in paths:
        name, url = escape_mrkdwn(Path(p).stem), github_url(origin, p)
        lines.append(f"• <{url}|{name}>" if url else f"• {name}")
    return payload_of("\n".join(lines))


def main(argv: list[str]) -> int:
    match argv:
        case ["note", date, url, file]:
            path = Path(file)
            for payload in note_payloads(date, url, path.stem, path.read_text(encoding="utf-8")):
                print(json.dumps(payload))
        case ["links", date, origin, *paths] if paths:
            print(json.dumps(links_payload(date, origin, paths)))
        case ["url", origin, path]:
            print(github_url(origin, path))
        case _:
            print(__doc__, file=sys.stderr)
            return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
