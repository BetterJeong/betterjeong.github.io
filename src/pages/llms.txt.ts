// AI 검색·AI 도구가 사이트 구조를 쉽게 읽도록 정리한 목록 (/llms.txt)
import type { APIRoute } from 'astro';
import { SITE } from '../site.config';
import { absoluteUrl, getPosts, listedInSitemap, postUrl, postsByCategory } from '../lib/posts';

export const GET: APIRoute = async () => {
  const groups = [...postsByCategory(await getPosts()).entries()].sort((a, b) => (a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : 0));
  let out = `# ${SITE.title}\n\n> ${SITE.description}\n\n`;
  out += `- 작성자: ${SITE.author.name} (${absoluteUrl('/about/')})\n`;
  out += `- 언어: 한국어\n`;
  out += `- 전체 글 목록: ${absoluteUrl('/sitemap.xml')}\n`;
  out += `- RSS: ${absoluteUrl('/feed.xml')}\n`;
  for (const [cat, posts] of groups) {
    out += `\n## ${cat}\n\n`;
    for (const post of posts.filter(listedInSitemap)) {
      const desc = (post.data.description ?? post.data.excerpt ?? '').replace(/\s+/g, ' ').trim();
      out += `- [${post.data.title.trim()}](${absoluteUrl(postUrl(post))}): ${desc}\n`;
    }
  }
  return new Response(out, { headers: { 'Content-Type': 'text/plain; charset=utf-8' } });
};
