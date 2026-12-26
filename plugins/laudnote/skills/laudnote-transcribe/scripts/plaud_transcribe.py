#!/usr/bin/env python3
"""Plaudの録音1件を、取得から文字起こしまで行う。音声は外部の文字起こしサービスに送らない。

  python3 -I plaud_transcribe.py --link <get_fileの結果を保存したファイル> --out <作業フォルダ> [--vocab 用語集]
      [--plaud-transcript <get_transcriptの結果> ...] [--budget 秒] [--keep-audio]

  python3 -I plaud_transcribe.py --check      音声から文字起こしできる環境かを調べる（mode: audio / simple）

終了コード  0=完了  75=時間切れ（同じコマンドをもう一度実行すると続きから）  2=リンクの期限切れ（get_fileからやり直す）  1=失敗
"""
import argparse, bisect, hashlib, importlib.util, json, os, re, shutil, subprocess, sys, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path

RATE, CHUNK, SEARCH = 16000, 600, 20            # 10分ずつ。切れ目は前後20秒でいちばん静かな所
MAX_BYTES = 2_000_000_000
MODELS = {"fast": "small", "standard": "large-v3-turbo", "best": "large-v3"}
GHOST = re.compile(r"^(ご視聴(いただき)?ありがとうございま(した|す)|チャンネル登録.{0,20}|最後までご視聴.{0,20}|字幕.{0,12}|おやすみなさい)[。!！]?$")


def say(m): print(m, flush=True)


def need(module, package):
    if importlib.util.find_spec(module) is None:
        say(f"準備: {package} を入れています（初回だけ）")
        base = [sys.executable, "-m", "pip", "install", "-q", "--disable-pip-version-check"]
        if subprocess.run(base + [package], capture_output=True).returncode:
            r = subprocess.run(base + ["--break-system-packages", package], capture_output=True, text=True)
            if r.returncode: sys.exit(f"{package} を入れられませんでした: {r.stderr.strip().splitlines()[-1][:200] if r.stderr.strip() else ''}")
        importlib.invalidate_caches()


def ffmpeg():
    p = shutil.which("ffmpeg")
    if p: return p
    need("imageio_ffmpeg", "imageio-ffmpeg")
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def allowed(url):
    u = urllib.parse.urlsplit(url); h = (u.hostname or "").lower()
    return u.scheme == "https" and h.endswith(".amazonaws.com") and "plaud" in h and u.port in (None, 443) and not u.username


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a): return None


def download(link_file, dest):
    m = re.search(r'"presigned_url"\s*:\s*"((?:[^"\\]|\\.)*)"', Path(link_file).read_text("utf-8", "replace"))
    if not m: sys.exit("音声のリンクが見つかりません。get_file の結果を保存したファイルか確かめてください")
    url = json.loads(f'"{m[1]}"')
    if not allowed(url): sys.exit("リンク先がPlaudの保管場所ではないため、止めました")
    tmp = dest.with_suffix(".part")
    try:
        with urllib.request.build_opener(NoRedirect).open(url, timeout=60) as r, open(tmp, "wb") as f:
            n = 0
            while b := r.read(1 << 20):
                n += len(b)
                if n > MAX_BYTES: sys.exit("音声が大きすぎます")
                f.write(b)
    except urllib.error.HTTPError as e:
        tmp.unlink(missing_ok=True); say(f"音声を取れませんでした（{e.code}）。リンクの期限切れなら get_file からやり直してください")
        sys.exit(2 if e.code in (400, 401, 403) else 1)
    except (urllib.error.URLError, TimeoutError):
        tmp.unlink(missing_ok=True); sys.exit("音声を取れませんでした。通信を確かめてください")
    tmp.rename(dest)


def cuts(audio, np):
    total, at, out = len(audio), 0, []
    while total - at > (CHUNK + SEARCH * 3) * RATE:
        mid = at + CHUNK * RATE; lo = mid - SEARCH * RATE
        part = audio[lo:mid + SEARCH * RATE]; w = RATE // 2
        e = np.add.reduceat(np.abs(part), np.arange(0, len(part) - w, w))
        end = lo + int(e.argmin()) * w + w // 2
        out.append((at, end)); at = end
    return out + [(at, total)]


