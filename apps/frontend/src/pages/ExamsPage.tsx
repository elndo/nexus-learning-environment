import { useEffect, useState } from 'react';
import { Clock, Flag } from 'lucide-react';
import { Badge, Button, Card, MockDataBanner, Modal, SectionHeader } from '../components/ui/Primitives';
import { MOCK_QUESTIONS } from '../data/mockData';

export function ExamsPage() {
  const [currentIdx, setCurrentIdx] = useState(0);
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [flagged, setFlagged] = useState<Record<string, boolean>>({});
  const [remainingSec, setRemainingSec] = useState(15 * 60);
  const [confirmOpen, setConfirmOpen] = useState(false);
  const [submitted, setSubmitted] = useState(false);

  useEffect(() => {
    if (submitted) return;
    const id = window.setInterval(() => {
      setRemainingSec((s) => {
        if (s <= 1) {
          setSubmitted(true);
          return 0;
        }
        return s - 1;
      });
    }, 1000);
    return () => window.clearInterval(id);
  }, [submitted]);

  const current = MOCK_QUESTIONS[currentIdx];
  const mins = String(Math.floor(remainingSec / 60)).padStart(2, '0');
  const secs = String(remainingSec % 60).padStart(2, '0');

  const correctCount = MOCK_QUESTIONS.filter((q) => {
    const picked = answers[q.id];
    const opt = q.options.find((o) => o.id === picked);
    return opt?.isCorrect;
  }).length;
  const scorePercent = Math.round((correctCount / MOCK_QUESTIONS.length) * 100);

  function handleReset() {
    setAnswers({});
    setFlagged({});
    setCurrentIdx(0);
    setRemainingSec(15 * 60);
    setSubmitted(false);
  }

  return (
    <div>
      <SectionHeader
        title="Question Bank & Exam Engine"
        subtitle="Soal latihan original (bukan exam dump). Bahasa soal mengikuti bahasa ujian target dengan pembahasan lengkap."
        action={
          <div className="inline-flex items-center gap-2 rounded-lg border border-nexus-border bg-nexus-surface px-3 py-1.5 text-sm font-mono">
            <Clock className="h-4 w-4 text-sky-400" aria-hidden="true" />
            <span>{mins}:{secs}</span>
          </div>
        }
      />

      <MockDataBanner note="Sesi ujian Phase 1 berjalan di memori browser dengan 3 soal preview. Immutable exam snapshots & riwayat DB aktif pada Phase 3." />

      {!submitted ? (
        <div className="grid gap-6 lg:grid-cols-4">
          <Card className="lg:col-span-3">
            <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <Badge tone="accent">Soal {currentIdx + 1} / {MOCK_QUESTIONS.length}</Badge>
                <Badge>{current.objectiveCode}</Badge>
                <Badge>{current.difficulty}</Badge>
              </div>
              <Button
                variant={flagged[current.id] ? 'danger' : 'ghost'}
                onClick={() => setFlagged((prev) => ({ ...prev, [current.id]: !prev[current.id] }))}
              >
                <Flag className="h-4 w-4" aria-hidden="true" />
                {flagged[current.id] ? 'Diflag' : 'Flag'}
              </Button>
            </div>

            <p className="mb-4 text-base font-medium text-nexus-text">{current.prompt}</p>

            <div className="space-y-2.5">
              {current.options.map((opt) => {
                const selected = answers[current.id] === opt.id;
                return (
                  <button
                    key={opt.id}
                    type="button"
                    onClick={() => setAnswers((prev) => ({ ...prev, [current.id]: opt.id }))}
                    className={`w-full rounded-lg border p-3.5 text-left text-sm transition-colors ${
                      selected
                        ? 'border-sky-500 bg-sky-500/15 text-sky-100'
                        : 'border-nexus-border bg-nexus-bg/70 text-nexus-text hover:border-sky-500/50'
                    }`}
                  >
                    <span className="mr-2 font-mono font-semibold text-sky-300">{opt.label}.</span>
                    {opt.text}
                  </button>
                );
              })}
            </div>

            <div className="mt-6 flex flex-wrap items-center justify-between gap-3">
              <div className="flex gap-2">
                <Button
                  variant="secondary"
                  disabled={currentIdx === 0}
                  onClick={() => setCurrentIdx((i) => Math.max(0, i - 1))}
                >
                  Sebelumnya
                </Button>
                <Button
                  variant="secondary"
                  disabled={currentIdx === MOCK_QUESTIONS.length - 1}
                  onClick={() => setCurrentIdx((i) => Math.min(MOCK_QUESTIONS.length - 1, i + 1))}
                >
                  Berikutnya
                </Button>
              </div>
              <Button onClick={() => setConfirmOpen(true)}>Submit Ujian</Button>
            </div>
          </Card>

          <Card>
            <h2 className="mb-3 text-sm font-semibold">Navigasi Soal</h2>
            <div className="grid grid-cols-4 gap-2">
              {MOCK_QUESTIONS.map((q, i) => {
                const answered = Boolean(answers[q.id]);
                const isFlag = Boolean(flagged[q.id]);
                return (
                  <button
                    key={q.id}
                    type="button"
                    onClick={() => setCurrentIdx(i)}
                    className={`rounded-lg border py-2 text-xs font-semibold ${
                      i === currentIdx
                        ? 'border-sky-400 bg-sky-500/25 text-sky-100'
                        : isFlag
                          ? 'border-amber-500/60 bg-amber-500/15 text-amber-200'
                          : answered
                            ? 'border-emerald-500/50 bg-emerald-500/15 text-emerald-200'
                            : 'border-nexus-border bg-nexus-bg text-nexus-muted'
                    }`}
                  >
                    {i + 1}
                  </button>
                );
              })}
            </div>
            <p className="mt-3 text-xs text-nexus-muted">
              Terjawab: {Object.keys(answers).length} / {MOCK_QUESTIONS.length}
            </p>
          </Card>
        </div>
      ) : (
        <div className="space-y-5">
          <Card>
            <div className="flex flex-wrap items-center justify-between gap-4">
              <div>
                <h2 className="text-lg font-semibold">Hasil Evaluasi (Preview)</h2>
                <p className="text-sm text-nexus-muted">
                  Skor: <strong className="text-sky-300">{scorePercent}%</strong> ({correctCount} dari {MOCK_QUESTIONS.length} benar)
                </p>
              </div>
              <Button variant="secondary" onClick={handleReset}>Ulangi Simulasi</Button>
            </div>
          </Card>

          {MOCK_QUESTIONS.map((q, i) => {
            const picked = answers[q.id];
            const pickedOpt = q.options.find((o) => o.id === picked);
            const isCorrect = Boolean(pickedOpt?.isCorrect);
            return (
              <Card key={q.id}>
                <div className="mb-2 flex items-center gap-2">
                  <Badge tone={isCorrect ? 'ok' : 'danger'}>{isCorrect ? 'Benar' : 'Perlu Review'}</Badge>
                  <Badge>{q.objectiveCode}</Badge>
                </div>
                <p className="text-sm font-medium text-nexus-text">{i + 1}. {q.prompt}</p>
                <p className="mt-2 text-xs text-emerald-300">{q.explanationCorrect}</p>
                {pickedOpt && !pickedOpt.isCorrect && (
                  <p className="mt-1 text-xs text-rose-300">
                    Alasan opsi {pickedOpt.label} kurang tepat: {pickedOpt.distractorReason}
                  </p>
                )}
                <p className="mt-2 text-[11px] text-nexus-muted">Referensi: {q.reference}</p>
              </Card>
            );
          })}
        </div>
      )}

      <Modal open={confirmOpen} title="Konfirmasi Submit Ujian" onClose={() => setConfirmOpen(false)}>
        <p className="text-sm text-nexus-muted">
          Anda telah menjawab {Object.keys(answers).length} dari {MOCK_QUESTIONS.length} soal. Apakah Anda yakin ingin mengakhiri simulasi ujian dan melihat pembahasan?
        </p>
        <div className="mt-4 flex justify-end gap-2">
          <Button variant="secondary" onClick={() => setConfirmOpen(false)}>Batal</Button>
          <Button
            onClick={() => {
              setConfirmOpen(false);
              setSubmitted(true);
            }}
          >
            Ya, Submit
          </Button>
        </div>
      </Modal>
    </div>
  );
}
