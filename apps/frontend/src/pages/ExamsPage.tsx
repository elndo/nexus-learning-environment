import { useEffect, useState } from 'react';
import { Clock, Flag } from 'lucide-react';
import { Badge, Button, Card, MockDataBanner, Modal, ProgressBar, SectionHeader } from '../components/ui/Primitives';
import { useAuth } from '../context/AuthContext';
import { MOCK_QUESTIONS } from '../data/mockData';
import { apiRequest } from '../lib/api';

interface AttemptOption {
  label: string;
  text: string;
  is_correct?: boolean;
  distractor_reason?: string;
}

interface AttemptQuestion {
  code: string;
  objective_code: string;
  difficulty: string;
  prompt: string;
  options: AttemptOption[];
  selected_labels: string[];
  is_flagged: boolean;
  is_correct?: boolean;
  explanation_correct?: string;
  reference_note?: string;
}

interface AttemptData {
  attempt_id: number;
  exam_title: string;
  status: string;
  expires_at: string;
  score_percent: number | null;
  passed: boolean | null;
  questions: AttemptQuestion[];
  objective_analytics: { objective_code: string; correct: number; total: number; accuracy_percent: number }[];
}

interface HistoryRow {
  attempt_id: number;
  exam_title: string;
  status: string;
  score_percent: number | null;
  passed: boolean | null;
  started_at: string;
}

