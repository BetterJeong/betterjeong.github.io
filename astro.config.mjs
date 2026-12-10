import { defineConfig } from 'astro/config';
import { unified } from '@astrojs/markdown-remark';
import remarkMath from 'remark-math';
import rehypeKatex from 'rehype-katex';
import remarkCjkFriendly from 'remark-cjk-friendly';
import { remarkCodeLang, remarkDisplayMath, rehypeContent } from './src/lib/markdown.mjs';
import rootAssets from './src/integrations/root-assets.mjs';
import { createRequire } from 'node:module';

// 수식 스타일(CSS)은 본문을 그린 KaTeX와 같은 버전을 CDN에서 불러온다.
const fromRehypeKatex = createRequire(createRequire(import.meta.url).resolve('rehype-katex'));
const KATEX_VERSION = fromRehypeKatex('katex/package.json').version;

export default defineConfig({
  site: 'https://betterjeong.github.io',
  // 글 주소가 모두 /로 끝난다 (예: /ai/24120301/)
  trailingSlash: 'always',
  build: { format: 'directory' },
  integrations: [rootAssets()],
  markdown: {
    // 예전 블로그는 $...$, $$...$$ 수식을 MathJax로 그렸다. 이제 빌드할 때 KaTeX로 그려 둔다.
    // 한국어 강조(**굵게**) 처리, 수식, 이미지·표·광고 자리 처리
    processor: unified({
      remarkPlugins: [remarkCjkFriendly, remarkMath, remarkDisplayMath, remarkCodeLang],
      rehypePlugins: [[rehypeKatex, { strict: false }], rehypeContent],
    }),
    shikiConfig: {
      themes: { light: 'github-light', dark: 'github-dark' },
      wrap: false,
    },
  },
  vite: { define: { __KATEX_VERSION__: JSON.stringify(KATEX_VERSION) } },
  devToolbar: { enabled: false },
});
