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

/**
 * - 이미지: 늦게 불러오기(loading=lazy)로 첫 화면을 빠르게
 * - 표: 가로 스크롤 상자로 감싸 모바일에서 화면이 넘치지 않게
 * - 광고 자리: 글(_posts)의 두 번째 소제목(h2) 앞에 빈 표시를 넣는다. 광고 단위 ID가 있을 때만 그 자리에 광고가 들어간다.
 *   소개·개인정보처리방침 같은 일반 페이지(_pages)에는 넣지 않는다.
 */
export function rehypeContent() {
  return (tree, file) => {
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

    const isPage = /[\\/]_pages[\\/]/.test(file?.path ?? '');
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
