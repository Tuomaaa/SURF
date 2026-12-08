const $ = id => document.getElementById(id);
const state = {
  name: '', jawblock: '', datasets: [], episodes: [], index: 0, edits: {}, count: 0,
  frame: 0, drawn: null, picture: null, crop: false, playing: false, timer: 0,
  datasetRequest: 0, episodeRequest: 0, frameRequest: 0,
};
const historic = {
  2: [[169, 186], [311, 315]],
  3: [[140, 150], [221, 226]],
  4: [[118, 164], [258, 263]],
  5: [[87, 92], [224, 229]],
  8: [[108, 115], [196, 200]],
};
const editorButtons = ['negative', 'restore', 'add', 'exclude'];
const transportButtons = [$('play'), ...document.querySelectorAll('[data-step]')];
const current = () => state.episodes[state.index];
const isJawblock = () => state.name === state.jawblock;
const storageKey = (name = state.name) => `m1-review:v1:${name}`;

function node(tag, className, content = '') {
  const element = document.createElement(tag);
  element.className = className;
  element.textContent = content;
  return element;
}

function button(content, callback, className = '') {
  const element = node('button', className, content);
  element.type = 'button';
  element.addEventListener('click', callback);
  return element;
}

function status(message, error = false) {
  $('status').textContent = message;
  $('status').classList.toggle('error', error);
}

async function api(route, data = {}, signal) {
  const response = await fetch(`/api/${route}?${new URLSearchParams(data)}`, {signal});
  const result = await response.json();
  if (!response.ok) throw new Error(result.error || `HTTP ${response.status}`);
  return result;
}

function getRows(entry, name = state.name, edits = state.edits) {
  if (Object.hasOwn(edits, entry.ep)) return edits[entry.ep];
  return name === state.jawblock ? [] : entry.source;
}

function readEdits(name) {
  return JSON.parse(localStorage.getItem(storageKey(name)) || '{}') || {};
}

function labelKind(rows) {
  if (!rows.length) return '无接触';
  return rows.some(row => row.event === 'exclude') ? '排除' : '有接触标注';
}

function persist() {
  try {
    localStorage.setItem(storageKey(), JSON.stringify(state.edits));
    status('复核稿已保存在此浏览器。');
  } catch (error) {
    status(`无法自动保存，请导出 CSV。${error.message}`, true);
  }
}

function setRows(rows) {
  state.edits[current().ep] = rows;
  persist();
  renderList();
  renderDraft();
}

function patchRow(index, patch) {
  state.edits[current().ep] = getRows(current()).map((row, i) => i === index ? {...row, ...patch} : row);
  persist();
  renderList();
}

function renderList() {
  $('count').textContent = state.episodes.length;
  $('episodes').replaceChildren(...state.episodes.map((entry, index) => {
    const select = button(`EP ${String(entry.ep).padStart(2, '0')}`, () => selectEpisode(index), 'episode-button');
    select.setAttribute('aria-current', String(index === state.index));
    const rows = getRows(entry);
    const kind = labelKind(rows);
    const reviewed = isJawblock() || Object.hasOwn(state.edits, entry.ep);
    const hasHistory = isJawblock() && Boolean(historic[entry.ep]);
    const text = reviewed ? `${kind}${hasHistory ? ' · 有历史' : ''}` : '待复核';
    const highlight = hasHistory || JSON.stringify(entry.source) !== JSON.stringify(rows);
    select.append(node('span', `episode-state${highlight ? ' conflict' : ''}`, text));
    return select;
  }));
}

function setAvailable(available) {
  for (const element of [...transportButtons, $('position'), $('jump')]) element.disabled = !available;
}

function setEditorAvailable(available) {
  for (const id of editorButtons) $(id).disabled = !available;
}

function showMessage(message) {
  $('loading').textContent = message;
  $('loading').hidden = !message;
}

function repaint() {
  if (!state.picture) return;
  const canvas = $('frame');
  const width = canvas.width;
  const height = canvas.height;
  const context = canvas.getContext('2d');
  const image = state.picture;
  context.fillStyle = '#0f100e';
  context.fillRect(0, 0, width, height);
  if (state.crop) {
    const [left, top, cropWidth, cropHeight] = [360, 200, 680, 520];
    const scale = Math.min(width / cropWidth, height / cropHeight);
    const outWidth = cropWidth * scale;
    const outHeight = cropHeight * scale;
    const sx = image.naturalWidth / 1280;
    const sy = image.naturalHeight / 720;
    context.drawImage(image, left * sx, top * sy, cropWidth * sx, cropHeight * sy,
      (width - outWidth) / 2, (height - outHeight) / 2, outWidth, outHeight);
  } else {
    context.drawImage(image, 0, 0, width, height);
  }
}

