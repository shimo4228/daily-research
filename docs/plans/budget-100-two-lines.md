# 月 $100 で 1 日 2 本を続ける

著者の指示（2026-12-10）: Max plan の API クレジット（月 $100、2026-11-20 付与）を使い切ったので、次の付与まで
run を止める（launchd の job を 2026-12-10 に bootout した。bootout だけでは再起動で登録が戻り、2026-12-13 に
1 回走ったので、同日に bootout と `launchctl disable` で止め直した）。再開後は 1 日 2 本のまま、月 $100 に収める。

## 実測（2026-12-10、Console の cost CSV 2026-11-10〜12-09 と `state/api-spend.jsonl`）

- Console の実額は 30 日で $149.93。うち Opus 5.5 が $130.12
- `credential = "ant"` に替えた 2026-11-19 までは、Console（jrp key）と `claude -p` の報告額が日ごとに一致した
  （Console は UTC 日付、run は JST 5:00 = 前日 20:00 UTC なので 1 日ずらして照合）。替えた後は Console が
  報告額の **約 1.45 倍**（2 本の日 12-06〜12-08 で 1.34〜1.54）
- Console の構成比（Opus の cache write 35% / output 29〜32% / cache read 16〜21%）は前後で変わらない。
  使い方でなく単価側の変化で、`claude -p` の料金表が Console の請求より低い。報告額だけを見る課金ゲート
  （`monthly_cap_usd` / `daily_cap_usd`）は実額を約 3 割低く数えている
- 「11-20 から 2 倍」に見えた残りの分は本数: 2026-11-21〜12-05 は 1 日 3 本（輪番 1 + learn + wide）で、
  12-06 から 2 本に戻った
- 2 本の日（12-06〜12-09）の報告額の 1 日平均: call1 $2.32 / audit + confirm $0.51 / call2 $0.24、
  計 $3.07。実額に直すと約 $4.45/日、30 日で約 $134

## 目標

実額で 30 日 $95 以下（$5 は余白）= 約 $3.17/日 = 報告額で約 $2.19/日。今より 1 日 $0.88（約 29%）減らす。

## 変更

1. **呼3（照合監査）を止める** — `[audit] enabled = false`。報告額で −$0.51/日（実額 約 −$0.74）。
   呼2 の原典照合は残る。代替は `model = "sonnet"` で、削減幅は未測定
2. **呼1 の effort を high → medium** — `[effort] call1 = "medium"`。目標まで残り報告額 −$0.37/日
   （call1 の約 16%）が要る。medium での削減幅は未測定なので、再開後 7 日の metrics で確かめる。届かなければ
   `CALL1_MAX_TURNS` を 55 → 40 に下げる
3. **課金ゲートを実額で数える** — `[billing]` に `cost_multiplier`（既定 1.0、ant では実測の 1.45）を足し、
   `billing_record` が記録額に掛ける。`--max-budget-usd` は `claude -p` の単位のままなので、call1_max_usd /
   call2_max_usd は割り戻した値を渡す
4. **月の区切りをクレジットの付与日に合わせる** — 今は暦月で集計する。`[billing]` に `cycle_start_day = 20`
   を足し、月の合計を付与日から数える。`monthly_cap_usd = 95`、`daily_cap_usd = 6`
5. 本数は今のまま（`lines_per_day = 1` + daily の wide）

1 と 2 は `config.toml` だけ。3 と 4 は `scripts/lib/billing.sh` と `scripts/lib/dr_pipeline.py` の [billing] の
契約、`config.example.toml`、テストを変える。

## 確かめ方

- 再開後 7 日: Console の日別実額と `state/api-spend.jsonl` を照合し、1 日平均が $3.17 以下か、倍率が 1.45 の
  ままかを見る。超えていれば手順 2 の max-turns に進む
- ノートの質: 呼3 を止めた後の 7 本で、呼2 の照合が直した件数（metrics）と、ソースの解決率を前の 7 本と比べる

## 失効条件

- Opus 5.5 の単価か `claude -p` の料金表が変わったら、倍率 1.45 を測り直す
- クレジットの額か付与日が変わったら、目標と `cycle_start_day` を直す

## 再開の手順

再開は付与日（20 日）以降にする。台帳の 2026-12-19 までの行は報告額のままで、倍率を掛けない。付与日より前に
再開すると、11-20〜12-19 の期間の合計を実額より約 3 割低く数える。

著者の指示（2026-12-13）で定期実行をやめ、`~/Library/LaunchAgents/com.shimomoto.daily-research.plist` を消した。
再開の予定は無い。再び回すときは、repo 直下にある同じ内容の写し（gitignore 対象）を `~/Library/LaunchAgents/` に
置いてから、enable して bootstrap する（job は `launchctl disable` で無効のままなので、enable を飛ばすと bootstrap が
失敗する）。

```bash
cp ~/MyAI_Lab/daily-research/com.shimomoto.daily-research.plist ~/Library/LaunchAgents/
launchctl enable gui/$(id -u)/com.shimomoto.daily-research
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.shimomoto.daily-research.plist
```

止めるときは `launchctl bootout gui/$(id -u)/com.shimomoto.daily-research` に続けて
`launchctl disable gui/$(id -u)/com.shimomoto.daily-research` を打つ。bootout は今の起動中だけ登録を外し、
disable が再起動後の読み込みを止める。

実行者: この repo のセッション。3・4 は Review に `/code-review medium`（課金ゲートの判定が変わる）。
