# Laudnote（ラウドノート）

Plaudで録った1日が、翌朝には議事録とやることになって、Googleドライブに届きます。Claudeのプラグインです。

紹介ページ：https://katayama502.github.io/plaud-raw-audio-transcribe/

## できること

1. **録る**：いつもどおりPlaudで録音します。
2. **まとまる**：前の日の録音を、Claudeが文字起こしし、議事録と「やること・依頼・相談・決まったこと」に分けます。
3. **集まる**：Googleドライブの「Laudnote」フォルダに、日付順でたまります。
4. **使う**：議事録とまとめはGoogleドキュメントなので、Geminiからも参照できます。表づくりやメールの下書き、過去の決定を探すときに使えます。

| フォルダ | 中身 | 形式 |
| --- | --- | --- |
| `3_毎日のまとめ` | 1日1枚。やること、依頼、相談、決まったこと、案件ごとの動き | Googleドキュメント |
| `2_議事録` | 会議・商談・相談・講義だけ | Googleドキュメント |
| `1_文字起こし` | 全部の録音の全文（話した人と時刻つき） | Markdown |

## はじめかた

1. [laudnote.plugin](https://katayama502.github.io/plaud-raw-audio-transcribe/laudnote.plugin) をダウンロードします。
2. Claudeの「プラグイン」を開き、「追加」から「プラグインをアップロード」を選んで、このファイルを入れます。
3. 新しい会話で「**Laudnoteをはじめる**」と言います。PlaudとGoogleドライブの接続など、残りは順に案内します。

Claude Codeでは、次の2行で追加できます。

```
/plugin marketplace add katayama502/plaud-raw-audio-transcribe
/plugin install laudnote@katayama502-plaud
```

## 無料プランでも使えます

| | Claude 無料 | Claude 有料 |
| --- | --- | --- |
| 動かし方 | 「昨日の分をまとめて」と言う | 毎朝自動 |
| 文字起こし | Plaudが作ったものを使う（Plaud無料は月300分まで） | 音声からClaudeが作る。Plaudの枠を使わない |
| 議事録・仕分け・ドライブ保存 | できる | できる |

有料プランでも、音声を取りに行けない設定のときは、Plaudの文字起こしを使う方法に自動で切り替わります。

## Geminiで使うには

Geminiの設定でGoogle Workspaceの連携をオンにし、メッセージで `@` からGoogleドライブを選びます（[Googleのヘルプ](https://support.google.com/gemini/answer/15229592?hl=ja)）。会社や学校のアカウントは、管理者の設定が要ります。Geminiでできることは、アカウントや時期によって変わります。

## 前の版を使っていた方へ

`plaud-raw-audio-transcribe`（1.1.0まで）と `plaud-daily-sort` は、Laudnoteにまとまりました。Claude Codeでは、次の順で入れ替えてください。

```
/plugin uninstall plaud-raw-audio-transcribe@katayama502-plaud
/plugin marketplace update katayama502-plaud
/plugin install laudnote@katayama502-plaud
```

Claudeのアプリでは、前のスキルを外してからLaudnoteを追加します。前の版で作った定期タスクが残っていると二重に動くので、止めてください。前に作ったファイルはそのまま残ります。

## 知っておいてください

- 話した人の聞き分けは推定です。名前や金額は、まとめの「確認してください」で確かめてください。
- フォルダには会話の全文が入ります。共有設定に気をつけてください。
- 録音には周りの人の声も入ります。録音することを、先に相手へ伝えてください。
- 音声は外部の文字起こしサービスに送りません。文字起こしの道具とモデルは、初回にPyPI・Hugging Face・GitHubから取得します。
- Plaud側の録音は読み取るだけで、変更しません。

Plaud社・Anthropic社・Google社の公式製品ではありません。PlaudとGemini、Googleドライブは、それぞれの権利者の商標です。

ライセンス：[MIT](LICENSE)