async function seek(target) {
  if (!state.count || !Number.isInteger(target)) return;
  const frame = Math.max(0, Math.min(target, state.count - 1));
  state.frame = frame;
  $('position').value = frame;
  $('jump').value = frame;
  if (frame === state.drawn) {
    state.frameRequest++;
    return;
  }
  const request = ++state.frameRequest;
  const picture = new Image();
  picture.src = `/api/frame?${new URLSearchParams({name: state.name, ep: current().ep, frame})}`;
  try {
    await picture.decode();
    if (request !== state.frameRequest) return;
    state.drawn = frame;
    state.picture = picture;
    repaint();
    $('timecode').textContent = `FRAME ${frame} / ${state.count - 1}`;
    showMessage('');
  } catch {
    if (request !== state.frameRequest) return;
    stop();
    status(`第 ${frame} 帧读取失败。`, true);
    if (state.drawn === null) showMessage('视频帧读取失败');
  }
}

function stop() {
  state.playing = false;
  clearTimeout(state.timer);
  $('play').textContent = '播放';
  $('play').setAttribute('aria-label', '播放');
}

function jump(target) {
  stop();
  seek(target);
}

function togglePlayback() {
  if (!state.count) return;
  if (state.playing) return stop();
  state.playing = true;
  $('play').textContent = '暂停';
  $('play').setAttribute('aria-label', '暂停');
  const episode = state.episodeRequest;
  async function tick(target) {
    const start = performance.now();
    await seek(target);
    if (!state.playing || episode !== state.episodeRequest) return;
    if (state.frame === state.count - 1) return stop();
    state.timer = setTimeout(() => tick(state.frame + 1), Math.max(0, 67 - (performance.now() - start)));
  }
  tick(state.frame === state.count - 1 ? 0 : state.frame + 1);
}

function renderRanges() {
  const ranges = $('ranges');
  ranges.replaceChildren();
  const rows = current().source;
  const last = Math.max(1, state.count - 1);
  const paint = (kind, a, b) => {
    const left = Math.min(a, last);
    const right = Math.min(b, last);
    const range = node('span', `interval ${kind}`);
    range.style.left = `${left / last * 100}%`;
    range.style.width = `${Math.max(0, right - left) / last * 100}%`;
    ranges.append(range);
  };
  let onset = null;
  for (const row of rows) {
    if (row.event === 'onset') onset = row.t_b;
    if (row.event === 'release' && onset !== null && row.t_a !== null) {
      paint('contact', onset, row.t_a);
      onset = null;
    }
  }
  for (const row of rows) {
    const start = row.t_a ?? row.t_b;
    if (start !== null) paint(row.event, start, row.t_b ?? start);
  }
  const history = isJawblock() ? historic[current().ep] : null;
  if (history) {
    paint('historic-onset', ...history[0]);
    paint('historic-release', ...history[1]);
  }
}

function renderSource() {
  const entry = current();
  $('source').replaceChildren();
  if (!entry.source.length) $('source').append(node('p', 'muted', '无事件行。'));
  for (const row of entry.source) {
    const first = row.t_a ?? row.t_b;
    const line = first === null ? node('div', 'source-row') : button('', () => jump(first), 'source-row');
    const top = node('span', 'event-summary');
    top.append(node('span', `event-name ${row.event}`, row.event));
    if (first !== null) top.append(node('span', 'bounds', `${row.t_a ?? '…'} → ${row.t_b ?? '…'}`));
    line.append(top);
    if (row.note) line.append(node('span', 'event-note', row.note));
    $('source').append(line);
  }
  const points = isJawblock() ? historic[entry.ep] : null;
  $('history').hidden = !points;
  $('history').replaceChildren();
  if (points) {
    $('history').append(node('span', 'muted', '第一版标注，仅供对照'));
    for (const [i, [a, b]] of points.entries()) {
      const kind = i === 0 ? 'onset' : 'release';
      $('history').append(button(`${kind} ${a}–${b}`, () => jump(a), `historic-${kind}`));
    }
  }
}