def vocab(path):
    if not path or not Path(path).is_file(): return [], []
    words, fixes = [], []
    for l in Path(path).read_text("utf-8", "replace").splitlines():
        l = l.strip().lstrip("-・* ").strip()
        if not l or l[0] in "#>|`" : continue
        if m := re.match(r"(.{1,40}?)\s*(?:→|=>)\s*(.{1,40})$", l): fixes.append((m[1].strip(), m[2].strip())); words.append(m[2].strip())
        elif len(l) <= 40: words.append(l)
    return list(dict.fromkeys(words)), fixes


# ---------- だれが話したか ----------
VOICE = "https://github.com/k2-fsa/sherpa-onnx/releases/download/speaker-recongition-models/3dspeaker_speech_campplus_sv_zh_en_16k-common_advanced.onnx"
VOICE_SUM = "53cab20ba8f2eb2f6e2d89ecc18e88ef3222169b61b4419cbc13666744a4574b"
SAME_VOICE, MOST = .5, 1500                     # 声の近さの境目（実際の会議3本で確かめた値）と、比べる行の上限


def voice_model():
    f = Path.home() / ".cache" / "plaud-voice" / "voice.onnx"
    if f.exists() and hashlib.sha256(f.read_bytes()).hexdigest() == VOICE_SUM: return str(f)
    f.parent.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(VOICE, timeout=60) as r: b = r.read(100_000_000)
    if hashlib.sha256(b).hexdigest() != VOICE_SUM: raise ValueError("声の道具の中身が想定と違います")
    t = f.with_suffix(".part"); t.write_bytes(b); t.rename(f)
    return str(f)


def group(V, w, np):  # 声の近い行どうしを順にまとめる
    n, S, W, m = len(V), V @ V.T, w.copy(), [[i] for i in range(len(V))]
    np.fill_diagonal(S, -2)
    while n > 1:
        i, j = divmod(int(S.argmax()), n)
        if S[i, j] < SAME_VOICE: break
        x = (S[i] * W[i] + S[j] * W[j]) / (W[i] + W[j]); x[(S[i] == -2) | (S[j] == -2)] = -2
        W[i] += W[j]; m[i] += m[j]; m[j] = []
        S[i] = S[:, i] = x; S[j] = S[:, j] = -2; S[i, i] = -2
    return [g for g in m if g]


def voices(audio, rows, np):  # 1行ごとの声を比べて、話者A・Bに分ける
    need("sherpa_onnx", "sherpa-onnx==2.0.4")
    import sherpa_onnx as so
    x = so.SpeakerEmbeddingExtractor(so.SpeakerEmbeddingExtractorConfig(model=voice_model(), num_threads=os.cpu_count() or 2))
    V, D, K = [], [], []
    for i, r in enumerate(rows):
        a = np.array(audio[int(r["s"] * RATE):int(r["e"] * RATE)])
        if len(a) < .7 * RATE: continue
        a = (a / (np.sqrt((a ** 2).mean()) + 1e-6) * .05).astype(np.float32)
        q = x.create_stream(); q.accept_waveform(RATE, a); q.input_finished()
        v = np.array(x.compute(q)); V.append(v / (np.linalg.norm(v) + 1e-9)); D.append(len(a) / RATE); K.append(i)
    if len(V) < 4: return {}
    V, D = np.array(V), np.array(D)
    use = np.sort(np.argsort(-D)[:MOST]); use = use[D[use] >= 1.2]
    if len(use) < 4: return {}
    found = [[int(use[i]) for i in g] for g in group(V[use], D[use], np)]
    big = sorted((g for g in found if D[g].sum() >= max(12, .01 * D.sum()) and len(g) >= 3), key=lambda g: -D[g].sum())[:8]
    if not big: return {}
    c = np.array([(V[g] * D[g][:, None]).sum(0) for g in big]); c /= np.linalg.norm(c, axis=1, keepdims=True)
    return {K[i]: f"話者{chr(65 + int(k))}" for i, k in enumerate((V @ c.T).argmax(1))}


