import { Link } from 'react-router-dom';
import { ShieldAlert, ShieldCheck } from 'lucide-react';
import { Badge, Card, CodeBlock, MockDataBanner, SectionHeader } from '../components/ui/Primitives';

const SAMPLE_AUTH_LOG = [
  'Dec 22 09:11:58 ubuntu-lab sshd[4098]: Invalid user test from 203.0.113.45 port 52408',
  'Dec 22 09:12:01 ubuntu-lab sshd[4102]: Failed password for invalid user admin from 203.0.113.45 port 52411 ssh2',
  'Dec 22 09:12:03 ubuntu-lab sshd[4104]: Failed password for root from 203.0.113.45 port 52412 ssh2',
  'Dec 22 09:12:05 ubuntu-lab sshd[4106]: Failed password for root from 203.0.113.45 port 52415 ssh2',
  'Dec 22 09:13:10 ubuntu-lab sshd[4120]: Accepted publickey for nexus-admin from 10.10.20.100 port 51204 ssh2',
].join('\n');

const MITRE_ITEMS = [
  { id: 'T1110', tactic: 'Credential Access', name: 'Brute Force', coverage: 'SOC-2088 / LAB-SEC-001' },
  { id: 'T1046', tactic: 'Discovery', name: 'Network Service Discovery', coverage: 'Authorized lab subnet only' },
  { id: 'T1190', tactic: 'Initial Access', name: 'Exploit Public-Facing App', coverage: 'OWASP Juice Shop / WebGoat (isolated)' },
  { id: 'T1078', tactic: 'Defense Evasion / Persistence', name: 'Valid Accounts', coverage: 'Auth log triage & least privilege' },
];

export function CybersecurityPage() {
  return (
    <div>
      <SectionHeader
        title="Cybersecurity Center"
        subtitle="Fondasi seimbang Blue Team/SOC/IR, Web Security (OWASP), dan latihan Red Team terkendali hanya di lab terisolasi."
      />

      <MockDataBanner />

      <div className="mb-5 rounded-xl border border-rose-500/40 bg-rose-500/10 p-4 text-sm text-rose-100">
        <div className="flex items-start gap-2.5">
          <ShieldAlert className="mt-0.5 h-5 w-5 shrink-0 text-rose-300" aria-hidden="true" />
          <p className="text-xs leading-relaxed">
            <strong>Aturan Keselamatan Wajib:</strong> Semua materi ofensif, enumerasi, dan pengujian kerentanan hanya boleh dilakukan pada target lokal yang sengaja rentan dan terisolasi (mis. OWASP Juice Shop, WebGoat, DVWA pada VM privat). Dilarang memindai atau menguji sistem pihak ketiga.
          </p>
        </div>
      </div>

      <div className="grid gap-5 lg:grid-cols-2">
        <Card>
          <div className="mb-3 flex items-center justify-between">
            <h2 className="text-base font-semibold">Blue Team: Sample Auth Log Triage</h2>
            <Badge tone="accent">RFC 5737 TEST-NET</Badge>
          </div>
          <CodeBlock title="Synthetic /var/log/auth.log (preview)" code={SAMPLE_AUTH_LOG} />
          <p className="mt-3 text-xs text-nexus-muted">
            IP `203.0.113.45` adalah alamat dokumentasi aman (RFC 5737), bukan IP publik nyata.
          </p>
          <Link to="/labs/soc-ssh-bruteforce-triage" className="mt-3 inline-flex text-sm font-medium text-sky-400 hover:underline">
            Buka Lab Triage →
          </Link>
        </Card>

        <Card>
          <div className="mb-3 flex items-center justify-between">
            <h2 className="text-base font-semibold">MITRE ATT&amp;CK Mapping (Baseline)</h2>
            <ShieldCheck className="h-4 w-4 text-emerald-400" aria-hidden="true" />
          </div>
          <div className="space-y-2.5">
            {MITRE_ITEMS.map((item) => (
              <div key={item.id} className="rounded-lg border border-nexus-border bg-nexus-bg/70 p-3">
                <div className="flex items-center justify-between gap-2">
                  <span className="font-mono text-xs font-semibold text-sky-300">{item.id}</span>
                  <Badge>{item.tactic}</Badge>
                </div>
                <div className="mt-1 text-sm font-medium text-nexus-text">{item.name}</div>
                <div className="text-xs text-nexus-muted">{item.coverage}</div>
              </div>
            ))}
          </div>
        </Card>
      </div>
    </div>
  );
}
