export function ConceptualDiagram({
  kind,
}: {
  kind: 'osi-encapsulation' | 'isolated-lab' | 'vlan-trunk';
}) {
  if (kind === 'osi-encapsulation') {
    return (
      <figure className="rounded-lg border border-nexus-border bg-nexus-bg p-4">
        <svg
          viewBox="0 0 720 190"
          className="h-auto w-full"
          role="img"
          aria-label="Diagram konseptual proses encapsulation dari Application Data ke Segment, Packet, Frame, dan Bit"
        >
          <rect x="0" y="0" width="720" height="190" fill="#080e1a" rx="8" />
          {[
            { y: 18, w: 180, x: 270, label: 'Application: Data', fill: '#1e3a5f', stroke: '#38bdf8' },
            { y: 52, w: 280, x: 220, label: 'Transport (TCP): [TCP Hdr | Data] = Segment', fill: '#172554', stroke: '#60a5fa' },
            { y: 86, w: 390, x: 165, label: 'Internet (IP): [IP Hdr | TCP | Data] = Packet', fill: '#164e63', stroke: '#22d3ee' },
            { y: 120, w: 510, x: 105, label: 'Link (Ethernet): [Eth Hdr | IP | TCP | Data | FCS] = Frame', fill: '#064e3b', stroke: '#34d399' },
            { y: 154, w: 620, x: 50, label: 'Physical: 01001101 01101110 10110010 ... (Bits)', fill: '#1e293b', stroke: '#94a3b8' },
          ].map((row) => (
            <g key={row.label}>
              <rect
                x={row.x}
                y={row.y}
                width={row.w}
                height="26"
                rx="5"
                fill={row.fill}
                stroke={row.stroke}
                strokeWidth="1.2"
              />
              <text
                x="360"
                y={row.y + 17}
                textAnchor="middle"
                fill="#e2e8f0"
                fontSize="11"
                fontFamily="Consolas, monospace"
              >
                {row.label}
              </text>
            </g>
          ))}
        </svg>
        <figcaption className="mt-2 text-center text-xs text-nexus-muted">
          Diagram orisinal konseptual (SVG): Encapsulation TCP/IP (bukan screenshot software).
        </figcaption>
      </figure>
    );
  }

  if (kind === 'vlan-trunk') {
    return (
      <figure className="rounded-lg border border-nexus-border bg-nexus-bg p-4">
        <svg
          viewBox="0 0 720 185"
          className="h-auto w-full"
          role="img"
          aria-label="Diagram konseptual dua switch terhubung melalui link trunk IEEE 802.1Q"
        >
          <rect x="0" y="0" width="720" height="185" fill="#080e1a" rx="8" />
          <rect x="115" y="48" width="150" height="58" rx="8" fill="#131f35" stroke="#38bdf8" strokeWidth="1.5" />
          <text x="190" y="75" textAnchor="middle" fill="#e2e8f0" fontSize="13" fontWeight="600">Switch A</text>
          <text x="190" y="93" textAnchor="middle" fill="#94a3b8" fontSize="10">Access: VLAN 10, 20</text>

          <rect x="455" y="48" width="150" height="58" rx="8" fill="#131f35" stroke="#38bdf8" strokeWidth="1.5" />
          <text x="530" y="75" textAnchor="middle" fill="#e2e8f0" fontSize="13" fontWeight="600">Switch B</text>
          <text x="530" y="93" textAnchor="middle" fill="#94a3b8" fontSize="10">Access: VLAN 10, 20</text>

          <line x1="265" y1="77" x2="455" y2="77" stroke="#22d3ee" strokeWidth="3" strokeDasharray="7 4" />
          <rect x="298" y="44" width="124" height="24" rx="4" fill="#164e63" stroke="#22d3ee" />
          <text x="360" y="60" textAnchor="middle" fill="#e0f2fe" fontSize="10">802.1Q Trunk (10,20)</text>

          <rect x="55" y="132" width="105" height="34" rx="6" fill="#172554" stroke="#60a5fa" />
          <text x="107" y="153" textAnchor="middle" fill="#dbeafe" fontSize="11">PC-A1 (VLAN 10)</text>
          <line x1="155" y1="106" x2="107" y2="132" stroke="#60a5fa" strokeWidth="1.4" />

          <rect x="195" y="132" width="105" height="34" rx="6" fill="#064e3b" stroke="#34d399" />
          <text x="247" y="153" textAnchor="middle" fill="#d1fae5" fontSize="11">PC-A2 (VLAN 20)</text>
          <line x1="225" y1="106" x2="247" y2="132" stroke="#34d399" strokeWidth="1.4" />

          <rect x="420" y="132" width="105" height="34" rx="6" fill="#172554" stroke="#60a5fa" />
          <text x="472" y="153" textAnchor="middle" fill="#dbeafe" fontSize="11">PC-B1 (VLAN 10)</text>
          <line x1="495" y1="106" x2="472" y2="132" stroke="#60a5fa" strokeWidth="1.4" />

          <rect x="560" y="132" width="105" height="34" rx="6" fill="#064e3b" stroke="#34d399" />
          <text x="612" y="153" textAnchor="middle" fill="#d1fae5" fontSize="11">PC-B2 (VLAN 20)</text>
          <line x1="565" y1="106" x2="612" y2="132" stroke="#34d399" strokeWidth="1.4" />
        </svg>
        <figcaption className="mt-2 text-center text-xs text-nexus-muted">
          Diagram orisinal konseptual (SVG): Segmentasi VLAN & link trunk IEEE 802.1Q.
        </figcaption>
      </figure>
    );
  }

  return (
    <figure className="rounded-lg border border-nexus-border bg-nexus-bg p-4">
      <svg
        viewBox="0 0 720 240"
        className="h-auto w-full"
        role="img"
        aria-label="Diagram konseptual topologi lab terisolasi dengan MikroTik CHR, Ubuntu Server, dan Windows Host"
      >
        <rect x="0" y="0" width="720" height="240" fill="#080e1a" rx="8" />
        <rect x="240" y="14" width="240" height="44" rx="8" fill="#1e293b" stroke="#f59e0b" strokeWidth="1.4" />
        <text x="360" y="34" textAnchor="middle" fill="#fef3c7" fontSize="12" fontWeight="600">WAN / VMware NAT</text>
        <text x="360" y="49" textAnchor="middle" fill="#fcd34d" fontSize="10">Update terkontrol • No public scan</text>

        <line x1="360" y1="58" x2="360" y2="82" stroke="#f59e0b" strokeWidth="1.8" />

        <rect x="220" y="82" width="280" height="52" rx="8" fill="#164e63" stroke="#22d3ee" strokeWidth="1.6" />
        <text x="360" y="105" textAnchor="middle" fill="#e0f2fe" fontSize="13" fontWeight="600">MikroTik CHR (Router / Firewall)</text>
        <text x="360" y="122" textAnchor="middle" fill="#a5f3fc" fontSize="10">ether1: DHCP WAN | ether2: 10.10.20.1/24</text>

        <line x1="275" y1="134" x2="145" y2="162" stroke="#38bdf8" strokeWidth="1.8" />
        <line x1="360" y1="134" x2="360" y2="162" stroke="#38bdf8" strokeWidth="1.8" />
        <line x1="445" y1="134" x2="575" y2="162" stroke="#34d399" strokeWidth="1.8" />

        <rect x="40" y="162" width="200" height="56" rx="8" fill="#131f35" stroke="#38bdf8" />
        <text x="140" y="185" textAnchor="middle" fill="#e2e8f0" fontSize="12" fontWeight="600">Ubuntu Server VM</text>
        <text x="140" y="201" textAnchor="middle" fill="#94a3b8" fontSize="10">10.10.20.10/24 • SSH/DNS/HTTP</text>

        <rect x="260" y="162" width="200" height="56" rx="8" fill="#131f35" stroke="#38bdf8" />
        <text x="360" y="185" textAnchor="middle" fill="#e2e8f0" fontSize="12" fontWeight="600">Windows Host</text>
        <text x="360" y="201" textAnchor="middle" fill="#94a3b8" fontSize="10">10.10.20.100/24 • Winbox/Wireshark</text>

        <rect x="480" y="162" width="200" height="56" rx="8" fill="#064e3b" stroke="#34d399" />
        <text x="580" y="185" textAnchor="middle" fill="#d1fae5" fontSize="12" fontWeight="600">Optional Lab Nodes</text>
        <text x="580" y="201" textAnchor="middle" fill="#a7f3d0" fontSize="10">Packet Tracer / Isolated Target</text>
      </svg>
      <figcaption className="mt-2 text-center text-xs text-nexus-muted">
        Diagram orisinal konseptual (SVG): Isolated Learning Lab. Dilarang memindai/menguji target publik.
      </figcaption>
    </figure>
  );
}
