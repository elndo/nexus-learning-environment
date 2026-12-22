import { useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { ArrowLeft, Bookmark, CheckCircle2, ExternalLink } from 'lucide-react';
import { ConceptualDiagram } from '../components/diagrams/TopologySvg';
import {
  Badge,
  Button,
  Card,
  CodeBlock,
  MockDataBanner,
  SectionHeader,
  StatusBadge,
} from '../components/ui/Primitives';
import { MOCK_LESSONS } from '../data/mockData';

export function LessonReaderPage() {
  const { slug } = useParams();
  const lesson = MOCK_LESSONS.find((l) => l.slug === slug) ?? MOCK_LESSONS[0];

  const [bookmarked, setBookmarked] = useState(false);
  const [completed, setCompleted] = useState(false);
  const [note, setNote] = useState('');
  const [selectedAnswers, setSelectedAnswers] = useState<Record<string, string>>({});

  return (
    <div>
      <Link to={`/courses/${lesson.courseSlug}`} className="mb-3 inline-flex items-center gap-1 text-xs text-sky-400 hover:underline">
        <ArrowLeft className="h-3.5 w-3.5" /> Kembali ke Course
      </Link>

      <SectionHeader
        title={lesson.title}
        subtitle={lesson.summary}
        action={
          <div className="flex flex-wrap items-center gap-2">
            <StatusBadge status={lesson.status} />
            <Button
              variant={bookmarked ? 'primary' : 'secondary'}
              onClick={() => setBookmarked((v) => !v)}
            >
              <Bookmark className="h-4 w-4" aria-hidden="true" />
              {bookmarked ? 'Bookmarked' : 'Bookmark'}
            </Button>
            <Button
              variant={completed ? 'primary' : 'secondary'}
              onClick={() => setCompleted((v) => !v)}
            >
              <CheckCircle2 className="h-4 w-4" aria-hidden="true" />
              {completed ? 'Selesai (preview)' : 'Tandai Selesai'}
            </Button>
          </div>
        }
      />

      <MockDataBanner note="Interaksi bookmark, catatan, dan status selesai pada Phase 1 hanya disimpan sementara di memori browser hingga API persistensi Phase 2–3 aktif." />

      <div className="grid gap-6 lg:grid-cols-4">
        {/* Table of Contents */}
        <aside className="lg:col-span-1">
          <Card className="sticky top-20">
            <h2 className="mb-2 text-xs font-semibold uppercase tracking-wider text-nexus-muted">
              Daftar Isi
            </h2>
            <ul className="space-y-1.5 text-sm">
              <li><a href="#objectives" className="text-nexus-muted hover:text-sky-300">Learning Objectives</a></li>
              {lesson.sections.map((sec) => (
                <li key={sec.id}>
                  <a href={`#${sec.id}`} className="text-nexus-muted hover:text-sky-300">{sec.heading}</a>
                </li>
              ))}
              <li><a href="#glossary" className="text-nexus-muted hover:text-sky-300">Glosarium ID–EN</a></li>
              <li><a href="#commands" className="text-nexus-muted hover:text-sky-300">Commands &amp; Output</a></li>
              <li><a href="#troubleshooting" className="text-nexus-muted hover:text-sky-300">Troubleshooting</a></li>
              <li><a href="#knowledge-check" className="text-nexus-muted hover:text-sky-300">Knowledge Check</a></li>
            </ul>

            <div className="mt-5 border-t border-nexus-border pt-4">
              <label htmlFor="lesson-note" className="mb-1.5 block text-xs font-semibold text-nexus-muted">
                Catatan Belajar (Preview)
              </label>
              <textarea
                id="lesson-note"
                rows={4}
                value={note}
                onChange={(e) => setNote(e.target.value)}
                placeholder="Tulis catatan pribadi untuk lesson ini..."
                className="w-full rounded-lg border border-nexus-border bg-nexus-bg p-2 text-xs text-nexus-text placeholder:text-nexus-muted/60"
              />
            </div>
          </Card>
        </aside>

        {/* Lesson body */}
        <article className="space-y-6 lg:col-span-3">
          <Card>
            <div className="flex flex-wrap gap-2 text-xs">
              <Badge tone="accent">{lesson.domain}</Badge>
              <Badge>{lesson.level}</Badge>
              <Badge>{lesson.estimatedMinutes} menit</Badge>
              <Badge>v{lesson.version}</Badge>
            </div>
            <div id="objectives" className="mt-4">
              <h2 className="text-base font-semibold">Learning Objectives</h2>
              <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-nexus-muted">
                {lesson.objectives.map((obj) => (
                  <li key={obj}>{obj}</li>
                ))}
              </ul>
            </div>
          </Card>

          <Card>
            <div className="space-y-5">
              {lesson.sections.map((sec) => (
                <section key={sec.id} id={sec.id}>
                  <h2 className="mb-2 text-lg font-semibold text-nexus-text">{sec.heading}</h2>
                  <div className="space-y-3 text-sm leading-relaxed text-nexus-muted">
                    {sec.paragraphs.map((p, idx) => (
                      <p key={idx}>{p}</p>
                    ))}
                  </div>
                </section>
              ))}
              <ConceptualDiagram kind={lesson.diagramKind} />
              <div className="rounded-lg border border-sky-500/30 bg-sky-500/10 p-3.5 text-sm text-sky-100">
                <strong className="font-semibold">Real-world context:</strong> {lesson.realWorldContext}
              </div>
            </div>
          </Card>

          <Card>
            <h2 id="glossary" className="mb-3 text-base font-semibold">Glosarium Indonesia–Inggris</h2>
            <div className="overflow-x-auto">
              <table className="w-full min-w-[480px] text-left text-sm">
                <thead className="border-b border-nexus-border text-xs text-nexus-muted">
                  <tr>
                    <th className="py-2 pr-3">Istilah Teknis</th>
                    <th className="py-2 pr-3">Padanan Indonesia</th>
                    <th className="py-2">Penjelasan</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-nexus-border/60 text-nexus-muted">
                  {lesson.glossary.map((g) => (
                    <tr key={g.term}>
                      <td className="py-2.5 pr-3 font-medium text-nexus-text">{g.term}</td>
                      <td className="py-2.5 pr-3">{g.indonesia}</td>
                      <td className="py-2.5">{g.definition}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>

          <Card>
            <h2 id="commands" className="mb-3 text-base font-semibold">Commands &amp; Expected Output</h2>
            <div className="space-y-4">
              {lesson.commands.map((cmd) => (
                <div key={cmd.title} className="space-y-1.5">
                  <div className="text-sm font-medium text-nexus-text">{cmd.title}</div>
                  <CodeBlock title={cmd.platform} code={cmd.command} />
                  <p className="text-xs text-nexus-muted">{cmd.explanation}</p>
                </div>
              ))}
              <CodeBlock title="Expected Output (referensi)" code={lesson.expectedOutput} />
            </div>
          </Card>

          <Card>
            <h2 id="troubleshooting" className="mb-3 text-base font-semibold">Troubleshooting</h2>
            <div className="space-y-3">
              {lesson.troubleshooting.map((t) => (
                <div key={t.symptom} className="rounded-lg border border-nexus-border bg-nexus-bg/70 p-3.5 text-sm">
                  <div className="font-medium text-amber-200">Gejala: {t.symptom}</div>
                  <div className="mt-1 text-xs text-nexus-muted">
                    <strong>Penyebab:</strong> {t.cause}
                  </div>
                  <div className="mt-1 text-xs text-nexus-muted">
                    <strong>Diagnosis:</strong> {t.diagnosis}
                  </div>
                  <div className="mt-1 text-xs text-emerald-300">
                    <strong>Perbaikan:</strong> {t.fix}
                  </div>
                </div>
              ))}
            </div>
            <div className="mt-4 rounded-lg border border-nexus-border bg-nexus-surface p-3.5 text-sm text-nexus-muted">
              <strong className="text-nexus-text">Latihan Praktik:</strong> {lesson.practicePrompt}
            </div>
          </Card>

          <Card>
            <h2 id="knowledge-check" className="mb-3 text-base font-semibold">Knowledge Check</h2>
            {lesson.knowledgeCheck.map((kc) => {
              const picked = selectedAnswers[kc.id];
              return (
                <div key={kc.id} className="space-y-2">
                  <p className="text-sm font-medium text-nexus-text">{kc.prompt}</p>
                  <div className="space-y-2">
                    {kc.options.map((opt) => {
                      const isPicked = picked === opt.id;
                      const style = !picked
                        ? 'border-nexus-border bg-nexus-bg/60 hover:border-sky-500/50'
                        : opt.isCorrect
                          ? 'border-emerald-500/60 bg-emerald-500/15 text-emerald-100'
                          : isPicked
                            ? 'border-rose-500/60 bg-rose-500/15 text-rose-100'
                            : 'border-nexus-border bg-nexus-bg/40 text-nexus-muted';
                      return (
                        <button
                          key={opt.id}
                          type="button"
                          onClick={() => setSelectedAnswers((prev) => ({ ...prev, [kc.id]: opt.id }))}
                          className={`w-full rounded-lg border p-3 text-left text-sm transition-colors ${style}`}
                        >
                          <div className="font-medium">{opt.text}</div>
                          {picked && (isPicked || opt.isCorrect) && (
                            <div className="mt-1 text-xs opacity-90">{opt.reason}</div>
                          )}
                        </button>
                      );
                    })}
                  </div>
                </div>
              );
            })}
          </Card>

          <Card>
            <h2 className="mb-2 text-base font-semibold">Referensi Resmi</h2>
            <ul className="space-y-1.5 text-sm">
              {lesson.references.map((ref) => (
                <li key={ref.url}>
                  <a
                    href={ref.url}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1.5 text-sky-400 hover:underline"
                  >
                    {ref.label} <ExternalLink className="h-3.5 w-3.5" aria-hidden="true" />
                  </a>
                </li>
              ))}
            </ul>
          </Card>
        </article>
      </div>
    </div>
  );
}
