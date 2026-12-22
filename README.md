# Plaud録音の文字起こし・議事録・自動仕分けスキル

Plaudの録音を、Plaud側でまだ文字起こししていないものも含めて**音声ファイルごと取得**し、Claudeが文字起こしして**議事録・講義ノート・メモ**にまとめるスキルです。毎朝自動で動かして、話の中から**タスクや依頼を仕分ける**こともできます。

紹介ページ：https://katayama502.github.io/plaud-raw-audio-transcribe/

## 入っているスキル

| スキル | すること |
| --- | --- |
| `plaud-raw-audio-transcribe` | 頼んだときに録音を取ってきて、文字起こしから議事録まで作る |
| `plaud-daily-sort`（1.1.0で追加） | 毎朝、前日分の録音を自動で文字起こしし、タスクなどに仕分けて残す |

## できること

- Plaudのクラウドにある録音を、期間を指定してまとめて取得（指定がなければ前日分）
- 音声をオープンソースの音声認識エンジン（faster-whisper）で文字起こし
- 録音の中身から形を選んでまとめる（会議→議事録、講義→講義ノート、1人の音声メモ→メモ）
- 議事録には決定事項・ToDo（担当・期限）・保留・次回を整理。全録音のToDoを最後に一覧で出す
- Plaudの文字起こし枠を使わない。5分未満の短い録音も対象

### 毎朝の自動仕分け（plaud-daily-sort）

1. 決めた時刻（既定は5:40）に、前日1日分の録音を取得して文字起こし。終わらなかった分は9:40と12:40にやり直す
2. 話を1件ずつに分け、**タスク・希望・要件・要確認・メモ**のどれかを付ける
3. 頼まれた話か頼んだ話か、だれの話か（本人・他の人・不明）も、分かる範囲で付ける。取引先名や依頼の段階など、自分用の印も足せる
4. Googleドライブに保存。使う人は、パソコンのObsidianにも自動で写す
5. 件数と主なタスクを通知

処理済みの録音は飛ばすので、メモは二重になりません。

## 必要なもの

1. PlaudのMCPコネクタがClaudeにつながっていること（[Plaud公式の手順](https://docs.plaud.ai/plaud-mcp-cli/mcp)）
2. Plaudアプリのクラウド同期がオンになっていること
3. コードを実行できること（Python・ffmpeg・pip。Claudeのアプリでは「コード実行」がオン）

自動仕分けには、さらに次が必要です。

- Claudeの定期タスクが使えること
- GoogleドライブのコネクタがClaudeにつながっていること
- Obsidianにも残す場合は、パソコンとClaudeがつながっていること（写す時刻に、パソコンが起きていてClaudeのアプリが開いている必要があります）

## 追加のしかた

### Claude Code

```
/plugin marketplace add katayama502/plaud-raw-audio-transcribe
/plugin install plaud-raw-audio-transcribe@katayama502-plaud
```

### Claudeのアプリ（claude.ai・デスクトップ）

1. ZIPをダウンロード（自動仕分けも使う場合は両方）
   - [plaud-raw-audio-transcribe.zip](https://katayama502.github.io/plaud-raw-audio-transcribe/plaud-raw-audio-transcribe.zip)（文字起こしと議事録）
   - [plaud-daily-sort.zip](https://katayama502.github.io/plaud-raw-audio-transcribe/plaud-daily-sort.zip)（毎朝の自動仕分け）
2. Claudeのプラグイン（またはスキル）の画面から、ZIPを1つずつアップロード（[公式ヘルプ](https://support.claude.com/en/articles/12512180-use-skills-in-claude)）

## 使い方

- 「Plaudから取ってきて」 … 前日分をまとめて議事録に
- 「まだ文字起こししてない録音を全部」 … 保存済みのノートと見比べて未処理の分だけ
- 「12月15日から19日までの録音を議事録にして」 … 期間を指定
- 「Plaudを毎朝自動で仕分けて」 … 名前・時刻・残す場所を聞いて、定期タスクを作る
- 「昨日の録音を仕分けて」 … 今すぐ1回だけ仕分ける

## 安全のために

- 文字起こしはClaudeの実行環境の中だけで行い、外部の文字起こしサービスに送りません
- 音声ファイルは処理が終わったら削除します
- 音声のダウンロードリンク（期限つき）は会話やノートに残しません
- Plaudのコネクタは読み取り専用で、Plaud側のデータは変更しません
- 自動仕分けが書き込むのは、決めたフォルダの中だけ。上書き・削除・共有の変更・だれかへの連絡はしません
- Googleドライブのフォルダには会話の全文が入ります。共有しないでください
- 録音には周りの人の声も入ります。録音することを、相手に先に伝えてください

## 構成

```
.claude-plugin/marketplace.json
plugins/plaud-raw-audio-transcribe/
  .claude-plugin/plugin.json
  skills/plaud-raw-audio-transcribe/SKILL.md
  skills/plaud-daily-sort/SKILL.md
  skills/plaud-daily-sort/references/   定期タスクの文面
docs/            紹介ページ（GitHub Pages）
```

## 注意

このスキルはPlaud社およびAnthropic社の公式製品ではありません。Plaudはその権利者の商標です。

## ライセンス

MIT
