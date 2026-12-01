"""notes_slack.py の単体テスト (payload の形と分割)。送信側は test-notes.bats。"""

import notes_slack


def test_split_text_keeps_every_paragraph_within_the_limit():
    text = "\n\n".join(f"段落{i}" * 5 for i in range(40))
    parts = notes_slack.split_text(text, 100)
    assert len(parts) > 1
    assert all(len(p) <= 100 for p in parts)
    assert "\n\n".join(parts) == text


def test_split_text_cuts_an_unbroken_run_by_length():
    assert notes_slack.split_text("あ" * 25, 10) == ["あ" * 10, "あ" * 10, "あ" * 5]


def test_long_note_is_numbered_and_only_the_last_part_has_the_link():
    raw = "---\na: 1\n---\n" + "\n\n".join(["x" * 5000] * 4)
    payloads = notes_slack.note_payloads("2026-12-02", "https://e.invalid/n", "n", raw)
    assert [p["text"][-5:] for p in payloads] == ["(1/2)", "(2/2)"]
    assert [len(p["blocks"]) for p in payloads] == [1, 2]
    for p in payloads:
        markdown = [b["text"] for b in p["blocks"] if b["type"] == "markdown"]
        assert sum(map(len, markdown)) <= 12_000


def test_a_rule_in_the_body_is_not_frontmatter():
    assert notes_slack.strip_frontmatter("# t\n\n---\n\nb\n---\n") == "# t\n\n---\n\nb\n---"


def test_text_field_escapes_control_characters():
    payload = notes_slack.note_payloads("d", "", "<!channel>", "b")[0]
    assert payload["text"] == "Daily Research d: &lt;!channel&gt;"


def test_links_payload_without_a_github_origin_names_the_note():
    assert notes_slack.links_payload("d", "", ["x/a.md"])["text"] == "*Daily Research d*\n• a"


def test_mentions_in_the_body_do_not_notify():
    body = notes_slack.note_payloads("d", "", "n", "<!channel> <@U1> <a>")[0]["blocks"][0]["text"]
    assert body == "<\u200b!channel> <\u200b@U1> <a>"


def test_github_url_accepts_https_and_ssh_origins_only():
    want = "https://github.com/o/r/blob/main/d/a%20b.md"
    assert notes_slack.github_url("https://github.com/o/r.git", "d/a b.md") == want
    assert notes_slack.github_url("git@github.com:o/r.git", "d/a b.md") == want
    assert notes_slack.github_url("/tmp/r.git", "d/a b.md") == ""


def test_every_payload_turns_unfurling_off():
    for p in (
        notes_slack.note_payloads("d", "", "n", "b")[0],
        notes_slack.links_payload("d", "", ["a.md"]),
    ):
        assert (p["unfurl_links"], p["unfurl_media"]) == (False, False)
