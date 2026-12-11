// 글 본문(마크다운) 변환에 쓰는 작은 플러그인들.
import { visit } from 'unist-util-visit';

/** 코드 블록 언어 이름을 소문자로 (예전 Rouge는 ```Java처럼 대문자도 알아봤다) */
export function remarkCodeLang() {
  return (tree) => {
    visit(tree, 'code', (node) => {
      if (node.lang) node.lang = node.lang.toLowerCase();
    });
  };
}

/**
 * 문단 하나가 수식 하나($$...$$ 한 줄)로만 되어 있으면 가운데 정렬 수식(display)으로 바꾼다.
 * 예전 kramdown이 하던 방식과 같다. 여러 줄로 쓴 $$ 블록은 remark-math가 원래 display로 처리한다.
 */
export function remarkDisplayMath() {
  return (tree) => {
    visit(tree, 'paragraph', (node, index, parent) => {
      if (!parent || index === undefined) return;
      const kids = node.children.filter((c) => !(c.type === 'text' && !c.value.trim()));
      if (kids.length !== 1 || kids[0].type !== 'inlineMath') return;
      const value = kids[0].value;
      parent.children[index] = {
        type: 'math',
        value,
        data: {
          hName: 'pre',
          hChildren: [
            {
              type: 'element',
              tagName: 'code',
              properties: { className: ['language-math', 'math-display'] },
              children: [{ type: 'text', value }],
            },
          ],
        },
      };
    });
  };
}

const textOf = (node) =>
  node.type === 'text' ? node.value : (node.children ?? []).map(textOf).join('');
const squash = (s) => s.replace(/[^\p{L}\p{N}]/gu, '').toLowerCase();

/**
 * 글 화면 맨 위에 이미 글 제목(h1)이 있으므로 본문의 '# ...'(h1)을 정리한다. 글 파일은 그대로 둔다.
 * - 본문 첫 소제목이 h1이고 글 제목과 겹치면(예: 제목 "[운영체제 공룡책] 메인 메모리", 본문 "# 메인 메모리") 지운다.
 * - 그래도 본문에 h1이 남아 있으면(큰 단락 제목으로 쓴 글) 모든 소제목을 한 단계씩 낮춘다(h1→h2, h2→h3 …).
 */
function tidyPostHeadings(tree, title) {
  const first = tree.children.find((n) => n.type === 'element' && /^h[1-6]$/.test(n.tagName));
  const want = squash(String(title ?? ''));
  if (first?.tagName === 'h1' && want) {
    const got = squash(textOf(first));
    if (got && want.includes(got)) tree.children.splice(tree.children.indexOf(first), 1);
  }
  let hasH1 = false;
  visit(tree, 'element', (node) => {
    if (node.tagName === 'h1') hasH1 = true;
  });
  if (!hasH1) return;
  visit(tree, 'element', (node) => {
    const m = /^h([1-5])$/.exec(node.tagName);
    if (m) node.tagName = `h${Number(m[1]) + 1}`;
  });
}

/**
 * - 글(_posts)의 본문 h1 정리 (tidyPostHeadings)
 * - 이미지: 늦게 불러오기(loading=lazy)로 첫 화면을 빠르게
 * - 표: 가로 스크롤 상자로 감싸 모바일에서 화면이 넘치지 않게
 * - 광고 자리: 글(_posts)의 두 번째 소제목(h2) 앞에 빈 표시를 넣는다. 광고 단위 ID가 있을 때만 그 자리에 광고가 들어간다.
 *   소개·개인정보처리방침 같은 일반 페이지(_pages)에는 넣지 않는다.
 */
export function rehypeContent() {
  return (tree, file) => {
    const isPage = /[\\/]_pages[\\/]/.test(file?.path ?? '');
    if (!isPage) tidyPostHeadings(tree, file?.data?.astro?.frontmatter?.title);

    visit(tree, 'element', (node, index, parent) => {
      if (node.tagName === 'img') {
        node.properties ||= {};
        node.properties.loading ??= 'lazy';
        node.properties.decoding ??= 'async';
      }
      if (node.tagName === 'table' && parent && index !== undefined && parent.properties?.className?.[0] !== 'table-wrap') {
        parent.children[index] = {
          type: 'element',
          tagName: 'div',
          properties: { className: ['table-wrap'] },
          children: [node],
        };
      }
    });

    const h2s = tree.children.filter((n) => n.type === 'element' && n.tagName === 'h2');
    if (!isPage && h2s.length >= 2) {
      const at = tree.children.indexOf(h2s[1]);
      tree.children.splice(at, 0, {
        type: 'element',
        tagName: 'div',
        properties: { className: ['ad-anchor'], dataAd: 'article', ariaHidden: 'true', dataPagefindIgnore: '' },
        children: [],
      });
    }
  };
}
