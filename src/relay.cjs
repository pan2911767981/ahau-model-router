"use strict";
const http = require('node:http');
const https = require('node:https');
const {timingSafeEqual} = require('node:crypto');

// Transport only: do not deserialize either stream. One outbound request per call.
const connectionFields = ['connection','keep-alive','proxy-connection','proxy-authorization',
  'proxy-authenticate','transfer-encoding','upgrade','te','trailer'];
function headersFor(source, excluded) {
  const skip = new Set([...connectionFields,...excluded,
    ...(source.connection || '').split(',').map(x => x.trim().toLowerCase())]);
  return Object.fromEntries(Object.entries(source).filter(([k]) => !skip.has(k)));
}
function createRelay({origin,prefix='',keys,authorize,onAuthExpired=()=>{},audit=()=>{}}) {
  const prefixOf = typeof prefix === 'function' ? prefix : () => prefix;
  const endpoint = new URL(origin);
  const transport = endpoint.protocol === 'https:' ? https : http;
  const allowed = keys.filter(Boolean).map(k => Buffer.from(k));
  if (!allowed.length) throw new Error('missing relay credentials');
  function reject(res,status) {
    if (res.destroyed) return;
    if (res.headersSent) { res.destroy(); return; }
    res.writeHead(status,{'connection':'close','content-type':'application/json'});
    res.end('{"error":"'+http.STATUS_CODES[status]+'"}');
  }
  const server = http.createServer({requestTimeout:0,headersTimeout:60000},async (req,res)=>{
    const path = req.url.split('?',1)[0];
    if (req.method === 'GET' && path === '/health') {
      res.writeHead(200,{'content-type':'application/json'});
      return res.end('{"ok":true,"service":"model-router"}');
    }
    if (!((req.method === 'GET' && path === '/v1/models') ||
          (req.method === 'POST' && path === '/v1/chat/completions'))) return reject(res,404);
    const match = /^Bearer\s+(.+)$/i.exec(req.headers.authorization || '');
    const key = Buffer.from(match ? match[1] : (req.headers['x-api-key'] || ''));
    if (!allowed.some(k=>k.length===key.length && timingSafeEqual(k,key))) return reject(res,401);
    let upstream, response, closed=false, stage='auth', code;
    const started=Date.now();
    const cancel=()=>{ if(closed) return; closed=true; response?.destroy(); upstream?.destroy(); };
    req.on('error',cancel);
    res.on('error',cancel);
    res.once('close',()=>{ if(!res.writableFinished) cancel();
      audit({stage:!res.writableFinished && !code ? 'cancelled' : stage,
        status:res.headersSent ? res.statusCode : null, complete:res.writableFinished,
        elapsed_ms:Date.now()-started, ...(code ? {code} : {})}); });
    try {
      const auth = await authorize();
      if(closed || res.destroyed) return;
      if(!auth) return reject(res,503);
      const headers = headersFor(req.headers,['authorization','x-api-key','host','cookie','origin','referer','expect','forwarded','x-forwarded-for','x-forwarded-host','x-forwarded-proto']);
      stage='transport';
      upstream = transport.request({hostname:endpoint.hostname, port:endpoint.port||undefined,
        method:req.method,path:prefixOf()+req.url,agent:false,headers:{...headers,...auth}},incoming=>{
        response=incoming;stage='upstream';
        if (closed || res.destroyed) {incoming.destroy();return;}
        const interrupted=()=>{if(!closed){code='EINCOMPLETE';res.destroy();}};
        incoming.on('error',interrupted);
        incoming.on('aborted',interrupted);
        const status=incoming.statusCode;
        if(status===401 || status===403 || (status>=300 && status<400)) onAuthExpired(status);
        const outgoing=headersFor(incoming.headers,['set-cookie','set-cookie2','proxy-authenticate']);
        res.writeHead(status,outgoing);
        res.flushHeaders();
        incoming.pipe(res);
      });
      upstream.on('error',err=>{
        if(closed || response) return;
        code=/^E[A-Z0-9_]{1,35}$/.test(err.code) ? err.code : 'ETRANSPORT';
        reject(res,502);
      });
      req.pipe(upstream);
    } catch { code=stage==='auth'?'EAUTH':'ETRANSPORT'; cancel(); reject(res,stage==='auth'?503:502); }
  });
  server.timeout=0;
  return server;
}
module.exports={createRelay};
