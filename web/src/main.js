import * as api from './api.js';
import { MeshViewer } from './viewer.js';
import { number, signed, dateTime, siteName, sideName, methodName } from './format.js';

const element = id => document.getElementById(id);
const ui = Object.fromEntries(['server-state', 'upload-form', 'metadata-file', 'mesh-file', 'upload-button', 'example-button', 'upload-status', 'refresh-button', 'record-list', 'record-count', 'list-status', 'viewer', 'viewer-placeholder', 'fit-button', 'detail-status', 'metadata-detail', 'baseline-select', 'current-select', 'compare-form', 'compare-button', 'csv-button', 'compare-status', 'compare-result'].map(id => [id, element(id)]));
let records = [], selectedId = null, activeLoad = null, loadVersion = 0, comparison = null, viewer = null, comparisonVersion = 0, listVersion = 0;

function status(id, message, kind = '') { ui[id].textContent = message; ui[id].dataset.kind = kind; }
function setBusy(ids, busy) { for (const id of ids) ui[id].disabled = busy; }
function addDetails(parent, pairs, grouped = false) {
  parent.replaceChildren();
  for (const [label, value] of pairs) {
    const term = document.createElement('dt'), description = document.createElement('dd');
    term.textContent = label; description.textContent = value;
    if (grouped) { const group = document.createElement('div'); group.append(term, description); parent.append(group); }
    else parent.append(term, description);
  }
}

function renderRecords() {
  ui['record-list'].replaceChildren(); ui['record-count'].textContent = String(records.length);
  for (const record of records) {
    const item = document.createElement('li'), button = document.createElement('button');
    button.type = 'button'; button.className = 'record-button'; button.dataset.recordId = record.measurement_id;
    button.setAttribute('aria-current', String(record.measurement_id === selectedId));
    for (const [className, text] of [
      ['record-title', record.measurement_id],
      ['record-meta', `${siteName(record.body_site)} · ${sideName(record.side)} · ${record.provenance?.data_kind === 'synthetic' ? '합성 자료' : '측정 자료'}`],
      ['record-meta', dateTime(record.recorded_at)], ['record-volume', `${number(record.volume?.value)} mL`]
    ]) { const line = document.createElement('span'); line.className = className; line.textContent = text; button.append(line); }
    button.addEventListener('click', () => selectRecord(record.measurement_id)); item.append(button); ui['record-list'].append(item);
  }
  for (const id of ['baseline-select', 'current-select']) {
    const previous = ui[id].value;
    ui[id].replaceChildren(new Option('기록 선택', ''));
    for (const record of records) ui[id].append(new Option(`${record.measurement_id} · ${number(record.volume.value)} mL`, record.measurement_id));
    if (records.some(record => record.measurement_id === previous)) ui[id].value = previous;
  }
  invalidateComparison();
}

async function refreshRecords(preferredId = null) {
  const version = ++listVersion;
  ui['refresh-button'].disabled = true; status('list-status', '기록을 불러오는 중입니다.');
  try {
    const next = await api.listRecords();
    if (version !== listVersion) return;
    if (!Array.isArray(next)) throw new Error('기록 목록 응답을 확인해 주세요.');
    records = next.sort((a, b) => String(b.recorded_at).localeCompare(String(a.recorded_at)) || String(a.measurement_id).localeCompare(String(b.measurement_id)));
    renderRecords(); status('list-status', records.length ? '' : '아직 저장된 기록이 없습니다. 합성 예제로 시작할 수 있습니다.');
    const nextId = preferredId ?? (records.some(record => record.measurement_id === selectedId) ? selectedId : records[0]?.measurement_id);
    if (nextId) await selectRecord(nextId);
    else { selectedId = null; viewer?.clear(); ui['metadata-detail'].replaceChildren(); ui['viewer-placeholder'].hidden = false; ui['viewer-placeholder'].textContent = '먼저 기록을 추가해 주세요.'; ui['fit-button'].disabled = true; }
  } catch (error) { if (version === listVersion) status('list-status', error.message, 'error'); }
  finally { if (version === listVersion) ui['refresh-button'].disabled = false; }
}

async function selectRecord(id) {
  activeLoad?.abort(); activeLoad = new AbortController(); const version = ++loadVersion;
  selectedId = id;
  for (const button of ui['record-list'].querySelectorAll('button')) button.setAttribute('aria-current', String(button.dataset.recordId === id));
  status('detail-status', '형상과 측정 정보를 불러오는 중입니다.'); ui['fit-button'].disabled = true;
  viewer?.clear(); ui['metadata-detail'].replaceChildren(); ui['viewer-placeholder'].hidden = false; ui['viewer-placeholder'].textContent = '형상을 불러오는 중입니다.';
  try {
    const [record, mesh] = await Promise.all([api.getRecord(id, activeLoad.signal), api.getMesh(id, activeLoad.signal)]);
    if (version !== loadVersion) return;
    addDetails(ui['metadata-detail'], [
      ['측정 ID', record.measurement_id], ['대상 ID', record.object_id],
      ['측정 시각', dateTime(record.recorded_at)], ['부위 / 좌우', `${siteName(record.body_site)} / ${sideName(record.side)}`],
      ['관심영역', record.roi.id], ['경계 범위', `${number(record.roi.lower_mm)}–${number(record.roi.upper_mm)} mm (+Y)`],
      ['체적', `${number(record.volume.value)} mL`], ['계산 / 복원', methodName(record.reconstruction.method)],
      ['형상 파일', record.mesh.file], ['자료 구분', record.provenance.data_kind === 'synthetic' ? '합성 자료' : '측정 자료']
    ]);
    if (!viewer) throw new Error('이 환경에서 3D 화면을 사용할 수 없습니다. 메타데이터와 비교 기능은 사용할 수 있습니다.');
    viewer.show(mesh, record); ui['viewer-placeholder'].hidden = true; ui['fit-button'].disabled = false; status('detail-status', '');
  } catch (error) {
    if (error.name === 'AbortError' || version !== loadVersion) return;
    status('detail-status', error.message, 'error'); ui['viewer-placeholder'].hidden = false; ui['viewer-placeholder'].textContent = '형상을 표시하지 못했습니다.';
  }
}