function renderDraft() {
  const entry = current();
  const rows = getRows(entry);
  $('verdict').textContent = labelKind(rows);
  $('draft').replaceChildren();
  $('draft-hint').textContent = rows.length ? '' : '无接触的 episode 导出时没有事件行。';
  for (const [index, row] of rows.entries()) {
    const container = node('div', 'draft-row');
    const top = node('div', 'event-summary');
    top.append(node('span', `event-name ${row.event}`, row.event));
    top.append(button('删除', () => setRows(getRows(entry).filter((_, i) => i !== index)), 'delete'));
    container.append(top);
    if (row.event !== 'exclude') {
      for (const key of ['t_a', 't_b']) {
        const endpoint = node('div', 'endpoint');
        const label = node('label', '', key);
        const input = node('input', '');
        input.type = 'number';
        input.min = 0;
        input.max = entry.length - 1;
        input.step = 1;
        input.value = row[key] ?? '';
        input.id = `${row.event}-${index}-${key}`;
        label.htmlFor = input.id;
        input.addEventListener('change', () => {
          if (!input.reportValidity()) {
            input.value = getRows(entry)[index][key] ?? '';
            return;
          }
          patchRow(index, {[key]: input.value === '' ? null : input.valueAsNumber});
        });
        endpoint.append(label, input, button('用当前帧', () => {
          if (state.drawn === null) return;
          input.value = state.drawn;
          patchRow(index, {[key]: state.drawn});
        }));
        endpoint.append(button('跳转', () => {
          const value = getRows(entry)[index][key];
          if (value !== null) jump(value);
        }));
        container.append(endpoint);
      }
    }
    const note = node('input', '');
    note.type = 'text';
    note.placeholder = '备注';
    note.setAttribute('aria-label', `${row.event} 备注`);
    note.value = row.note;
    note.addEventListener('input', () => patchRow(index, {note: note.value}));
    container.append(note);
    $('draft').append(container);
  }
}

async function selectEpisode(index) {
  if (!state.episodes[index]) return;
  stop();
  state.episodeAbort?.abort();
  const controller = new AbortController();
  state.episodeAbort = controller;
  state.frameRequest++;
  const request = ++state.episodeRequest;
  state.index = index;
  state.count = 0;
  state.frame = 0;
  state.drawn = null;
  state.picture = null;
  const entry = current();
  $('episode-title').textContent = `Episode ${String(entry.ep).padStart(2, '0')} · Front camera`;
  $('timecode').textContent = '';
  $('ranges').replaceChildren();
  $('position').value = 0;
  $('jump').value = 0;
  status('');
  setAvailable(false);
  setEditorAvailable(true);
  renderList();
  renderSource();
  renderDraft();
  showMessage('读取视频帧…');
  try {
    const data = await api('episode', {name: state.name, ep: entry.ep}, controller.signal);
    if (request !== state.episodeRequest) return;
    if (!data.frames) throw new Error('没有可用的视频帧');
    state.count = data.frames;
    $('position').max = data.frames - 1;
    $('jump').max = data.frames - 1;
    renderRanges();
    setAvailable(true);
    if (data.frames !== entry.length) status(`Metadata 有 ${entry.length} 帧，视频可读 ${data.frames} 帧。`);
    await seek(0);
  } catch (error) {
    if (request === state.episodeRequest && error.name !== 'AbortError') showMessage(`视频读取失败。${error.message}`);
  }
}

async function selectDataset(name, index = 0) {
  const request = ++state.datasetRequest;
  state.episodeRequest++;
  state.frameRequest++;
  state.episodeAbort?.abort();
  stop();
  state.count = 0;
  state.episodes = [];
  setAvailable(false);
  setEditorAvailable(false);
  renderList();
  $('source').replaceChildren();
  $('draft').replaceChildren();
  $('history').hidden = true;
  $('export').disabled = true;
  $('jawblock').hidden = true;
  showMessage('读取 dataset…');
  try {
    const result = await api('dataset', {name});
    if (request !== state.datasetRequest) return;
    state.name = name;
    state.episodes = result;
    state.edits = {};
    try { state.edits = readEdits(name); }
    catch { status('旧复核稿读取失败。', true); }
    $('jawblock').hidden = !isJawblock();
    $('export').disabled = !state.episodes.length;
    if (!state.episodes.length) return showMessage('此 dataset 没有 episode。');
    await selectEpisode(index);
  } catch (error) {
    if (request === state.datasetRequest) showMessage(`Dataset 读取失败。${error.message}`);
  }
}

