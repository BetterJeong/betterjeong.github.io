// 날짜는 모두 한국 시간(+09:00) 기준으로 다룬다.
const KST_OFFSET_MS = 9 * 60 * 60 * 1000;
const WEEKDAYS = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

/** YAML이 UTC 자정으로 읽은 '날짜만 있는 값'을 한국 시간 자정으로 옮긴다. 시각이 있는 값은 그대로 둔다. */
export function fromKstDate(d: Date): Date {
  const dateOnly =
    d.getUTCHours() === 0 && d.getUTCMinutes() === 0 && d.getUTCSeconds() === 0 && d.getUTCMilliseconds() === 0;
  return dateOnly ? new Date(d.getTime() - KST_OFFSET_MS) : d;
}

/** 한국 시간으로 옮긴 Date (getUTC*로 읽으면 한국 시간 값이 나온다) */
function kst(d: Date): Date {
  return new Date(d.getTime() + KST_OFFSET_MS);
}

const pad = (n: number) => String(n).padStart(2, '0');

/** 2025.07.24 */
export function formatDot(d: Date): string {
  const k = kst(d);
  return `${k.getUTCFullYear()}.${pad(k.getUTCMonth() + 1)}.${pad(k.getUTCDate())}`;
}

/** 2025-07-24T00:00:00+09:00 (sitemap·구조화 데이터) */
export function formatIso(d: Date): string {
  return kst(d).toISOString().slice(0, 19) + '+09:00';
}

/** Thu, 24 Jul 2025 00:00:00 +0900 (RSS) */
export function formatRfc822(d: Date): string {
  const k = kst(d);
  return (
    `${WEEKDAYS[k.getUTCDay()]}, ${pad(k.getUTCDate())} ${MONTHS[k.getUTCMonth()]} ${k.getUTCFullYear()} ` +
    `${pad(k.getUTCHours())}:${pad(k.getUTCMinutes())}:${pad(k.getUTCSeconds())} +0900`
  );
}

export function sameDay(a: Date, b: Date): boolean {
  return formatDot(a) === formatDot(b);
}
