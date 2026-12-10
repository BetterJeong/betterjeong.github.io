import { getCollection, type CollectionEntry } from 'astro:content';
import { SITE } from '../site.config';

export type Post = CollectionEntry<'posts'>;
export type Page = CollectionEntry<'pages'>;

/* ───────── 주소 규칙 (바꾸면 안 됨) ─────────
 * 글 주소 = /<첫 번째 카테고리 소문자>/<파일 이름 끝 YYMMDDNN>/
 * 예: categories: [Operating System], 2025-07-24-25072401.md → /operating%20system/25072401/
 * 예전 Jekyll permalink(/:categories/:title/)와 같은 결과를 낸다.
 */

export const slugOf = (post: Post): string => post.id.slice(11);
export const categoryOf = (post: Post): string => post.data.categories[0];

/** 주소 한 칸으로 쓰는 카테고리 이름 (디코딩된 형태, 예: 'operating system', 'c#') */
export const categorySegment = (category: string): string => category.toLowerCase();

const encodePath = (path: string): string =>
  path
    .split('/')
    .map((part) => encodeURIComponent(part))
    .join('/');

/** 디코딩된 글 경로 (예: /operating system/25072401/) */
export const postPath = (post: Post): string => `/${categorySegment(categoryOf(post))}/${slugOf(post)}/`;

/** 링크에 쓰는 인코딩된 글 주소 (예: /operating%20system/25072401/) */
export const postUrl = (post: Post): string => encodePath(postPath(post));

export const categoryUrl = (category: string): string =>
  `/categories/${encodeURIComponent(categorySegment(category))}/`;

/** 인코딩된 경로 → 절대 주소 */
export const absoluteUrl = (path: string): string => new URL(path, SITE.url).href;

export const trimSlashes = (path: string): string => path.replace(/^\/+|\/+$/g, '');

/** 디코딩된 경로를 인코딩 (redirect_from 값 등) */
export const encodeUrlPath = encodePath;

/* ───────── 글 목록 ───────── */

let cache: Post[] | undefined;

/** 공개 글 전체, 최신순 (같은 날짜는 번호가 큰 글이 먼저) */
export async function getPosts(): Promise<Post[]> {
  if (!cache) {
    const all = await getCollection('posts', (p) => p.data.published !== false);
    cache = all.sort((a, b) => b.data.date.getTime() - a.data.date.getTime() || slugOf(b).localeCompare(slugOf(a)));
  }
  return cache;
}

export function postsByCategory(posts: Post[]): Map<string, Post[]> {
  const map = new Map<string, Post[]>();
  for (const post of posts) {
    const cat = categoryOf(post);
    if (!map.has(cat)) map.set(cat, []);
    map.get(cat)!.push(post);
  }
  return map;
}

export const listedInSitemap = (post: Post): boolean => post.data.sitemap !== false && !post.data.noindex;

/* ───────── 본문 텍스트 ───────── */

const ENTITIES: Record<string, string> = { amp: '&', lt: '<', gt: '>', quot: '"', apos: "'", nbsp: ' ', '#39': "'" };

export function htmlToText(html: string): string {
  return html
    .replace(/<script[\s\S]*?<\/script>/gi, ' ')
    .replace(/<style[\s\S]*?<\/style>/gi, ' ')
    .replace(/<math[\s\S]*?<\/math>/gi, ' ')
    .replace(/<!--[\s\S]*?-->/g, ' ')
    .replace(/<[^>]+>/g, ' ')
    .replace(/&(#x?[0-9a-f]+|[a-z]+);/gi, (m, name: string) => {
      if (name[0] === '#') {
        const code = name[1] === 'x' || name[1] === 'X' ? parseInt(name.slice(2), 16) : parseInt(name.slice(1), 10);
        return Number.isFinite(code) ? String.fromCodePoint(code) : m;
      }
      return ENTITIES[name.toLowerCase()] ?? m;
    })
    .replace(/\s+/g, ' ')
    .trim();
}

/** Liquid truncate와 같게: 길이를 넘으면 (길이 - 3)자 + 말줄임표 */
export function truncate(text: string, length: number, ellipsis = '...'): string {
  const chars = Array.from(text);
  return chars.length > length ? chars.slice(0, length - 3).join('') + ellipsis : text;
}

export const postText = (post: Post): string => htmlToText(post.rendered?.html ?? '');

/** 검색 결과·공유 미리보기 설명: description → 없으면 '짧은 부제 — 본문 앞부분' */
export function postDescription(post: Post): string {
  if (post.data.description) return post.data.description.trim();
  const body = truncate(postText(post), 130, '…');
  return post.data.excerpt ? `${post.data.excerpt.trim()} — ${body}` : body;
}

/** 한국어 기준 분당 500자 정도로 읽는다고 보고 계산 */
export const readingMinutes = (post: Post): number =>
  Math.max(1, Math.round(postText(post).replace(/\s/g, '').length / 500));

export const hasMath = (post: Post | Page): boolean => (post.rendered?.html ?? '').includes('class="katex');

/* ───────── 카테고리 색 ───────── */

const TONES = ['pink', 'teal', 'purple', 'amber', 'blue', 'green', 'coral'] as const;
export type Tone = (typeof TONES)[number];

/** 카테고리마다 늘 같은 파스텔 색 (site.config.ts의 categoryTones, 없으면 이름으로 정함) */
export function toneOf(category: string): Tone {
  const set = SITE.categoryTones[category];
  if (set && (TONES as readonly string[]).includes(set)) return set as Tone;
  let h = 0;
  for (const ch of category.toLowerCase()) h = (h * 31 + ch.codePointAt(0)!) >>> 0;
  return TONES[h % TONES.length];
}

/** 예전 카테고리 페이지 앵커(#operating-system)와 같은 id */
export const categoryAnchor = (category: string): string =>
  category
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-+|-+$/g, '');