function validate(entry, rows) {
  if (rows.length === 1 && rows[0].event === 'exclude') return rows[0].note.trim() ? '' : '排除需要备注';
  if (rows.length % 2) return '接触区间需要成对的 onset 和 release';
  let previousEnd = null;
  for (const [i, {event, t_a, t_b}] of rows.entries()) {
    const onset = i % 2 === 0;
    if (event !== (onset ? 'onset' : 'release')) return '事件顺序应交替为 onset、release';
    if ([t_a, t_b].some(value => value !== null && (!Number.isInteger(value) || value < 0 || value >= entry.length))) return '帧号超出范围';
    if (onset && (t_b === null || (t_a === null && (i !== 0 || t_b !== 0)))) return 'onset 缺少有效端点';
    if (!onset && (t_a === null || (t_b === null && i !== rows.length - 1))) return 'release 缺少有效端点';
    if (t_a !== null && t_b !== null && t_a >= t_b) return 't_b 必须大于 t_a';
    if (previousEnd !== null && t_a < previousEnd) return '相邻事件区间重叠';
    previousEnd = t_b;
  }
  return '';
}

function csvCell(value) {
  const text = String(value ?? '');
  return /[",\r\n]/.test(text) ? `"${text.replaceAll('"', '""')}"` : text;
}

function buildCsv(name, episodes, edits) {
  const lines = ['episode_index,event,t_a_frame,t_b_frame,note'];
  for (const [index, entry] of episodes.entries()) {
    const rows = getRows(entry, name, edits);
    const issue = validate(entry, rows);
    if (issue) return {problem: {name, index, episode: entry.ep, issue}};
    for (const row of rows) lines.push([entry.ep, row.event, row.t_a, row.t_b, row.note].map(csvCell).join(','));
  }
  return {csv: `${lines.join('\r\n')}\r\n`, events: lines.length - 1};
}

async function showExportProblem({name, index, episode, issue}) {
  if (state.name !== name || !current()) {
    $('datasets').value = name;
    await selectDataset(name, index);
  } else if (state.index !== index) {
    await selectEpisode(index);
  }
  status(`${name} · Episode ${episode} · ${issue}`, true);
}

function download(filename, blob) {
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = filename;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 3000);
}

function exportCsv() {
  const {csv, events, problem} = buildCsv(state.name, state.episodes, state.edits);
  if (problem) return showExportProblem(problem);
  download(`${state.name}.csv`, new Blob([csv], {type: 'text/csv;charset=utf-8'}));
  status(`已下载当前 CSV，共 ${events} 条事件。`);
}

function crc32(bytes) {
  let crc = 0xffffffff;
  for (const byte of bytes) {
    crc ^= byte;
    for (let i = 0; i < 8; i++) crc = (crc >>> 1) ^ ((crc & 1) ? 0xedb88320 : 0);
  }
  return (crc ^ 0xffffffff) >>> 0;
}

function zipCsvFiles(files) {
  const utf8 = new TextEncoder();
  const localParts = [];
  const directoryParts = [];
  let fileOffset = 0;
  let directoryLength = 0;
  for (const {name, csv} of files) {
    const filename = utf8.encode(name);
    const payload = utf8.encode(csv);
    const checksum = crc32(payload);
    const entry = new DataView(new ArrayBuffer(30));
    entry.setUint32(0, 0x04034b50, true);
    entry.setUint16(4, 20, true); // Reader version 2.0
    entry.setUint16(6, 0x800, true); // UTF-8 names, stored without compression
    entry.setUint16(12, 33, true); // DOS date 1980-01-01
    entry.setUint32(14, checksum, true);
    entry.setUint32(18, payload.length, true);
    entry.setUint32(22, payload.length, true);
    entry.setUint16(26, filename.length, true);
    localParts.push(entry.buffer, filename, payload);

    const directoryEntry = new Uint8Array(46);
    const fields = new DataView(directoryEntry.buffer);
    fields.setUint32(0, 0x02014b50, true);
    fields.setUint16(4, 20, true);
    directoryEntry.set(new Uint8Array(entry.buffer, 4, 26), 6);
    fields.setUint32(42, fileOffset, true);
    directoryParts.push(directoryEntry, filename);
    fileOffset += entry.byteLength + filename.length + payload.length;
    directoryLength += directoryEntry.length + filename.length;
  }

  const end = new DataView(new ArrayBuffer(22));
  end.setUint32(0, 0x06054b50, true);
  end.setUint16(8, files.length, true);
  end.setUint16(10, files.length, true);
  end.setUint32(12, directoryLength, true);
  end.setUint32(16, fileOffset, true);
  return new Blob([...localParts, ...directoryParts, end.buffer], {type: 'application/zip'});
}

