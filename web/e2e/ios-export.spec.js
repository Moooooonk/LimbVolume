import { readFile, readdir } from 'node:fs/promises';
import { isAbsolute, join } from 'node:path';
import { expect, test } from '@playwright/test';

const decimal = new Intl.NumberFormat('ko-KR', { maximumFractionDigits: 2 });
const signed = value => `${value > 0 ? '+' : ''}${decimal.format(value)}`;

async function readExport(folder) {
  const names = await readdir(folder);
  const jsonNames = names.filter(name => name.endsWith('.json'));
  const objNames = names.filter(name => name.endsWith('.obj'));
  expect(jsonNames, `JSON exports in ${folder}`).toHaveLength(1);
  expect(objNames, `OBJ exports in ${folder}`).toHaveLength(1);

  const jsonPath = join(folder, jsonNames[0]);
  const objPath = join(folder, objNames[0]);
  const metadata = JSON.parse(await readFile(jsonPath, 'utf8'));
  expect(metadata.provenance.data_kind).toBe('synthetic');
  expect(metadata.mesh.file).toBe(objNames[0]);
  expect(metadata.mesh.unit).toBe('mm');
  expect(metadata.volume.unit).toBe('mL');
  expect(metadata.volume.value).toBeGreaterThan(0);
  return { jsonPath, objPath, metadata, obj: await readFile(objPath) };
}

async function upload(page, record) {
  await page.locator('#metadata-file').setInputFiles(record.jsonPath);
  await page.locator('#mesh-file').setInputFiles(record.objPath);
  const responsePromise = page.waitForResponse(response =>
    new URL(response.url()).pathname === '/api/records' && response.request().method() === 'POST');
  const button = page.locator('#upload-button');
  await button.click();
  const response = await responsePromise;
  const body = await response.text();
  expect(response.status(), body).toBe(201);
  expect(JSON.parse(body)).toEqual(record.metadata);
  await expect(page.locator('#upload-status')).toHaveText(`${record.metadata.measurement_id} 기록을 저장했습니다.`);
  await expect(button).toBeEnabled();
}

async function inspectRecord(page, record) {
  const metadata = record.metadata;
  const button = page.locator('#record-list button').filter({
    has: page.getByText(metadata.measurement_id, { exact: true })
  });
  const recordPath = `/api/records/${encodeURIComponent(metadata.measurement_id)}`;
  const detailPromise = page.waitForResponse(response => new URL(response.url()).pathname === recordPath);
  const meshPromise = page.waitForResponse(response => new URL(response.url()).pathname === `${recordPath}/mesh`);
  await button.click();
  const [detail, mesh] = await Promise.all([detailPromise, meshPromise]);
  expect(detail.status()).toBe(200);
  expect(await detail.json()).toEqual(metadata);
  expect(mesh.status()).toBe(200);
  expect(Buffer.compare(await mesh.body(), record.obj)).toBe(0);

  await expect(button).toHaveAttribute('aria-current', 'true');
  const detailPanel = page.locator('#metadata-detail');
  for (const value of [metadata.measurement_id, metadata.object_id, metadata.roi.id,
    `${decimal.format(metadata.volume.value)} mL`, metadata.mesh.file, '합성 자료']) {
    await expect(detailPanel.getByText(value, { exact: true })).toBeVisible();
  }
  await expect(page.locator('#viewer canvas')).toBeVisible();
  await expect(page.locator('#viewer-placeholder')).toBeHidden();
  await expect(page.locator('#detail-status')).toBeEmpty();
  await page.locator('#fit-button').click();
}

test('uploads iPhone exports, views both records, compares volumes and downloads CSV', async ({ page }) => {
  const directory = process.env.LIMBVOLUME_IOS_EXPORTS;
  expect(directory && isAbsolute(directory), 'Set LIMBVOLUME_IOS_EXPORTS to an absolute export directory.').toBe(true);
  const [baseline, current] = await Promise.all(['a', 'b'].map(name => readExport(join(directory, name))));
  const baselineId = baseline.metadata.measurement_id;
  const currentId = current.metadata.measurement_id;
  expect(baselineId).not.toBe(currentId);
  const baselineMl = baseline.metadata.volume.value;
  const currentMl = current.metadata.volume.value;
  expect(currentMl).not.toBe(baselineMl);
  const deltaMl = currentMl - baselineMl;
  const percentChange = deltaMl / baselineMl * 100;

  const pageErrors = [];
  page.on('pageerror', error => pageErrors.push(error.message));
  await page.goto('/');
  await expect(page.locator('#server-state')).toHaveText('로컬 서버 연결됨');
  await expect(page.locator('#record-count')).toHaveText('0');
  await upload(page, baseline);
  await upload(page, current);
  await expect(page.locator('#record-count')).toHaveText('2');

  await page.reload();
  await expect(page.locator('#record-count')).toHaveText('2');
  await expect(page.locator('#fit-button')).toBeEnabled();
  await inspectRecord(page, baseline);
  await inspectRecord(page, current);

  await page.locator('#baseline-select').selectOption(baselineId);
  await page.locator('#current-select').selectOption(currentId);
  await page.locator('#compare-button').click();
  const comparison = page.locator('#compare-result');
  await expect(comparison).toBeVisible();
  await expect(comparison.locator('dd')).toHaveText([
    `${decimal.format(baselineMl)} mL`, `${decimal.format(currentMl)} mL`,
    `${signed(deltaMl)} mL`, `${signed(percentChange)}%`
  ]);

  const downloadPromise = page.waitForEvent('download');
  await page.locator('#csv-button').click();
  const download = await downloadPromise;
  expect(download.suggestedFilename()).toBe('limbvolume-comparison.csv');
  const csv = await readFile(await download.path(), 'utf8');
  expect(csv.startsWith('\uFEFF')).toBe(true);
  const [header, row, ...remaining] = csv.slice(1).trimEnd().split(/\r?\n/);
  expect(remaining).toHaveLength(0);
  expect(header).toBe('baseline_id,current_id,baseline_ml,current_ml,delta_ml,percent_change');
  // The ID contract excludes commas and quotes, and all other fields are numeric.
  const [csvBaseline, csvCurrent, ...numbers] = row.split(',');
  expect([csvBaseline, csvCurrent]).toEqual([baselineId, currentId]);
  expect(numbers).toHaveLength(4);
  [baselineMl, currentMl, deltaMl, percentChange].forEach((value, index) => {
    expect(Number(numbers[index])).toBeCloseTo(value, 8);
  });
  await expect(page.locator('#compare-status')).toHaveText('비교 결과 CSV를 내려받았습니다.');
  expect(pageErrors).toEqual([]);

  console.log(`Browser-verified export comparison: ${baselineMl.toFixed(2)} → ${currentMl.toFixed(2)} mL, ${signed(deltaMl)} mL (${signed(percentChange)}%).`);
});
