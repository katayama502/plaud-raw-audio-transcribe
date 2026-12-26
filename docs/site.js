document.querySelectorAll('[data-copy]').forEach((b) => {
  b.addEventListener('click', async () => {
    const el = document.getElementById(b.dataset.copy);
    try {
      await navigator.clipboard.writeText(el.textContent);
      b.textContent = 'コピーしました';
    } catch (e) {
      const r = document.createRange();
      r.selectNodeContents(el);
      const s = getSelection();
      s.removeAllRanges();
      s.addRange(r);
      b.textContent = '選択しました';
    }
    setTimeout(() => { b.textContent = 'コピー'; }, 2000);
  });
});

const share = document.getElementById('share');
if (share && navigator.share) {
  share.hidden = false;
  share.addEventListener('click', () => {
    navigator.share({ title: document.title, url: 'https://katayama502.github.io/plaud-raw-audio-transcribe/' }).catch(() => {});
  });
}
