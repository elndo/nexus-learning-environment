import { describe, expect, it } from 'vitest';
import { parseAuthLog } from './authLog';

describe('synthetic auth.log parser', () => {
  it('classifies failed and accepted SSH events without dropping usernames or sources', () => {
    const events = parseAuthLog([
      '# local synthetic fixture',
      'Dec 22 09:11:58 ubuntu-lab sshd[4098]: Invalid user test from 203.0.113.45 port 52408',
      'Dec 22 09:13:10 ubuntu-lab sshd[4120]: Accepted publickey for nexus-admin from 10.10.20.100 port 51204 ssh2',
    ].join('\n'));

    expect(events).toHaveLength(2);
    expect(events[0]).toMatchObject({ kind: 'failed', username: 'test', sourceIp: '203.0.113.45' });
    expect(events[1]).toMatchObject({ kind: 'accepted', username: 'nexus-admin', sourceIp: '10.10.20.100' });
  });

  it('keeps malformed lines visible as unparsed events', () => {
    expect(parseAuthLog('unexpected input')[0]).toMatchObject({ kind: 'other', message: 'Format baris tidak dikenali' });
  });
});
