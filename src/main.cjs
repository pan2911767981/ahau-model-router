"use strict";
const {createRelay}=require('./relay.cjs');
const {spawn}=require('node:child_process');
const path=require('node:path');
const origin='https://myvpn.ahau.edu.cn:10443';
const env=process.env;
const cipher=env.AHAU_VPN_CIPHER || '';
if(!/^[a-zA-Z0-9._%+=:-]+$/.test(cipher) || !env.AHAU_API_KEY) throw Error('missing upstream config');
const prefix='/https/webvpn'+cipher;
const keys=(env.HARVESTER_API_KEYS||'').split(',').map(s=>s.trim()).filter(Boolean);
const host=env.MODEL_ROUTER_HOST || '127.0.0.1';
const port=parseInt(env.MODEL_ROUTER_PORT || '8790',10);
const python=env.PYTHON || (process.platform==='win32' ? 'python' : 'python3');
const sessionScript=path.join(__dirname,'session.py');
let session=null,pending=null;
// Login is separate from the data path. Never resend an application request.
function loadSession(renew=false){
  if(pending) return pending;
  pending=new Promise((resolve,reject)=>{
    // stderr is inherited so the 2FA auth URL / progress shows up in the console log.
    const child=spawn(python,['-B',sessionScript,renew?'renew':'init'],{env:{...env,PATH:env.PATH||env.Path||'',AHAU_USERNAME:env.AHAU_USERNAME,AHAU_PASSWORD:env.AHAU_PASSWORD,AHAU_VPN_CIPHER:cipher},stdio:['ignore','pipe','inherit']});
    let out='';
    child.stdout.on('data',d=>{out+=d.toString();});
    child.on('error',reject);
    child.on('close',code=>{code===0?resolve(out.trim()):reject(new Error('session_exit_'+code));});
  }).then(cookie=>{
    if(!cookie || /[\r\n]/.test(cookie)) throw Error('bad_cookie');
    session={authorization:'Bearer '+env.AHAU_API_KEY,cookie,origin,referer:origin+prefix+'/'};return session;})
    .catch(()=>{session=null;console.error('upstream_session_unavailable');return null;})
    .finally(()=>{pending=null;});
  return pending;
}
const server=createRelay({origin,prefix,keys,authorize:()=>session||loadSession(),
 onAuthExpired:()=>{if(!pending){session=null;void loadSession(true);}},
 audit:summary=>console.log(JSON.stringify(summary))});
server.listen(port,host,()=>{console.log('model-router listening on http://'+host+':'+port);void loadSession();});
process.on('SIGTERM',()=>server.close());
process.on('SIGINT',()=>server.close());
