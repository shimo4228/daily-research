# Slack にノートの全文を送る

著者の指示（2026-12-02）: 毎朝の Slack がリンクだけで GitHub を辿るのが面倒なので、全文を送る。

- `scripts/lib/notes.sh` の `notes_link_digest`（リンク 1 通）を `notes_slack_send`（ノート 1 本 = 1 通）に置き換える
- 本文は Block Kit の `markdown` block で送る。見出し・表・リンクが描かれる。上限は payload あたり計 12,000 字
  （docs.slack.dev、2026-12-02 確認）。直近 12 本のノートは 3,500〜4,600 字なので通常は 1 通、超える分は段落で割る
- frontmatter は送らない（表題は本文の H1 にある）。push が通った日は末尾に GitHub リンクを付ける
- 全文は GitHub に依らず読めるので、push が失敗した日も commit できたノートは送る
- Slack が受け取らなかったノートは、従来のリンクの形で 1 通にまとめて送り直す
- 送る先・webhook・non-fatal の扱いは変えない。承認や行動を求める文面は付けない（ADR-0009）
- payload の組み立ては `scripts/lib/notes_slack.py`（stdlib）。新しい依存は無い
- 実行者: この session。Review は `/code-review medium` と `security-reviewer`（外に出るデータの範囲が変わる）