def plaud_voices(files):  # Plaud側の文字起こしにある話者の区切り
    out = []
    def walk(o):
        if isinstance(o, dict):
            if {"start_time", "end_time", "speaker"} <= o.keys():
                name = re.sub(r"[\[\]\n\r|]", " ", str(o["speaker"] or "")).strip()[:40]
                if name: out.append((o["start_time"] / 1000, o["end_time"] / 1000, name))
            else:
                for v in o.values(): walk(v)
        elif isinstance(o, list):
            for v in o: walk(v)
    for f in files or []:
        t = Path(f).read_text("utf-8", "replace"); m = re.search(r"^\{", t, re.M)
        if m: walk(json.JSONDecoder().raw_decode(t[m.start():])[0])
    return sorted(set(out))


def who(turns, starts, a, b):
    got = {}
    for x, y, k in turns[max(0, bisect.bisect_left(starts, a) - 12):bisect.bisect_right(starts, b)]:
        o = min(b, y) - max(a, x)
        if o > 0: got[k] = got.get(k, 0) + o
    if not got: return ""
    k = max(got, key=got.get)
    return k if got[k] >= .5 * sum(got.values()) else ""


def clock(s): s = int(s); return f"{s//3600:02d}:{s//60%60:02d}:{s%60:02d}"


def loop(t):  # 「はいはいはいはい…」のような機械の空回り
    m = re.search(r"(.{1,15}?)\1{5,}", t)
    return re.sub(r"(.{1,15}?)\1{5,}", r"\1\1", t) if m else t


def check():  # 音声から文字起こしできる環境か（外への通信が許されているか）
    ways = {"文字起こしのモデル": "https://huggingface.co/mobiuslabsgmbh/faster-whisper-large-v3-turbo/resolve/main/config.json",
            "Plaudの音声": "https://apne1-prod-plaud-content-storage.s3-accelerate.amazonaws.com/", "声の聞き分け": VOICE}
    ng = []
    for name, url in ways.items():
        try: urllib.request.urlopen(urllib.request.Request(url, method="HEAD"), timeout=20).close()
        except urllib.error.HTTPError as e:
            if name != "Plaudの音声" or e.headers.get("Server") != "AmazonS3": ng.append(name)   # 保管庫自身の「権限なし」は、届いている印
        except Exception: ng.append(name)
    say(json.dumps({"mode": "simple" if set(ng) - {"声の聞き分け"} else "audio", "blocked": ng}, ensure_ascii=False))


