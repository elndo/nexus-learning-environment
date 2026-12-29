import { afterEach, describe, expect, it, vi } from 'vitest';
import {
  clearAllOfflineCaches,
  downloadOfflinePack,
  getOfflineLessonBySlug,
  listDownloadedPacks,
  removeOfflinePack,
} from './offlinePacks';

function createMemoryCaches() {
  const stores = new Map<string, Map<string, Response>>();
  return {
    async open(name: string) {
      if (!stores.has(name)) stores.set(name, new Map());
      const map = stores.get(name)!;
      const norm = (key: RequestInfo | URL) => {
        const raw = typeof key === 'string' ? key : key instanceof URL ? key.toString() : key.url;
        return new URL(raw, 'http://127.0.0.1').pathname;
      };
      return {
        async put(key: RequestInfo | URL, resp: Response) {
          map.set(norm(key), resp);
        },
        async match(key: RequestInfo | URL) {
          const found = map.get(norm(key));
          return found ? found.clone() : undefined;
        },
        async keys() {
          return Array.from(map.keys()).map((u) => new Request(`http://127.0.0.1${u}`));
        },
        async delete(key: RequestInfo | URL) {
          return map.delete(norm(key));
        },
      };
    },
    async delete(name: string) {
      return stores.delete(name);
    },
  };
}

describe('offlinePacks (Phase 7A)', () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it('downloads, lists, reads offline lesson, removes, and clears packs', async () => {
    vi.stubGlobal('caches', createMemoryCaches());
    vi.stubGlobal(
      'fetch',
      vi.fn(async () =>
        new Response(
          JSON.stringify({
            schema_version: '1.0',
            pack_id: 'networking-fundamentals',
            title: 'Networking Fundamentals',
            domain: 'Network Engineering',
            pack_version: '1.0',
            exported_at: '2026-12-29T00:00:00Z',
            contains_user_data: false,
            lessons: [
              {
                slug: 'osi-tcpip-encapsulation',
                course_slug: 'networking-fundamentals',
                title: 'Offline OSI Lesson',
                summary: 'Offline summary',
                domain: 'Network Engineering',
                level: 'Beginner',
                estimated_minutes: 25,
                prerequisites: [],
                objectives: ['Obj 1'],
                sections: [{ id: 's1', heading: 'H1', paragraphs: ['P1'] }],
                glossary: [],
                real_world_context: 'Context',
                diagram_kind: 'osi-encapsulation',
                commands: [],
                expected_output: '',
                troubleshooting: [],
                practice_prompt: '',
                knowledge_check: [],
                references: [],
                version: '1.0',
                status: 'verified',
              },
            ],
          }),
          { status: 200 },
        ),
      ),
    );

    await downloadOfflinePack('networking-fundamentals');
    const packs = await listDownloadedPacks();
    expect(packs).toHaveLength(1);

    const lesson = await getOfflineLessonBySlug('osi-tcpip-encapsulation');
    expect(lesson?.title).toBe('Offline OSI Lesson');

    await removeOfflinePack('networking-fundamentals');
    expect(await listDownloadedPacks()).toHaveLength(0);

    await downloadOfflinePack('networking-fundamentals');
    await clearAllOfflineCaches();
    expect(await listDownloadedPacks()).toHaveLength(0);
  });
});
