# -*- coding: utf-8 -*-
PAGE = r"""<!doctype html><html lang=es><head>
<meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>Forja DNNS</title><link rel=manifest href=/manifest.json>
<style>
:root{--bg:#f4f5f7;--card:#fff;--card2:#f8fafc;--tinta:#0b1220;--mut:#64748b;--bd:#e2e8f0;--acc:#f59e0b;--ok:#16a34a;--mal:#dc2626}
*{box-sizing:border-box}body{margin:0;font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;background:var(--bg);color:var(--tinta)}
.top{display:flex;justify-content:space-between;align-items:center;padding:14px 20px;background:var(--tinta);color:#fff}
.top b{font-size:18px}.top .acc{color:var(--acc)}
.wrap{max-width:920px;margin:22px auto;padding:0 16px}
.card{background:var(--card);border:1px solid var(--bd);border-radius:12px;padding:18px;margin-bottom:16px}
h2{margin:0 0 12px;font-size:17px}h3{margin:0 0 8px;font-size:15px}
label{display:block;font-size:13px;color:var(--mut);margin:10px 0 4px}
input,select{width:100%;padding:9px 11px;border:1px solid var(--bd);border-radius:8px;font-size:14px;background:#fff}
.row2{display:grid;grid-template-columns:1fr 1fr;gap:12px}
button{cursor:pointer;border:1px solid var(--bd);background:#fff;border-radius:8px;padding:8px 14px;font-size:14px}
.btn{background:var(--acc);color:#3a2a00;border:0;font-weight:600}
.btn2{background:var(--tinta);color:#fff;border:0}
.mut{color:var(--mut)}.sm{font-size:13px}
table{width:100%;border-collapse:collapse;font-size:14px}td,th{text-align:left;padding:8px 6px;border-bottom:1px solid var(--bd)}
.pill{font-size:12px;padding:2px 8px;border-radius:999px;background:#eef2ff}.pill.ok{background:#dcfce7;color:#166534}.pill.no{background:#fef2f2;color:#991b1b}
.msg{font-size:13px;margin-top:8px;min-height:16px}
.ov{position:fixed;inset:0;background:rgba(0,0,0,.5);display:flex;align-items:center;justify-content:center;padding:16px;z-index:9}
.modal{background:#fff;border-radius:12px;padding:20px;max-width:560px;width:100%;max-height:88vh;overflow:auto}
.mono{font-family:ui-monospace,Consolas,monospace;font-size:12px;word-break:break-all;background:var(--card2);padding:8px;border-radius:6px}
.warn{background:#fffbeb;border:1px solid #fde68a;color:#92400e;padding:10px;border-radius:8px;font-size:13px}
.qr{width:180px;height:180px;margin:8px auto;display:block;background:#fff;border:1px solid var(--bd);border-radius:8px;padding:6px}
</style></head><body>
<div class=top><b>Forja<span class=acc> DNNS</span> — lanzadera</b><span id=top-r></span></div>
<div class=wrap id=app></div>

<script>
const $=id=>document.getElementById(id);
let AUTH=("__AUTH__"==="1");
const NODOS={testnet06:"https://api.testnet.chainweb-community.org",mainnet01:"https://api.chainweb-community.org"};
function esc(s){return String(s==null?"":s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));}
async function jpost(u,b){return (await fetch(u,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(b||{})})).json();}
async function jget(u){return (await fetch(u)).json();}

function render(){
  $("top-r").innerHTML = AUTH? '<button onclick="salir()">Salir</button>' : '';
  $("app").innerHTML = AUTH? panelHTML() : loginHTML();
  if(AUTH) cargar();
}
function loginHTML(){return '<div class=card style="max-width:380px;margin:40px auto">'+
  '<h2>Acceso administración</h2><label>Contraseña</label><input id=pw type=password onkeydown="if(event.key===\'Enter\')entrar()">'+
  '<button class=btn style="width:100%;margin-top:12px" onclick=entrar()>Entrar</button><div class=msg id=lmsg></div></div>';}
async function entrar(){const d=await jpost("/api/login",{clave:$("pw").value});
  if(d.ok){AUTH=true;render();}else $("lmsg").innerHTML='<span style=color:var(--mal)>'+esc(d.error||"error")+'</span>';}
async function salir(){await jpost("/api/logout");AUTH=false;render();}

function panelHTML(){return ''+
 '<div class=card><h2>Nuevo proyecto tokenizado</h2>'+
  '<div class=row2><div><label>ID (corto, a-z0-9-_)</label><input id=f-id placeholder=demofund></div>'+
   '<div><label>Nombre visible</label><input id=f-nom placeholder="Fondo Demo"></div></div>'+
  '<div class=row2><div><label>Red</label><select id=f-red onchange=redsync()><option value=testnet06>testnet06 (juguete)</option><option value=mainnet01>mainnet01 (real)</option></select></div>'+
   '<div><label>Namespace</label><input id=f-ns value=free></div></div>'+
  '<div class=row2><div><label>Módulo (contrato)</label><input id=f-mod placeholder=demofund></div>'+
   '<div><label>Símbolo</label><input id=f-sym placeholder=DEMO></div></div>'+
  '<div class=row2><div><label>Decimales</label><input id=f-dec type=number value=6></div>'+
   '<div><label>Token estable (caja)</label><input id=f-stable value=free.kob></div></div>'+
  '<div class=row2><div><label>Contraseña de cifrado (protege la clave; NO se guarda)</label><input id=f-pass type=password></div>'+
   '<div><label>Repetir contraseña</label><input id=f-pass2 type=password></div></div>'+
  '<button class=btn style="margin-top:12px" onclick=crear()>Generar claves y registrar proyecto</button><div class=msg id=nmsg></div>'+
  '<div class=warn style="margin-top:10px">La clave privada del deployer y esta contraseña se muestran <b>una sola vez</b>. Guárdalas en sitio seguro; sin la contraseña el proyecto no se puede desplegar.</div></div>'+
 '<div class=card><h2>Proyectos</h2><div id=lista><span class=mut>Cargando…</span></div></div>';}

function redsync(){/* namespace por defecto según red */ const r=$("f-red").value; if(r==="mainnet01"&&$("f-ns").value==="free")$("f-ns").value=""; if(r==="testnet06"&&!$("f-ns").value)$("f-ns").value="free";}

async function cargar(){
  const d=await jget("/api/proyectos");const c=$("lista");
  if(!d.ok){c.innerHTML='<span class=mut>error</span>';return;}
  if(!d.proyectos.length){c.innerHTML='<span class=mut>Aún no hay proyectos.</span>';return;}
  let h='<table><tr><th>Proyecto</th><th>Red</th><th>Contrato</th><th></th></tr>';
  d.proyectos.forEach(p=>{h+='<tr><td><b>'+esc(p.nombre||p.id)+'</b><br><small class=mut>'+esc(p.id)+'</small></td>'+
    '<td>'+esc(p.red)+'</td><td class=sm>'+esc(p.modulo)+'</td>'+
    '<td style=white-space:nowrap><button onclick="verEstado(\''+esc(p.id)+'\')">Estado</button> '+
    (p.red==="testnet06"?'<button onclick="fondear(\''+esc(p.id)+'\')">Grifo</button> ':'')+
    '<button class=btn2 onclick="desplegar(\''+esc(p.id)+'\')">Desplegar</button> '+
    '<button onclick="montarPortal(\''+esc(p.id)+'\')">Montar portal</button></td></tr>';});
  c.innerHTML=h+'</table>';
}
function modal(html){const ov=document.createElement("div");ov.className="ov";ov.innerHTML='<div class=modal>'+html+'</div>';
  ov.onclick=e=>{if(e.target===ov)ov.remove();};document.body.appendChild(ov);return ov;}
function cerrar(){const o=document.querySelector(".ov");if(o)o.remove();}

async function crear(){
  const m=$("nmsg");
  const p1=$("f-pass").value,p2=$("f-pass2").value;
  if(p1.length<8){m.innerHTML='<span style=color:var(--mal)>La contraseña de cifrado debe tener 8+ caracteres.</span>';return;}
  if(p1!==p2){m.innerHTML='<span style=color:var(--mal)>Las contraseñas no coinciden.</span>';return;}
  m.textContent="Generando…";
  const cfg={id:$("f-id").value.trim(),nombre:$("f-nom").value.trim(),red:$("f-red").value,
    nodo:NODOS[$("f-red").value],chain:"2",namespace:$("f-ns").value.trim(),modulo:$("f-mod").value.trim(),
    simbolo:$("f-sym").value.trim(),decimales:$("f-dec").value,stable:$("f-stable").value.trim(),passphrase:$("f-pass").value};
  const d=await jpost("/api/proyecto/nuevo",cfg);
  if(!d.ok){m.innerHTML='<span style=color:var(--mal)>'+esc(d.error)+'</span>';return;}
  m.textContent="";$("f-pass").value="";$("f-pass2").value="";
  modal('<h2>Proyecto «'+esc(d.id)+'» creado</h2>'+
    '<div class=warn>'+esc(d.aviso)+'</div>'+
    '<h3 style=margin-top:12px>Cuenta del gestor (firma el contrato Y recibe el dinero operativo)</h3>'+
    '<div class=mono>'+esc(d.gestor.account)+'</div><div class=qr>'+d.gestor.qr+'</div>'+
    '<div class=mono>clave privada: '+esc(d.gestor.secret)+'</div>'+
    '<p class="sm mut" style="margin-top:6px">Impórtala en eckoWALLET para mover el dinero (puente/exchange, USDC↔€). Envíale KDA para poder desplegar.</p>'+
    '<h3 style=margin-top:10px>Keyset admin</h3><div class=mono>'+esc(d.admin_keyset)+'</div>'+
    '<button class=btn style="margin-top:14px;width:100%" onclick="cerrar();cargar()">He guardado la clave y la contraseña</button>');
}
async function verEstado(id){
  const d=await jpost("/api/proyecto/estado",{id});
  if(!d.ok){alert(d.error||"error");return;}
  modal('<h2>Estado · '+esc(id)+'</h2>'+
    '<p class=sm>Cuenta deployer:</p><div class=mono>'+esc(d.cuenta)+'</div><div class=qr>'+d.qr+'</div>'+
    '<p>Saldo: <b>'+d.saldo+' KDA</b> — '+(d.fondeada?'<span class="pill ok">listo para desplegar</span>':'<span class="pill no">falta fondear (mín '+d.minimo+' KDA)</span>')+'</p>'+
    '<button class=btn style="margin-top:10px" onclick=cerrar()>Cerrar</button>');
}
function montarPortal(id){
  modal('<h2>Montar portal del fondo · '+esc(id)+'</h2>'+
   '<p class=sm>Genera la web del fondo (preventas, NAV, dividendos, voto, redención, panel admin) y la levanta como servicio. El DNS+NPM del subdominio lo creas tú después.</p>'+
   '<div class=row2><div><label>Subdominio (informativo)</label><input id=mp-dom placeholder="'+esc(id)+'.dnns.es"></div>'+
    '<div><label>Puerto (vacío = automático)</label><input id=mp-port type=number placeholder="auto"></div></div>'+
   '<div class=row2><div><label>Ruta secreta del panel admin</label><input id=mp-path placeholder="971629502014"></div>'+
    '<div><label>Nombre visible de la moneda</label><input id=mp-moneda value="KOB"></div></div>'+
   '<p class=sm class=mut>El panel admin del portal se abre con la <b>contraseña de cifrado</b> de este proyecto (la que pusiste al crearlo). No hay contraseña aparte.</p>'+
   '<details style="margin-top:10px"><summary class=sm style="cursor:pointer">Correo (SMTP) para avisos — opcional</summary>'+
    '<div class=row2><div><label>Servidor</label><input id=mp-sh placeholder="mail.dnns.es"></div><div><label>Puerto</label><input id=mp-sp value="587"></div></div>'+
    '<div class=row2><div><label>Usuario del buzón</label><input id=mp-su></div><div><label>Contraseña del buzón</label><input id=mp-spw type=password></div></div>'+
    '<div class=row2><div><label>Remitente (From)</label><input id=mp-sf></div><div><label>Avisos van a</label><input id=mp-st></div></div></details>'+
   '<button class=btn style="margin-top:14px" onclick="hacerMontar(\''+esc(id)+'\')">Montar portal</button>'+
   '<button style="margin-top:14px;margin-left:8px" onclick=cerrar()>Cancelar</button><div class=msg id=mpmsg></div>');
}
async function hacerMontar(id){
  const m=$("mpmsg");
  m.textContent="Montando el portal…";
  const body={id:id,dominio:$("mp-dom").value.trim(),puerto:$("mp-port").value.trim(),
    admin_path:$("mp-path").value.trim(),
    moneda_nombre:$("mp-moneda").value.trim(),
    smtp:{host:$("mp-sh").value.trim(),port:$("mp-sp").value.trim(),user:$("mp-su").value.trim(),pass:$("mp-spw").value,from:$("mp-sf").value.trim(),to:$("mp-st").value.trim()}};
  const d=await jpost("/api/proyecto/montar-portal",body);
  if(!d.ok){m.innerHTML='<span style=color:var(--mal)>'+esc(d.error)+'</span>';return;}
  const host=(d.url_interna||'').replace("http://","");
  m.innerHTML='✅ Portal montado: <b>'+esc(d.url_interna)+'</b><br><span class=sm>servicio '+esc(d.servicio)+'. Para el exterior: crea el subdominio (Dynu) + host NPM apuntando a <b>'+esc(host)+'</b>'+(d.admin_path?'. Panel admin: <b>/'+esc(d.admin_path)+'</b>':'')+(d.revisor_pass?'<br>Acceso REVISOR (solo lectura, para compartir): <b>'+esc(d.revisor_pass)+'</b>':'')+'</span>';
}
function fondear(id){
  modal('<h2>Fondear con el grifo · '+esc(id)+'</h2>'+
    '<p class=sm>Pide 100 KDA de <b>testnet</b> a la cuenta deployer (máx 100 por petición, 1 cada 30 min). Necesita tu contraseña de cifrado para firmar.</p>'+
    '<label>Contraseña de cifrado</label><input id=gpass type=password>'+
    '<button class=btn style="margin-top:12px" onclick="hacerGrifo(\''+esc(id)+'\')">Pedir al grifo</button>'+
    '<button style="margin-top:12px;margin-left:8px" onclick=cerrar()>Cancelar</button><div class=msg id=gmsg></div>');
}
async function hacerGrifo(id){
  const m=$("gmsg");m.textContent="Pidiendo al grifo…";
  const d=await jpost("/api/proyecto/grifo",{id,passphrase:$("gpass").value});
  if(!d.ok){m.innerHTML='<span style=color:var(--mal)>'+esc(d.error)+'</span>';return;}
  m.innerHTML='✅ '+esc(d.resumen||'grifo OK')+'<br><span class=sm>rk: '+esc(d.rk||'')+'</span>';
}
function desplegar(id){
  modal('<h2>Desplegar · '+esc(id)+'</h2>'+
    '<p class=sm>Se renderiza el contrato y se firma con el deployer. En seco (dry-run) valida sin gastar gas; enviar de verdad consume KDA.</p>'+
    '<label>Contraseña de cifrado</label><input id=dpass type=password>'+
    '<label style="margin-top:8px"><input type=checkbox id=denv style="width:auto;margin-right:6px">Enviar de verdad (gasta gas)</label>'+
    '<button class=btn style="margin-top:12px" onclick="hacerDesplegar(\''+esc(id)+'\')">Desplegar</button>'+
    '<button style="margin-top:12px;margin-left:8px" onclick=cerrar()>Cancelar</button><div class=msg id=dmsg></div>');
}
async function hacerDesplegar(id){
  const m=$("dmsg");m.textContent="Firmando…";
  const d=await jpost("/api/proyecto/desplegar",{id,passphrase:$("dpass").value,enviar:$("denv").checked});
  if(!d.ok){m.innerHTML='<span style=color:var(--mal)>'+esc(d.error)+'</span>';return;}
  if(d.enviado===false)m.innerHTML='✅ Dry-run OK · contrato '+esc(d.modulo)+' ('+d.lineas+' líneas) firmado y validado, no difundido.';
  else if(d.pendiente)m.innerHTML='⏳ Enviado, pendiente. rk: '+esc(d.rk);
  else m.innerHTML='✅ Desplegado. rk: '+esc(d.rk);
}
if("serviceWorker" in navigator)navigator.serviceWorker.register("/sw.js?"+"__VER__");
render();
</script></body></html>"""
