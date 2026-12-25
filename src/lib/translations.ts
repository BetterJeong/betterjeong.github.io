import { getCollection, type CollectionEntry } from 'astro:content';
import { getPosts, postPath, postUrl, trimSlashes, type Post } from './posts';
import { foreignLocales, localeUrl, locales, type Alternate, type ForeignLocale } from './i18n';

export interface Translation {
  entry: CollectionEntry<'translations'>;
  source: Post;
  lang: ForeignLocale;
  path: string;
  route: string;
}
let cached: Promise<Translation[]> | undefined;
export function getTranslations(): Promise<Translation[]> {
  return cached ??= (async () => {
    const sources = new Map((await getPosts()).map((post) => [post.id, post]));
    const seen = new Set<string>();
    const result: Translation[] = [];
    for (const entry of await getCollection('translations', (entry) => entry.data.published)) {
      const source = sources.get(entry.data.source_id);
      if (!source) throw new Error('Translation source is missing or unpublished: ' + entry.id);
      const lang = entry.data.lang;
      const key = lang + ':' + source.id;
      if (seen.has(key)) throw new Error('Duplicate translation: ' + key);
      seen.add(key);
      result.push({ entry, source, lang, path: localeUrl(lang, postUrl(source)), route: trimSlashes(postPath(source)) });
    }
    return result.sort((a, b) => b.source.data.date.getTime() - a.source.data.date.getTime() || a.source.id.localeCompare(b.source.id));
  })();
}
const common = ['/', '/about/', '/categories/', '/tags/', '/search/'];
const normalize = (path: string): string => {
  let value = path;
  try { value = decodeURIComponent(path); } catch { /* keep malformed sequences as-is */ }
  const clean = trimSlashes(value);
  return clean ? '/' + clean + '/' : '/';
};
export async function getAlternates(path: string): Promise<Alternate[]> {
  const key = normalize(path);
  for (const base of common) {
    if (locales.some((locale) => normalize(localeUrl(locale, base)) === key)) {
      return locales.map((locale) => ({ locale, href: localeUrl(locale, base) }));
    }
  }
  const all = await getTranslations();
  const matched = all.find((item) => normalize(item.path) === key || normalize(postUrl(item.source)) === key);
  if (!matched) return [];
  return [
    { locale: 'ko', href: postUrl(matched.source) },
    ...all.filter((item) => item.source.id === matched.source.id).map((item) => ({ locale: item.lang, href: item.path })),
  ];
}
export type LocalKind = 'home' | 'about' | 'categories' | 'tags' | 'search' | 'post';
export interface LocalProps { lang: ForeignLocale; kind: LocalKind; translation?: Translation }
export async function localizedStaticPaths(lang: ForeignLocale): Promise<{ params: { path: string | undefined }; props: LocalProps }[]> {
  const kinds = ['home', 'about', 'categories', 'tags', 'search'] as const;
  const paths: { params: { path: string | undefined }; props: LocalProps }[] = kinds.map((kind) => ({
    params: { path: kind === 'home' ? undefined : kind }, props: { lang, kind },
  }));
  for (const translation of (await getTranslations()).filter((item) => item.lang === lang)) {
    paths.push({ params: { path: translation.route }, props: { lang, kind: 'post', translation } });
  }
  return paths;
}

export const localizedRoutes = foreignLocales.flatMap((lang) =>
  common.filter((path) => path !== '/search/').map((path) => localeUrl(lang, path)),
);
export function groupId(value: string): string {
  return 'group-' + Array.from(value.toLowerCase(), (char) => char.codePointAt(0)!.toString(16)).join('-');
}
