# -*- coding: utf-8 -*-
# Plantilla del portal del FONDO (parametrizada). Todas las etiquetas visibles salen de
# variables de la instalacion (portal.json), inyectadas por _render:
# __VER__ __MOD__ __NET__ __KOB__ (moneda) __SIMBOLO__ (token) __NOMBRE__ (fondo) __ADMIN__
PAGE = r"""<!doctype html><html lang=es><head>
<meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>__NOMBRE__ — fondo tokenizado</title>
<link rel=manifest href=/manifest.json><meta name=theme-color content="#0b1220">
<script>document.documentElement.setAttribute("data-tema",localStorage.getItem("kl1_tema")||"claro")</script>
<style>
:root{--bg:#0b1220;--panel:#0e1526;--card:#111a2e;--card2:#0c1322;--linea:#24304a;--tinta:#e6edf7;--suave:#93a3bd;--ok:#34d399;--mal:#f87171;--acc:#5eead4;--acc2:#38bdf8;
--nav-label:#5b6b86;--nav-hover:#141f38;--nav-activo-bg:rgba(94,234,212,.12);--nav-activo-tx:#5eead4}
html[data-tema="claro"]{--bg:#f5f7fb;--panel:#ffffff;--card:#ffffff;--card2:#eef2f8;--linea:#e2e8f0;--tinta:#0f1a2e;--suave:#5b6b86;--acc:#0d9488;--acc2:#0284c7;
--nav-label:#8494ad;--nav-hover:#f1f5fb;--nav-activo-bg:rgba(13,148,136,.12);--nav-activo-tx:#0d9488}
*{box-sizing:border-box}html,body{height:100%}
body{margin:0;font-family:system-ui,Segoe UI,Roboto,sans-serif;background:var(--bg);color:var(--tinta)}
a{color:var(--acc2)}
button{font:inherit;cursor:pointer;border-radius:10px;border:1px solid var(--linea);background:var(--card);color:var(--tinta);padding:9px 14px}
.btn-main{background:linear-gradient(90deg,var(--acc),var(--acc2));color:#062018;border:0;font-weight:700}
.btn-main:disabled{opacity:.5;cursor:default}
input,select{font:inherit;background:var(--card2);border:1px solid var(--linea);color:var(--tinta);border-radius:9px;padding:9px 11px;width:100%}
label{display:block;font-size:12px;color:var(--suave);margin:10px 0 4px}
.hid{display:none!important}

/* ---- pantalla cerrada ---- */
.hero{max-width:520px;margin:12vh auto;text-align:center;padding:0 16px}
.hero .big{font-weight:800;font-size:44px;color:var(--acc);letter-spacing:2px}
.hero h1{font-size:28px;margin:10px 0}.hero p{color:var(--suave);line-height:1.6}

/* ---- layout con sidebar ---- */
.app{display:flex;min-height:100vh}
.sidebar{width:236px;flex:none;background:var(--panel);border-right:1px solid var(--linea);display:flex;flex-direction:column;padding:14px 0}
.brand{display:flex;align-items:center;gap:10px;padding:6px 16px 16px}
.brand .box{width:34px;height:34px;border-radius:10px;background:linear-gradient(135deg,var(--acc),var(--acc2));display:flex;align-items:center;justify-content:center;color:#052018;font-weight:800;font-size:15px}
.brand .nom{font-weight:700;line-height:1.05}.brand .sub{font-size:11px;color:var(--suave)}
.nav-grupo{padding:8px .6rem}
.nav-label{font-size:.66rem;font-weight:600;letter-spacing:.07em;text-transform:uppercase;color:var(--nav-label);padding:6px 10px 4px}
.nav-item{display:flex;align-items:center;gap:11px;padding:9px 11px;border-radius:9px;color:var(--suave);cursor:pointer;font-size:14px;user-select:none}
.nav-item:hover{background:var(--nav-hover)}
.nav-item.on{background:var(--nav-activo-bg);color:var(--nav-activo-tx);font-weight:500}
.nav-ic{width:18px;height:18px;flex:none}
.sidebar-foot{margin-top:auto;padding:10px .6rem 0;border-top:1px solid var(--linea)}
.content{flex:1;display:flex;flex-direction:column;min-width:0}
.topbar{display:flex;align-items:center;gap:12px;padding:12px 20px;border-bottom:1px solid var(--linea);position:sticky;top:0;background:var(--bg);z-index:5}
.badge{font-size:11px;color:#f0b75e;border:1px solid #6b5a2e;background:#221c0e;border-radius:20px;padding:2px 8px}
.sp{flex:1}
.wbtn.on{border-color:var(--acc);color:var(--acc)}
main{padding:20px;max-width:940px;width:100%;margin:0 auto}

.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:12px}
.card{background:var(--card);border:1px solid var(--linea);border-radius:14px;padding:16px}
.k{color:var(--suave);font-size:13px}.v{font-size:22px;font-weight:700;margin-top:4px}.v.sm{font-size:16px}
.row{display:flex;justify-content:space-between;padding:7px 0;border-bottom:1px solid var(--linea)}.row:last-child{border:0}
.msg{margin-top:10px;font-size:14px;min-height:18px}
.pill{font-size:11px;border-radius:20px;padding:2px 9px;border:1px solid var(--linea)}
.pill.ok{color:var(--ok);border-color:#1c5c45}.pill.no{color:var(--mal);border-color:#5c1c1c}
.prop{border:1px solid var(--linea);border-radius:12px;padding:14px;margin-bottom:10px}
.bar{height:8px;background:var(--card2);border-radius:6px;overflow:hidden;margin:4px 0}.bar>i{display:block;height:100%;background:var(--acc)}
small.mut{color:var(--suave)}
table{width:100%;border-collapse:collapse;font-size:14px}td,th{padding:6px 4px;border-bottom:1px solid var(--linea);text-align:left}
.foot{color:var(--suave);font-size:12px;text-align:center;padding:18px}
.ov{position:fixed;inset:0;background:rgba(0,0,0,.55);display:flex;align-items:center;justify-content:center;z-index:20}
.modal{background:var(--card);border:1px solid var(--linea);border-radius:16px;padding:18px;width:340px;max-width:92vw}
.sec-title{font-size:18px;font-weight:700;margin:0 0 14px}

@media(max-width:820px){
  .app{flex-direction:column}
  .sidebar{width:100%;flex-direction:row;overflow-x:auto;border-right:0;border-bottom:1px solid var(--linea);padding:8px}
  .brand{display:none}.nav-label{display:none}.nav-grupo{display:flex;padding:0}
  .sidebar-foot{margin:0;border-top:0;border-left:1px solid var(--linea)}
  .nav-item.on{background:transparent;border-bottom:3px solid var(--acc);border-radius:0}
}
</style></head><body>

<!-- PANTALLA CERRADA -->
<div id="cerrado" class="hero">
  <div class="big">__NOMBRE__</div>
  <h1>Fondo inmobiliario tokenizado</h1>
  <p>Copropiedad fraccionada de locales: cada __SIMBOLO__ es una porción del fondo y de su alquiler.
     <br>Prototipo de juguete sobre testnet06 (Kadena).</p>
  <p><b>Conecta tu wallet para entrar.</b></p>
  <button class="btn-main" style="font-size:16px;padding:12px 22px" onclick="conectar()">Conectar eckoWALLET</button>
</div>

<!-- APP -->
<div id="app" class="app hid">
  <aside class="sidebar">
    <div class="brand"><div class="box">__SIMBOLO__</div><div><div class="nom">__NOMBRE__</div><div class="sub">Fondo tokenizado</div></div></div>
    <nav class="nav-grupo" id="grp-fondo" style="display:block">
      <div class="nav-label">Fondo</div>
      <div class="nav-item on" data-t="resumen" onclick="tab('resumen')"><svg class="nav-ic" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="7" height="7"/><rect x="14" y="3" width="7" height="7"/><rect x="14" y="14" width="7" height="7"/><rect x="3" y="14" width="7" height="7"/></svg>Resumen</div>
      <div class="nav-item" data-t="cuenta" onclick="tab('cuenta')"><svg class="nav-ic" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="8" r="4"/><path d="M4 20c0-4 4-6 8-6s8 2 8 6"/></svg>Mi cuenta</div>
      <div class="nav-item" data-t="preventa" onclick="tab('preventa')"><svg class="nav-ic" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="m3 11 18-5v12L3 14v-3z"/><path d="M11.6 16.8a3 3 0 1 1-5.8-1.6"/></svg>Preventa</div>
    </nav>
    <nav class="nav-grupo">
      <div class="nav-label">Comunidad</div>
      <div class="nav-item" data-t="votos" onclick="tab('votos')"><svg class="nav-ic" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="m9 11 3 3L22 4"/><path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11"/></svg>Votaciones</div>
      <div class="nav-item" data-t="libro" onclick="tab('libro')"><svg class="nav-ic" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/></svg>Libro</div>
    </nav>
    <nav class="nav-grupo hid" id="grp-admin">
      <div class="nav-label">Administración</div>
      <div class="nav-item" data-t="admin-cuentas" onclick="tab('admin-cuentas')"><svg class="nav-ic" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M3 21h18"/><path d="M5 21V7l7-4 7 4v14"/><path d="M9 9h.01"/><path d="M9 13h.01"/><path d="M9 17h.01"/><path d="M15 9h.01"/><path d="M15 13h.01"/><path d="M15 17h.01"/></svg>Cuentas</div>
      <div class="nav-item" data-t="admin-wl" onclick="tab('admin-wl')"><svg class="nav-ic" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="m16 11 2 2 4-4"/></svg>Lista blanca</div>
      <div class="nav-item" data-t="admin-emision" onclick="tab('admin-emision')"><svg class="nav-ic" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="8" cy="8" r="6"/><path d="M18.09 10.37A6 6 0 1 1 10.34 18"/><path d="M7 6h1v4"/></svg>Emisión</div>
      <div class="nav-item" data-t="admin-teso" onclick="tab('admin-teso')"><svg class="nav-ic" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12V7H5a2 2 0 0 1 0-4h14v4"/><path d="M3 5v14a2 2 0 0 0 2 2h16v-5"/><path d="M18 12a2 2 0 0 0 0 4h4v-4Z"/></svg>Tesorería</div>
      <div class="nav-item" data-t="admin-gob" onclick="tab('admin-gob')"><svg class="nav-ic" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="m16 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z"/><path d="m2 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z"/><path d="M7 21h10"/><path d="M12 3v18"/><path d="M3 7h2c2 0 5-1 7-2 2 1 5 2 7 2h2"/></svg>Gobernanza</div>
      <div class="nav-item" data-t="admin-liq" onclick="tab('admin-liq')"><svg class="nav-ic" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M8.5 14.5A2.5 2.5 0 0 0 11 12c0-1.38-.5-2-1-3-1.072-2.143-.224-4.054 2-6 .5 2.5 2 4.9 4 6.5 2 1.6 3 3.5 3 5.5a7 7 0 1 1-14 0c0-1.153.433-2.294 1-3a2.5 2.5 0 0 0 2.5 2.5z"/></svg>Liquidación</div>
    </nav>
  </aside>

  <div class="content">
    <div class="topbar">
      <span class="badge">testnet · juguete</span><span class="sp"></span>
      <button id="langbtn" title="Language / Idioma" onclick="toggleLang()" style="padding:9px 12px">EN</button>
      <button id="tema" title="Cambiar tema" onclick="toggleTema()" style="padding:9px 12px">◐</button>
      <button class="wbtn" id="wbtn" onclick="conectar()">Conectar wallet</button>
    </div>
    <main>

    <section id="s-resumen"><h2 class="sec-title">Resumen del fondo</h2>
      <div class="grid">
        <div class="card"><div class="k">NAV (valor por token)</div><div class="v" id="f-nav">—</div></div>
        <div class="card"><div class="k">Tokens en circulación</div><div class="v" id="f-supply">—</div></div>
        <div class="card"><div class="k">Valor inmuebles</div><div class="v" id="f-inm">—</div></div>
        <div class="card"><div class="k">Caja del fondo (KOB)</div><div class="v" id="f-caja">—</div></div>
      </div>
      <div class="card" style="margin-top:12px">
        <div class="row"><span class="k">Wallet de la comunidad (caja on-chain)</span><span class="v sm" id="f-cajakob">—</span></div>
        <div class="row"><span class="k">Cuenta de custodia</span><span class="v sm" id="f-cuenta">—</span></div>
        <div class="row" id="f-red-row" style="display:none"><span class="k">⚠ Fondo en redención</span><span class="v sm" id="f-red">—</span></div>
      </div>
      <div class="card hid" id="res-prev" style="margin-top:12px;border-color:#2e5c6b"></div>
    </section>

    <section id="s-cuenta" class="hid"><h2 class="sec-title">Mi cuenta</h2>
      <div class="grid">
        <div class="card"><div class="k">Tus __SIMBOLO__</div><div class="v" id="c-bal">—</div></div>
        <div class="card"><div class="k">Valor aprox.</div><div class="v" id="c-val">—</div></div>
        <div class="card"><div class="k">Lista blanca</div><div class="v sm" id="c-appr">—</div></div>
      </div>
      <div class="card" style="margin-top:12px">
        <small class="mut">Los dividendos se pagan automáticamente a tu wallet según tu % cuando la empresa los reparte. No hay que reclamar nada.</small>
      </div>
      <div class="card hid" id="c-redbox" style="margin-top:12px;border-color:#6b5a2e">
        <div class="k">Redención abierta — puedes vender tus __SIMBOLO__ al fondo a precio fijo</div>
        <button class="btn-main" style="margin-top:10px;width:100%" onclick="redimir()">Redimir mis __SIMBOLO__</button>
        <div class="msg" id="c-redmsg"></div>
      </div>
    </section>

    <section id="s-preventa" class="hid"><h2 class="sec-title">Preventas</h2>
      <div id="preventas-list"><small class="mut">Cargando…</small></div>
    </section>

    <section id="s-votos" class="hid"><h2 class="sec-title">Votaciones</h2><div id="votos-list"><small class="mut">Cargando…</small></div></section>

    <section id="s-libro" class="hid"><h2 class="sec-title">Libro de registros</h2>
      <div style="display:flex;gap:8px;margin-bottom:12px;flex-wrap:wrap">
        <button onclick="descargarFiscalidad()">⤓ Mi fiscalidad (CSV)</button>
        <button id="lib-full" class="hid" onclick="descargarLibro()">⤓ Libro completo (CSV)</button>
      </div>
      <div id="libro-list"><small class="mut">Cargando…</small></div>
      <small class="mut">Pincha en un apunte para ver el detalle y la transacción en blockchain.</small>
    </section>

    <section id="s-admin-cuentas" class="hid"><h2 class="sec-title">Cuentas · estructura</h2>
      <div class="card" style="margin-bottom:12px">
        <b>Dos cosas viajan en el fondo</b>
        <div class="row"><span class="k">__SIMBOLO__ — participaciones</span><span class="v sm">la propiedad (las “acciones”)</span></div>
        <div class="row"><span class="k">KOB — dinero</span><span class="v sm">el efectivo (alquiler · gastos · dividendos)</span></div>
        <small class="mut">Una misma wallet (k:…) puede guardar las dos a la vez. Los socios tienen sus __SIMBOLO__ en su propia wallet (ver Lista blanca).</small>
      </div>
      <div id="cuentas-list"><small class="mut">Cargando…</small></div>
    </section>

    <section id="s-admin-wl" class="hid"><h2 class="sec-title">Lista blanca · KYC</h2>
      <div class="card"><b>Aprobar / editar wallet</b>
        <label>Wallet (k:…)</label><input id="a-wl-w" placeholder="k:...">
        <label>DNI</label><input id="a-wl-dni"><label>Nombre</label><input id="a-wl-nom">
        <div style="display:flex;gap:8px;margin-top:10px"><button class="btn-main" onclick="admWhitelist(true)">Aprobar</button><button onclick="admWhitelist(false)">Revocar</button></div>
        <div class="msg" id="a-wl-msg"></div>
      </div>
      <div class="card" style="margin-top:12px"><b>Wallets en lista blanca</b>
        <div id="wl-list" style="margin-top:10px"><small class="mut">…</small></div>
      </div>
    </section>

    <section id="s-admin-emision" class="hid"><h2 class="sec-title">Emisión</h2>
      <div class="card" style="margin-bottom:12px">
        <details><summary style="cursor:pointer;font-weight:700;font-size:16px">Nueva preventa</summary>
        <div style="margin-top:12px">
        <div class="grid" style="grid-template-columns:1fr 1fr;gap:8px">
          <div><label>ID corto</label><input id="a-prev-id" placeholder="local-1"></div>
          <div><label>Precio del local (KOB)</label><input id="a-prev-precio" type="number" placeholder="50000" oninput="calcObjetivo()"></div>
          <div><label>Nombre</label><input id="a-prev-nom" placeholder="Local Centro"></div>
          <div><label>Tipo</label><input id="a-prev-tipo" placeholder="Local comercial"></div>
          <div><label>Dirección</label><input id="a-prev-dir" placeholder="C/ Mayor 3, Palma"></div>
          <div><label>Estado</label><input id="a-prev-est" placeholder="Alquilado / Vacío / En obras"></div>
          <div><label>Superficie</label><input id="a-prev-sup" placeholder="70 m²"></div>
          <div><label>Renta mensual</label><input id="a-prev-renta" placeholder="500 €/mes"></div>
          <div><label>Rentabilidad estimada</label><input id="a-prev-rent" placeholder="7,2 % anual"></div>
        </div>
        <label>Descripción</label><input id="a-prev-desc" placeholder="Detalles públicos del inmueble…">
        <div style="margin-top:12px;font-weight:600">Gastos de compra</div>
        <div class="grid" style="grid-template-columns:1fr 1fr;gap:8px">
          <div><label>Notaría (KOB)</label><input id="a-prev-notaria" type="number" placeholder="0" oninput="calcObjetivo()"></div>
          <div><label>Abogado (KOB)</label><input id="a-prev-abogado" type="number" placeholder="0" oninput="calcObjetivo()"></div>
          <div><label>Gestoría (KOB)</label><input id="a-prev-gestoria" type="number" placeholder="0" oninput="calcObjetivo()"></div>
          <div><label>Impuestos / ITP (KOB)</label><input id="a-prev-impuestos" type="number" placeholder="0" oninput="calcObjetivo()"></div>
          <div><label>Otros gastos (KOB)</label><input id="a-prev-otros" type="number" placeholder="0" oninput="calcObjetivo()"></div>
        </div>
        <div class="card" style="margin-top:10px;background:var(--card2)"><div class="row" style="border:0"><span class="k">Objetivo total a recaudar</span><span class="v" id="a-prev-obj">— KOB</span></div><small class="mut">Precio del local + gastos de compra. Es lo que los socios financian.</small></div>
        <button class="btn-main" style="margin-top:10px;width:100%" onclick="revisarPreventa()">Revisar y abrir preventa</button>
        <div class="msg" id="a-prev-msg"></div>
        </div></details>
        <div id="a-prev-list" style="margin-top:12px"></div>
      </div>
      <div class="card"><b>Revalorización (tasador) — por local</b>
        <div id="a-loc-list" style="margin-top:10px"><small class="mut">Cargando…</small></div>
        <div class="msg" id="a-tas-msg"></div>
        <small class="mut">Cada local se valora por separado; el valor del fondo es la suma. Sube o baja el NAV. La compra de un local se hace desde su preventa al 100%.</small>
      </div>
    </section>

    <section id="s-admin-teso" class="hid"><h2 class="sec-title">Tesorería</h2>
      <p class="mut" style="margin:-6px 0 16px;font-size:13px">Ingresos, pagos y reparto del fondo. Cada movimiento queda en la blockchain.</p>
      <div class="grid">
        <div class="card">
          <div style="display:flex;align-items:center;gap:10px;margin-bottom:14px">
            <span style="flex:none;width:34px;height:34px;border-radius:50%;background:var(--card2);display:inline-flex;align-items:center;justify-content:center;color:var(--acc)"><svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M12 5v14"/><path d="m5 12 7 7 7-7"/></svg></span>
            <div><div style="font-weight:600;font-size:15px">Ingresar alquiler</div><div class="mut" style="font-size:12px">Entra a la caja</div></div>
          </div>
          <label>Importe (KOB)</label><input id="a-alq" type="number" placeholder="500">
          <label>Concepto / origen</label><input id="a-alq-n" placeholder="alquiler local A, junio">
          <button class="btn-main" style="margin-top:12px;width:100%" onclick="admAlquiler()">Depositar</button><div class="msg" id="a-alq-msg"></div>
          <small class="mut">Si falta KOB: <a href="#" onclick="admKob();return false">acuñar juguete a la gestora</a></small>
        </div>
        <div class="card">
          <div style="display:flex;align-items:center;gap:10px;margin-bottom:14px">
            <span style="flex:none;width:34px;height:34px;border-radius:50%;background:var(--card2);display:inline-flex;align-items:center;justify-content:center;color:var(--acc)"><svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M12 19V5"/><path d="m5 12 7-7 7 7"/></svg></span>
            <div><div style="font-weight:600;font-size:15px">Pagar</div><div class="mut" style="font-size:12px">Sale de la caja</div></div>
          </div>
          <label>Importe (KOB)</label><input id="a-gas" type="number" placeholder="1200">
          <label>Concepto (queda en la blockchain)</label><input id="a-gas-n" placeholder="notaría / gestoría / ITP / IBI / proveedor">
          <label>Destino (vacío = tu wallet de gestor)</label><input id="a-gas-to" placeholder="k:… del proveedor si cobra en USDC">
          <button class="btn-main" style="margin-top:12px;width:100%" onclick="admGasto()">Pagar</button><div class="msg" id="a-gas-msg"></div>
        </div>
        <div class="card">
          <div style="display:flex;align-items:center;gap:10px;margin-bottom:14px">
            <span style="flex:none;width:34px;height:34px;border-radius:50%;background:var(--card2);display:inline-flex;align-items:center;justify-content:center;color:var(--acc)"><svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/></svg></span>
            <div><div style="font-weight:600;font-size:15px">Repartir dividendo</div><div class="mut" style="font-size:12px">A cada socio por %</div></div>
          </div>
          <label>Total a repartir (KOB de la caja)</label><input id="a-div" type="number" placeholder="3000">
          <button class="btn-main" style="margin-top:12px;width:100%" onclick="admDividendo()">Repartir por %</button><div class="msg" id="a-div-msg"></div>
          <small class="mut">Se paga a cada socio su parte según su % (saldo/supply), desde la caja.</small>
        </div>
      </div>
    </section>

    <section id="s-admin-gob" class="hid"><h2 class="sec-title">Gobernanza</h2>
      <div class="card"><b>Nueva votación</b>
        <label>ID corto</label><input id="a-p-id" placeholder="p1"><label>Pregunta</label><input id="a-p-desc" placeholder="¿Repartir o reinvertir?">
        <label>Opciones (separadas por coma)</label><input id="a-p-opts" placeholder="repartir, reinvertir">
        <label>Días de plazo</label><input id="a-p-dias" type="number" value="7">
        <button class="btn-main" style="margin-top:10px;width:100%" onclick="admPropuesta()">Abrir votación</button><div class="msg" id="a-p-msg"></div>
      </div>
    </section>

    <section id="s-admin-liq" class="hid"><h2 class="sec-title">Liquidación</h2>
      <div class="card" style="border-color:#6b2e2e"><b>Redención</b>
        <label>Precio de venta del inmueble (KOB)</label><input id="a-red" type="number">
        <button class="btn-main" style="margin-top:10px;width:100%;background:#f87171;color:#210" onclick="admRedencion()">Abrir redención</button><div class="msg" id="a-red-msg"></div>
        <small class="mut" style="display:block;margin-top:8px">Bloquea mint y dividendos; fija el precio fijo de recompra.</small>
      </div>
    </section>

    <div class="foot">__NOMBRE__ · __NET__ · __VER__</div>
    </main>
  </div>
</div>

<script>
const NET="__NET__", KOB="__KOB__", SYM="__SIMBOLO__", NOM="__NOMBRE__";
let _cuenta=null, _admin=false, _rol="gestor";
const $=id=>document.getElementById(id);
function fmt(n,d){return (n==null||isNaN(n))?"—":Number(n).toLocaleString("es-ES",{maximumFractionDigits:d==null?4:d})}
function esc(s){return String(s==null?"":s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));}
// ---- Idioma ES/EN: traduce el texto estático de la interfaz (menú, títulos, etiquetas, botones) ----
const _I18N={
 "Fondo":"Fund","Resumen":"Overview","Mi cuenta":"My account","Preventa":"Presale","Comunidad":"Community",
 "Votaciones":"Voting","Libro":"Ledger","Administración":"Administration","Cuentas":"Accounts","Lista blanca":"Whitelist",
 "Emisión":"Issuance","Tesorería":"Treasury","Gobernanza":"Governance","Liquidación":"Redemption",
 "testnet · juguete":"testnet · sandbox","Conectar wallet":"Connect wallet","Fondo tokenizado":"Tokenized fund",
 "Resumen del fondo":"Fund overview","Preventas":"Presales","Libro de registros":"Ledger",
 "Cuentas · estructura":"Accounts · structure","Lista blanca · KYC":"Whitelist · KYC",
 "NAV (valor por token)":"NAV (value per token)","Tokens en circulación":"Tokens in circulation",
 "Valor inmuebles":"Property value","Caja del fondo (KOB)":"Fund cash (KOB)","Valor aprox.":"Approx. value",
 "Wallet de la comunidad (caja on-chain)":"Community wallet (on-chain cash)","Cuenta de custodia":"Custody account",
 "Ingresos, pagos y reparto del fondo. Cada movimiento queda en la blockchain.":"Income, payments and distribution of the fund. Every movement is recorded on-chain.",
 "Ingresar alquiler":"Deposit rent","Entra a la caja":"Into the cash","Pagar":"Pay","Sale de la caja":"Out of the cash",
 "Repartir dividendo":"Distribute dividend","A cada socio por %":"To each holder by %","Depositar":"Deposit",
 "Importe (KOB)":"Amount (KOB)","Concepto / origen":"Concept / source","Repartir por %":"Distribute by %",
 "Concepto (queda en la blockchain)":"Concept (recorded on-chain)","Total a repartir (KOB de la caja)":"Total to distribute (KOB from cash)",
 "Aprobar / editar wallet":"Approve / edit wallet","Aprobar":"Approve","Revocar":"Revoke","Nombre":"Name","Descripción":"Description",
 "Wallets en lista blanca":"Whitelisted wallets","Nueva preventa":"New presale","Gastos de compra":"Purchase costs",
 "Objetivo total a recaudar":"Total funding target","Revisar y abrir preventa":"Review and open presale",
 "Acceso administración":"Administration access","Entrar":"Enter","Cargando…":"Loading…",
 "Precio del local + gastos de compra. Es lo que los socios financian.":"Property price + purchase costs. This is what holders fund."
};
const _I18N_REV={}; for(const k in _I18N) _I18N_REV[_I18N[k]]=k;
let _lang=localStorage.getItem("f_lang")||"es";
function _tw(node,map){
  if(node.nodeType===3){const raw=node.nodeValue,t=raw.trim(); if(t&&map[t]) node.nodeValue=raw.replace(t,map[t]);}
  else if(node.nodeType===1&&node.tagName!=="SCRIPT"&&node.tagName!=="STYLE"){for(const c of node.childNodes)_tw(c,map);}
}
function setLang(l){if(l===_lang)return;_tw(document.body,l==="en"?_I18N:_I18N_REV);_lang=l;localStorage.setItem("f_lang",l);const b=$("langbtn");if(b)b.textContent=(l==="en"?"ES":"EN");}
function toggleLang(){setLang(_lang==="en"?"es":"en");}

async function conectar(){
  if(!window.kadena||!window.kadena.isKadena){alert("Instala la extensión eckoWALLET.");return;}
  try{
    const r=await window.kadena.request({method:"kda_connect",networkId:NET});
    const acc=(r&&r.account)?r.account:r; _cuenta=acc.account||acc;
    localStorage.setItem("kl1_cuenta",_cuenta); entrar();
  }catch(e){alert("No se pudo conectar: "+(e.message||e));}
}
function entrar(){
  $("wbtn").textContent=_cuenta.slice(0,7)+"…"+_cuenta.slice(-4); $("wbtn").classList.add("on");
  $("cerrado").classList.add("hid"); $("app").classList.remove("hid");
  cargarFondo(); cargarCuenta();
}
async function autoConectar(){
  try{ if(window.kadena&&window.kadena.isKadena){
    const r=await window.kadena.request({method:"kda_checkStatus",networkId:NET});
    if(r&&(r.account||r.status==="success")){ _cuenta=(r.account&&(r.account.account||r.account))||localStorage.getItem("kl1_cuenta"); if(_cuenta){entrar();return;} }
  }}catch(e){}
}
function tab(t){
  document.querySelectorAll("main > section").forEach(s=>s.classList.add("hid"));
  const el=$("s-"+t); if(el)el.classList.remove("hid");
  document.querySelectorAll(".nav-item[data-t]").forEach(b=>b.classList.toggle("on",b.dataset.t===t));
  const load={resumen:cargarFondo,cuenta:cargarCuenta,votos:cargarVotos,libro:cargarLibro,preventa:cargarPreventa,"admin-wl":cargarWhitelist,"admin-cuentas":cargarCuentas,"admin-emision":()=>{cargarFondo();admListPreventas();admListLocales();}};
  if(load[t])load[t]();
}
async function cargarCuentas(){
  const c=$("cuentas-list"); c.innerHTML='<small class="mut">Cargando…</small>';
  const d=await (await fetch("/api/admin/cuentas")).json();
  if(!d.ok){c.innerHTML='<small class="mut">error</small>';return;}
  c.innerHTML="";
  d.cuentas.forEach(x=>{
    const dir=x.address||"—";
    c.innerHTML+='<div class="card" style="margin-bottom:12px">'+
      '<div style="display:flex;justify-content:space-between;align-items:center"><b>'+x.rol+'</b><span class="pill">'+x.tipo+'</span></div>'+
      '<div class="row"><span class="k">Dirección</span><span class="v sm" title="'+dir+'">'+dir.slice(0,16)+'…'+dir.slice(-4)+'</span></div>'+
      (x.kl1!=null?'<div class="row"><span class="k">Saldo '+SYM+' (participaciones)</span><span class="v sm">'+fmt(x.kl1,2)+' '+SYM+'</span></div>':'')+
      '<div class="row"><span class="k">Saldo KOB (dinero)</span><span class="v sm">'+(x.kob==null?'0':fmt(x.kob,2))+' KOB</span></div>'+
      '<small class="mut" style="display:block;margin-top:8px">'+x.expl+'</small></div>';
  });
}
function aplicarTema(x){document.documentElement.setAttribute("data-tema",x);localStorage.setItem("kl1_tema",x);}
function toggleTema(){aplicarTema(document.documentElement.getAttribute("data-tema")==="claro"?"oscuro":"claro");}
async function cargarWhitelist(){
  const c=$("wl-list"); c.innerHTML='<small class="mut">Cargando…</small>';
  const d=await (await fetch("/api/admin/whitelist-list")).json();
  if(!d.ok){c.innerHTML='<small class="mut">error</small>';return;}
  if(!d.lista.length){c.innerHTML='<small class="mut">Aún no hay wallets.</small>';return;}
  let h='<table><tr><th>Wallet</th><th>KYC</th><th>Estado</th><th></th></tr>';
  d.lista.forEach(w=>{
    const kyc=esc((w.nombre||'')+(w.dni?' · '+w.dni:''));
    h+='<tr><td title="'+w.account+'">'+w.account.slice(0,10)+'…'+w.account.slice(-4)+'</td>'+
       '<td><small class=mut>'+(kyc||'—')+'</small></td>'+
       '<td>'+(w.approved?'<span class="pill ok">aprobada</span>':'<span class="pill no">revocada</span>')+'</td>'+
       '<td style="white-space:nowrap"><button onclick="editarWL(this)" data-w="'+w.account+'" data-d="'+esc(w.dni||'')+'" data-n="'+esc(w.nombre||'')+'">✎</button> '+
       (w.approved?'<button onclick="wlRevocar(\''+w.account+'\')">Revocar</button>':'')+'</td></tr>';
  });
  c.innerHTML=h+'</table>';
}
function editarWL(b){$("a-wl-w").value=b.dataset.w;$("a-wl-dni").value=b.dataset.d;$("a-wl-nom").value=b.dataset.n;$("a-wl-w").scrollIntoView({behavior:"smooth",block:"center"});}
async function wlRevocar(w){if(!confirm("¿Revocar "+w.slice(0,12)+"…?"))return;await post("/api/admin/whitelist",{wallet:w,approved:false},$("a-wl-msg"));cargarWhitelist();}

let _fondo={};
async function cargarFondo(){
  try{const d=await (await fetch("/api/fondo")).json(); _fondo=d;
    $("f-nav").textContent=fmt(d.nav,4); $("f-supply").textContent=fmt(d.supply,2);
    $("f-inm").textContent=fmt(d.valor_inmuebles,2)+" "+KOB; $("f-caja").textContent=fmt(d.caja,2)+" "+KOB;
    $("f-cajakob").textContent=(d.caja_kob==null?"0":fmt(d.caja_kob,2))+" "+KOB;
    $("f-cuenta").textContent=d.cuenta_caja?d.cuenta_caja.slice(0,12)+"…":"—";
    if(d.redemption_open){$("f-red-row").style.display="flex";$("f-red").textContent=fmt(d.redeem_price,4)+" "+KOB+"/"+SYM;}
  }catch(e){}
}
function dr(k,v){return '<div class="row"><span class="k">'+k+'</span><span class="v sm">'+v+'</span></div>';}
function barra(p){const pc=Math.min(100,p.pct||0);
  return '<div class="bar" style="height:12px;margin:10px 0"><i style="width:'+pc+'%"></i></div>'+
    '<div style="display:flex;justify-content:space-between"><span class="k">'+fmt(p.raised,2)+' / '+fmt(p.target,2)+' '+KOB+'</span><span class="k">'+pc.toFixed(1)+'%</span></div>';}
async function cargarPreventa(){
  await cargarCuenta();
  const d=await (await fetch("/api/preventas")).json();
  const c=$("preventas-list");
  if(!d.ok||!d.preventas.length){c.innerHTML='<div class="card"><small class="mut">Aún no hay preventas.</small></div>';return;}
  c.innerHTML="";
  d.preventas.forEach(p=>{const open=p.status==="open",pc=Math.min(100,p.pct||0);
    const campos=[["Tipo",p.tipo],["Dirección",p.direccion],["Estado",p.estado],["Superficie",p.superficie],["Renta mensual",p.renta],["Rentabilidad",p.rentabilidad]];
    const detalle=campos.filter(x=>x[1]).map(x=>dr(x[0],esc(x[1]))).join("");
    const gastos=[["Precio del local",p.precio_local],["Notaría",p.c_notaria],["Abogado",p.c_abogado],["Gestoría",p.c_gestoria],["Impuestos / ITP",p.c_impuestos],["Otros gastos",p.c_otros]];
    const gr=gastos.filter(x=>Number(x[1])>0).map(x=>dr(x[0],fmt(Number(x[1]),2)+" "+KOB)).join("");
    const bloqueGastos=gr?('<div style="margin:8px 0 2px;font-weight:600;font-size:13px">Desglose de la compra</div>'+gr+dr("<b>Objetivo total</b>",fmt(p.target,2)+" "+KOB)):"";
    c.innerHTML+='<details class="prop"'+(open?' open':'')+'>'+
      '<summary style="cursor:pointer;display:flex;justify-content:space-between;align-items:center;gap:10px">'+
        '<span><b>'+esc(p.nombre||p.id)+'</b>'+(p.tipo?' <small class=mut>· '+esc(p.tipo)+'</small>':'')+(p.direccion?'<br><small class=mut>'+esc(p.direccion)+'</small>':'')+'</span>'+
        '<span class="pill '+(open?'ok':'no')+'" style="white-space:nowrap">'+(open?('abierta · '+pc.toFixed(0)+'%'):('cerrada · '+pc.toFixed(0)+'%'))+'</span>'+
      '</summary><div style="margin-top:10px">'+
        detalle+
        (p.descripcion?'<small class="mut" style="display:block;margin:6px 0">'+esc(p.descripcion)+'</small>':'')+
        bloqueGastos+
        barra(p)+
        dr("Estado de la ronda",open?"Abierta a socios":"Cerrada")+
        (open
          ?('<div style="margin-top:10px;display:flex;gap:8px"><input type="number" id="buy-'+p.id+'" placeholder="KOB"><button class="btn-main" onclick="comprar(\''+p.id+'\')">Comprar</button></div><div class="msg" id="buym-'+p.id+'"></div>')
          :'<small class="mut">Preventa cerrada — ya no admite nuevas compras.</small>')+
      '</div></details>';
  });
}
async function cargarCuenta(){
  if(!_cuenta)return;
  try{const d=await (await fetch("/api/cuenta?wallet="+encodeURIComponent(_cuenta))).json();
    if(!d.ok)return;
    $("c-bal").textContent=fmt(d.balance,2); $("c-val").textContent=fmt(d.balance*(_fondo.nav||0),2)+" "+KOB;
    $("c-appr").innerHTML=d.approved?'<span class="pill ok">aprobada</span>':'<span class="pill no">no aprobada</span>';
    $("c-redbox").classList.toggle("hid",!(_fondo.redemption_open&&d.balance>0));
  }catch(e){}
}
async function claim(){
  $("c-msg").textContent="Enviando cobro…"; $("c-claim").disabled=true;
  try{const d=await (await fetch("/api/claim",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({wallet:_cuenta})})).json();
    if(d.ok){$("c-msg").innerHTML='✅ Cobrado. <a href="/tx?rk='+d.rk+'" target=_blank>ver tx</a>'; cargarCuenta();}
    else $("c-msg").textContent="❌ "+(JSON.stringify(d.error)||"error");
  }catch(e){$("c-msg").textContent="❌ "+e;}
}
async function firmar(cmd){
  const res=await window.kadena.request({method:"kda_requestSign",data:{networkId:NET,signingCmd:cmd}});
  return (res&&(res.signedCmd||res.body||(res.result&&res.result.signedCmd)))||res;
}
async function firmarYEnviar(prep,msgEl){
  msgEl.textContent="Firma en tu wallet…";
  const p=await (await fetch(prep.url,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(prep.body)})).json();
  if(!p.ok){msgEl.textContent="❌ "+(p.error||"error");return;}
  let firmado; try{firmado=await firmar(p.signingCmd);}catch(e){msgEl.textContent="Cancelado.";return;}
  msgEl.textContent="Enviando…";
  const out=await (await fetch("/api/emitir",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({signed:firmado})})).json();
  if(!out.ok){msgEl.textContent="❌ "+(out.error||"error");return;}
  msgEl.innerHTML='⏳ Enviado. <a href="/tx?rk='+out.request_key+'" target=_blank>ver</a>'; return out.request_key;
}
function registrar(body){try{fetch("/api/registro",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)});}catch(e){}}
async function comprar(id){
  const amt=$("buy-"+id).value;
  const rk=await firmarYEnviar({url:"/api/comprar/preparar",body:{wallet:_cuenta,id:id,amount:amt}},$("buym-"+id));
  if(rk){registrar({accion:"compra",wallet:_cuenta,id:id,amount:amt,rk:rk});setTimeout(()=>{cargarPreventa();cargarFondo();},6000);}
}
async function redimir(){
  const rk=await firmarYEnviar({url:"/api/redimir/preparar",body:{wallet:_cuenta}},$("c-redmsg"));
  if(rk)setTimeout(()=>{cargarCuenta();cargarFondo();},6000);
}
async function cargarVotos(){
  const c=$("votos-list"); c.innerHTML='<small class="mut">Cargando…</small>';
  const d=await (await fetch("/api/propuestas")).json();
  if(!d.ok||!d.propuestas.length){c.innerHTML='<div class="card"><small class="mut">No hay votaciones.</small></div>';return;}
  c.innerHTML="";
  d.propuestas.forEach(p=>{
    const total=Object.values(p.tally).reduce((a,b)=>a+b,0)||1; let opts="";
    p.options.forEach(o=>{const w=p.tally[o]||0,pc=Math.round(w/total*100);
      opts+='<div style="margin:8px 0"><div style="display:flex;justify-content:space-between"><span>'+esc(o)+'</span><span class="mut">'+fmt(w,0)+' '+SYM+' · '+pc+'%</span></div><div class="bar"><i style="width:'+pc+'%"></i></div>'+
      (p.status==="open"?'<button onclick="votar('+JSON.stringify(p.id)+','+JSON.stringify(o)+')" style="margin-top:4px">Votar '+esc(o)+'</button>':'')+'</div>';});
    c.innerHTML+='<div class="prop"><div style="display:flex;justify-content:space-between"><b>'+esc(p.description)+'</b><span class="pill '+(p.status==="open"?"ok":"no")+'">'+esc(p.status)+'</span></div>'+opts+'<div class="msg" id="vm-'+p.id+'"></div></div>';
  });
}
async function votar(id,op){ const rk=await firmarYEnviar({url:"/api/voto/preparar",body:{wallet:_cuenta,id:id,opcion:op}},$("vm-"+id)); if(rk)registrar({accion:"voto",wallet:_cuenta,id:id,opcion:op,rk:rk}); setTimeout(cargarVotos,6000); }
async function cargarLibro(){
  const d=await (await fetch("/api/libro")).json();
  const c=$("libro-list");
  if($("lib-full"))$("lib-full").classList.toggle("hid",!_admin);
  if(!d.ok||!d.registro.length){c.innerHTML='<div class="card"><small class="mut">Aún no hay apuntes.</small></div>';return;}
  let h='<div class="card" style="padding:6px 12px"><table><tr><th>Fecha</th><th>Concepto</th><th>De → A</th><th style="text-align:right">Importe</th></tr>';
  d.registro.forEach((r,i)=>{
    const imp=r.importe?((r.signo||"")+fmt(Number(r.importe),2)+" "+KOB):"";
    const col=r.signo==="-"?"var(--mal)":(r.signo==="+"?"var(--ok)":"var(--tinta)");
    const flujo=(r.de||r.a)?(esc(r.de)+' <b>→</b> '+esc(r.a)):'';
    h+='<tr onclick="toggleDet('+i+')" style="cursor:pointer"><td>'+esc(r.fecha)+'</td><td>'+esc(r.concepto)+(r.nota?' <small class=mut>· '+esc(r.nota)+'</small>':'')+'</td><td class=sm>'+flujo+'</td><td style="text-align:right;color:'+col+'">'+imp+'</td></tr>';
    h+='<tr id="det-'+i+'" class="hid"><td colspan="4" style="background:var(--card2)"><small class=mut>'+esc(JSON.stringify(r.detalle))+'</small>'+(r.rk?' · <a href="/tx?rk='+encodeURIComponent(r.rk)+'" target=_blank>ver en blockchain ↗</a>':'')+'</td></tr>';
  });
  c.innerHTML=h+'</table></div>';
}
function toggleDet(i){$("det-"+i).classList.toggle("hid");}
function descargarLibro(){window.open("/api/libro/descargar","_blank");}
function descargarFiscalidad(){if(!_cuenta){alert("Conecta tu wallet primero.");return;}window.open("/api/fiscalidad?csv=1&wallet="+encodeURIComponent(_cuenta),"_blank");}
function abrirAdmin(){
  if($("grp-admin").classList.contains("hid")){
    const ov=document.createElement("div");ov.className="ov";ov.onclick=e=>{if(e.target===ov)ov.remove();};
    ov.innerHTML='<div class="modal"><b>Acceso administración</b><label>Contraseña del fondo (la de cifrado del proyecto)</label><input id="m-cif" type="password" onkeydown="if(event.key===\'Enter\')adminLogin()"><button class="btn-main" style="margin-top:12px;width:100%" onclick="adminLogin()">Entrar</button><div class="msg" id="m-msg"></div></div>';
    document.body.appendChild(ov);
  } else tab("admin-cuentas");
}
async function adminLogin(){
  const d=await (await fetch("/api/admin/login",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({clave:$("m-cif").value})})).json();
  if(d.ok){_admin=true;_rol=d.rol||"gestor";document.querySelector(".ov").remove();$("grp-admin").classList.remove("hid");
    if(_rol==="revisor"){
      document.body.classList.add("revisor");
      const st=document.createElement("style");st.textContent=".revisor .btn-main{opacity:.4;pointer-events:none;filter:grayscale(1)}";document.head.appendChild(st);
      const b=document.createElement("div");b.textContent="Modo revisor · solo lectura (no puedes firmar ni modificar)";b.style.cssText="background:#fef3c7;color:#92400e;text-align:center;padding:8px;font-size:13px;position:sticky;top:0;z-index:9";document.body.prepend(b);
    }
    tab("admin-cuentas");resetIdle();}
  else $("m-msg").textContent="❌ contraseña incorrecta";
}
// Cierre de sesión de gestor por INACTIVIDAD (10 min). Se resetea con cualquier actividad.
let _idle=null;
function resetIdle(){
  if(!_admin) return;
  clearTimeout(_idle);
  _idle=setTimeout(async()=>{
    try{await fetch("/api/admin/logout",{method:"POST"});}catch(e){}
    _admin=false;
    alert("Sesión de gestor cerrada por inactividad (10 minutos). Vuelve a entrar.");
    location.reload();
  },600000);
}
["mousemove","keydown","click","scroll","touchstart"].forEach(ev=>document.addEventListener(ev,resetIdle,{passive:true}));
async function post(url,body,msgEl){
  msgEl.textContent="Enviando (firma servidor)…";
  const d=await (await fetch(url,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)})).json();
  if(d.ok)msgEl.innerHTML='✅ hecho'+(d.rk?' · <a href="/tx?rk='+d.rk+'" target=_blank>ver</a>':'');
  else msgEl.textContent="❌ "+(JSON.stringify(d.error)||"error");
  return d;
}
async function admWhitelist(ap){await post("/api/admin/whitelist",{wallet:$("a-wl-w").value.trim(),approved:ap,dni:$("a-wl-dni").value,nombre:$("a-wl-nom").value},$("a-wl-msg"));cargarWhitelist();}
async function admListLocales(){
  const c=$("a-loc-list"); if(!c)return;
  const d=await (await fetch("/api/admin/locales")).json();
  if(!d.ok||!d.locales.length){c.innerHTML='<small class="mut">Aún no hay locales comprados. Cada local entra al comprarlo desde su preventa (al 100%).</small>';return;}
  let h='<table><tr><th>Local</th><th>Precio compra</th><th>Valor actual</th><th></th></tr>';
  d.locales.forEach(l=>{h+='<tr><td>'+esc(l.nombre)+'</td><td>'+fmt(l.precio,0)+' '+KOB+'</td>'+
    '<td><input type="number" id="rev-'+l.id+'" value="'+l.valor+'" style="width:130px"></td>'+
    '<td><button class="btn-main" onclick="admRevalorizar(\''+l.id+'\')">Fijar</button></td></tr>';});
  h+='</table><div class="row" style="margin-top:8px;border:0"><span class="k">Valor total del fondo (suma)</span><span class="v sm">'+fmt(d.total,2)+' '+KOB+'</span></div>';
  c.innerHTML=h;
}
async function admRevalorizar(id){await post("/api/admin/revalorizar",{id:id,valor:$("rev-"+id).value},$("a-tas-msg"));admListLocales();cargarFondo();}
async function admMint(){await post("/api/admin/mint",{wallet:$("a-mint-w").value.trim(),value_in:$("a-mint-v").value},$("a-mint-msg"));cargarFondo();}
async function admComprarInmueble(){await post("/api/admin/comprar-inmueble",{amount:$("a-buy-v").value,seller:$("a-buy-s").value.trim(),nota:$("a-buy-n").value},$("a-buy-msg"));cargarFondo();}
function _pv(id){return Number($(id).value)||0;}
function revisarPreventa(){
  const t=calcObjetivo();
  if(!$("a-prev-id").value.trim()){alert("Falta el ID de la preventa.");return;}
  if(t<=0){alert("El objetivo debe ser > 0. Pon al menos el precio del local.");return;}
  const campos=[["ID",$("a-prev-id").value],["Nombre",$("a-prev-nom").value],["Tipo",$("a-prev-tipo").value],["Dirección",$("a-prev-dir").value],["Estado",$("a-prev-est").value],["Superficie",$("a-prev-sup").value],["Renta mensual",$("a-prev-renta").value],["Rentabilidad",$("a-prev-rent").value],["Descripción",$("a-prev-desc").value]];
  const gastos=[["Precio del local",_pv("a-prev-precio")],["Notaría",_pv("a-prev-notaria")],["Abogado",_pv("a-prev-abogado")],["Gestoría",_pv("a-prev-gestoria")],["Impuestos / ITP",_pv("a-prev-impuestos")],["Otros gastos",_pv("a-prev-otros")]];
  let h='<div class="modal" style="max-height:82vh;overflow:auto;width:420px"><b>Revisa la preventa antes de lanzarla</b>';
  h+=campos.filter(x=>x[1]&&x[1].trim()).map(x=>dr(x[0],x[1])).join("");
  h+='<div style="margin:8px 0 2px;font-weight:600">Desglose de la compra</div>'+gastos.filter(x=>x[1]>0).map(x=>dr(x[0],fmt(x[1],2)+" "+KOB)).join("")+dr("<b>Objetivo total a recaudar</b>",fmt(t,2)+" "+KOB);
  h+='<div style="display:flex;gap:8px;margin-top:14px"><button class="btn-main" onclick="confirmarPreventa()">Confirmar y abrir</button><button onclick="cerrarModal()">Seguir editando</button></div><div class="msg" id="a-prev-msg2"></div></div>';
  const ov=document.createElement("div");ov.className="ov";ov.innerHTML=h;ov.onclick=e=>{if(e.target===ov)cerrarModal();};document.body.appendChild(ov);
}
function cerrarModal(){const o=document.querySelector(".ov");if(o)o.remove();}
async function confirmarPreventa(){
  const m=$("a-prev-msg2");
  const d=await post("/api/admin/preventa",_preventaBody(),m);
  if(d&&d.ok){ m.innerHTML="✅ Preventa abierta correctamente."; setTimeout(()=>{cerrarModal();admListPreventas();cargarPreventa();},1000); }
  // si falla, la ventana se queda abierta con el error para que corrijas
}
function calcObjetivo(){
  const t=_pv("a-prev-precio")+_pv("a-prev-notaria")+_pv("a-prev-abogado")+_pv("a-prev-gestoria")+_pv("a-prev-impuestos")+_pv("a-prev-otros");
  $("a-prev-obj").textContent=fmt(t,2)+" "+KOB;
  return t;
}
function _preventaBody(){
  return {id:$("a-prev-id").value.trim(),target:calcObjetivo(),
    nombre:$("a-prev-nom").value,tipo:$("a-prev-tipo").value,direccion:$("a-prev-dir").value,estado:$("a-prev-est").value,
    superficie:$("a-prev-sup").value,renta:$("a-prev-renta").value,rentabilidad:$("a-prev-rent").value,descripcion:$("a-prev-desc").value,
    precio_local:$("a-prev-precio").value,c_notaria:$("a-prev-notaria").value,c_abogado:$("a-prev-abogado").value,
    c_gestoria:$("a-prev-gestoria").value,c_impuestos:$("a-prev-impuestos").value,c_otros:$("a-prev-otros").value};
}
async function admListPreventas(){
  const d=await (await fetch("/api/preventas")).json();
  const c=$("a-prev-list"); if(!c)return;
  if(!d.ok||!d.preventas.length){c.innerHTML='<small class="mut">No hay preventas.</small>';return;}
  let h='<table><tr><th>Preventa</th><th>Recaudado</th><th>Estado</th><th></th></tr>';
  d.preventas.forEach(p=>{h+='<tr><td>'+esc(p.nombre||p.id)+'<br><small class=mut>'+esc(p.id)+'</small></td>'+
    '<td>'+fmt(p.raised,0)+' / '+fmt(p.target,0)+'<br><small class=mut>'+Math.min(100,p.pct||0).toFixed(0)+'%</small></td>'+
    '<td><span class="pill '+(p.status==="open"?"ok":"no")+'">'+p.status+'</span></td>'+
    '<td style="white-space:nowrap">'+(p.status==="open"
        ?'<button onclick="admCerrarPreventa(\''+p.id+'\')">Cerrar</button>'
        :(p.comprado?'<span class="pill ok">local comprado</span>':'<button class="btn-main" onclick="admComprarLocal(\''+p.id+'\')">Comprar local</button>'))
      +(p.comprado?'':' <button onclick="admBorrarPreventa(\''+p.id+'\')" title="Borrar">🗑</button>')+'</td></tr>';});
  c.innerHTML=h+'</table>';
}
async function admCerrarPreventa(id){if(!confirm("¿Cerrar la preventa "+id+"?"))return;await post("/api/admin/preventa",{cerrar:true,id:id},$("a-prev-msg"));admListPreventas();}
async function admBorrarPreventa(id){if(!confirm("¿Borrar la preventa "+id+"? Se cierra y desaparece del portal (on-chain no se puede borrar, se oculta)."))return;await post("/api/admin/borrar-preventa",{id:id},$("a-prev-msg"));admListPreventas();cargarPreventa();}
async function admComprarLocal(id){
  const destino=prompt("Wallet destino del PRECIO del local:\n· Déjalo VACÍO = tu wallet de gestor (lo pasas tú a € y pagas).\n· O pega la wallet k: del VENDEDOR si cobra en USDC (se le envía directo, queda en la blockchain).\n(Los gastos —notaría, gestoría, ITP…— NO se pagan aquí: quedan en la caja; págalos luego con 'Pagar', cada uno a su wallet y concepto, y queda en la blockchain.)","");
  if(destino===null)return;
  const d=await post("/api/admin/comprar-local",{id:id,destino:destino.trim()},$("a-prev-msg"));
  if(d&&d.resumen)$("a-prev-msg").textContent="✅ "+d.resumen;admListPreventas();cargarFondo();}
async function admKob(){await post("/api/admin/kob",{amount:100000},$("a-alq-msg"));}
async function admAlquiler(){await post("/api/admin/alquiler",{amount:$("a-alq").value,nota:$("a-alq-n").value},$("a-alq-msg"));cargarFondo();}
async function admGasto(){await post("/api/admin/gasto",{amount:$("a-gas").value,nota:$("a-gas-n").value,to:$("a-gas-to").value.trim()},$("a-gas-msg"));cargarFondo();}
async function admDividendo(){
  const d=await post("/api/admin/dividendo",{amount:$("a-div").value},$("a-div-msg"));
  if(d&&d.ok&&d.resumen)$("a-div-msg").textContent="✅ "+d.resumen;
  cargarFondo();
}
async function admPropuesta(){await post("/api/admin/propuesta",{id:$("a-p-id").value.trim(),description:$("a-p-desc").value,options:$("a-p-opts").value.split(","),dias:$("a-p-dias").value},$("a-p-msg"));}
async function admRedencion(){if(!confirm("¿Abrir redención? Bloquea mint y dividendos."))return;await post("/api/admin/redencion",{sale_value:$("a-red").value},$("a-red-msg"));cargarFondo();}

aplicarTema(localStorage.getItem("kl1_tema")||"claro");
if(_lang==="en"){_tw(document.body,_I18N);const _lb=$("langbtn");if(_lb)_lb.textContent="ES";}
if("serviceWorker" in navigator)navigator.serviceWorker.register("/sw.js");
if("__ADMIN__"==="1"){ $("cerrado").classList.add("hid"); $("app").classList.remove("hid"); abrirAdmin(); }
else autoConectar();
</script></body></html>"""
