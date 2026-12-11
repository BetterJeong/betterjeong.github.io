// 저장소 최상위 assets/ 폴더(글 이미지·카드·파비콘)를 /assets/ 주소로 그대로 내보낸다.
// 글 파일과 자동화 스크립트(make_card.py 등)가 assets/images/... 경로를 쓰고 있어서 폴더를 옮기지 않는다.
//
// 빌드가 끝나면 폴더 이름의 %XX를 실제 문자로 되돌린다.
// 예: 카테고리 C#의 글은 dist/c%23/... 로 만들어지는데, GitHub Pages는 /c%23/ 요청을 'c#' 폴더에서 찾는다.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const MIME = {
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg',
  '.gif': 'image/gif',
  '.webp': 'image/webp',
  '.svg': 'image/svg+xml',
  '.ico': 'image/x-icon',
  '.webmanifest': 'application/manifest+json',
  '.json': 'application/json',
  '.xml': 'application/xml',
  '.pdf': 'application/pdf',
  '.mp4': 'video/mp4',
};

async function decodeDirNames(dir) {
  for (const entry of await fs.promises.readdir(dir, { withFileTypes: true })) {
    if (!entry.isDirectory()) continue;
    const full = path.join(dir, entry.name);
    await decodeDirNames(full);
    if (/%[0-9A-Fa-f]{2}/.test(entry.name)) {
      const decoded = decodeURIComponent(entry.name);
      await fs.promises.rename(full, path.join(dir, decoded));
    }
  }
}

export default function rootAssets() {
  let root;
  return {
    name: 'root-assets',
    hooks: {
      'astro:config:done': ({ config }) => {
        root = fileURLToPath(config.root);
      },
      'astro:server:setup': ({ server }) => {
        const base = path.join(root, 'assets');
        server.middlewares.use((req, res, next) => {
          let url;
          try {
            url = decodeURIComponent((req.url || '').split('?')[0]);
          } catch {
            return next();
          }
          if (!url.startsWith('/assets/')) return next();
          const file = path.join(root, url);
          if (!file.startsWith(base) || !fs.existsSync(file) || fs.statSync(file).isDirectory()) return next();
          res.setHeader('Content-Type', MIME[path.extname(file).toLowerCase()] || 'application/octet-stream');
          fs.createReadStream(file).pipe(res);
        });
      },
      'astro:build:done': async ({ dir, logger }) => {
        const out = fileURLToPath(dir);
        await fs.promises.cp(path.join(root, 'assets'), path.join(out, 'assets'), { recursive: true });
        await decodeDirNames(out);
        logger.info('assets/ 복사, 폴더 이름 디코딩 완료');
      },
    },
  };
}
