import { useMemo } from 'react';
import { Background, Controls, MiniMap, ReactFlow, type Edge, type Node } from '@xyflow/react';
import '@xyflow/react/dist/style.css';

const nodeStyle = {
  width: 190,
  minHeight: 70,
  whiteSpace: 'pre-line' as const,
  background: '#111c2d',
  color: '#e2e8f0',
  border: '1px solid #38bdf8',
  borderRadius: 10,
  padding: 12,
  fontSize: 12,
};

interface TopologyDevice {
  device: string;
  role: string;
  iface: string;
  ip: string;
  notes: string;
}

export function LabTopology({ devices }: { devices: TopologyDevice[] }) {
  const { nodes, edges } = useMemo(() => {
    const centerX = 280;
    const gap = 96;
    const totalHeight = Math.max(devices.length - 1, 0) * gap;
    const nodes: Node[] = [
      {
        id: 'lab-segment',
        position: { x: centerX, y: Math.max(25, totalHeight / 2) },
        data: { label: 'Lab Network Segment\nScope listed in IP table' },
        style: { ...nodeStyle, borderColor: '#f59e0b' },
      },
      ...devices.map((device, index) => ({
        id: `device-${index}`,
        position: { x: 20, y: index * gap },
        data: { label: `${device.device}\n${device.role}\n${device.iface}: ${device.ip}` },
        style: nodeStyle,
      })),
    ];
    const edges: Edge[] = devices.map((device, index) => ({
      id: `edge-${index}`,
      source: `device-${index}`,
      target: 'lab-segment',
      label: device.iface,
      style: { stroke: '#38bdf8' },
    }));
    return { nodes, edges };
  }, [devices]);

  return (
    <section aria-label="Interactive lab topology" className="h-[340px] overflow-hidden rounded-xl border border-nexus-border bg-[#080e1a]">
      <ReactFlow
        nodes={nodes}
        edges={edges}
        fitView
        nodesDraggable
        nodesConnectable={false}
        elementsSelectable
        proOptions={{ hideAttribution: true }}
      >
        <Background color="#334155" gap={24} size={1} />
        <MiniMap pannable zoomable nodeColor="#38bdf8" />
        <Controls showInteractive={false} />
      </ReactFlow>
    </section>
  );
}
