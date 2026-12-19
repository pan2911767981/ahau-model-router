import os,sys,urllib.request,urllib.parse,ssl,http.cookiejar,json,threading,subprocess,re
import html as _html
import secrets
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/125.0 Safari/537.36")



def _env(name, default=""):
    try:
        value = os.environ.get(name)
        if value is None or str(value).strip() == "":
            return default
        return str(value)
    except Exception:
        return default


def _env_int(name, default):
    try:
        return int(str(_env(name, str(default))).strip())
    except Exception:
        return default

# ---------------------------------------------------------------------------
# AHAU School LLM gateway (WebVPN CAS; credentials from environment only)
# ---------------------------------------------------------------------------

RSA_MODULUS = (
    "008aed7e057fe8f14c73550b0e6467b023616ddc8fa91846d2613cdb7f7621e3"
    "cada4cd5d812d627af6b87727ade4e26d26208b7326815941492b2204c3167ab"
    "2d53df1e3a2c9153bdb7c8c2e968df97a5e7e01cc410f92c4c2c2fba529b3ee"
    "988ebc1fca99ff5119e036d732c368acf8beba01aa2fdafa45b21e4de4928d0d403"
)
CAS_LOGIN_URL = ("https://ids.ahau.edu.cn/cas/login?service="
                 "https://myvpn.ahau.edu.cn/enlink/api/client/callback/cas")
CAS_SEND_SMS_URL = "https://ids.ahau.edu.cn/cas/smsLogin/sendSms_double"
AHAU_VPN_BASE = "https://myvpn.ahau.edu.cn:10443/https/webvpn"
VPN_SERVICE_TREE_URL = "https://myvpn.ahau.edu.cn/enlink/api/client/service/group/treeWithService/"

TWOFA_PAGE = """<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>安农统一身份认证 - 二次认证</title>
<style>
 body{font-family:system-ui,-apple-system,"Segoe UI","Microsoft YaHei",sans-serif;margin:0;background:#f5f6f8;color:#222}
 .card{max-width:420px;margin:8vh auto;background:#fff;border-radius:12px;padding:28px;box-shadow:0 4px 24px rgba(0,0,0,.08)}
 h1{font-size:20px;margin:0 0 6px} p{color:#555;line-height:1.6;margin:8px 0}
 .row{display:flex;gap:8px;margin-top:16px}
 input{flex:1;font-size:20px;letter-spacing:4px;padding:10px 12px;border:1px solid #cfd4dc;border-radius:8px;min-width:0}
 button{font-size:15px;padding:10px 18px;border:0;border-radius:8px;background:#1f6feb;color:#fff;cursor:pointer}
 button:disabled{background:#9ab4dd;cursor:default}
 #send{background:#eef2f7;color:#1f4f8f;white-space:nowrap}
 #msg{min-height:22px;margin-top:12px;font-size:14px;color:#c0392b}
 .note{margin-top:18px;font-size:12px;color:#999;line-height:1.6}
 #msg.ok{color:#1a7f37}#msg.info{color:#555}
 .who{margin-top:4px;color:#666;font-size:14px}
</style></head><body>
<div class="card">
 <h1>学校统一身份认证 · 二次认证</h1>
 <div class="who">账号 <b>__USER__</b>　手机 <b>__PHONE__</b></div>
 <p>点「发送验证码」，把收到的短信验证码填进来后提交。此页面由本机模型路由器自动弹出，仅在本机/本网可达。</p>
<p class="note">合理使用，请勿浪费 Token：学校算力是全体师生的公共财产。</p>
 <div class="row"><input id="code" inputmode="numeric" autocomplete="one-time-code" maxlength="8" placeholder="短信验证码"><button id="send" type="button">发送验证码</button></div>
 <div class="row"><button id="submit" type="button" style="flex:1">提交认证</button></div>
 <div id="msg"></div>
</div>
<script>
var K="__TOKEN__";
var msg=document.getElementById("msg");
function say(t,cls){msg.className=cls||"";msg.textContent=t;}
document.getElementById("send").onclick=function(){
  var b=this; if(b.disabled) return; b.disabled=true;
  say("正在发送…","info");
  fetch("/api/send?k="+encodeURIComponent(K),{method:"POST"}).then(function(r){return r.json()}).then(function(j){
    if(j.success){say("已发送，请查收短信（60 秒内可重发）","info");var n=60;var t=setInterval(function(){n--;b.textContent=n+" 秒";if(n<=0){clearInterval(t);b.disabled=false;b.textContent="发送验证码";}},1000);}
    else{b.disabled=false;say(j.errormsg||"发送失败，请重试");}
  }).catch(function(){b.disabled=false;say("发送请求失败，请检查路由器窗口是否还在运行");});
};
document.getElementById("submit").onclick=function(){
  var code=document.getElementById("code").value.trim();
  if(!code){say("请先输入短信验证码");return;}
  say("正在提交…","info");
  fetch("/api/verify?k="+encodeURIComponent(K),{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({code:code})})
   .then(function(r){return r.json()}).then(function(j){
     if(j.ok){say("认证成功 ✔ 可以关闭此页面，路由器会自动继续。","ok");document.getElementById("submit").disabled=true;}
     else{say(j.msg||"验证码错误或已失效");}
   }).catch(function(){say("提交请求失败，请检查路由器窗口是否还在运行");});
};
document.getElementById("code").addEventListener("keydown",function(e){if(e.key==="Enter")document.getElementById("submit").click();});
</script></body></html>"""


