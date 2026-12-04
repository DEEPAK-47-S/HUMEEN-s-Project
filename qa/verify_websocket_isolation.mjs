import fs from 'fs';

const API = 'https://fastapi-backend-production-d56af28a.up.railway.app/api/v1';
const WS_URL = 'wss://fastapi-backend-production-d56af28a.up.railway.app/ws/updates';
const creds = JSON.parse(fs.readFileSync('qa/.qa_credentials.json', 'utf8')).accounts;

async function login(acc) {
  const r = await fetch(`${API}/auth/login`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email: acc.email, password: acc.password }),
  });
  return (await r.json()).access_token;
}

function connectWs(token) {
  return new Promise((resolve) => {
    const url = token ? `${WS_URL}?token=${encodeURIComponent(token)}` : WS_URL;
    const ws = new WebSocket(url);
    const msgs = [];
    ws.addEventListener('message', (e) => msgs.push(e.data));
    ws.addEventListener('open', () => resolve({ ok: true, ws, msgs }));
    ws.addEventListener('close', (e) => resolve({ ok: false, code: e.code }));
    ws.addEventListener('error', () => resolve({ ok: false, code: 'ERR' }));
  });
}

async function run() {
  // TEST C: Auth rejection (missing & invalid token)
  const noTok = await connectWs(null);
  const badTok = await connectWs('invalid.jwt.token');
  console.log('TEST C (no token rejected):', !noTok.ok, noTok.code);
  console.log('TEST C (bad token rejected):', !badTok.ok, badTok.code);

  const [caTok, cbTok, eaTok, ebTok] = await Promise.all([
    login(creds.client_a),
    login(creds.client_b),
    login(creds.employee_a),
    login(creds.employee_b),
  ]);

  // TEST A: Client A/B isolation
  const caWs = await connectWs(caTok);
  const cbWs = await connectWs(cbTok);
  caWs.ws.send('EVENT_CLIENT_A_ONLY');
  cbWs.ws.send('EVENT_CLIENT_B_ONLY');
  await new Promise((r) => setTimeout(r, 800));
  console.log('TEST A (Client A got own, not B):', caWs.msgs.includes('EVENT_CLIENT_A_ONLY') && !caWs.msgs.includes('EVENT_CLIENT_B_ONLY'));
  console.log('TEST A (Client B got own, not A):', cbWs.msgs.includes('EVENT_CLIENT_B_ONLY') && !cbWs.msgs.includes('EVENT_CLIENT_A_ONLY'));
  caWs.ws.close();
  cbWs.ws.close();

  // TEST B: Employee A/B isolation
  const eaWs = await connectWs(eaTok);
  const ebWs = await connectWs(ebTok);
  eaWs.ws.send('EVENT_EMP_A_ONLY');
  ebWs.ws.send('EVENT_EMP_B_ONLY');
  await new Promise((r) => setTimeout(r, 800));
  console.log('TEST B (Emp A got own, not B):', eaWs.msgs.includes('EVENT_EMP_A_ONLY') && !eaWs.msgs.includes('EVENT_EMP_B_ONLY'));
  console.log('TEST B (Emp B got own, not A):', ebWs.msgs.includes('EVENT_EMP_B_ONLY') && !ebWs.msgs.includes('EVENT_EMP_A_ONLY'));
  eaWs.ws.close();
  ebWs.ws.close();

  // TEST D: Multiple connections for same user
  const m1 = await connectWs(caTok);
  const m2 = await connectWs(caTok);
  m1.ws.close();
  await new Promise((r) => setTimeout(r, 300));
  const waitMsg = new Promise((resolve) => {
    const t = setTimeout(() => resolve(false), 4000);
    m2.ws.addEventListener('message', (e) => {
      if (e.data === 'EVENT_MULTI_CONN') { clearTimeout(t); resolve(true); }
    });
  });
  m2.ws.send('EVENT_MULTI_CONN');
  const m2Got = await waitMsg;
  console.log('TEST D (2nd conn active after 1st closes):', m2Got);
  m2.ws.close();
}

run().catch((e) => { console.error(e); process.exit(1); });
