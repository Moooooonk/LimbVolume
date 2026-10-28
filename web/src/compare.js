export function compareMeasurements(baseline, current) {
  for (const record of [baseline, current]) {
    if (!record || !['measurement_id', 'object_id', 'body_site', 'side'].every(field => typeof record[field] === 'string' && record[field].length)) throw new Error('기록 식별 정보를 확인해 주세요.');
    if (!record.roi || typeof record.roi.id !== 'string' || !record.roi.id || record.roi.axis !== '+Y' || !Number.isFinite(record.roi.lower_mm) || !Number.isFinite(record.roi.upper_mm) || record.roi.upper_mm <= record.roi.lower_mm) throw new Error('관심영역 경계를 확인해 주세요.');
    if (record.coordinate_system?.name !== 'roi-local' || record.coordinate_system.handedness !== 'right' || record.coordinate_system.up_axis !== '+Y') throw new Error('좌표계를 확인해 주세요.');
  }
  const fields = ['object_id', 'body_site', 'side'];
  for (const field of fields) if (baseline[field] !== current[field]) throw new Error(`비교 조건이 다릅니다: ${field}`);
  for (const field of ['id', 'axis', 'lower_mm', 'upper_mm']) if (baseline.roi?.[field] !== current.roi?.[field]) throw new Error(`관심영역이 다릅니다: ${field}`);
  for (const field of ['name', 'handedness', 'up_axis']) if (baseline.coordinate_system?.[field] !== current.coordinate_system?.[field]) throw new Error(`좌표계가 다릅니다: ${field}`);
  if (baseline.volume?.unit !== 'mL' || current.volume?.unit !== 'mL' || baseline.mesh?.unit !== 'mm' || current.mesh?.unit !== 'mm') throw new Error('단위를 확인해 주세요.');
  const before = baseline.volume.value, after = current.volume.value;
  if (!Number.isFinite(before) || before <= 0 || !Number.isFinite(after) || after <= 0) throw new Error('체적은 양수여야 합니다.');
  const delta = after - before;
  return { baseline_id: baseline.measurement_id, current_id: current.measurement_id, baseline_ml: before, current_ml: after, delta_ml: delta, percent_change: delta / before * 100 };
}

export function csvCell(value) {
  let text = String(value ?? '');
  // Spreadsheet applications may interpret leading symbols as formulae.
  if (/^(?:\s*[=+@\-]|[\t\r])/.test(text) && typeof value !== 'number') text = `'${text}`;
  return /[",\r\n]/.test(text) ? `"${text.replaceAll('"', '""')}"` : text;
}

export function comparisonCsv(result) {
  const columns = ['baseline_id', 'current_id', 'baseline_ml', 'current_ml', 'delta_ml', 'percent_change'];
  return '\uFEFF' + columns.join(',') + '\r\n' + columns.map(key => csvCell(result[key])).join(',') + '\r\n';
}
