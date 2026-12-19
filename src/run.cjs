"use strict";
// 启动器：读取 .env（不依赖任何 npm 包），然后启动 main.cjs
const fs=require('node:fs');
const path=require('node:path');

// repo 布局（src/ 与平台目录并列）与发布包布局（src/ 在包子目录内）都能找到 .env 所在目录
let root=path.resolve(__dirname,'..');
if(!fs.existsSync(path.join(root,'env.template.txt'))){
  const cwd=process.cwd();
  if(fs.existsSync(path.join(cwd,'env.template.txt'))) root=cwd;
  else if(fs.existsSync(path.join(root,'..','env.template.txt'))) root=path.resolve(root,'..');
}

console.log([
'==============================================================',
' 安农校园网模型网关 - 本机转发器 (AHAU model-router)',
'--------------------------------------------------------------',
' 【使用倡议】',
'  1. 请勿浪费 TOKEN：学校算力是全体师生的公共财产，每次调用都有成本。',
'     只用于你本人的正当学习与科研，精简上下文，必要时设置 max_tokens。',
'  2. 一切解释权归学校所有，请以学校的管理规定为准。',
'  3. 未经作者允许，不得擅自分发、转发本程序及其配置。',
'  4. 严禁把学校账号或本工具用于任何第三方中转站、代充、倒卖或共享账号；',
'     如发现有人瞎用（尤其是送入中转站牟利），本人坚决反对并向学校举报。',
'  本人尊重学校领导与学校管理规定，也依法维护自身的合法权利。',
'--------------------------------------------------------------',
' 仅本机使用：http://127.0.0.1:<MODEL_ROUTER_PORT>   Ctrl+C 可停止',
'=============================================================='
].join('\n'));

const envFile=process.env.MODEL_ROUTER_ENV || path.join(root,'.env');
if(fs.existsSync(envFile)){
  const text=fs.readFileSync(envFile,'utf8').replace(/^\uFEFF/,'');
  for(const raw of text.split(/\r?\n/)){
    const line=raw.trim();
    if(!line || line.startsWith('#')) continue;
    const i=line.indexOf('=');
    if(i<1) continue;
    const k=line.slice(0,i).trim();
    let v=line.slice(i+1).trim();
    if(v.length>=2 && ((v[0]==="'" && v[v.length-1]==="'") || (v[0]==='"' && v[v.length-1]==='"'))) v=v.slice(1,-1);
    if(process.env[k]===undefined) process.env[k]=v;
  }
}
if(!process.env.AHAU_STATE_DIR) process.env.AHAU_STATE_DIR=path.join(root,'state');
if(process.env.AHAU_VPN_CIPHER && process.env.AHAU_VPN_CIPHER.includes('REPLACE_ME')) process.env.AHAU_VPN_CIPHER='';
const required=['HARVESTER_API_KEYS','AHAU_USERNAME','AHAU_PASSWORD','AHAU_API_KEY'];
const missing=required.filter(k=>!process.env[k] || process.env[k].includes('REPLACE_ME'));
if(missing.length){
  console.error('missing config: '+missing.join(', '));
  console.error('请把 '+envFile+' 里对应的 REPLACE_ME_... 填好再试。');
  process.exit(2);
}
require('./main.cjs');
