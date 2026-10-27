export class ApiError extends Error {
  constructor(message, status = 0) { super(message); this.name = 'ApiError'; this.status = status; }
}

export function detailMessage(detail) {
  if (typeof detail === 'string') return detail;
  if (Array.isArray(detail)) return detail.map(item => typeof item === 'string' ? item : item.msg ?? JSON.stringify(item)).join('; ');
  if (detail && typeof detail === 'object') return detail.message ?? detail.error ?? JSON.stringify(detail);
  return '요청을 처리하지 못했습니다.';
}

async function request(path, options = {}) {
  let response;
  try { response = await fetch(path, options); }
  catch (error) { if (error.name === 'AbortError') throw error; throw new ApiError('서버에 연결할 수 없습니다. 실행 상태를 확인해 주세요.'); }
  if (!response.ok) {
    let payload;
    try { payload = await response.json(); } catch { payload = null; }
    throw new ApiError(detailMessage(payload?.detail ?? payload?.message ?? `요청 오류 (${response.status})`), response.status);
  }
  return response;
}

export const health = async () => (await request('/api/health')).json();
export const listRecords = async () => (await request('/api/records')).json();
export const getRecord = async (id, signal) => (await request(`/api/records/${encodeURIComponent(id)}`, { signal })).json();
export const getMesh = async (id, signal) => (await request(`/api/records/${encodeURIComponent(id)}/mesh`, { signal })).text();
export async function saveRecord(metadataFile, meshFile) {
  const data = new FormData();
  data.append('metadata', metadataFile, metadataFile.name);
  data.append('mesh', meshFile, meshFile.name);
  return (await request('/api/records', { method: 'POST', body: data })).json();
}
export const compareRecords = async (baseline, current) => (await request(`/api/compare?${new URLSearchParams({ baseline, current })}`)).json();
export const downloadComparison = async (baseline, current) => (await request(`/api/compare.csv?${new URLSearchParams({ baseline, current })}`)).blob();

export async function importSyntheticExample(name) {
  if (!['box-a', 'box-b'].includes(name)) throw new ApiError('지원하지 않는 예제입니다.');
  const [metadata, mesh] = await Promise.all([
    request(`/examples/synthetic-box/${name}.json`), request(`/examples/synthetic-box/${name}.obj`)
  ]);
  return saveRecord(new File([await metadata.blob()], `${name}.json`, { type: 'application/json' }),
    new File([await mesh.blob()], `${name}.obj`, { type: 'text/plain' }));
}
