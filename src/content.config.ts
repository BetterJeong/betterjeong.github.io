import { defineCollection } from 'astro:content';
import { glob } from 'astro/loaders';
import { z } from 'astro/zod';
import { fromKstDate } from './lib/dates';

// 날짜만 적은 값(2025-07-24)은 한국 시간 자정으로 본다 (예전 Jekyll timezone: Asia/Seoul과 같다).
const kstDate = z.coerce.date().transform(fromKstDate);

// _posts/<폴더>/YYYY-MM-DD-YYMMDDNN.md. 폴더 이름은 주소와 무관하다.
const posts = defineCollection({
  loader: glob({
    pattern: '**/*.md',
    base: './_posts',
    generateId: ({ entry }) => entry.split('/').pop()!.replace(/\.md$/, ''),
  }),
  schema: z.looseObject({
    title: z.string(),
    excerpt: z.string().optional(),
    description: z.string().optional(),
    categories: z.array(z.string()).min(1),
    // 태그 (글 아래 #태그, /tags/<태그 소문자>/). 부제(excerpt)와 따로 둔다
    tags: z.array(z.coerce.string()).optional(),
    date: kstDate,
    last_modified_at: kstDate.optional(),
    redirect_from: z.array(z.string()).optional(),
    header: z
      .looseObject({
        og_image: z.string().optional(),
        teaser: z.string().optional(),
      })
      .optional(),
    ads: z.boolean().optional(),
    published: z.boolean().optional(),
    noindex: z.boolean().optional(),
    sitemap: z.union([z.literal(false), z.looseObject({})]).optional(),
    // AI 도움을 받은 글 표시 (기록용, 화면에는 보이지 않는다)
    ai_assisted: z.boolean().optional(),
    // center면 본문을 가운데 정렬한다 (네이버 블로그처럼). 없으면 왼쪽 정렬
    align: z.enum(['left', 'center']).optional(),
  }),
});

// _pages/*.md: 소개·개인정보처리방침처럼 글이 아닌 페이지. permalink가 곧 주소다.
const pages = defineCollection({
  loader: glob({ pattern: '*.md', base: './_pages' }),
  schema: z.looseObject({
    title: z.string().default(''),
    permalink: z.string(),
    description: z.string().optional(),
    last_modified_at: kstDate.optional(),
    noindex: z.boolean().optional(),
    sitemap: z.literal(false).optional(),
    // 페이지 모양 이름 (예: resume → 소개 페이지를 이력서처럼)
    class: z.string().optional(),
  }),
});

// Translations have their own collection so legacy filename-based post IDs and URLs stay intact.
const language = z.enum(['en', 'ja', 'zh']);
const translations = defineCollection({
  loader: glob({ pattern: '**/*.md', base: './_translations/posts', generateId: ({ entry }) => entry.replace(/\.md$/, '') }),
  schema: z.object({
    lang: language,
    source_id: z.string(),
    title: z.string(),
    excerpt: z.string(),
    description: z.string(),
    tags: z.array(z.string()).default([]),
    published: z.boolean().default(false),
  }),
});
const translatedPages = defineCollection({
  loader: glob({ pattern: '*.md', base: './_translations/pages' }),
  schema: z.object({ lang: language, title: z.string(), description: z.string() }),
});
export const collections = { posts, pages, translations, translatedPages };
