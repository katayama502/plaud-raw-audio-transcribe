# Plaud録音の文字起こし・議事録スキル

Plaudの録音を、Plaud側でまだ文字起こししていないものも含めて**音声ファイルごと取得**し、Claudeが文字起こしして**議事録・講義ノート・メモ**にまとめるスキルです。

紹介ページ：https://katayama502.github.io/plaud-raw-audio-transcribe/

## できること

- Plaudのクラウドにある録音を、期間を指定してまとめて取得（指定がなければ前日分）
- 音声をオープンソースの音声認識エンジン（faster-whisper）で文字起こし
- 録音の中身から形を選んでまとめる（会議→議事録、講義→講義ノート、1人の音声メモ→メモ）
- 議事録には決定事項・ToDo（担当・期限）・保留・次回を整理。全録音のToDoを最後に一覧で出す
- Plaudの文字起こし枠を使わない。5分未満の短い録音も対象

## 必要なもの

1. PlaudのMCPコネクタがClaudeにつながっていること（[Plaud公式の手順](https://docs.plaud.ai/plaud-mcp-cli/mcp)）
2. Plaudアプリのクラウド同期がオンになっていること
3. コードを実行できること（Python・ffmpeg・pip。Claudeのアプリでは「コード実行」がオン）

## 追加のしかた

### Claude Code

```
/plugin marketplace add katayama502/plaud-raw-audio-transcribe
/plugin install plaud-raw-audio-transcribe@katayama502-plaud
```

### Claudeのアプリ（claude.ai・デスクトップ）

1. [plaud-raw-audio-transcribe.zip](https://katayama502.github.io/plaud-raw-audio-transcribe/plaud-raw-audio-transcribe.zip) をダウンロード
2. Claudeのプラグイン（またはスキル）の画面から、ZIPをアップロード（[公式ヘルプ](https://support.claude.com/en/articles/12512180-use-skills-in-claude)）

## 使い方

- 「Plaudから取ってきて」 … 前日分をまとめて議事録に
- 「まだ文字起こししてない録音を全部」 … 保存済みのノートと見比べて未処理の分だけ
- 「12月15日から19日までの録音を議事録にして」 … 期間を指定

## 安全のために

- 文字起こしはClaudeの実行環境の中だけで行い、外部の文字起こしサービスに送りません
- 音声ファイルは処理が終わったら削除します
- 音声のダウンロードリンク（期限つき）は会話やノートに残しません
- Plaudのコネクタは読み取り専用で、Plaud側のデータは変更しません

## 構成

```
.claude-plugin/marketplace.json
plugins/plaud-raw-audio-transcribe/
  .claude-plugin/plugin.json
  skills/plaud-raw-audio-transcribe/SKILL.md
docs/            紹介ページ（GitHub Pages）
```

## 注意

このスキルはPlaud社およびAnthropic社の公式製品ではありません。Plaudはその権利者の商標です。

## ライセンス

MIT
