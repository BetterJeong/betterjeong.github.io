// AdSense 판매자 확인 파일 (/ads.txt). site.config.ts의 adsense.client로 만든다.
import type { APIRoute } from 'astro';
import { SITE } from '../site.config';

export const GET: APIRoute = () => {
  const client = SITE.adsense.client;
  const body = client
    ? `google.com, ${client.replace('ca-pub-', 'pub-')}, DIRECT, f08c47fec0942fa0\n`
    : '# Google AdSense publisher ID is not configured yet (set adsense.client in src/site.config.ts).\n';
  return new Response(body, { headers: { 'Content-Type': 'text/plain; charset=utf-8' } });
};