def main():
    if sys.argv[1:] == ["--check"]: return check()
    a = argparse.ArgumentParser()
    a.add_argument("--link"); a.add_argument("--audio"); a.add_argument("--out", required=True)
    a.add_argument("--quality", choices=MODELS, default="standard"); a.add_argument("--vocab"); a.add_argument("--language", default="ja")
    a.add_argument("--plaud-transcript", nargs="*", help="get_transcript の結果を保存したファイル（全ページ分）"); a.add_argument("--no-speakers", action="store_true"); a.add_argument("--keep-audio", action="store_true")
    a.add_argument("--budget", type=int, default=0); a.add_argument("--only-minutes", type=float, default=0)
    o = a.parse_args(); began = time.time()
    os.umask(0o077); out = Path(o.out); out.mkdir(parents=True, exist_ok=True)
    src, pcm, state = out / "audio.bin", out / "audio.f32", out / "progress.jsonl"
    done = [json.loads(l) for l in state.read_text("utf-8").splitlines()] if state.exists() else []
    if (out / "transcript.md").exists(): say("文字起こしは済んでいます"); return
    need("faster_whisper", "faster-whisper==1.2.1")
    import numpy as np
    if not pcm.exists():
        if o.audio: given = Path(o.audio)
        elif o.link:
            if not src.exists(): download(o.link, src)
            given = src
        else: sys.exit("--link か --audio が必要です")
        lim = ["-t", str(o.only_minutes * 60)] if o.only_minutes else []
        r = subprocess.run([ffmpeg(), "-v", "error", "-nostdin", "-protocol_whitelist", "file", "-i", str(given), *lim, "-f", "f32le", "-ac", "1", "-ar", str(RATE), "-y", str(pcm) + ".part"], capture_output=True, text=True)
        if r.returncode: sys.exit("音声を読めませんでした: " + r.stderr[-200:])
        os.rename(str(pcm) + ".part", pcm)
        if o.keep_audio and src.exists(): shutil.copyfile(src, out / "original_audio")
        src.unlink(missing_ok=True)
    audio = np.memmap(pcm, np.float32, "r") if pcm.stat().st_size else np.zeros(0, np.float32)
    plan = cuts(audio, np); words, fixes = vocab(o.vocab)
    say(f"長さ {clock(len(audio)/RATE)} ／ {len(plan)}区切り（済み {len(done)}）")
    if len(done) < len(plan):
        from faster_whisper import WhisperModel
        model = WhisperModel(MODELS[o.quality], device="cpu", compute_type="int8", cpu_threads=os.cpu_count() or 2)
    slow = 0
    for i in range(len(done), len(plan)):
        if o.budget and i > len(done) - 0 and time.time() - began + slow > o.budget and i > 0 and slow:
            say(f"ここまで {i}/{len(plan)}。同じコマンドをもう一度実行すると続きから進みます"); sys.exit(75)
        t0 = time.time(); s, e = plan[i]
        segs, _ = model.transcribe(np.array(audio[s:e]), language=None if o.language == "auto" else o.language, beam_size=5, vad_filter=True,
                                   vad_parameters={"min_silence_duration_ms": 700, "speech_pad_ms": 300}, condition_on_previous_text=False,
                                   hotwords="、".join(words)[:400] or None)
        rows = []
        for x in segs:
            t = loop(x.text.strip())
            if not t or (GHOST.match(t) and (x.no_speech_prob > .3 or x.avg_logprob < -.5)): continue
            if rows and rows[-1]["t"] == t and (x.avg_logprob < -.4 or s / RATE + x.start - rows[-1]["s"] < 1.0): continue
            for b, g in fixes: t = t.replace(b, g)
            rows.append({"s": round(s / RATE + x.start, 1), "e": round(s / RATE + x.end, 1), "t": t, "low": x.avg_logprob < -.5 or x.no_speech_prob > .6 or x.compression_ratio > 2.4})
        with open(state, "a", encoding="utf-8") as f: f.write(json.dumps(rows, ensure_ascii=False) + "\n")
        slow = max(slow, time.time() - t0); say(f"{i+1}/{len(plan)} 完了（{time.time()-t0:.0f}秒）")
    rows = [r for l in state.read_text("utf-8").splitlines() for r in json.loads(l)]
    low = sum(r["low"] for r in rows); turns, by_row, source = [], {}, "なし"
    if rows and not o.no_speakers:
        try: turns = plaud_voices(o.plaud_transcript)
        except (OSError, ValueError, TypeError): turns = []
        if turns: source = "Plaud"
        elif len(audio) > 20 * RATE:
            say("だれが話したかを分けています")
            try:
                by_row = voices(audio, rows, np)
                if by_row: source = "声の聞き分け（推定）"
            except Exception as e: say(f"話者は分けられませんでした（{type(e).__name__}）。文字起こしはできています")
    starts, text = [t[0] for t in turns], []
    for i, r in enumerate(rows):
        r["who"] = who(turns, starts, r["s"], r["e"]) if turns else by_row.get(i, "")
        text.append(f"[{clock(r['s'])}] {'〔?〕' if r['low'] else ''}{r['who'] + '：' if r['who'] else ''}{r['t']}\n")
    (out / "transcript.md").write_text("".join(text), "utf-8")
    share = {}
    for r in rows: share[r["who"] or "不明"] = round(share.get(r["who"] or "不明", 0) + r["e"] - r["s"])
    (out / "result.json").write_text(json.dumps({"minutes": round(len(audio) / RATE / 60, 1), "lines": len(rows), "low_confidence_lines": low, "model": MODELS[o.quality], "vocab_words": len(words), "speaker_source": source, "seconds_by_speaker": share}, ensure_ascii=False), "utf-8")
    del audio; pcm.unlink(missing_ok=True)
    say(f"完了: {len(rows)}行（聞き取りがあやしい行 {low}）→ transcript.md")


if __name__ == "__main__": main()
