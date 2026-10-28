const decimal = new Intl.NumberFormat('ko-KR', { maximumFractionDigits: 2 });
export const number = value => typeof value === 'number' && Number.isFinite(value) ? decimal.format(value) : '—';
export const signed = value => typeof value === 'number' && Number.isFinite(value) ? `${value > 0 ? '+' : ''}${number(value)}` : '—';
export function dateTime(value) {
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? '날짜 확인 필요' : new Intl.DateTimeFormat('ko-KR', { dateStyle: 'short', timeStyle: 'short' }).format(date);
}
export const siteName = value => ({ arm: '팔', leg: '다리', test_object: '시험 형상' }[value] ?? value ?? '—');
export const sideName = value => ({ left: '왼쪽', right: '오른쪽', not_applicable: '구분 없음' }[value] ?? value ?? '—');
export const methodName = value => ({ ai: 'AI 복원', surface_curvature: '표면 곡률 보완', analytic_reference: '해석적 기준값' }[value] ?? value ?? '—');