export function ExamsPage() {
  const { user, backendOnline } = useAuth();
  const [currentIdx, setCurrentIdx] = useState(0);
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [flagged, setFlagged] = useState<Record<string, boolean>>({});
  const [remainingSec, setRemainingSec] = useState(15 * 60);
  const [confirmOpen, setConfirmOpen] = useState(false);
  const [submitted, setSubmitted] = useState(false);

  // Live backend exam state
  const [liveAttempt, setLiveAttempt] = useState<AttemptData | null>(null);
  const [history, setHistory] = useState<HistoryRow[]>([]);

  useEffect(() => {
    if (!user || !backendOnline) return;
    apiRequest<HistoryRow[]>('/api/exams/history')
      .then(setHistory)
      .catch(() => {});
  }, [user, backendOnline, submitted]);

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

  async function startLiveExam() {
    const attempt = await apiRequest<AttemptData>('/api/exams/nexus-foundations-mock/attempts', {
      method: 'POST',
    });
    setLiveAttempt(attempt);
    setAnswers({});
    setFlagged({});
    setCurrentIdx(0);
    setSubmitted(false);
    const msLeft = Math.max(60000, new Date(attempt.expires_at).getTime() - Date.now());
    setRemainingSec(Math.floor(msLeft / 1000));
  }

  async function selectAnswer(code: string, labelOrId: string) {
    setAnswers((prev) => ({ ...prev, [code]: labelOrId }));
    if (liveAttempt && liveAttempt.status === 'in_progress') {
      await apiRequest(`/api/attempts/${liveAttempt.attempt_id}/answers`, {
        method: 'PATCH',
        body: JSON.stringify({
          question_code: code,
          selected_labels: [labelOrId],
          is_flagged: Boolean(flagged[code]),
        }),
      });
    }
  }

  async function toggleFlag(code: string) {
    const next = !flagged[code];
    setFlagged((prev) => ({ ...prev, [code]: next }));
    if (liveAttempt && liveAttempt.status === 'in_progress') {
      await apiRequest(`/api/attempts/${liveAttempt.attempt_id}/answers`, {
        method: 'PATCH',
        body: JSON.stringify({
          question_code: code,
          selected_labels: answers[code] ? [answers[code]] : [],
          is_flagged: next,
        }),
      });
    }
  }

  async function finalizeSubmit() {
    setConfirmOpen(false);
    if (liveAttempt && liveAttempt.status === 'in_progress') {
      const graded = await apiRequest<AttemptData>(`/api/attempts/${liveAttempt.attempt_id}/submit`, {
        method: 'POST',
      });
      setLiveAttempt(graded);
    }
    setSubmitted(true);
  }

  const mins = String(Math.floor(remainingSec / 60)).padStart(2, '0');
  const secs = String(remainingSec % 60).padStart(2, '0');

  // Unified rendering for live snapshot vs offline preview
  const isLiveMode = Boolean(liveAttempt);
  const questions = isLiveMode
    ? liveAttempt!.questions.map((q) => ({
        id: q.code,
        objectiveCode: q.objective_code,
        difficulty: q.difficulty,
        prompt: q.prompt,
        options: q.options.map((o) => ({
          id: o.label,
          label: o.label,
          text: o.text,
          isCorrect: Boolean(o.is_correct),
          distractorReason: o.distractor_reason ?? '',
        })),
        explanationCorrect: q.explanation_correct ?? '',
        reference: q.reference_note ?? '',
      }))
    : MOCK_QUESTIONS;

  const current = questions[currentIdx] ?? questions[0];
  const correctCount = isLiveMode
    ? liveAttempt!.questions.filter((q) => q.is_correct).length
    : MOCK_QUESTIONS.filter((q) => q.options.find((o) => o.id === answers[q.id])?.isCorrect).length;
  const scorePercent =
    isLiveMode && liveAttempt!.score_percent !== null
      ? liveAttempt!.score_percent
      : Math.round((correctCount / questions.length) * 100);

  return (
    <div>
      <SectionHeader
        title="Question Bank & Exam Engine"
        subtitle="Soal latihan original (bukan exam dump) dengan immutable snapshot saat ujian dimulai."
        action={
          <div className="flex items-center gap-2">
            {user && backendOnline && !isLiveMode && (
              <Button onClick={() => void startLiveExam()}>Mulai Ujian Snapshot (DB)</Button>
            )}
            <div className="inline-flex items-center gap-2 rounded-lg border border-nexus-border bg-nexus-surface px-3 py-1.5 text-sm font-mono">
              <Clock className="h-4 w-4 text-sky-400" aria-hidden="true" />
              <span>{mins}:{secs}</span>
            </div>
          </div>
        }
      />

      {!isLiveMode && (
        <MockDataBanner note="Sesi ini berjalan dalam mode preview offline. Login dengan backend aktif lalu klik 'Mulai Ujian Snapshot (DB)' untuk penyimpanan riwayat & analitik objective." />
      )}

      {!submitted ? (
        <div className="grid gap-6 lg:grid-cols-4">
          <Card className="lg:col-span-3">
            <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <Badge tone="accent">Soal {currentIdx + 1} / {questions.length}</Badge>
                <Badge>{current.objectiveCode}</Badge>
                <Badge>{current.difficulty}</Badge>
              </div>
              <Button
                variant={flagged[current.id] ? 'danger' : 'ghost'}
                onClick={() => void toggleFlag(current.id)}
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
                    onClick={() => void selectAnswer(current.id, opt.id)}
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
                  disabled={currentIdx === questions.length - 1}
                  onClick={() => setCurrentIdx((i) => Math.min(questions.length - 1, i + 1))}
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
              {questions.map((q, i) => {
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
              Terjawab: {Object.keys(answers).length} / {questions.length}
            </p>
          </Card>
        </div>
      ) : (
        <div className="space-y-5">
          <Card>
            <div className="flex flex-wrap items-center justify-between gap-4">
              <div>
                <h2 className="text-lg font-semibold">Hasil Evaluasi {isLiveMode ? '(Snapshot DB)' : '(Preview)'}</h2>
                <p className="text-sm text-nexus-muted">
                  Skor: <strong className="text-sky-300">{scorePercent}%</strong> ({correctCount} dari {questions.length} benar)
                </p>
              </div>
              <Button
                variant="secondary"
                onClick={() => {
                  setAnswers({});
                  setFlagged({});
                  setCurrentIdx(0);
                  setRemainingSec(15 * 60);
                  setLiveAttempt(null);
                  setSubmitted(false);
                }}
              >
                Ulangi Simulasi
              </Button>
            </div>
          </Card>

          {isLiveMode && liveAttempt!.objective_analytics.length > 0 && (
            <Card>
              <h3 className="mb-3 text-sm font-semibold">Analitik Akurasi per Objective</h3>
              <div className="space-y-2.5">
                {liveAttempt!.objective_analytics.map((row) => (
                  <ProgressBar
                    key={row.objective_code}
                    value={row.accuracy_percent}
                    label={`${row.objective_code} (${row.correct}/${row.total})`}
                  />
                ))}
              </div>
            </Card>
          )}

          {questions.map((q, i) => {
            const picked = answers[q.id];
            const pickedOpt = q.options.find((o) => o.id === picked);
            const isCorrect = isLiveMode
              ? Boolean(liveAttempt!.questions[i]?.is_correct)
              : Boolean(pickedOpt?.isCorrect);
            return (
              <Card key={q.id}>
                <div className="mb-2 flex items-center gap-2">
                  <Badge tone={isCorrect ? 'ok' : 'danger'}>{isCorrect ? 'Benar' : 'Perlu Review'}</Badge>
                  <Badge>{q.objectiveCode}</Badge>
                </div>
                <p className="text-sm font-medium text-nexus-text">{i + 1}. {q.prompt}</p>
                <p className="mt-2 text-xs text-emerald-300">{q.explanationCorrect}</p>
                {pickedOpt && !pickedOpt.isCorrect && pickedOpt.distractorReason && (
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

      {history.length > 0 && (
        <Card className="mt-6 overflow-x-auto">
          <h2 className="mb-3 text-base font-semibold">Riwayat Ujian (Database)</h2>
          <table className="w-full min-w-[520px] text-left text-sm">
            <thead className="border-b border-nexus-border text-xs text-nexus-muted">
              <tr>
                <th className="py-2 pr-3">ID</th>
                <th className="py-2 pr-3">Exam</th>
                <th className="py-2 pr-3">Status</th>
                <th className="py-2 pr-3">Skor</th>
                <th className="py-2">Started</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-nexus-border/60 text-nexus-muted">
              {history.map((h) => (
                <tr key={h.attempt_id}>
                  <td className="py-2 pr-3 font-mono text-xs">#{h.attempt_id}</td>
                  <td className="py-2 pr-3 text-nexus-text">{h.exam_title}</td>
                  <td className="py-2 pr-3"><Badge tone={h.status === 'submitted' ? 'ok' : 'warn'}>{h.status}</Badge></td>
                  <td className="py-2 pr-3 font-mono">{h.score_percent ?? '-'}%</td>
                  <td className="py-2 text-xs">{h.started_at.slice(0, 19).replace('T', ' ')}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}

      <Modal open={confirmOpen} title="Konfirmasi Submit Ujian" onClose={() => setConfirmOpen(false)}>
        <p className="text-sm text-nexus-muted">
          Anda telah menjawab {Object.keys(answers).length} dari {questions.length} soal. Apakah Anda yakin ingin mengakhiri simulasi ujian dan melihat pembahasan?
        </p>
        <div className="mt-4 flex justify-end gap-2">
          <Button variant="secondary" onClick={() => setConfirmOpen(false)}>Batal</Button>
          <Button onClick={() => void finalizeSubmit()}>Ya, Submit</Button>
        </div>
      </Modal>
    </div>
  );
}