async function exportAll() {
  const control = $('export-all');
  control.disabled = true;
  control.textContent = '正在打包…';
  try {
    const loadedName = state.name;
    const loadedEpisodes = state.episodes;
    const edits = state.datasets.map(name => name === loadedName ? structuredClone(state.edits) : readEdits(name));
    const files = await Promise.all(state.datasets.map(async (name, index) => {
      const episodes = (name === loadedName && loadedEpisodes.length) ? loadedEpisodes : await api('dataset', {name});
      return {name: `${name}.csv`, ...buildCsv(name, episodes, edits[index])};
    }));
    const invalid = files.find(file => file.problem);
    if (invalid) return await showExportProblem(invalid.problem);
    download('m1_labels_reviewed.zip', zipCsvFiles(files));
    status(`已下载 ZIP，共 ${files.length} 份 CSV。`);
  } catch (error) {
    status(`批量导出失败。${error.message}`, true);
  } finally {
    control.textContent = '导出全部 CSV（ZIP）';
    control.disabled = false;
  }
}

$('datasets').addEventListener('change', event => selectDataset(event.target.value));
$('position').addEventListener('input', event => jump(event.target.valueAsNumber));
$('jump').addEventListener('change', event => jump(event.target.valueAsNumber));
$('play').addEventListener('click', togglePlayback);
for (const control of document.querySelectorAll('[data-step]')) {
  control.addEventListener('click', () => jump(state.frame + Number(control.dataset.step)));
}
for (const id of ['full', 'crop']) {
  $(id).addEventListener('click', () => {
    state.crop = id === 'crop';
    $('full').setAttribute('aria-pressed', String(!state.crop));
    $('crop').setAttribute('aria-pressed', String(state.crop));
    repaint();
  });
}
$('negative').addEventListener('click', () => setRows([]));
$('restore').addEventListener('click', () => setRows(structuredClone(current().source)));
$('exclude').addEventListener('click', () => setRows([{event: 'exclude', t_a: null, t_b: null, note: ''}]));
$('add').addEventListener('click', () => {
  const rows = getRows(current()).filter(row => row.event !== 'exclude');
  setRows([...rows, {event: 'onset', t_a: state.drawn, t_b: null, note: ''},
    {event: 'release', t_a: null, t_b: null, note: ''}]);
});
$('all-negative').addEventListener('click', () => {
  state.edits = Object.fromEntries(state.episodes.map(entry => [entry.ep, []]));
  persist();
  renderList();
  renderDraft();
  status(`已将 ${state.episodes.length} 个 episode 标为无接触。`);
});
$('export').addEventListener('click', exportCsv);
$('export-all').addEventListener('click', exportAll);
document.addEventListener('keydown', event => {
  if (event.target.closest('input, select, textarea') || event.ctrlKey || event.metaKey || event.altKey) return;
  if (event.code === 'Space' && !event.target.closest('button')) {
    event.preventDefault();
    togglePlayback();
  } else if (event.key === 'ArrowLeft' || event.key === 'ArrowRight') {
    event.preventDefault();
    const distance = event.shiftKey ? 10 : 1;
    jump(state.frame + (event.key === 'ArrowLeft' ? -distance : distance));
  }
});

setAvailable(false);
api('datasets').then(result => {
  state.jawblock = result.jawblock;
  if (!result.datasets.length) return showMessage('找不到带标注 CSV 的 M1 dataset。');
  state.datasets = result.datasets;
  $('export-all').disabled = false;
  $('datasets').replaceChildren(...result.datasets.map(name => new Option(name, name)));
  const first = result.datasets.includes(state.jawblock) ? state.jawblock : result.datasets[0];
  $('datasets').value = first;
  selectDataset(first);
}).catch(error => showMessage(`无法启动复核工具。${error.message}`));
