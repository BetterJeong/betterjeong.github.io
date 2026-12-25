// UI and URL language configuration. Korean remains at the existing root URL.
export const locales = ['ko', 'en', 'ja', 'zh'] as const;
export type Locale = (typeof locales)[number];
export type ForeignLocale = Exclude<Locale, 'ko'>;
export const foreignLocales = ['en', 'ja', 'zh'] as const;
export const languages = {
  ko: { label: '한국어', html: 'ko', og: 'ko_KR', date: 'ko-KR' },
  en: { label: 'English', html: 'en', og: 'en_US', date: 'en-US' },
  ja: { label: '日本語', html: 'ja', og: 'ja_JP', date: 'ja-JP' },
  zh: { label: '简体中文', html: 'zh-Hans', og: 'zh_CN', date: 'zh-CN' },
} as const;

const ko = {
  home: '홈', categories: '카테고리', tags: '태그', about: '소개', search: '검색',
  menu: '주 메뉴', language: '언어 선택', skip: '본문으로 건너뛰기', privacy: '개인정보처리방침',
  privacyFallback: '개인정보처리방침', tagline: '배우고 겪은 것들을 기록해요',
  description: 'Better Jeong의 블로그입니다. 개발 공부와 문제 해결 과정, 일상과 요즘 소식까지 배우고 겪은 것들을 기록합니다.',
  translatedOnly: '번역된 글을 모아 보고 있어요. 전체 글은 한국어 블로그에서 볼 수 있어요.',
  allOriginals: '한국어 전체 글 보기', latest: '최근 글', original: '한국어 원문',
  translationNote: 'AI의 도움으로 번역한 글입니다. 원문과 차이가 있을 수 있습니다.',
  discussion: '원문에서 댓글 보기', published: '게시', updated: '수정',
  empty: '아직 번역된 글이 없어요.', searchLoading: '검색 상자를 불러오는 중이에요.',
  searchDescription: 'Better Jeong 블로그 글 검색', toc: '목차', views: '조회',
  noTranslation: '번역 없음 · 해당 언어 홈', page: '페이지',
};
type Labels = typeof ko;
export const messages: Record<Locale, Labels> = {
  ko,
  en: {
    home: 'Home', categories: 'Categories', tags: 'Tags', about: 'About', search: 'Search',
    menu: 'Main navigation', language: 'Language', skip: 'Skip to content', privacy: 'Privacy Policy',
    privacyFallback: 'Privacy policy (Korean)', tagline: 'Notes on what I learn and experience',
    description: "Better Jeong's blog about software development, problem solving, everyday life and technology.",
    translatedOnly: 'This edition contains translated posts. The complete archive is available in Korean.',
    allOriginals: 'Browse the Korean archive', latest: 'Recent posts', original: 'Korean original',
    translationNote: 'This article was translated with AI assistance. The Korean original may differ.',
    discussion: 'Discuss on the original post', published: 'Published', updated: 'Updated',
    empty: 'No translated posts yet.', searchLoading: 'Loading search…',
    searchDescription: 'Search Better Jeong’s English posts', toc: 'Contents', views: 'Views',
    noTranslation: 'Not translated · language home', page: 'Page',
  },
  ja: {
    home: 'ホーム', categories: 'カテゴリー', tags: 'タグ', about: 'プロフィール', search: '検索',
    menu: 'メインメニュー', language: '言語を選択', skip: '本文へ移動', privacy: 'プライバシーポリシー',
    privacyFallback: 'プライバシーポリシー（韓国語）', tagline: '学んだこと・経験したことを記録します',
    description: 'Better Jeong のブログ。ソフトウェア開発、問題解決、日常、技術について記録します。',
    translatedOnly: '翻訳済みの記事を掲載しています。すべての記事は韓国語版で読めます。',
    allOriginals: '韓国語版の全記事を見る', latest: '最近の記事', original: '韓国語の原文',
    translationNote: 'この記事はAIの支援を受けて翻訳しています。韓国語の原文と異なる場合があります。',
    discussion: '原文のコメントを見る', published: '公開', updated: '更新',
    empty: '翻訳済みの記事はまだありません。', searchLoading: '検索を読み込んでいます…',
    searchDescription: 'Better Jeong の日本語記事を検索', toc: '目次', views: '閲覧',
    noTranslation: '未翻訳・言語別ホーム', page: 'ページ',
  },
  zh: {
    home: '首页', categories: '分类', tags: '标签', about: '关于我', search: '搜索',
    menu: '主导航', language: '选择语言', skip: '跳转到正文', privacy: '隐私政策',
    privacyFallback: '隐私政策（韩语）', tagline: '记录所学与所经历',
    description: 'Better Jeong 的博客，记录软件开发、解决问题的过程、日常生活与技术。',
    translatedOnly: '此版本仅展示已翻译的文章。韩语版提供全部文章。',
    allOriginals: '浏览韩语版全部文章', latest: '最新文章', original: '韩语原文',
    translationNote: '本文借助 AI 翻译，可能与韩语原文存在差异。',
    discussion: '查看原文评论', published: '发布', updated: '更新',
    empty: '暂无已翻译的文章。', searchLoading: '正在加载搜索…',
    searchDescription: '搜索 Better Jeong 的中文文章', toc: '目录', views: '浏览',
    noTranslation: '尚未翻译 · 语言首页', page: '页面',
  },
};

export const localeUrl = (locale: Locale, path = '/'): string => locale === 'ko' ? path : '/' + locale + path;
export interface Alternate { locale: Locale; href: string }
export const isForeign = (locale: Locale): locale is ForeignLocale => locale !== 'ko';