function invalidateComparison() {
  comparisonVersion++; comparison = null; ui['compare-result'].hidden = true; ui['csv-button'].disabled = true;
  status('compare-status', '');
}

ui['upload-form'].addEventListener('submit', async event => {
  event.preventDefault(); const metadata = ui['metadata-file'].files[0], mesh = ui['mesh-file'].files[0];
  if (!metadata || !mesh) { status('upload-status', 'JSON과 OBJ를 모두 선택해 주세요.', 'error'); return; }
  setBusy(['upload-button', 'example-button'], true); status('upload-status', '파일을 검증하고 저장하는 중입니다.');
  try { const record = await api.saveRecord(metadata, mesh); status('upload-status', `${record.measurement_id} 기록을 저장했습니다.`, 'success'); ui['upload-form'].reset(); await refreshRecords(record.measurement_id); }
  catch (error) { status('upload-status', error.status === 409 ? `${error.message} 다른 측정 ID인지 확인해 주세요.` : error.message, 'error'); }
  finally { setBusy(['upload-button', 'example-button'], false); }
});

ui['example-button'].addEventListener('click', async () => {
  setBusy(['upload-button', 'example-button'], true); status('upload-status', '합성 예제 JSON과 OBJ를 업로드하는 중입니다.');
  let added = 0, existing = 0;
  try {
    for (const name of ['box-a', 'box-b']) {
      try { await api.importSyntheticExample(name); added++; }
      catch (error) { if (error.status === 409) existing++; else throw error; }
    }
    await refreshRecords('synthetic-box-a');
    if (records.some(record => record.measurement_id === 'synthetic-box-a') && records.some(record => record.measurement_id === 'synthetic-box-b')) {
      ui['baseline-select'].value = 'synthetic-box-a'; ui['current-select'].value = 'synthetic-box-b';
    }
    status('upload-status', `${added}개 추가 · ${existing}개는 저장되어 있던 기록입니다. 기준 1,000 mL, 비교 1,100 mL로 비교할 수 있습니다.`, 'success');
  } catch (error) { status('upload-status', `예제 불러오기 중 오류: ${error.message}`, 'error'); if (added) await refreshRecords(); }
  finally { setBusy(['upload-button', 'example-button'], false); }
});

ui['compare-form'].addEventListener('submit', async event => {
  event.preventDefault(); invalidateComparison();
  const baseline = ui['baseline-select'].value, current = ui['current-select'].value, version = comparisonVersion;
  if (!baseline || !current) { status('compare-status', '기준 기록과 비교 기록을 선택해 주세요.', 'error'); return; }
  if (baseline === current) { status('compare-status', '서로 다른 두 기록을 선택해 주세요.', 'error'); return; }
  ui['compare-button'].disabled = true; status('compare-status', '비교 조건을 확인하는 중입니다.');
  try {
    const result = await api.compareRecords(baseline, current);
    if (version !== comparisonVersion) return;
    comparison = { baseline, current, result };
    addDetails(ui['compare-result'], [['기준 체적', `${number(result.baseline_ml)} mL`], ['비교 체적', `${number(result.current_ml)} mL`], ['체적 차이', `${signed(result.delta_ml)} mL`], ['변화율', `${signed(result.percent_change)}%`]], true);
    ui['compare-result'].hidden = false; ui['csv-button'].disabled = false; status('compare-status', '같은 관심영역의 두 기록을 비교했습니다.', 'success');
  } catch (error) { if (version === comparisonVersion) status('compare-status', error.message, 'error'); }
  finally { ui['compare-button'].disabled = false; }
});

ui['csv-button'].addEventListener('click', async () => {
  if (!comparison) return;
  const selected = comparison; ui['csv-button'].disabled = true;
  try {
    const blob = await api.downloadComparison(selected.baseline, selected.current);
    const link = document.createElement('a'), url = URL.createObjectURL(blob);
    link.href = url; link.download = 'limbvolume-comparison.csv'; document.body.append(link); link.click(); link.remove(); setTimeout(() => URL.revokeObjectURL(url), 1000);
    if (comparison === selected) status('compare-status', '비교 결과 CSV를 내려받았습니다.', 'success');
  } catch (error) { status('compare-status', error.message, 'error'); }
  finally { if (comparison === selected) ui['csv-button'].disabled = false; }
});

for (const id of ['baseline-select', 'current-select']) ui[id].addEventListener('change', invalidateComparison);
ui['refresh-button'].addEventListener('click', () => refreshRecords()); ui['fit-button'].addEventListener('click', () => viewer?.fit());
ui.viewer.addEventListener('viewererror', event => status('detail-status', event.detail, 'error'));
try { viewer = new MeshViewer(ui.viewer); } catch { ui['viewer-placeholder'].textContent = '3D 화면을 사용할 수 없는 환경입니다. 기록과 비교는 확인할 수 있습니다.'; }
api.health().then(() => status('server-state', '로컬 서버 연결됨')).catch(error => status('server-state', error.message, 'error'));
await refreshRecords();
