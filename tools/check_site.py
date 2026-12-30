"""Exercise the published UI with Chrome on loopback, without a model or npm."""
import functools
from http.server import HTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
import shutil
import subprocess
import tempfile
import threading

ROOT = Path(__file__).resolve().parents[1]
TEST = """
document.addEventListener('DOMContentLoaded', () => window.addEventListener('load', () => {
  const el = id => document.getElementById(id);
  const prompt = el('prompt').value;
  if (!prompt.includes(el('task').value) || !el('guide').textContent.includes('Writing')) return;
  el('revision').click();
  const sample = el('answer').value;
  if (!el('result').textContent.includes('Facts remain unverified')) return;
  for (const bad of [sample.replace('36','360'),sample.replace('May 9','not May 9')]) {
    el('answer').value = bad;
    el('answer').dispatchEvent(new Event('input'));
    if (el('result').dataset.ok !== 'no') return;
  }
  for (const [value,expected] of [['May 8','no'],['May 9 and May 8','no'],['9 May','yes'],['May 19','no'],['','no']]) {
    el('answer').value = sample.replace('May 9',value);
    el('answer').dispatchEvent(new Event('input'));
    if (el('result').dataset.ok !== expected) return;
  }
  el('task').value = 'Write a note to the volunteers.';
  el('task').dispatchEvent(new Event('input'));
  if (!el('prompt').value.includes(el('task').value) || el('prompt').value === prompt) return;
  el('draft').click();
  if (el('result').dataset.ok !== 'no' || !el('result').textContent.includes('18:30')) return;
  el('revision').click();
  if (el('result').dataset.ok === 'yes') document.body.dataset.test = 'passed';
}));
"""
with tempfile.TemporaryDirectory() as tmp:
    site = Path(tmp) / "liora-skill"
    shutil.copytree(ROOT / "docs", site)
    (site / "test.js").write_text(TEST, encoding="utf-8")
    page = site / "index.html"
    page.write_text(page.read_text(encoding="utf-8").replace("</body>", '<script src="test.js"></script></body>'),
                    encoding="utf-8")
    handler = functools.partial(SimpleHTTPRequestHandler, directory=tmp)
    with HTTPServer(("127.0.0.1", 0), handler) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        result = subprocess.run([
            "google-chrome", "--headless", "--disable-gpu", "--disable-background-networking",
            "--no-first-run", "--user-data-dir=" + tmp + "/profile", "--dump-dom",
            f"http://127.0.0.1:{server.server_port}/liora-skill/"
        ], stdout=subprocess.PIPE, check=True, timeout=45)
        server.shutdown()
    if b'<body data-test="passed">' not in result.stdout:
        raise SystemExit("Prompt or reply check failed")
    print("Guide, edited prompt and both sample replies verified")
