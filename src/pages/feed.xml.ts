// RSS (/feed.xml). 네이버 서치어드바이저·구글에 제출된 주소라 경로를 바꾸지 않는다.
import type { APIRoute } from 'astro';
import { SITE } from '../site.config';
import { absoluteUrl, categoryOf, getPosts, postText, postUrl, truncate } from '../lib/posts';
import { formatRfc822 } from '../lib/dates';

const esc = (s: string) =>
  s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#39;');

export const GET: APIRoute = async () => {
  const posts = (await getPosts()).slice(0, 10);
  const items = posts
    .map((post) => {
      const url = absoluteUrl(postUrl(post));
      const description =
        post.data.description ?? `${(post.data.excerpt ?? '').trim()} — ${truncate(postText(post), 300)}`;
      return `
    <item>
      <title>${esc(post.data.title)}</title>
      <dc:creator>${esc(SITE.author.name)}</dc:creator>
      <category>${esc(categoryOf(post))}</category>
      <description>${esc(description)}</description>
      <pubDate>${formatRfc822(post.data.date)}</pubDate>
      <link>${url}</link>
      <guid isPermaLink="true">${url}</guid>
    </item>`;
    })
    .join('');
  const xml = `<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom" xmlns:dc="http://purl.org/dc/elements/1.1/">
  <channel>
    <title>${esc(SITE.title)}</title>
    <description>${esc(SITE.description)}</description>
    <link>${SITE.url}</link>
    <language>${SITE.locale}</language>
    <atom:link href="${SITE.url}/feed.xml" rel="self" type="application/rss+xml" />
    <lastBuildDate>${posts[0] ? formatRfc822(posts[0].data.date) : ''}</lastBuildDate>${items}
  </channel>
</rss>
`;
  return new Response(xml, { headers: { 'Content-Type': 'application/rss+xml; charset=utf-8' } });
};
