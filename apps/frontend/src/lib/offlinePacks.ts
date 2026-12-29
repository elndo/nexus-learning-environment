/**
 * Explicit offline lesson pack manager backed by Cache API ('nexus-packs-v1').
 * Only stores public non-PII lesson packs explicitly chosen by the user.
 */

import type { Lesson } from '../types/nexus';

export const OFFLINE_PACK_CACHE = 'nexus-packs-v1';

export interface OfflinePackMeta {
  pack_id: string;
  title: string;
  domain: string;
  version: string;
  lesson_count: number;
  approx_bytes: number;
}

export interface OfflinePackBundle {
  schema_version: string;
  pack_id: string;
  title: string;
  domain: string;
  pack_version: string;
  exported_at: string;
  contains_user_data: boolean;
  lessons: Array<{
    slug: string;
    course_slug: string;
    title: string;
    summary: string;
    domain: string;
    level: Lesson['level'];
    estimated_minutes: number;
    prerequisites: string[];
    objectives: string[];
    sections: Lesson['sections'];
    glossary: Lesson['glossary'];
    real_world_context: string;
    diagram_kind: Lesson['diagramKind'];
    commands: Lesson['commands'];
    expected_output: string;
    troubleshooting: Lesson['troubleshooting'];
    practice_prompt: string;
    knowledge_check: Lesson['knowledgeCheck'];
    references: Lesson['references'];
    version: string;
    status: Lesson['status'];
  }>;
}

function packUrl(packId: string): string {
  return `/api/offline/packs/${encodeURIComponent(packId)}`;
}

export async function downloadOfflinePack(packId: string): Promise<OfflinePackBundle> {
  const resp = await fetch(packUrl(packId), { credentials: 'include' });
  if (!resp.ok) {
    throw new Error(`Gagal mengunduh offline pack (${resp.status}).`);
  }
  const bundle = (await resp.json()) as OfflinePackBundle;
  if ('caches' in globalThis) {
    const cache = await caches.open(OFFLINE_PACK_CACHE);
    await cache.put(
      packUrl(packId),
      new Response(JSON.stringify(bundle), {
        status: 200,
        headers: { 'Content-Type': 'application/json' },
      }),
    );
  }
  return bundle;
}

export async function listDownloadedPacks(): Promise<OfflinePackBundle[]> {
  if (!('caches' in globalThis)) return [];
  const cache = await caches.open(OFFLINE_PACK_CACHE);
  const requests = await cache.keys();
  const out: OfflinePackBundle[] = [];
  for (const req of requests) {
    const resp = await cache.match(req);
    if (!resp) continue;
    try {
      const data = (await resp.json()) as OfflinePackBundle;
      if (data && Array.isArray(data.lessons)) {
        out.push(data);
      }
    } catch {
      // Ignore corrupt cache entry
    }
  }
  return out;
}

export async function removeOfflinePack(packId: string): Promise<boolean> {
  if (!('caches' in globalThis)) return false;
  const cache = await caches.open(OFFLINE_PACK_CACHE);
  return cache.delete(packUrl(packId));
}

export async function clearAllOfflineCaches(): Promise<void> {
  if (!('caches' in globalThis)) return;
  await caches.delete(OFFLINE_PACK_CACHE);
}

export async function getOfflineLessonBySlug(slug: string): Promise<Lesson | null> {
  const packs = await listDownloadedPacks();
  for (const pack of packs) {
    const found = pack.lessons.find((l) => l.slug === slug);
    if (found) {
      return {
        slug: found.slug,
        courseSlug: found.course_slug,
        title: found.title,
        summary: found.summary,
        domain: found.domain,
        level: found.level,
        estimatedMinutes: found.estimated_minutes,
        prerequisites: found.prerequisites,
        objectives: found.objectives,
        sections: found.sections,
        glossary: found.glossary,
        realWorldContext: found.real_world_context,
        diagramKind: found.diagram_kind,
        commands: found.commands,
        expectedOutput: found.expected_output,
        troubleshooting: found.troubleshooting,
        practicePrompt: found.practice_prompt,
        knowledgeCheck: found.knowledge_check,
        references: found.references,
        version: found.version,
        status: found.status,
      };
    }
  }
  return null;
}
