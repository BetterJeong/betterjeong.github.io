// 사이트맵 (/sitemap.xml). 구글·네이버에 제출된 주소라 경로를 바꾸지 않는다.
// 글: lastmod = last_modified_at(없으면 작성일). 일반 페이지: 홈·소개·개인정보처리방침·카테고리·태그.
// 태그는 글이 TAG_INDEX_MIN개 이상인 것만 넣는다 (나머지는 noindex).
import type { APIRoute } from 'astro';
import { getCollection } from 'astro:content';
import {
  TAG_INDEX_MIN,
  absoluteUrl,
  categoryUrl,
  getPosts,
  listedInSitemap,
  postUrl,
  postsByCategory,
  postsByTag,
  tagUrl,
} from '../lib/posts';
import { formatIso } from '../lib/dates';
import { getTranslations, localizedRoutes } from '../lib/translations';

const entry = (loc: string, lastmod: Date, priority: string) => `
    <url>
        <loc>${absoluteUrl(loc)}</loc>
        <lastmod>${formatIso(lastmod)}</lastmod>
        <changefreq>weekly</changefreq>
        <priority>${priority}</priority>
    </url>`;

export const GET: APIRoute = async () => {
  const posts = await getPosts();
  const now = new Date();
  const newest = posts[0]?.data.date ?? now;
  const urls: string[] = posts
    .filter(listedInSitemap)
    .map((post) => entry(postUrl(post), post.data.last_modified_at ?? post.data.date, '0.5'));

  urls.push(entry('/', newest, '1.0'));
  for (const path of localizedRoutes) urls.push(entry(path, newest, '0.6'));
  for (const translation of await getTranslations()) {
    if (listedInSitemap(translation.source)) {
      urls.push(entry(translation.path, translation.source.data.last_modified_at ?? translation.source.data.date, '0.5'));
    }
  }
  for (const page of await getCollection('pages')) {
    if (page.data.sitemap === false || page.data.noindex) continue;
    urls.push(entry(page.data.permalink, page.data.last_modified_at ?? now, '0.6'));
  }
  urls.push(entry('/categories/', newest, '0.6'));
  for (const [name, list] of postsByCategory(posts)) {
    urls.push(entry(categoryUrl(name), list[0].data.date, '0.4'));
  }
  urls.push(entry('/tags/', newest, '0.4'));
  for (const [name, list] of postsByTag(posts)) {
    if (list.length >= TAG_INDEX_MIN) urls.push(entry(tagUrl(name), list[0].data.date, '0.3'));
  }

  const xml = `<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
        xsi:schemaLocation="http://www.sitemaps.org/schemas/sitemap/0.9 http://www.sitemaps.org/schemas/sitemap/0.9/sitemap.xsd"
        xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">${urls.join('')}
</urlset>
`;
  return new Response(xml, { headers: { 'Content-Type': 'application/xml; charset=utf-8' } });
};