class Session:
    """Minimal WebVPN CAS client for the AHAU School OpenAI-style LLM API.

    Credentials are never hardcoded: username, password, api key and the VPN
    cipher are read from environment variables only.
    """

    def __init__(self):
        self.username = _env('AHAU_USERNAME')
        self.password = _env('AHAU_PASSWORD')
        self.vpn_cipher = _env('AHAU_VPN_CIPHER').strip()
        if 'REPLACE_ME' in self.vpn_cipher:
            self.vpn_cipher = ''
        here = os.path.dirname(os.path.abspath(__file__))
        self.security_js = _env('AHAU_SECURITY_JS') or os.path.join(here, 'cas_security.js')
        self.state_dir = _env('AHAU_STATE_DIR') or os.path.join(here, 'state')
        try:
            os.makedirs(self.state_dir, exist_ok=True)
        except Exception:
            pass
        self.cookie_path = os.path.join(self.state_dir, 'ahau_cookies.txt')
        self._login_lock = threading.Lock()
        self.ctx = ssl.create_default_context()
        self.cj = None
        self.opener = None
        self._init_session()

    def _init_session(self):
        try:
            self.cj = http.cookiejar.MozillaCookieJar(self.cookie_path)
        except Exception:
            try:
                self.cj = http.cookiejar.CookieJar()
            except Exception:
                self.cj = None
        try:
            if self.cookie_path and os.path.exists(self.cookie_path):
                self.cj.load(ignore_discard=True, ignore_expires=False)
        except Exception:
            pass
        handlers = [urllib.request.ProxyHandler({})]
        try:
            if self.cj is not None:
                handlers.append(urllib.request.HTTPCookieProcessor(self.cj))
            if self.ctx is not None:
                handlers.append(urllib.request.HTTPSHandler(context=self.ctx))
        except Exception:
            pass
        try:
            self.opener = urllib.request.build_opener(*handlers)
        except Exception:
            self.opener = urllib.request.build_opener(
                urllib.request.ProxyHandler({}))

    def _discover_cipher(self):
        """登录后从学校 WebVPN 应用列表 API 自动获取「大模型调用侧」的 webvpn 加密串。"""
        try:
            import base64
            user_id = None
            try:
                for c in self.cj:
                    if c.name == 'clientInfo' and c.value:
                        try:
                            info = json.loads(base64.b64decode(c.value).decode('utf-8'))
                            user_id = info.get('userId')
                        except Exception:
                            pass
                        break
            except Exception:
                pass
            payload = json.dumps({"nameLike": "", "serviceNameLike": "", "userId": user_id}).encode('utf-8')
            req = urllib.request.Request(VPN_SERVICE_TREE_URL, data=payload, headers={
                "User-Agent": UA, "Content-Type": "application/json",
                "Referer": "https://myvpn.ahau.edu.cn/enlink/"})
            resp = self.opener.open(req, timeout=20)
            data = json.loads(resp.read().decode('utf-8', 'ignore'))
            best = {'exact': '', 'name': '', 'host': ''}

            def walk(node):
                if isinstance(node, dict):
                    for s in (node.get('serviceList') or []):
                        name = str(s.get('name') or '')
                        server = str(s.get('server') or '')
                        url = str(s.get('urlPlus') or '')
                        if '/webvpn' in url and url.split('/webvpn', 1)[1].split('/', 1)[0]:
                            cand = url.split('/webvpn', 1)[1].split('/', 1)[0]
                            if 'llmv1' in server and not best['host']:
                                best['host'] = cand
                            if name == '大模型调用侧_web' and not best['exact']:
                                best['exact'] = cand
                            if '大模型调用侧' in name and not best['name']:
                                best['name'] = cand
                    for ch in (node.get('children') or []):
                        walk(ch)
                elif isinstance(node, list):
                    for ch in node:
                        walk(ch)

            walk(data.get('data') if isinstance(data, dict) else data)
            return best['exact'] or best['name'] or best['host'] or ''
        except Exception:
            return ''

    def _urls(self):
        cipher = str(self.vpn_cipher or "").strip()
        if not cipher:
            return None, None
        gate = AHAU_VPN_BASE + cipher + "/"
        target = gate + "v1/chat/completions"
        return gate, target

    def _has_session(self):
        try:
            for cookie in self.cj:
                if cookie.name in ("ENSSESSIONID", "clientInfo") and cookie.value:
                    return True
        except Exception:
            return False
        return False

    def _save_session(self):
        try:
            self.cj.save(ignore_discard=True, ignore_expires=False)
        except Exception:
            pass

    def encrypt_password(self, password):
        try:
            js_path = str(self.security_js).replace("\\", "/")
            # eval() below runs the school's own cas_security.js (RSA utils) that was already
            # shipped with the router; it is static content read from disk, never user input.
            node_code = (
                "const fs=require('fs');"
                "const secCode=fs.readFileSync('" + js_path + "','utf-8');"
                "global.window=global;global.$w=global;eval(secCode);"
                'const keyModulus="' + RSA_MODULUS + '";'
                "RSAUtils.setMaxDigits(131);"
                'const key=RSAUtils.getKeyPair("010001","",keyModulus);'
                "const enc=RSAUtils.encryptedString(key,"
                + "fs.readFileSync(0,'utf-8'));"
                "process.stdout.write(enc);"
            )
            res = subprocess.check_output(["node", "-e", node_code], input=password.encode('utf-8'), env=dict(os.environ), timeout=6)
            return res.decode("utf-8", "ignore").strip()
        except Exception:
            return ""

    def login(self):
        with self._login_lock:
            return self._login_locked()

    def _login_locked(self):
        try:
            if self.opener is None or not self.username or not self.password:
                return False
            try:
                self.cj.clear()
            except Exception:
                pass
            enc_pass = self.encrypt_password(self.password)
            if not enc_pass:
                return False
            req = urllib.request.Request(CAS_LOGIN_URL,
                                         headers={"User-Agent": UA})
            resp = self.opener.open(req, timeout=10)
            html = resp.read().decode("utf-8", "ignore")
            match = re.search(r'name="execution"\s+value="(.*?)"', html)
            if not match:
                return False
            execution = match.group(1)
            form = {
                "username": self.username,
                "password": enc_pass,
                "rememberMe": "true",
                "execution": execution,
                "encrypted": "true",
                "_eventId": "submit",
                "loginType": "1",
            }
            encoded = urllib.parse.urlencode(form).encode("utf-8")
            post_req = urllib.request.Request(
                CAS_LOGIN_URL, data=encoded,
                headers={
                    "Content-Type": "application/x-www-form-urlencoded",
                    "Referer": CAS_LOGIN_URL,
                    "Origin": "https://ids.ahau.edu.cn",
                    "User-Agent": UA,
                })
            post_resp = self.opener.open(post_req, timeout=15)
            final_url = str(post_resp.geturl() or "")
            if "error" in final_url.lower():
                return False
            post_body = post_resp.read().decode("utf-8", "ignore")
            if re.search(r'name="smsCode"', post_body):
                # CAS 二次认证（短信验证码）：交互式弹页面，人工完成
                if not self._double_auth(post_body, final_url):
                    return False
            if not self.vpn_cipher:
                self.vpn_cipher = self._discover_cipher()
            gate, _ = self._urls()
            if not gate:
                return False
            gate_req = urllib.request.Request(
                gate, headers={"User-Agent": UA,
                               "Referer": "https://myvpn.ahau.edu.cn/"})
            self.opener.open(gate_req, timeout=15)
            self._save_session()
            return True
        except Exception:
            return False

    # ------------------------------------------------------------------
    # CAS 二次认证 (SMS code) interactive helper
    # ------------------------------------------------------------------
    @staticmethod
    def _parse_double_auth(html):
        fields = {}
        for tag in re.findall(r'<input\b[^>]*>', html, re.I):
            nm = re.search(r'\bname\s*=\s*"([^"]*)"', tag, re.I)
            if not nm:
                continue
            name = nm.group(1)
            vm = re.search(r'\bvalue\s*=\s*"([^"]*)"', tag, re.I)
            fields[name] = vm.group(1) if vm else ""
        return fields

    def _send_sms_code(self, state, lock):
        try:
            with lock:
                fields = dict(state['fields'])
            data = urllib.parse.urlencode({
                'request_username': fields.get('username', '') or self.username,
                'type': fields.get('type', '1') or '1',
            }).encode('utf-8')
            req = urllib.request.Request(CAS_SEND_SMS_URL, data=data, headers={
                'Content-Type': 'application/x-www-form-urlencoded',
                'Referer': CAS_LOGIN_URL,
                'Origin': 'https://ids.ahau.edu.cn',
                'X-Requested-With': 'XMLHttpRequest',
                'User-Agent': UA,
            })
            resp = self.opener.open(req, timeout=15)
            body = resp.read().decode('utf-8', 'ignore')
            try:
                j = json.loads(body)
            except Exception:
                return {'success': False, 'errormsg': '学校返回无法解析，请稍后重试'}
            return {'success': bool(j.get('success')), 'errormsg': str(j.get('errormsg') or '')}
        except Exception:
            return {'success': False, 'errormsg': '发送失败，请检查网络后重试'}

    def _verify_sms_code(self, state, lock, code):
        if not re.fullmatch(r'\d{4,8}', code or ''):
            return {'ok': False, 'msg': '请输入短信里的数字验证码'}
        try:
            with lock:
                fields = dict(state['fields'])
            fields['smsCode'] = code
            data = urllib.parse.urlencode(fields).encode('utf-8')
            req = urllib.request.Request(CAS_LOGIN_URL, data=data, headers={
                'Content-Type': 'application/x-www-form-urlencoded',
                'Referer': CAS_LOGIN_URL,
                'Origin': 'https://ids.ahau.edu.cn',
                'User-Agent': UA,
            })
            resp = self.opener.open(req, timeout=20)
            final_url = str(resp.geturl() or '')
            body = resp.read().decode('utf-8', 'ignore')
            host = urlparse(final_url).hostname or ''
            if (host and host != 'ids.ahau.edu.cn') or 'ticket=' in final_url.lower() or 'smsCode' not in body:
                with lock:
                    state['ok'] = True
                    state['msg'] = '认证成功'
                return {'ok': True, 'msg': '认证成功'}
            # 仍在登录页：保存响应里新下发的 execution 等字段，供下一次提交
            new_fields = self._parse_double_auth(body)
            if new_fields.get('smsCode') is not None and new_fields.get('execution'):
                with lock:
                    state['fields'] = new_fields
            msg = '验证码错误或已失效'
            mm = re.search(r'id="swiSpan2"[^>]*>([^<]{1,80})<', body)
            if mm and mm.group(1).strip():
                msg = mm.group(1).strip()
            return {'ok': False, 'msg': msg}
        except Exception:
            return {'ok': False, 'msg': '提交失败，请重试'}

    def _write_auth_hint(self, url):
        try:
            with open(os.path.join(self.state_dir, 'auth_url.txt'), 'w', encoding='utf-8') as f:
                f.write(url + "\n")
        except Exception:
            pass

    def _clear_auth_hint(self):
        try:
            os.remove(os.path.join(self.state_dir, 'auth_url.txt'))
        except Exception:
            pass

    def _double_auth(self, html, page_url):
        if _env('AHAU_INTERACTIVE_LOGIN', '1').strip() == '0':
            return False
        fields = self._parse_double_auth(html)
        if 'smsCode' not in fields:
            return False
        phone = fields.get('phone', '')
        user = fields.get('username', '') or self.username
        bind_host = _env('AHAU_AUTH_HOST', '127.0.0.1')
        port = _env_int('AHAU_AUTH_PORT', 8897)
        timeout = _env_int('AHAU_AUTH_TIMEOUT', 300)
        token = secrets.token_urlsafe(12)
        state = {'fields': fields, 'ok': False, 'msg': ''}
        lock = threading.Lock()
        done = threading.Event()
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def _reply(self, code, body, ctype='application/json; charset=utf-8'):
                data = body.encode('utf-8') if isinstance(body, str) else body
                self.send_response(code)
                self.send_header('Content-Type', ctype)
                self.send_header('Content-Length', str(len(data)))
                self.send_header('Cache-Control', 'no-store')
                self.end_headers()
                try:
                    self.wfile.write(data)
                except Exception:
                    pass

            def _authed(self):
                qs = urllib.parse.urlparse(self.path).query
                q = urllib.parse.parse_qs(qs)
                return (q.get('k') or [''])[0] == token

            def do_GET(self):
                path = urllib.parse.urlparse(self.path).path
                if path in ('/', '/auth'):
                    if not self._authed():
                        return self._reply(403, 'forbidden', 'text/plain; charset=utf-8')
                    page = (TWOFA_PAGE
                            .replace('__PHONE__', _html.escape(phone or '-'))
                            .replace('__USER__', _html.escape(user or '-'))
                            .replace('__TOKEN__', token))
                    return self._reply(200, page, 'text/html; charset=utf-8')
                return self._reply(404, '{"error":"not found"}')

            def do_POST(self):
                if not self._authed():
                    return self._reply(403, '{"error":"forbidden"}')
                path = urllib.parse.urlparse(self.path).path
                n = int(self.headers.get('Content-Length') or 0)
                raw = self.rfile.read(n).decode('utf-8', 'ignore') if n else ''
                if path == '/api/send':
                    out = outer._send_sms_code(state, lock)
                    return self._reply(200, json.dumps(out, ensure_ascii=False))
                if path == '/api/verify':
                    try:
                        payload = json.loads(raw or '{}')
                    except Exception:
                        payload = {}
                    code = str(payload.get('code') or '').strip()
                    out = outer._verify_sms_code(state, lock, code)
                    if out.get('ok'):
                        done.set()
                    return self._reply(200, json.dumps(out, ensure_ascii=False))
                return self._reply(404, '{"error":"not found"}')

        try:
            srv = ThreadingHTTPServer((bind_host, port), Handler)
        except Exception:
            # 端口被占用（例如上一次的认证页没关）：不阻塞，直接失败
            sys.stderr.write('[auth] cannot bind http://%s:%d/ - port in use\n' % (bind_host, port))
            sys.stderr.flush()
            return False
        th = threading.Thread(target=srv.serve_forever, daemon=True)
        th.start()
        shown_host = '127.0.0.1' if bind_host in ('0.0.0.0', '') else bind_host
        local_url = 'http://%s:%d/?k=%s' % (shown_host, port, token)
        public = _env('AHAU_AUTH_PUBLIC_URL')
        hint_url = (public.rstrip('/') + '/?k=' + token) if public else local_url
        self._write_auth_hint(hint_url)
        sys.stderr.write('[auth] 2FA required: open %s (waiting %ds)\n' % (hint_url, timeout))
        sys.stderr.flush()
        if _env('AHAU_AUTH_NO_BROWSER', '').strip() != '1':
            try:
                webbrowser.open(local_url)
            except Exception:
                pass
        done.wait(timeout)
        ok = False
        with lock:
            ok = bool(state.get('ok'))
        try:
            srv.shutdown()
            srv.server_close()
        except Exception:
            pass
        self._clear_auth_hint()
        if not ok:
            sys.stderr.write('[auth] 2FA not completed (timeout or cancelled)\n')
            sys.stderr.flush()
        return ok


if __name__ == '__main__':
    os.umask(0o077)
    auth = Session()
    if sys.argv[1] == 'renew' or not auth._has_session():
        if not auth.login(): raise SystemExit(1)
    elif not auth.vpn_cipher:
        auth.vpn_cipher = auth._discover_cipher() or ''
        if not auth.vpn_cipher and not auth.login(): raise SystemExit(1)
    if not auth._urls()[1]: raise SystemExit(1)
    target = urllib.request.Request(auth._urls()[1])
    auth.cj.add_cookie_header(target)
    cookie = target.get_header('Cookie')
    if not cookie: raise SystemExit(1)
    # private pipe to main.cjs, never inherited by the logger
    sys.stdout.write(json.dumps({"cookie": cookie, "cipher": str(auth.vpn_cipher or "")}))
