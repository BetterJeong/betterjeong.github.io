// 사이트 전체 설정. 예전 _config.yml이 하던 일을 여기서 한다.
// url·comments.repo는 바꾸면 검색 노출과 댓글 연결이 끊기므로 그대로 둔다 (AGENTS.md 참고).

export const SITE = {
  url: 'https://betterjeong.github.io',
  title: 'Done is better than perfect',
  name: 'Better Jeong',
  // 홈 화면 큰 제목 아래 한 줄 소개
  tagline: '배우고 겪은 것들을 기록해요',
  description:
    'Better Jeong의 블로그입니다. 개발 공부와 문제 해결 과정, 일상과 요즘 소식까지 배우고 겪은 것들을 기록합니다.',
  locale: 'ko-KR',
  logo: '/assets/images/flower_88x88.png',
  // 공유 미리보기 기본 이미지 (1200x630)
  ogImage: '/assets/images/og-default.png',

  author: {
    name: 'Better Jeong',
    avatar: '/assets/images/profile/profile_img.jpg',
    bio: 'Artificial Intelligence Engineer',
    location: 'Seoul, South Korea',
    links: [
      { label: 'GitHub', url: 'https://github.com/BetterJeong' },
      { label: 'LinkedIn', url: 'https://www.linkedin.com/in/betterjeong/' },
      { label: 'Instagram', url: 'https://instagram.com/_betterjeong' },
    ],
  },

  // utterances 댓글 저장소. 글 주소(pathname)별 이슈에 댓글이 연결되어 있다.
  comments: {
    repo: 'BetterJeong/blog-comments',
    issueTerm: 'pathname',
  },

  analytics: {
    gtag: 'G-TG87JJ91Y4',
    // 글 조회수 (GoatCounter, https://<코드>.goatcounter.com 의 <코드>). 세고, 글 화면·목록에 보여준다.
    // 비우면 조회수 관련 코드가 전혀 나오지 않는다.
    // GoatCounter 설정에서 'Allow adding visitor counts on your website'를 켜야 숫자를 읽을 수 있다.
    goatcounter: 'betterjeong',
  },

  // Google AdSense. client를 비우면 광고 관련 코드가 전혀 나오지 않는다.
  // slots는 승인 뒤 만든 광고 단위 ID. 비워 두면 그 자리에는 아무것도 나오지 않고 자동 광고만 동작한다.
  // 광고 단위 ID = 애드센스 > 광고 > 광고 단위 기준 > 디스플레이 광고(반응형)로 만든 코드의 data-ad-slot 숫자.
  // 이 자리 광고의 크기는 src/layouts/Base.astro의 <style>(ad_list·ad_article·ad_sidebar)이 정한다.
  // 이 자리에만 광고를 띄우려면 애드센스 > 광고 > 사이트 수정에서 자동 광고를 끈다(광고 단위는 그래도 나온다).
  // 특정 글에서 광고를 끄려면 front matter에 ads: false
  adsense: {
    client: 'ca-pub-8697540025602768',
    slots: {
      list: '2113912340', // 홈 목록 중간
      article: '7501970397', // 글 본문 중간 (두 번째 소제목 앞)
      sidebar: '3562725386', // 글 오른쪽 목차 아래, 홈·카테고리 목록 사이드바 아래
    },
  },

  postsPerPage: 10,

  // 카테고리 색 (pink·teal·purple·amber·blue·green·coral). 없는 카테고리는 이름으로 색이 정해진다.
  categoryTones: {
    Info: 'pink',
    Diary: 'pink',
    Education: 'pink',
    AI: 'purple',
    NLP: 'purple',
    'Operating System': 'teal',
    'Computer Architecture': 'blue',
    'Design Pattern': 'green',
    Java: 'green',
    Python: 'green',
    'C#': 'green',
    iOS: 'green',
    React: 'green',
    Algorithm: 'coral',
    Baekjoon: 'coral',
    Programmers: 'coral',
    Blog: 'amber',
  } as Record<string, string>,
} as const;
