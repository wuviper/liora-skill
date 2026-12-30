// Keep guide selection, prompt composition and all reply checks in the workspace.
window.addEventListener('load', () => {
  const page = id => document.getElementById(id);
  const frame = document.querySelector('iframe').contentDocument;
  if (!frame) {
    page('guide').textContent = 'Open the full workspace to try this example offline.';
    return;
  }
  const workspace = id => frame.getElementById(id);
  function enter(id, value) {
    workspace(id).value = value;
    workspace(id).dispatchEvent(new Event('input'));
  }
  const example = page('task').value;
  enter('lines', '2');
  enter('include', 'Room B\n36');
  enter('avoid', '18:30\n19:00');
  function build() {
    const original = page('task').value === example;
    enter('observedDate', original ? 'May 9' : '');
    page('checks').textContent = 'Two lines · Include Room B and 36 · Avoid 18:30 and 19:00 · ' + (original ? 'Compare May 9' : 'Date unchecked for custom tasks');
    enter('request', page('task').value);
    page('guide').textContent = workspace('selection').textContent;
    page('prompt').value = workspace('output').value;
    page('copy').disabled = !page('prompt').value;
    page('status').textContent = '';
    check();
  }
  function check() {
    enter('reply', page('answer').value);
    const report = workspace('report');
    page('result').dataset.ok = report.dataset.ok;
    page('result').replaceChildren(...report.cloneNode(true).childNodes);
  }
  page('copy').onclick = async () => {
    const prompt = page('prompt');
    try {
      await navigator.clipboard.writeText(prompt.value);
      page('status').textContent = 'Copied';
    } catch {
      prompt.select();
      page('status').textContent = 'Copy the selected text manually.';
    }
  };
  page('task').oninput = build;
  page('answer').oninput = check;
  for (const id of ['draft', 'revision']) {
    page(id).onclick = () => {
      page('answer').value = 'Join us for Open Studio on May 9' +
        (id === 'draft' ? ' at 18:30' : '') + '.\nRoom B has 36 seats.';
      check();
    };
  }
  build();
  document.querySelector('fieldset').disabled = false;
});
