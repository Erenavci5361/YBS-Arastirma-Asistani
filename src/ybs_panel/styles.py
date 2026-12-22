"""Panel CSS ve tasarim belirtecleri."""
# Tasarım belirteçleri. Arayüz ve okuma metni sans-serif (Segoe UI Variable, sistem yedekleri). Bekleme durumları nötr;
# kehribar yalnız uyarı, kırmızı yalnız hata için.
CSS = """
:root{
--paper:#f4f4f0;--paper-top:#fafaf7;--surface:#ffffff;--side:#1b2a4a;
--side-ink:#f4f4f0;--side-ink-2:#c7d0df;--side-line:rgb(244 244 240 / .14);--side-hover:rgb(244 244 240 / .08);--side-active-bg:rgb(212 163 56 / .18);
--ink:#1b2a4a;--ink-2:#2d3134;--muted:#555c63;--line:#d8d8d0;--line-2:#e9e9e2;--neutral-wash:#ebebe5;
--petrol:#1e5631;--petrol-ink:#154024;--petrol-wash:#e4f0e8;--on-petrol:#f4f4f0;
--gold:#d4a338;--amber:#8a6514;--amber-wash:#fbf4e2;--danger:#a3261b;--danger-wash:#fbe9e7;--focus:#1e5631;
--ui:"Segoe UI Variable Text","Segoe UI",system-ui,-apple-system,"Noto Sans",Roboto,"Helvetica Neue",Arial,sans-serif;
--display:"Segoe UI Variable Display","Segoe UI",system-ui,-apple-system,"Noto Sans",Roboto,sans-serif;
--t-xs:.8125rem;--t-sm:.875rem;--t-md:1rem;--t-lg:1.1875rem;--t-xl:1.375rem;--t-2xl:1.625rem;
--s1:.25rem;--s2:.5rem;--s3:.75rem;--s4:1rem;--s5:1.5rem;--s6:2rem;--s7:3rem;
--r-s:4px;--r-m:8px;--r-l:12px;--r-pill:999px;--shadow-1:0 1px 2px rgb(20 35 58 / .05),0 2px 8px rgb(20 35 58 / .04);
--measure:66ch;--sidew:15.5rem;--tap:44px;--jump-h:3.75rem;--topbar-h:3.85rem}
@media (prefers-color-scheme:dark){:root:not([data-theme="acik"]){
--paper:#0f1722;--paper-top:#121c29;--surface:#152132;--side:#111b28;
--ink:#e6ebf2;--ink-2:#aab7c8;--line:#2a3a52;--line-2:#1f2c3f;--neutral-wash:#1c2a3c;
--petrol:#6cc0bf;--petrol-ink:#90d4d2;--petrol-wash:#173438;--on-petrol:#0d1a24;
--amber:#f0c06a;--amber-wash:#2f2819;--danger:#ff9e94;--danger-wash:#3a1d1b;--focus:#90d4d2;--shadow-1:none}}
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%;scroll-behavior:smooth;scroll-padding-top:calc(var(--topbar-h) + var(--s4))}
[id]{scroll-margin-top:calc(var(--topbar-h) + var(--s4))}
@media (min-width:900px){html{scroll-padding-top:calc(var(--jump-h) + var(--s4))}[id]{scroll-margin-top:calc(var(--jump-h) + var(--s4))}}
@media (min-width:1150px){html{scroll-padding-top:var(--s5)}[id]{scroll-margin-top:var(--s5)}}
@media (prefers-reduced-motion:reduce){html{scroll-behavior:auto}}
body{margin:0;color:var(--ink);font:400 var(--t-md)/1.55 var(--ui);
background:linear-gradient(180deg,var(--paper-top) 0,var(--paper) 22rem) fixed,var(--paper)}
a{color:var(--petrol-ink);text-underline-offset:.18em;text-decoration-thickness:1px}a:hover{text-decoration-thickness:2px}
:focus-visible{outline:3px solid var(--focus);outline-offset:2px;border-radius:var(--r-s)}
.skip{position:absolute;left:-999px;top:var(--s2);background:var(--surface);color:var(--ink);padding:var(--s2) var(--s4);
border:1px solid var(--line);border-radius:var(--r-s);z-index:20}.skip:focus{left:var(--s2)}
.shell{min-height:100vh}
.topbar{display:flex;align-items:center;gap:var(--s3);padding:var(--s2) var(--s4);background:var(--side);color:var(--side-ink);border-bottom:1px solid var(--side-line);
position:sticky;top:0;z-index:10}
.brand{color:var(--side-ink);text-decoration:none;font:650 var(--t-md)/1.25 var(--display);margin-right:auto;padding:var(--s2) 0;min-height:var(--tap)}
.brand small{display:block;font:400 var(--t-xs)/1.35 var(--ui);color:var(--side-ink-2)}
details.menu>summary{list-style:none;cursor:pointer;min-height:var(--tap);display:flex;align-items:center;gap:var(--s2);
padding:0 var(--s4);border:1px solid var(--side-line);border-radius:var(--r-m);background:var(--side-hover);color:var(--side-ink);font-weight:600}
details.menu>summary::after{content:"";width:.5em;height:.5em;border:solid currentColor;border-width:0 2px 2px 0;transform:rotate(45deg) translateY(-2px)}
details.menu[open]>summary::after{transform:rotate(-135deg) translateY(-2px)}
details.menu .panel{position:absolute;left:0;right:0;top:100%;background:var(--side);color:var(--side-ink);border-bottom:1px solid var(--side-line);
padding:var(--s2) var(--s4) var(--s4);box-shadow:0 12px 24px rgb(15 23 42 / .22)}
.nav{display:flex;flex-direction:column;gap:2px}
.nav a{display:flex;align-items:center;min-height:var(--tap);padding:0 var(--s3);border-radius:var(--r-m);color:var(--side-ink-2);text-decoration:none;
border-left:3px solid transparent}
.nav a:hover{background:var(--side-hover);color:var(--side-ink)}
.nav a[aria-current=page]{background:var(--side-active-bg);color:var(--side-ink);font-weight:650;border-left-color:var(--gold)}
.side{display:none}
.profile{font-size:var(--t-xs);color:var(--side-ink-2);line-height:1.5}.profile strong{color:var(--side-ink);font-size:var(--t-sm)}
.profile ul{margin:0 0 var(--s2);padding-left:1rem}
@media (min-width:900px){.shell{display:grid;grid-template-columns:var(--sidew) minmax(0,1fr)}.topbar{display:none}
.side{display:flex;flex-direction:column;gap:var(--s5);position:sticky;top:0;height:100vh;overflow-y:auto;background:var(--side);color:var(--side-ink);
border-right:1px solid var(--side-line);padding:var(--s5) var(--s4)}.side .brand{margin:0;padding:0 var(--s3)}.side .profile{margin-top:auto;padding:0 var(--s3)}}
main{width:100%;max-width:72rem;padding:var(--s5) var(--s4) var(--s7)}
@media (min-width:900px){main{padding:var(--s6) clamp(var(--s5),4vw,var(--s7)) var(--s7)}}
.page-head{padding-bottom:var(--s4);margin-bottom:var(--s5);border-bottom:1px solid var(--line)}
h1{font:650 clamp(1.4rem,2.2vw,var(--t-2xl))/1.2 var(--display);margin:0 0 var(--s2);letter-spacing:-.01em}
.page-head p{margin:0 0 var(--s3);color:var(--ink-2);max-width:var(--measure);overflow-wrap:anywhere}
.status{display:flex;flex-wrap:wrap;gap:var(--s2);margin:0;padding:0;list-style:none}
h2{font:650 var(--t-lg)/1.3 var(--display);margin:0 0 var(--s3)}
h3{font:600 var(--t-md)/1.35 var(--ui);margin:var(--s4) 0 var(--s2)}
p{margin:0 0 var(--s3)}.muted{color:var(--ink-2)}.small{font-size:var(--t-sm)}
.empty{color:var(--ink-2);margin:0;padding:var(--s2) 0}
.badge{display:inline-flex;align-items:center;gap:.4em;font:600 var(--t-xs)/1.2 var(--ui);padding:.35rem .65rem;border-radius:var(--r-pill);
border:1px solid var(--line);background:var(--neutral-wash);color:var(--ink-2)}
.badge::before{content:"";width:.5em;height:.5em;border-radius:50%;border:2px solid currentColor}
.badge.warn{color:var(--amber);background:var(--amber-wash);border-color:transparent}.badge.warn::before{border-radius:1px;transform:rotate(45deg)}
.badge.ok{color:var(--petrol-ink);background:var(--petrol-wash);border-color:transparent}.badge.ok::before{background:currentColor}
.badge.err{color:var(--danger);background:var(--danger-wash);border-color:transparent}.badge.err::before{content:"!";border:0;width:auto;height:auto;font-weight:800}
.note{border-left:3px solid var(--line);background:var(--neutral-wash);padding:var(--s3) var(--s4);border-radius:0 var(--r-m) var(--r-m) 0;
margin:0 0 var(--s5);max-width:var(--measure)}.note p{margin:0}
.note.warn{border-left-color:var(--amber);background:var(--amber-wash)}.note.warn strong{color:var(--amber)}
.note.ok{border-left-color:var(--petrol);background:var(--petrol-wash)}
.note.err{border-left-color:var(--danger);background:var(--danger-wash)}.note.err strong{color:var(--danger)}
.note ul{margin:var(--s2) 0 0;padding-left:1.1rem}
.actions{display:flex;flex-wrap:wrap;gap:var(--s2);margin-top:var(--s3);align-items:center}
.btn{display:inline-flex;align-items:center;justify-content:center;min-height:var(--tap);padding:0 var(--s4);border-radius:var(--r-m);
font:600 var(--t-sm)/1.2 var(--ui);text-decoration:none;border:1px solid var(--line);background:var(--surface);color:var(--ink);cursor:pointer}
.btn:hover{border-color:var(--petrol);color:var(--petrol-ink)}
.btn:active{transform:scale(.98)}
.btn.primary{background:var(--petrol);border-color:var(--petrol);color:var(--on-petrol)}.btn.primary:hover{background:var(--petrol-ink);color:var(--on-petrol)}
.btn.ghost{background:transparent;border-color:transparent;color:var(--ink-2)}
.btn.ghost:hover{background:var(--neutral-wash);border-color:var(--line);color:var(--ink)}
.btn.icon{min-width:var(--tap);padding:0;font-size:1.05rem}
.btn[disabled],.btn[aria-disabled="true"]{opacity:.42;cursor:not-allowed;pointer-events:none}
.link-more{display:inline-flex;align-items:center;min-height:var(--tap);font-weight:600;font-size:var(--t-sm)}
.section{margin-bottom:var(--s6)}
.section-head{display:flex;align-items:center;justify-content:space-between;gap:var(--s3);flex-wrap:wrap;margin-bottom:var(--s2)}
.section-head h2{margin:0}
.lead-block{border-left:3px solid var(--petrol);padding:var(--s1) 0 var(--s1) var(--s4);max-width:var(--measure)}
.cols{display:grid;gap:var(--s6)}@media (min-width:1000px){.cols{grid-template-columns:minmax(0,1.4fr) minmax(0,1fr);align-items:start}}
.raised{background:var(--surface);border:1px solid var(--line);border-radius:var(--r-m);box-shadow:var(--shadow-1);padding:var(--s4) var(--s5)}
.raised h2{margin-bottom:var(--s1)}.raised .title{font-weight:600;margin:0 0 var(--s2);overflow-wrap:anywhere}
.day{font:700 1.45rem/1 var(--display);color:var(--petrol);font-variant-numeric:tabular-nums;text-align:right}
.day small{display:block;font:500 var(--t-xs)/1.4 var(--ui);color:var(--ink-2)}
ul.next{list-style:none;margin:0;padding:0;border-top:1px solid var(--line)}ul.next li{border-bottom:1px solid var(--line-2)}
ul.next a{display:grid;grid-template-columns:3rem minmax(0,1fr);gap:var(--s3);align-items:start;padding:var(--s3) var(--s2);
text-decoration:none;color:var(--ink);min-height:var(--tap);border-radius:var(--r-s)}ul.next a:hover{background:var(--petrol-wash)}
ul.next .t{font-weight:600;line-height:1.35;overflow-wrap:anywhere}ul.next .a{display:block;font-weight:400;font-size:var(--t-sm);color:var(--ink-2)}
ol.timeline{list-style:none;margin:0;padding:0}ol.timeline li{display:grid;grid-template-columns:8.5rem minmax(0,1fr);gap:var(--s3);padding:var(--s2) 0;
border-bottom:1px solid var(--line-2);font-size:var(--t-sm)}ol.timeline time{color:var(--ink-2);font-variant-numeric:tabular-nums}
ol.timeline .n{display:block;color:var(--ink-2);overflow-wrap:anywhere}@media (max-width:520px){ol.timeline li{grid-template-columns:1fr;gap:0}}
details.tech{margin-top:var(--s4);border-top:1px solid var(--line-2)}
details.tech>summary,details.profile>summary,.toc summary{list-style:none;cursor:pointer;min-height:var(--tap);display:flex;align-items:center;gap:.5em;
color:var(--ink-2);font-size:var(--t-sm);font-weight:600}
details.tech>summary::-webkit-details-marker,details.profile>summary::-webkit-details-marker,.toc summary::-webkit-details-marker,
details.topic>summary::-webkit-details-marker,details.menu>summary::-webkit-details-marker{display:none}
details.tech>summary::before,details.profile>summary::before,.toc summary::before{content:"";width:.45em;height:.45em;border:solid currentColor;
border-width:0 2px 2px 0;transform:rotate(-45deg)}
details.tech[open]>summary::before,details.profile[open]>summary::before,.toc details[open]>summary::before{transform:rotate(45deg)}
details.tech>summary:hover,details.profile>summary:hover{color:var(--ink)}.toc summary{color:var(--ink)}
dl.facts{display:grid;grid-template-columns:minmax(9rem,max-content) minmax(0,1fr);gap:var(--s2) var(--s4);margin:0 0 var(--s3);font-size:var(--t-sm)}
dl.facts dt{color:var(--ink-2)}dl.facts dd{margin:0;overflow-wrap:anywhere}
dl.facts dd ul{margin:0;padding-left:1.1rem}dl.facts dd li{margin:.2rem 0}
@media (max-width:520px){dl.facts{grid-template-columns:1fr;gap:0}dl.facts dd{margin-bottom:var(--s2)}}
nav.periods{display:flex;flex-wrap:wrap;gap:var(--s2);margin:0 0 var(--s4)}
nav.periods a{display:inline-flex;align-items:center;gap:.5em;min-height:var(--tap);padding:0 var(--s4);border:1px solid var(--line);border-radius:var(--r-m);
text-decoration:none;color:var(--ink);background:var(--surface);font-size:var(--t-sm);font-weight:600}
nav.periods a[aria-current=page]{border-color:var(--petrol);background:var(--petrol-wash);color:var(--petrol-ink)}
nav.periods a span{font-weight:400;color:var(--ink-2)}
ol.topics{list-style:none;margin:0;padding:0;background:var(--surface);border:1px solid var(--line);border-radius:var(--r-m);box-shadow:var(--shadow-1)}
ol.topics>li{display:grid;grid-template-columns:minmax(0,1fr) auto;align-items:start;border-top:1px solid var(--line-2)}
ol.topics>li:first-child{border-top:0}
details.topic>summary{list-style:none;cursor:pointer;display:grid;grid-template-columns:3rem minmax(0,1fr);gap:var(--s1) var(--s3);
align-items:start;padding:var(--s3) var(--s4);min-height:var(--tap)}
details.topic>summary:hover{background:var(--line-2)}details.topic[open]>summary{background:var(--petrol-wash)}
details.topic .title{font-weight:600;font-size:1.02rem;line-height:1.4;overflow-wrap:anywhere}
details.topic .area{display:block;font-size:var(--t-sm);color:var(--ink-2)}
details.topic .flags{display:flex;flex-wrap:wrap;gap:var(--s2);margin-top:var(--s2)}
details.topic .chev{display:inline-flex;gap:.4em;align-items:center;font-size:var(--t-xs);color:var(--petrol-ink);font-weight:600;margin-top:var(--s1)}
details.topic .chev::after{content:"";width:.45em;height:.45em;border:solid currentColor;border-width:0 2px 2px 0;transform:rotate(45deg) translateY(-2px)}
details.topic[open] .chev::after{transform:rotate(-135deg) translateY(-2px)}
details.topic .body{padding:var(--s4) var(--s4) var(--s5) calc(3rem + var(--s3) + var(--s4))}
@media (max-width:640px){details.topic>summary{grid-template-columns:2.4rem minmax(0,1fr);padding:var(--s3)}details.topic .body{padding:var(--s4) var(--s3)}}
.order{display:flex;flex-direction:column;gap:var(--s1);padding:var(--s2) var(--s2) var(--s2) 0}.order form{margin:0}
.q{font-size:1.06rem;line-height:1.6;margin:0 0 var(--s4);max-width:var(--measure)}
.scope{display:grid;gap:var(--s4)}@media (min-width:800px){.scope{grid-template-columns:1fr 1fr}}
.scope h3{margin-top:0}.scope ul{margin:0;padding-left:1.1rem}.scope li{margin:.2rem 0;overflow-wrap:anywhere}
form.stack{display:grid;gap:var(--s4);max-width:46rem}
.field label{display:block;font-weight:600;margin-bottom:var(--s1)}
.field .hint{display:block;font-size:var(--t-sm);color:var(--ink-2);margin-bottom:var(--s2)}
.field input[type=text],.field textarea,.field select,.filters input,.filters select{width:100%;font:inherit;color:var(--ink);background:var(--surface);
border:1px solid var(--line);border-radius:var(--r-m);padding:.6rem .75rem;min-height:var(--tap)}
.field textarea{min-height:6.5rem;resize:vertical;line-height:1.5}
.field input[aria-invalid=true],.field textarea[aria-invalid=true],.field select[aria-invalid=true]{border-color:var(--danger);border-width:2px}
.field .error{display:block;color:var(--danger);font-weight:600;font-size:var(--t-sm);margin-top:var(--s1)}
fieldset.group{border:1px solid var(--line);border-radius:var(--r-m);padding:var(--s4);margin:0;display:grid;gap:var(--s3)}
fieldset.group legend{font-weight:600;padding:0 var(--s2);color:var(--ink)}
.check{display:flex;gap:var(--s2);align-items:flex-start;min-height:var(--tap)}.check input{width:1.25rem;height:1.25rem;margin-top:.15rem}
.filters{display:grid;gap:var(--s3);grid-template-columns:1fr;align-items:end;margin:0 0 var(--s3);max-width:52rem}
@media (min-width:640px){.filters{grid-template-columns:minmax(0,2fr) minmax(0,1fr) auto auto}}
.filters label{display:block;font-weight:600;font-size:var(--t-sm);margin-bottom:var(--s1)}
ol.archive{list-style:none;margin:0;padding:0;display:grid;gap:var(--s4)}
ol.archive>li{background:var(--surface);border:1px solid var(--line);border-radius:var(--r-m);padding:var(--s4) var(--s5)}
ol.archive h2{font-size:1.05rem;margin:0 0 var(--s1);overflow-wrap:anywhere}
ol.archive .meta{display:flex;flex-wrap:wrap;gap:var(--s2);margin:var(--s2) 0}
ul.versions{list-style:none;margin:var(--s3) 0 0;padding:0;border-top:1px solid var(--line-2)}
ul.versions li{display:flex;flex-wrap:wrap;gap:var(--s2) var(--s4);align-items:center;justify-content:space-between;padding:var(--s2) 0;border-bottom:1px solid var(--line-2)}
ul.versions li>div:first-child{flex:1 1 18rem;min-width:0}
ul.versions .v{font-weight:600}ul.versions .d{display:block;font-size:var(--t-sm);color:var(--ink-2);max-width:var(--measure);overflow-wrap:anywhere}
.doc-status{display:grid;gap:var(--s2) var(--s5);grid-template-columns:repeat(auto-fit,minmax(14rem,1fr));margin:0 0 var(--s4);
padding:var(--s3) var(--s4);border-left:3px solid var(--amber);background:var(--amber-wash);border-radius:0 var(--r-m) var(--r-m) 0}
.doc-status div{font-size:var(--t-sm)}.doc-status dt{font-weight:600;color:var(--amber)}.doc-status dd{margin:0}
.reader{display:grid;gap:var(--s5);grid-template-columns:minmax(0,1fr)}
@media (min-width:1150px){.reader{grid-template-columns:minmax(0,1fr) 15rem}.toc{order:2}}
.toc{font-size:var(--t-sm)}.toc details,.toc nav{border:1px solid var(--line);border-radius:var(--r-m);background:var(--surface);padding:0 var(--s4)}
.toc nav{padding:var(--s3) var(--s4)}.toc nav>strong{display:block;margin-bottom:var(--s1)}
.toc ol{list-style:none;margin:0 0 var(--s3);padding:0}.toc li{margin:0}
.toc li a{display:block;padding:.45rem 0;line-height:1.35;border-bottom:1px solid var(--line-2)}.toc li:last-child a{border-bottom:0}
.toc .h3 a{padding-left:var(--s4)}.toc-wide{display:none}
@media (min-width:1150px){.toc-narrow{display:none}.toc-wide{display:block;position:sticky;top:var(--s5)}}
article.doc{background:var(--surface);border:1px solid var(--line);border-radius:var(--r-m);box-shadow:var(--shadow-1);
padding:var(--s5) clamp(var(--s4),5vw,var(--s7)) var(--s7);font:1.0625rem/1.7 var(--ui);min-width:0}
article.doc>*{max-width:var(--measure)}
article.doc h1{font-size:var(--t-xl);margin:0 0 var(--s4)}
article.doc h2{font-size:1.22rem;margin:var(--s6) 0 var(--s3);padding-top:var(--s2);border-top:1px solid var(--line-2)}
article.doc h3{font-size:1.05rem;margin:var(--s5) 0 var(--s2)}
article.doc p{margin:0 0 var(--s4)}article.doc ul,article.doc ol{padding-left:1.35rem;margin:0 0 var(--s4)}article.doc li{margin:.3rem 0}
article.doc blockquote{margin:0 0 var(--s5);padding:var(--s3) var(--s4);border-left:3px solid var(--line);background:var(--neutral-wash);
font-size:var(--t-sm);border-radius:0 var(--r-m) var(--r-m) 0}article.doc blockquote p{margin:0}
article.doc .ref{padding-left:2em;text-indent:-2em;margin-bottom:var(--s3)}
article.doc a{overflow-wrap:anywhere;word-break:break-word}
code{font-size:.86em;background:var(--line-2);padding:.08rem .32rem;border-radius:var(--r-s);overflow-wrap:anywhere}
.table-wrap{overflow-x:auto;margin:var(--s4) 0;border:1px solid var(--line-2);border-radius:var(--r-m);max-width:100%!important;box-shadow:inset -12px 0 12px -12px rgb(15 23 42 / .12)}
table{border-collapse:collapse;width:100%;min-width:36rem;font:var(--t-sm)/1.45 var(--ui)}
th,td{border-bottom:1px solid var(--line-2);padding:.55rem .7rem;text-align:left;vertical-align:top}
th{color:var(--ink);font-weight:650;background:var(--paper);position:sticky;top:0;z-index:1}
tbody tr:nth-child(even){background:var(--paper-top)}
tbody tr:hover{background:var(--petrol-wash)}
pre{white-space:pre-wrap;background:var(--surface);border:1px solid var(--line);padding:var(--s4);border-radius:var(--r-m);overflow-x:auto;font-size:var(--t-sm)}
ul.files{list-style:none;margin:0;padding:0;background:var(--surface);border:1px solid var(--line);border-radius:var(--r-m);overflow:hidden;box-shadow:var(--shadow-1)}
ul.files li+li{border-top:1px solid var(--line-2)}
ul.files a{display:flex;align-items:center;gap:var(--s2);min-height:var(--tap);padding:0 var(--s4);overflow-wrap:anywhere;text-decoration:none;color:var(--ink);font-size:var(--t-sm)}
ul.files a:hover{background:var(--petrol-wash);color:var(--petrol-ink)}
ul.files .f-ico{opacity:.7;font-size:.9rem;flex:0 0 auto}
ul.files .f-meta{margin-left:auto;font-size:var(--t-xs);color:var(--muted,var(--ink-2));font-variant-numeric:tabular-nums}
footer{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:var(--s3);color:var(--ink-2);font-size:var(--t-xs);margin-top:var(--s7);padding-top:var(--s3);border-top:1px solid var(--line-2)}
.back-top{display:inline-flex;align-items:center;min-height:var(--tap);padding:0 var(--s3);border-radius:var(--r-pill);border:1px solid var(--line);background:var(--surface);color:var(--ink-2);text-decoration:none;font:600 var(--t-xs)/1 var(--ui)}
.back-top:hover{border-color:var(--petrol);color:var(--petrol-ink)}
::selection{background:var(--petrol-wash);color:var(--ink)}
nav.crumbs ol{display:flex;flex-wrap:wrap;gap:var(--s2);list-style:none;margin:0 0 var(--s3);padding:0;font-size:var(--t-sm)}
nav.crumbs li+li::before{content:"/";margin-right:var(--s2);color:var(--ink-2)}
nav.crumbs a{display:inline-flex;align-items:center;min-height:2rem}
.topic-q{font-size:1.06rem;line-height:1.6;margin:var(--s2) 0 var(--s3);max-width:var(--measure)}
.past{border:1px solid var(--line);border-radius:var(--r-m);padding:var(--s4) var(--s5);background:var(--paper)}
.past .title{font-weight:600;margin:0 0 var(--s2)}
ol.sources{list-style:none;margin:0;padding:0;background:var(--surface);border:1px solid var(--line);border-radius:var(--r-m);box-shadow:var(--shadow-1)}
ol.sources>li{display:grid;grid-template-columns:3.5rem minmax(0,1fr);gap:var(--s1) var(--s3);padding:var(--s3) var(--s4);border-top:1px solid var(--line-2)}
ol.sources>li:first-child{border-top:0}
ol.sources .code{font:600 var(--t-sm)/1.6 var(--ui);color:var(--ink-2);font-variant-numeric:tabular-nums}
ol.sources h2{font:600 1.02rem/1.4 var(--ui);margin:0;overflow-wrap:anywhere}
ol.sources h2 a{color:var(--ink);text-decoration:none}ol.sources h2 a:hover{color:var(--petrol-ink);text-decoration:underline}
ol.sources .by{display:block;font-size:var(--t-sm);color:var(--ink-2);margin:var(--s1) 0 var(--s2);overflow-wrap:anywhere}
ol.sources .flags{display:flex;flex-wrap:wrap;gap:var(--s2)}
ol.sources .actions{grid-column:2;margin-top:var(--s2)}
@media (min-width:900px){ol.sources>li{grid-template-columns:3.5rem minmax(0,1fr) auto;align-items:start}
ol.sources .actions{grid-column:3;grid-row:1;margin-top:0;justify-content:flex-end}}
@media (max-width:520px){ol.sources>li{grid-template-columns:minmax(0,1fr);padding:var(--s3)}ol.sources .actions{grid-column:1}}
.filters.wide{max-width:60rem}@media (min-width:640px){.filters.wide{grid-template-columns:minmax(0,2fr) minmax(0,1fr) minmax(0,1fr) auto auto}}
.study{display:grid;gap:var(--s5);grid-template-columns:minmax(0,1fr);align-items:start}
@media (min-width:1100px){.study{grid-template-columns:minmax(0,1.7fr) minmax(19rem,1fr)}
.study>.notes{position:sticky;top:var(--s5);max-height:calc(100vh - 2*var(--s5));overflow-y:auto}}
.paper{background:var(--surface);border:1px solid var(--line);border-radius:var(--r-m);box-shadow:var(--shadow-1);padding:var(--s4) clamp(var(--s4),3vw,var(--s6)) var(--s5);min-width:0}
.paper h2{margin-top:var(--s5)}.paper h2:first-child{margin-top:0}
.paper .abstract{font-size:1.0625rem;line-height:1.7;max-width:var(--measure);margin:0 0 var(--s4)}
.access{border:1px solid var(--line);background:var(--neutral-wash);border-radius:var(--r-m);padding:var(--s3) var(--s4);margin:0 0 var(--s4);max-width:var(--measure)}
.access p{margin:0}.access p+p{margin-top:var(--s2)}
.access.ok{background:var(--petrol-wash);border-color:transparent}.access.warn{background:var(--amber-wash);border-color:transparent}
.access.warn strong{color:var(--amber)}
.pdf-frame{display:block;width:100%;height:min(82vh,62rem);border:1px solid var(--line);border-radius:var(--r-m);background:var(--paper)}
@media (max-width:640px){.pdf-frame{height:70vh}}
pre.extract{max-height:32rem;overflow:auto;font-size:var(--t-sm);line-height:1.55}
.notes{background:var(--surface);border:1px solid var(--line);border-radius:var(--r-m);box-shadow:var(--shadow-1);padding:var(--s4) var(--s5);
display:flex;flex-direction:column}
@media (min-width:1100px){.only-narrow{display:none}}
.sr-only{position:absolute;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap;border:0}
.access.compact{padding:var(--s2) var(--s4);margin-bottom:var(--s3)}
details.verify>summary{cursor:pointer;min-height:var(--tap);display:flex;align-items:center;font-size:var(--t-sm);font-weight:600;color:var(--petrol-ink)}
details.verify ul{margin:0 0 var(--s2);padding-left:1.1rem}
.notes h2{margin-bottom:var(--s1)}
.notes form{display:grid;gap:var(--s3)}
.notes textarea{width:100%;min-height:16rem;font:var(--t-md)/1.6 var(--ui);color:var(--ink);background:var(--paper-top);border:1px solid var(--line);
border-radius:var(--r-m);padding:var(--s3);resize:vertical}
@media (min-width:1100px){.notes textarea{min-height:0;height:clamp(12rem,34vh,22rem)}}
.notes textarea[aria-invalid=true]{border-color:var(--danger);border-width:2px}
.save-state{display:flex;flex-wrap:wrap;gap:var(--s2);align-items:center;font-size:var(--t-sm);color:var(--ink-2);margin:0 0 var(--s3)}
.pager{display:flex;flex-wrap:wrap;justify-content:space-between;gap:var(--s3);margin-top:var(--s5);padding-top:var(--s3);border-top:1px solid var(--line-2)}
.today{margin-bottom:var(--s6)}
.today-meta{margin:0 0 var(--s2);font-size:var(--t-sm);color:var(--ink-2)}
h2.topic{font:650 clamp(1.25rem,1.9vw,1.5rem)/1.3 var(--display);margin:0 0 var(--s2);max-width:var(--measure);overflow-wrap:anywhere}
.today .topic-q{margin:0 0 var(--s4);color:var(--ink-2)}
.screen-counts{display:flex;flex-wrap:wrap;gap:var(--s2);margin:0 0 var(--s4)}
.screen-counts a.badge{text-decoration:none}.screen-counts a.badge:hover{text-decoration:underline}
.progress{margin:0 0 var(--s4)}
ol.track{display:grid;grid-template-columns:repeat(10,minmax(0,1fr));gap:4px;list-style:none;margin:0 0 var(--s2);padding:0;max-width:30rem}
ol.track li{height:8px;border-radius:var(--r-pill);background:var(--line-2);border:1px solid var(--line)}
ol.track li.done{background:var(--petrol);border-color:var(--petrol)}
ol.track li.next{background:transparent;border:2px solid var(--petrol)}
.stage{margin:0;display:flex;flex-wrap:wrap;align-items:center;gap:.35rem .5rem}.progress .small{margin:var(--s1) 0 0}
ul.runs{list-style:none;margin:0 0 var(--s2);padding:0;border-top:1px solid var(--line)}
ul.runs li{display:grid;grid-template-columns:8.5rem minmax(0,1fr) auto auto;gap:var(--s2) var(--s3);align-items:center;
padding:var(--s2) 0;border-bottom:1px solid var(--line-2);min-height:var(--tap)}
ul.runs time{color:var(--ink-2);font-size:var(--t-sm);font-variant-numeric:tabular-nums}ul.runs .t{overflow-wrap:anywhere}
@media (max-width:640px){ul.runs li{grid-template-columns:minmax(0,1fr) auto}ul.runs time{grid-column:1/-1}ul.runs .t{grid-column:1/-1}}
.toolbar{display:flex;flex-wrap:wrap;gap:var(--s2) var(--s3);align-items:center;margin:0 0 var(--s3)}
details.runpick{position:relative}
details.runpick>summary{list-style:none;cursor:pointer;min-height:var(--tap);display:flex;align-items:center;gap:var(--s2);padding:0 var(--s4);
border:1px solid var(--line);border-radius:var(--r-m);background:var(--surface);font-weight:600;font-size:var(--t-sm);white-space:nowrap}
details.runpick>summary::-webkit-details-marker,details.more>summary::-webkit-details-marker,details.verify>summary::-webkit-details-marker{display:none}
details.runpick>summary::after{content:"";width:.45em;height:.45em;border:solid currentColor;border-width:0 2px 2px 0;transform:rotate(45deg) translateY(-2px)}
details.runpick ul{position:absolute;z-index:5;left:0;top:calc(100% + 4px);min-width:min(22rem,90vw);list-style:none;margin:0;padding:var(--s1);
background:var(--surface);border:1px solid var(--line);border-radius:var(--r-m);box-shadow:0 8px 20px rgb(20 35 58 / .12)}
details.runpick a{display:block;padding:var(--s2) var(--s3);border-radius:var(--r-s);text-decoration:none;color:var(--ink);min-height:var(--tap)}
details.runpick a span{display:block;font-size:var(--t-xs);color:var(--ink-2)}
details.runpick a:hover{background:var(--line-2)}details.runpick a[aria-current]{background:var(--petrol-wash);color:var(--petrol-ink);font-weight:600}
nav.quick{display:flex;gap:var(--s1);overflow-x:auto;max-width:100%;padding:2px;scrollbar-width:thin}
nav.quick a{display:inline-flex;align-items:center;gap:.45em;min-height:var(--tap);padding:0 var(--s3);border-radius:var(--r-pill);white-space:nowrap;
text-decoration:none;color:var(--ink-2);font-size:var(--t-sm);font-weight:600;border:1px solid var(--line);background:var(--surface)}
nav.quick a span{font-weight:500;font-variant-numeric:tabular-nums;color:var(--ink-2)}
nav.quick a:hover{border-color:var(--petrol);color:var(--ink)}
@media (max-width:520px){nav.quick{gap:2px}nav.quick a{padding:0 var(--s2);gap:.3em}}
ul.runs .badge{justify-self:start}
nav.quick a[aria-current]{background:var(--petrol);border-color:var(--petrol);color:var(--on-petrol)}nav.quick a[aria-current] span{color:var(--on-petrol)}
form.find{max-width:46rem;margin:0 0 var(--s2)}
.find-row{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:var(--s2)}
.find-row input{width:100%;font:inherit;color:var(--ink);background:var(--surface);border:1px solid var(--line);border-radius:var(--r-m);
padding:.6rem .75rem;min-height:var(--tap)}
details.more>summary,details.verify>summary{list-style:none;cursor:pointer;min-height:var(--tap);display:inline-flex;align-items:center;gap:.45em;
font-size:var(--t-sm);font-weight:600;color:var(--petrol-ink)}
details.more>summary::before,details.verify>summary::before{content:"";width:.4em;height:.4em;border:solid currentColor;border-width:0 2px 2px 0;transform:rotate(-45deg)}
details.more[open]>summary::before,details.verify[open]>summary::before{transform:rotate(45deg)}
.more-body{display:grid;gap:var(--s3);grid-template-columns:1fr;align-items:end;padding:0 0 var(--s2)}
@media (min-width:640px){.more-body{grid-template-columns:minmax(0,1fr) minmax(0,1fr) auto}}
.more-body label{display:block;font-weight:600;font-size:var(--t-sm);margin-bottom:var(--s1)}
.more-body select{width:100%;font:inherit;color:var(--ink);background:var(--surface);border:1px solid var(--line);border-radius:var(--r-m);padding:.6rem .75rem;min-height:var(--tap)}
p.result{font-size:var(--t-sm);color:var(--ink-2);margin:0 0 var(--s2)}p.result strong{color:var(--ink)}
ol.sources .why{margin:0 0 var(--s2);font-size:var(--t-sm);color:var(--ink-2);max-width:var(--measure);display:-webkit-box;-webkit-line-clamp:2;
-webkit-box-orient:vertical;overflow:hidden}
.readbar{display:flex;flex-wrap:wrap;gap:var(--s2) var(--s4);align-items:center;justify-content:space-between;margin:0 0 var(--s3)}
.readbar .pager{margin:0;padding:0;border:0;gap:var(--s3)}
@media (max-width:640px){.readbar{gap:0 var(--s4)}.readbar .pager{width:100%;justify-content:space-between}}
.pager{align-items:center}.pager .pos{font-size:var(--t-sm);color:var(--ink-2);font-variant-numeric:tabular-nums}
.page-head{margin-bottom:var(--s4)}
.day-strip{display:flex;gap:var(--s2);overflow-x:auto;max-width:100%;padding:2px var(--s5) var(--s2) 2px;margin:0 0 var(--s4);scrollbar-width:thin;
scroll-padding-inline:var(--s2);-webkit-mask-image:linear-gradient(90deg,#000 0,#000 calc(100% - 2rem),transparent 100%);
mask-image:linear-gradient(90deg,#000 0,#000 calc(100% - 2rem),transparent 100%)}
.day-pill{display:flex;flex-direction:column;justify-content:center;gap:2px;min-height:var(--tap);min-width:8.2rem;max-width:13rem;
padding:.45rem var(--s3);border-radius:var(--r-m);border:1px solid var(--line);background:var(--surface);text-decoration:none;color:var(--ink);flex:0 0 auto}
.day-pill:hover{border-color:var(--petrol)}
.day-pill .dp-top{display:flex;align-items:center;justify-content:space-between;gap:var(--s2);font:650 var(--t-xs)/1.2 var(--ui);color:var(--ink-2)}
.day-pill .dp-title{font:600 var(--t-sm)/1.25 var(--ui);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.day-pill .dp-state{font-size:var(--t-xs);color:var(--ink-2)}
.day-pill.pending{border-style:dashed;background:var(--paper-top)}
.day-pill[aria-current="page"]{background:var(--petrol);border-color:var(--petrol);color:var(--on-petrol)}
.day-pill[aria-current="page"] .dp-top,.day-pill[aria-current="page"] .dp-state{color:var(--on-petrol);opacity:.85}
.studio-sec{margin:0 0 var(--s6)}
.studio-grid{display:grid;gap:var(--s5);align-items:start}
@media (min-width:1100px){.studio-grid{grid-template-columns:minmax(0,1.72fr) minmax(19.5rem,1fr)}}
.studio-main{min-width:0}
.studio-title{font:750 clamp(1.6rem,2.6vw,2.15rem)/1.18 var(--display);letter-spacing:-.022em;margin:0 0 var(--s2);max-width:var(--measure);overflow-wrap:anywhere;color:var(--ink)}
.metric-strip{display:grid;grid-template-columns:repeat(auto-fit,minmax(7.5rem,1fr));gap:var(--s2);margin:0 0 var(--s4);padding:var(--s3) var(--s4);
background:var(--surface);border:1px solid var(--line);border-top:3px solid var(--petrol);border-radius:var(--r-m)}
.metric-strip div{min-width:0}
.metric-strip dt{font:600 var(--t-xs)/1.2 var(--ui);color:var(--muted,var(--ink-2));margin:0 0 2px}
.metric-strip dd{margin:0;font:700 var(--t-sm)/1.25 var(--ui);color:var(--ink);font-variant-numeric:tabular-nums}
html[data-text-size="kucuk"]{--read-size:.93rem;--read-lh:1.68}
html[data-text-size="buyuk"]{--read-size:1.15rem;--read-lh:1.85}
html[data-font="serif"] .studio-apa,html[data-font="serif"] .plain-box .doc{font-family:Georgia,"Cambria","Times New Roman",serif}
html[data-measure="dar"]{--measure:56ch}
html[data-measure="genis"]{--measure:80ch}
html[data-lh="siki"]{--read-lh:1.58}
html[data-lh="ferah"]{--read-lh:1.98}
.studio-apa{font-size:var(--read-size,1.03rem);line-height:var(--read-lh,1.68);color:var(--ink-2)}
.studio-apa p{margin:0 0 1.25em}
.studio-apa h2{color:var(--ink);font:700 1.4rem/1.25 var(--display);margin:var(--s6) 0 var(--s3);padding:var(--s3) 0 var(--s2);border-top:1px solid var(--line);border-bottom:1px solid var(--line-2);letter-spacing:-.015em}
.studio-apa h2:first-child{margin-top:0;border-top:0;padding-top:0}
.studio-apa h2::after{content:none}
.studio-apa h3{color:var(--ink);font:650 1.12rem/1.35 var(--display);margin:var(--s5) 0 var(--s2)}
.sec-h{display:flex;align-items:baseline;justify-content:space-between;gap:var(--s3);flex-wrap:wrap}
.sec-h-main{display:inline-flex;align-items:baseline;gap:var(--s2);min-width:0}
.sec-num{font:700 var(--t-xs)/1 var(--ui);color:var(--petrol-ink);background:var(--petrol-wash);padding:.22rem .48rem;border-radius:var(--r-s);font-variant-numeric:tabular-nums;flex:0 0 auto}
.sec-ico{color:var(--amber);font-size:1.05em;flex:0 0 auto}
.sec-top{display:inline-flex;align-items:center;min-height:var(--tap);padding:0 var(--s2);font:600 var(--t-xs)/1 var(--ui);color:var(--muted,var(--ink-2));text-decoration:none;border-radius:var(--r-s);white-space:nowrap;margin-left:auto}
.sec-top:hover{color:var(--petrol-ink);background:var(--petrol-wash)}
.sec-callout{margin:var(--s5) 0;padding:var(--s4) var(--s5);border-left:4px solid var(--amber);background:var(--amber-wash);border-radius:0 var(--r-m) var(--r-m) 0}
.sec-callout h2{margin-top:0;border-top:0;padding-top:0;border-bottom-color:color-mix(in srgb,var(--amber) 28%,transparent)}
.sec-callout .sec-num{background:var(--surface);color:var(--amber)}
@keyframes ybs-target-flash{0%{background:var(--petrol-wash);box-shadow:inset 4px 0 0 var(--petrol)}70%{background:var(--petrol-wash);box-shadow:inset 4px 0 0 var(--petrol)}100%{background:transparent;box-shadow:inset 4px 0 0 transparent}}
@media (prefers-reduced-motion:no-preference){
.studio-apa h2:target,.studio-apa h3:target,section[id]:target>.plain-head,section[id]:target>.cards-head{border-radius:var(--r-s);padding-left:var(--s3);animation:ybs-target-flash 1.6s ease-out}}
@media (prefers-reduced-motion:reduce){
.studio-apa h2:target,.studio-apa h3:target,section[id]:target>.plain-head,section[id]:target>.cards-head{border-radius:var(--r-s);padding-left:var(--s3);border-left:4px solid var(--petrol);background:var(--petrol-wash)}}
.studio-apa blockquote{margin:var(--s4) 0;padding:var(--s3) var(--s4);border-left:3px solid var(--petrol);background:var(--paper-top);border-radius:0 var(--r-m) var(--r-m) 0;color:var(--ink)}
.studio-banner{display:flex;flex-wrap:wrap;align-items:center;gap:var(--s2) var(--s3);margin:0 0 var(--s3);font-size:var(--t-sm);color:var(--ink-2)}
.jumpbar{display:flex;flex-wrap:wrap;gap:var(--s1);margin:0 0 var(--s4);padding:var(--s2) 0;border-top:1px solid var(--line-2);border-bottom:1px solid var(--line-2)}
.jumpbar a{display:inline-flex;align-items:center;gap:.35em;min-height:var(--tap);padding:0 var(--s3);border-radius:var(--r-pill);font-size:var(--t-xs);font-weight:600;
text-decoration:none;color:var(--ink-2);background:var(--neutral-wash);white-space:nowrap;flex:0 0 auto}
.jumpbar a .jb-min{opacity:.78;font-weight:500}
.jumpbar a:hover,.jumpbar a[aria-current="location"]{background:var(--petrol-wash);color:var(--petrol-ink)}
@media (min-width:1100px){.jumpbar a.only-narrow{display:none}}
.cite-wrap{position:relative;display:inline}
.cite-link{text-decoration:underline;text-underline-offset:.2em;border-radius:3px;padding:0 .1em;scroll-margin-top:calc(var(--jump-h) + var(--s4))}
.cite-link.cite-full{color:var(--petrol-ink);text-decoration-color:color-mix(in srgb,var(--petrol) 45%,transparent);text-decoration-style:solid}
.cite-link.cite-abs{color:var(--ink-2);text-decoration-color:var(--muted,var(--ink-2));text-decoration-style:dashed}
.cite-link.cite-unk{color:var(--ink-2);text-decoration-style:dotted}
.cite-link:hover,.cite-link:target{background:var(--petrol-wash);color:var(--petrol-ink)}
.cite-link:target{box-shadow:0 0 0 3px var(--amber-wash)}
.cite-sup{font-size:.72em;font-weight:700;margin-left:.1em;vertical-align:super;line-height:0}
.cite-full .cite-sup{color:var(--petrol-ink)}
.cite-abs .cite-sup{color:var(--muted,var(--ink-2))}
body.focus-mode .cite-sup{display:none}
body.focus-mode .cite-link{text-decoration:none;color:inherit}
.cite-chip{display:inline-flex;align-items:center;min-height:1.7rem;padding:0 .45em;border-radius:var(--r-s);background:var(--petrol-wash);color:var(--petrol-ink);
font-size:.82em;font-weight:600;text-decoration:none;white-space:nowrap}
.cite-chip:hover{background:var(--petrol);color:var(--on-petrol)}
.cite-pop{display:none;position:absolute;left:0;bottom:calc(100% + 6px);z-index:12;width:max-content;max-width:20rem;padding:var(--s2) var(--s3);
border:1px solid var(--line);border-left:3px solid var(--petrol);border-radius:var(--r-m);background:var(--surface);color:var(--ink);
box-shadow:0 10px 26px rgb(15 23 42 / .22);font:400 var(--t-xs)/1.45 var(--ui);pointer-events:none;white-space:normal}
.cite-pop .cp-head{display:block;font-weight:650;color:var(--ink);margin:0 0 2px}
.cite-pop .cp-meta{display:block;color:var(--petrol-ink);font-weight:600;margin:0 0 2px}
.cite-pop .cp-hint{display:block;color:var(--muted,var(--ink-2));font-size:.72rem}
@media (hover:hover) and (min-width:900px){.cite-wrap:hover .cite-pop,.cite-wrap:focus-within .cite-pop{display:block}}
.plain-box{margin:var(--s6) 0 0;padding:var(--s4) var(--s5);border:1px solid var(--line);border-left:4px solid var(--petrol);
border-radius:var(--r-l);background:var(--surface)}
@media (max-width:520px){.plain-box{padding:var(--s4)}}
.plain-head{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:var(--s2);margin:0 0 var(--s3)}
.plain-head h2{margin:0;font:650 var(--t-lg)/1.3 var(--display)}
.cards-sec{margin:var(--s6) 0 0}
.cards-head{display:flex;flex-wrap:wrap;align-items:baseline;justify-content:space-between;gap:var(--s2);margin:0 0 var(--s3)}
.cards-head h2{margin:0;font:650 var(--t-lg)/1.3 var(--display)}
.cards-grid,.quiz-list,ol.concept-flow{align-items:start}
.cards-grid{display:grid;gap:var(--s3);grid-template-columns:1fr}
@media (min-width:720px){.cards-grid{grid-template-columns:repeat(2,minmax(0,1fr))}}
details.flashcard{border:1px solid var(--line);border-radius:var(--r-l);background:var(--surface);overflow:hidden;box-shadow:var(--shadow-1)}
details.flashcard[open]{border-color:var(--petrol);box-shadow:0 0 0 1px var(--petrol)}
details.flashcard>summary{list-style:none;cursor:pointer;padding:var(--s4);display:flex;flex-direction:column;gap:var(--s2);min-height:var(--tap);position:relative;padding-right:2.8rem}
details.flashcard>summary::after,details.quiz-card>summary::after,.bib-det>summary::after,details.in-report>summary::after{content:"+";position:absolute;right:var(--s3);top:var(--s3);width:1.65rem;height:1.65rem;display:grid;place-items:center;
border-radius:50%;background:var(--neutral-wash);color:var(--ink);font:700 1rem/1 var(--ui)}
details.flashcard[open]>summary::after,details.quiz-card[open]>summary::after,.bib-det[open]>summary::after,details.in-report[open]>summary::after{content:"−";background:var(--petrol);color:var(--on-petrol)}
details.flashcard>summary::-webkit-details-marker{display:none}
.fc-top-row{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:var(--s2)}
.fc-kind{font:600 var(--t-xs)/1.2 var(--ui);color:var(--petrol-ink)}
.fc-status{display:inline-flex;align-items:center;font:650 .72rem/1 var(--ui);padding:.22rem .55rem;border-radius:var(--r-pill);white-space:nowrap}
.fc-st-new{background:var(--neutral-wash);color:var(--ink-2)}
.fc-st-ok{background:var(--petrol-wash);color:var(--petrol-ink)}
.fc-st-warn{background:var(--amber-wash);color:var(--amber)}
.fc-st-mid{background:var(--neutral-wash);color:var(--ink-2)}
.fc-q{font:650 var(--t-md)/1.35 var(--display);color:var(--ink);overflow-wrap:anywhere}
.fc-cue{font:600 var(--t-xs)/1.2 var(--ui);color:var(--ink-2)}
details.flashcard[open] .fc-cue{display:none}
.fc-body{padding:0 var(--s4) var(--s4);border-top:1px solid var(--line-2);background:var(--paper-top)}
.fc-body p{margin:var(--s3) 0 var(--s2);font-size:var(--t-sm);line-height:1.6;color:var(--ink)}
.fc-full-cite{font-size:var(--t-xs)!important;color:var(--muted,var(--ink-2))!important;border-top:1px solid var(--line-2);padding-top:var(--s2);margin-top:var(--s2)!important}
.fc-foot{display:flex;flex-wrap:wrap;gap:var(--s2) var(--s4);align-items:center}
.studio-aside{display:grid;gap:var(--s4);align-content:start}
.studio-toc{display:none;background:var(--surface);border:1px solid var(--line);border-radius:var(--r-l);padding:var(--s4)}
.studio-toc h2{margin:0 0 var(--s2);font:650 var(--t-sm)/1.3 var(--display);color:var(--ink)}
.studio-toc ol{list-style:none;margin:0;padding:0;display:grid;gap:2px}
.studio-toc a{display:flex;align-items:center;gap:var(--s2);min-height:var(--tap);padding:var(--s1) var(--s2);border-radius:var(--r-s);text-decoration:none;color:var(--ink-2);font-size:var(--t-xs);line-height:1.3;border-left:2px solid transparent}
.studio-toc a:hover,.studio-toc a[aria-current="location"]{background:var(--petrol-wash);color:var(--petrol-ink);border-left-color:var(--petrol);font-weight:650}
.studio-toc .toc-num{font-weight:700;font-variant-numeric:tabular-nums;color:var(--muted,var(--ink-2));flex:0 0 auto}
.studio-toc .toc-txt{min-width:0;flex:1 1 auto}
.studio-toc .toc-min{font-variant-numeric:tabular-nums;color:var(--muted,var(--ink-2));flex:0 0 auto;font-size:.72rem}
@media (min-width:1150px){.studio-aside{position:sticky;top:var(--s4);max-height:calc(100vh - 2rem);overflow-y:auto}.studio-toc{display:block}}
.bib-panel{background:var(--surface);border:1px solid var(--line);border-radius:var(--r-l);padding:var(--s4)}
.bib-head h2{margin:0 0 var(--s1);font:650 var(--t-md)/1.3 var(--display)}
.bib-head p{margin:0 0 var(--s3)}
ol.bib-list{list-style:none;margin:0;padding:0;display:grid;gap:var(--s3)}
.bib-item{padding:0;border:1px solid var(--line-2);border-radius:var(--r-m);background:var(--paper-top);overflow:hidden}
.bib-item:target{border-color:var(--petrol);box-shadow:0 0 0 2px var(--petrol-wash);background:var(--surface)}
.bib-target-bar{display:none;flex-direction:column;gap:var(--s2);padding:var(--s3);background:var(--surface);border-bottom:1px solid var(--line-2)}
.bib-target-bar .btb-top{display:flex;align-items:center;justify-content:space-between;gap:var(--s2);padding:.35rem var(--s2);border-radius:var(--r-s);background:var(--petrol-wash);font:650 var(--t-xs)/1.2 var(--ui);color:var(--petrol-ink)}
.bib-item:target .bib-target-bar{display:flex}
.bib-item:target .bib-det{display:none}
.back-cite-pill{display:inline-flex;align-items:center;min-height:var(--tap);padding:0 var(--s3);border-radius:var(--r-pill);background:var(--petrol);
color:var(--on-petrol);text-decoration:none;font:650 var(--t-xs)/1 var(--ui)}
.back-cite-pill:hover{background:var(--petrol-ink);color:var(--on-petrol)}
.bib-occ-row,.bib-target-occ{margin:var(--s1) 0 var(--s2)}
.bib-occ{display:inline-flex;flex-wrap:wrap;align-items:center;gap:4px;font-size:var(--t-xs);color:var(--muted,var(--ink-2))}
.cite-occ{display:inline-flex;align-items:center;justify-content:center;min-width:1.75rem;min-height:1.75rem;padding:0 .35rem;border-radius:var(--r-s);background:var(--petrol-wash);color:var(--petrol-ink);text-decoration:none;font-weight:700}
.cite-occ:hover{background:var(--petrol);color:var(--on-petrol)}
.bib-det>summary{list-style:none;cursor:pointer;padding:var(--s3);display:flex;flex-direction:column;gap:4px;min-height:var(--tap);position:relative;padding-right:2.6rem}
.bib-det>summary::-webkit-details-marker{display:none}
.bib-top{display:flex;align-items:baseline;gap:var(--s2);margin:0}
.bib-short{font:600 var(--t-xs)/1.35 var(--ui);color:var(--ink);overflow-wrap:anywhere}
.bib-meta{display:flex;flex-wrap:wrap;align-items:center;gap:6px}
.bib-meta .badge{padding:.14rem .45rem;font-size:.7rem}
.bib-body{padding:0 var(--s3) var(--s3);border-top:1px solid var(--line-2);background:var(--surface)}
.bib-code{font:700 var(--t-xs)/1.2 var(--ui);color:var(--petrol-ink);background:var(--petrol-wash);padding:.16rem .45rem;border-radius:var(--r-s);flex:0 0 auto}
.bib-apa{margin:var(--s2) 0;font-size:var(--t-xs);line-height:1.55;color:var(--ink-2);overflow-wrap:anywhere}
.bib-links{display:flex;flex-wrap:wrap;align-items:center;gap:var(--s2)}
.back-cite{font-size:var(--t-xs)}
.btn-sm{min-height:var(--tap);padding:0 var(--s3);font-size:var(--t-xs)}
.bib-foot{margin-top:var(--s4);padding-top:var(--s3);border-top:1px solid var(--line-2)}
.bib-foot .btn{width:100%}
.concept-sec,.quiz-sec,.feynman-sec{margin:var(--s6) 0 0}
.evidence-bar{padding:var(--s3) var(--s4);border:1px solid var(--line);border-radius:var(--r-l);background:var(--surface);margin:0 0 var(--s3)}
.ev-stats{display:flex;flex-wrap:wrap;gap:var(--s2) var(--s4);font-size:var(--t-sm);color:var(--ink-2);margin:0 0 var(--s2)}
.ev-stats strong{color:var(--ink)}
.ev-meter{height:8px;border-radius:var(--r-pill);background:var(--line-2);overflow:hidden}
.ev-meter span{display:block;height:100%;background:var(--petrol);border-radius:var(--r-pill)}
ol.concept-flow{list-style:none;margin:0;padding:0;display:grid;gap:var(--s3)}
.concept-node{padding:var(--s4);border:1px solid var(--line);border-left:3px solid var(--petrol);border-radius:var(--r-m);background:var(--surface)}
.cn-head{display:flex;align-items:baseline;gap:var(--s2);margin:0 0 var(--s2)}
.cn-num{display:inline-grid;place-items:center;width:1.6rem;height:1.6rem;border-radius:50%;background:var(--petrol-wash);color:var(--petrol-ink);
font:700 var(--t-xs)/1 var(--ui);flex:0 0 auto}
.cn-title{font:650 var(--t-md)/1.3 var(--display);color:var(--ink);text-decoration:none}
.cn-title:hover{color:var(--petrol-ink);text-decoration:underline}
.cn-sum{margin:0 0 var(--s2);font-size:var(--t-sm);color:var(--ink-2);line-height:1.55}
.cn-codes{display:flex;flex-wrap:wrap;gap:4px}
.quiz-list{display:grid;gap:var(--s3)}
details.quiz-card{border:1px solid var(--line);border-left:3px solid var(--gold);border-radius:var(--r-l);background:var(--surface);overflow:hidden}
details.quiz-card[open]{border-color:var(--petrol);border-left-color:var(--petrol)}
details.quiz-card>summary{list-style:none;cursor:pointer;padding:var(--s4);display:flex;flex-direction:column;gap:var(--s1);min-height:var(--tap);position:relative;padding-right:2.8rem}
details.quiz-card>summary::-webkit-details-marker{display:none}
.qz-tag{font:650 var(--t-xs)/1.2 var(--ui);color:var(--amber)}
.qz-q{font:650 var(--t-md)/1.35 var(--display);color:var(--ink)}
details.quiz-card[open] .fc-cue{display:none}
.qz-body{padding:0 var(--s4) var(--s4);border-top:1px solid var(--line-2);background:var(--paper-top)}
.qz-body p{margin:var(--s3) 0 var(--s2);font-size:var(--t-sm);line-height:1.6}
.feynman-sec{padding:var(--s4) var(--s5);border:1px solid var(--line);border-radius:var(--r-l);background:var(--surface)}
@media (max-width:520px){.feynman-sec{padding:var(--s4)}}
ol.feynman-steps{margin:0 0 var(--s3);padding-left:1.3rem;font-size:var(--t-sm);color:var(--ink-2);display:grid;gap:4px}
.feynman-form textarea{width:100%;font:inherit;color:var(--ink);background:var(--paper-top);border:1px solid var(--line);
border-radius:var(--r-m);padding:var(--s3);min-height:8rem;resize:vertical}
.feynman-foot{display:flex;flex-wrap:wrap;align-items:center;gap:var(--s2) var(--s4);margin-top:var(--s3)}
.today.compact-strip{padding:var(--s3) var(--s4);margin-bottom:var(--s4);border-left:4px solid var(--gold)}
.today.compact-strip .compact-row{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:var(--s2) var(--s4)}
.today.compact-strip .compact-info{min-width:0;flex:1 1 20rem}
.today.compact-strip h2.topic{font-size:var(--t-md);margin:0 0 var(--s1)}
.today.compact-strip .progress{margin:0}
.today.compact-strip ol.track{max-width:14rem;margin:0 0 4px}
.today.compact-strip ol.track li{height:5px}
.today.compact-strip .actions{margin:0}
.today.compact-strip details.tech{margin-top:var(--s2);padding-top:var(--s2)}
.learn-bar{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:var(--s2);margin:0 0 var(--s2);font-size:var(--t-xs);color:var(--muted,var(--ink-2))}
.learn-bar strong{color:var(--ink)}
.progress-toggles{display:flex;flex-wrap:wrap;gap:var(--s2);margin:0 0 var(--s3)}
.progress-toggles form{margin:0}
.btn.active-ok{background:var(--petrol-wash);border-color:var(--petrol);color:var(--petrol-ink);font-weight:700}
.btn.active-warn{background:var(--amber-wash);border-color:var(--gold);color:var(--amber);font-weight:700}
.terms-sec{margin:0 0 var(--s4);padding:var(--s3) var(--s4);border:1px solid var(--line);border-radius:var(--r-m);background:var(--surface)}
.terms-lbl{display:block;font:650 var(--t-xs)/1.2 var(--ui);color:var(--muted,var(--ink-2));margin:0 0 var(--s2)}
.terms-row{display:flex;flex-wrap:wrap;gap:var(--s2)}
details.term-chip{border:1px solid var(--line);border-radius:var(--r-m);background:var(--paper-top);max-width:100%}
details.term-chip[open]{border-color:var(--gold);background:var(--surface);flex-basis:100%}
details.term-chip>summary{list-style:none;cursor:pointer;padding:.35rem var(--s3);font:600 var(--t-xs)/1.3 var(--ui);color:var(--ink)}
details.term-chip>summary::-webkit-details-marker{display:none}
details.term-chip p{margin:0;padding:0 var(--s3) var(--s3);font-size:var(--t-xs);line-height:1.55;color:var(--ink-2)}
.plain-missing{margin:var(--s4) 0 0;padding:var(--s3) var(--s4);border:1px dashed var(--line);border-radius:var(--r-m)}
details.flashcard.fc-yalin{border-top:3px solid var(--petrol)}
details.flashcard.fc-bulgu{border-top:3px solid var(--ink)}
details.flashcard.fc-sinir{border-top:3px solid var(--gold)}
details.flashcard.fc-kaynak{border-top:3px solid var(--line)}
.nb-list{display:grid;gap:var(--s4);margin:var(--s4) 0 0}
.nb-card{padding:var(--s4) var(--s5);border:1px solid var(--line);border-radius:var(--r-l);background:var(--surface);box-shadow:var(--shadow-1)}
@media (max-width:520px){.nb-card{padding:var(--s4)}}
.nb-head{display:flex;flex-wrap:wrap;align-items:baseline;justify-content:space-between;gap:var(--s2);margin:0 0 var(--s3);padding-bottom:var(--s2);border-bottom:1px solid var(--line-2)}
.nb-head h2{margin:0;font-size:var(--t-lg)}
.nb-ozet{padding:var(--s3) var(--s4);border-left:3px solid var(--petrol);background:var(--paper-top);border-radius:0 var(--r-m) var(--r-m) 0;margin:0 0 var(--s3)}
.nb-ozet p{margin:0 0 var(--s2);white-space:pre-wrap;font-size:var(--t-sm);line-height:1.6}
.nb-articles{list-style:none;margin:0;padding:0;display:grid;gap:var(--s2)}
.nb-articles li{padding:var(--s3);border:1px solid var(--line-2);border-radius:var(--r-m);background:var(--paper-top)}
.nb-articles .nba-head{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:var(--s2);margin:0 0 var(--s1)}
.nb-articles p{margin:0;font-size:var(--t-sm);color:var(--ink-2);white-space:pre-wrap}
@media (prefers-reduced-motion:no-preference){details.flashcard:hover{transform:translateY(-1px)}}
.studio-head{margin:0 0 var(--s4);padding:var(--s4) var(--s5);border:1px solid var(--line);border-radius:var(--r-l);background:var(--surface);box-shadow:var(--shadow-1)}
@media (max-width:520px){.studio-head{padding:var(--s4)}}
.studio-eyebrow{margin:0 0 var(--s1);font:700 var(--t-xs)/1.3 var(--ui);letter-spacing:.06em;text-transform:uppercase;color:var(--petrol-ink)}
.meta-chips{display:flex;flex-wrap:wrap;align-items:center;gap:var(--s2);margin:0 0 var(--s3)}
.meta-chip{display:inline-flex;align-items:center;gap:.4em;min-height:var(--tap);padding:.25rem var(--s3);border-radius:var(--r-pill);border:1px solid var(--line);background:var(--paper-top);font:500 var(--t-xs)/1.25 var(--ui);color:var(--ink-2)}
.meta-chip strong{color:var(--ink);font-weight:700}
.mc-ico{font-size:.95em;opacity:.85}
details.meta-explain{position:relative;display:inline-block}
details.meta-explain>summary{list-style:none;cursor:pointer}
details.meta-explain>summary::-webkit-details-marker{display:none}
details.meta-explain>summary:hover,details.meta-explain[open]>summary{border-color:var(--petrol);background:var(--petrol-wash);color:var(--petrol-ink)}
.meta-explain-body{position:absolute;left:0;top:calc(100% + 6px);z-index:15;width:min(22rem,88vw);padding:var(--s3) var(--s4);border:1px solid var(--line);border-left:3px solid var(--petrol);border-radius:var(--r-m);background:var(--surface);box-shadow:0 10px 24px rgb(15 23 42 / .18);font-size:var(--t-xs);line-height:1.5;color:var(--ink-2)}
.meta-explain-body p{margin:0 0 var(--s2)}.meta-explain-body p:last-child{margin:0}.meta-explain-body strong{color:var(--ink)}
.mode-tabs{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:var(--s2);margin:0 0 var(--s3);border-bottom:1px solid var(--line-2)}
@media (max-width:600px){.mode-tabs{grid-template-columns:1fr}}
.mode-tabs a{display:flex;flex-direction:column;justify-content:center;gap:2px;min-height:var(--tap);padding:var(--s2) var(--s3);border-bottom:3px solid transparent;border-radius:var(--r-m) var(--r-m) 0 0;text-decoration:none;color:var(--ink-2);background:transparent}
.mode-tabs a:hover{background:var(--neutral-wash);color:var(--ink)}
.mode-tabs a[aria-current="page"]{border-bottom-color:var(--petrol);background:var(--petrol-wash);color:var(--petrol-ink)}
.mode-tabs .mt-lbl{font:700 var(--t-sm)/1.2 var(--ui);color:var(--ink)}
.mode-tabs a[aria-current="page"] .mt-lbl{color:var(--petrol-ink)}
.mode-tabs .mt-hint{font:400 .74rem/1.3 var(--ui);color:var(--muted,var(--ink-2))}
.mode-tabs a[aria-current="page"] .mt-hint{color:var(--petrol-ink)}
.studio-bar{display:flex;flex-wrap:wrap;align-items:center;gap:var(--s2);margin:0 0 var(--s3)}
@media (min-width:900px){.studio-bar{flex-wrap:nowrap;min-height:var(--tap);max-height:56px}}
@media (max-width:899px){.studio-bar .btn.primary{flex:1 1 100%}}
.studio-bar .btn,.studio-bar details.opt-menu>summary{min-height:var(--tap)}
.inline-form{margin:0}
.status-seg{display:inline-flex;flex-wrap:wrap;gap:2px;padding:2px;border-radius:var(--r-m);background:var(--neutral-wash);border:1px solid var(--line)}
.seg-btn{display:inline-flex;align-items:center;justify-content:center;min-height:calc(var(--tap) - 4px);padding:0 var(--s3);border:0;border-radius:6px;background:transparent;color:var(--ink-2);font:600 var(--t-xs)/1.1 var(--ui);cursor:pointer;white-space:nowrap}
.seg-btn:hover{background:var(--surface);color:var(--ink)}
.seg-btn.is-active{background:var(--surface);color:var(--ink);box-shadow:0 1px 2px rgb(15 23 42 / .1);font-weight:700}
.seg-btn.seg-ok.is-active{background:var(--petrol);color:var(--on-petrol)}
.seg-btn.seg-warn.is-active{background:var(--amber-wash);color:var(--amber);box-shadow:inset 0 0 0 1px var(--gold)}
details.opt-menu{position:relative;margin-left:auto}
details.opt-menu>summary{list-style:none;cursor:pointer;min-height:var(--tap);display:inline-flex;align-items:center;gap:.4em;padding:0 var(--s3);
border:1px solid var(--line);border-radius:var(--r-m);background:var(--surface);font:600 var(--t-xs)/1 var(--ui);color:var(--ink);white-space:nowrap}
details.opt-menu[open]>summary{border-color:var(--petrol);background:var(--petrol-wash);color:var(--petrol-ink)}
details.opt-menu>summary::-webkit-details-marker{display:none}
.sec-overview{padding-top:var(--s3);border-top:1px solid var(--line-2)}
.sec-ov-head{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:var(--s2);margin:0 0 var(--s2)}
.sec-resume a{display:inline-flex;align-items:center;min-height:var(--tap);padding:0 var(--s3);border-radius:var(--r-pill);background:var(--petrol-wash);color:var(--petrol-ink);font:650 var(--t-xs)/1 var(--ui);text-decoration:none}
.sec-resume a:hover{background:var(--petrol);color:var(--on-petrol)}
ol.sec-strip{list-style:none;margin:0;padding:0 0 4px;display:flex;gap:4px;overflow-x:auto;scrollbar-width:thin}
ol.sec-strip li{flex:1 0 auto;min-width:7.5rem}
ol.sec-strip a{display:flex;align-items:center;gap:4px;min-height:var(--tap);padding:0 var(--s2);border-top:3px solid var(--line);border-radius:0 0 var(--r-s) var(--r-s);background:var(--paper-top);text-decoration:none;color:var(--ink-2);font-size:var(--t-xs);white-space:nowrap}
ol.sec-strip li.is-active a,ol.sec-strip a:hover{border-top-color:var(--petrol);background:var(--petrol-wash);color:var(--petrol-ink)}
ol.sec-strip .sp-num{font-weight:700;font-variant-numeric:tabular-nums;color:var(--petrol-ink)}
ol.sec-strip .sp-min{color:var(--muted,var(--ink-2));font-variant-numeric:tabular-nums}
.opt-reset{padding:2px 0 6px;border-bottom:1px solid var(--line-2)}
.opt-reset .link-more{min-height:2rem;font-size:var(--t-xs)}
.learn-wrap{display:grid;gap:6px;margin:0 0 var(--s3)}
.learn-bar{margin:0}
.learn-meter{height:4px;border-radius:var(--r-pill);background:var(--neutral-wash);overflow:hidden}
.learn-meter span{display:block;height:100%;background:linear-gradient(90deg,var(--petrol),var(--gold));border-radius:var(--r-pill)}
.nav-group{font:650 .68rem/1.2 var(--ui);letter-spacing:.06em;text-transform:uppercase;color:var(--side-ink-2);opacity:.72;padding:var(--s3) var(--s3) var(--s1)}
.nav-group:first-child{padding-top:0}
.nav-ico{width:1.15rem;text-align:center;opacity:.85;margin-right:.45rem;flex:0 0 auto}
.nav-count{margin-left:auto;font:700 .7rem/1 var(--ui);padding:.18rem .45rem;border-radius:var(--r-pill);background:var(--gold);color:#1b2a4a;font-variant-numeric:tabular-nums}
.side-find{display:flex;gap:4px;margin:0}
.side-find input{width:100%;min-width:0;min-height:2.2rem;padding:0 var(--s2);border:1px solid var(--side-line);border-radius:var(--r-m);
background:var(--side-hover);color:var(--side-ink);font:400 var(--t-xs)/1.2 var(--ui)}
.side-find input::placeholder{color:var(--side-ink-2);opacity:.8}
.side-find button{min-height:2.2rem;padding:0 var(--s2);border:1px solid var(--side-line);border-radius:var(--r-m);background:var(--side-hover);color:var(--side-ink);font:600 var(--t-xs)/1 var(--ui);cursor:pointer}
.side-find button:hover{border-color:var(--gold)}
.nb-cards-row{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:var(--s2);padding:var(--s2) var(--s3);margin:0 0 var(--s3);border:1px solid var(--line-2);border-radius:var(--r-m);background:var(--paper-top);font-size:var(--t-xs);color:var(--ink-2)}
.nb-cards-row strong{color:var(--ink)}
.drill-done{margin:0 0 var(--s3)}
details.opt-menu .opt-panel{position:absolute;right:0;top:calc(100% + 4px);z-index:14;min-width:19.5rem;max-width:min(22rem,92vw);max-height:76vh;overflow-y:auto;padding:var(--s2) var(--s3);border:1px solid var(--line);
border-radius:var(--r-m);background:var(--surface);box-shadow:0 10px 24px rgb(15 23 42 / .18);display:flex;flex-direction:column;gap:6px}
details.opt-menu .opt-panel .actions{flex-direction:column;align-items:stretch;margin:0}
@media (max-width:640px){details.opt-menu .opt-panel{left:0;right:auto}}
details.in-report{margin:0 0 var(--s3);border:1px solid var(--line);border-radius:var(--r-m);background:var(--surface)}
details.in-report>summary{list-style:none;cursor:pointer;padding:var(--s2) 2.8rem var(--s2) var(--s3);min-height:var(--tap);display:flex;align-items:center;justify-content:space-between;position:relative;
font:600 var(--t-sm)/1.2 var(--ui);color:var(--ink)}
details.in-report>summary::-webkit-details-marker{display:none}
details.in-report .jumpbar{margin:0;padding:0 var(--s3) var(--s3);border:0}
.jumpbar-wide{display:none}
@media (min-width:900px) and (max-width:1149px){details.in-report{display:none}.jumpbar-wide{display:flex;flex-wrap:nowrap;overflow-x:auto;align-items:center;height:var(--jump-h);
padding:0 var(--s5) 0 0;scrollbar-width:thin;position:sticky;top:0;z-index:5;
background:color-mix(in srgb,var(--paper-top) 94%,transparent);backdrop-filter:blur(8px);
-webkit-mask-image:linear-gradient(90deg,#000 0,#000 calc(100% - 2.2rem),transparent 100%);
mask-image:linear-gradient(90deg,#000 0,#000 calc(100% - 2.2rem),transparent 100%)}}
@media (min-width:1150px){details.in-report,.jumpbar-wide{display:none}}
.opt-row{display:flex;align-items:center;justify-content:space-between;gap:var(--s2);padding-bottom:6px;border-bottom:1px solid var(--line-2)}
.opt-row>span:first-child{white-space:nowrap}
.size-pick{display:inline-flex;gap:2px;padding:2px;border-radius:var(--r-m);background:var(--neutral-wash);border:1px solid var(--line)}
.size-pick a{display:inline-flex;align-items:center;justify-content:center;min-width:var(--tap);min-height:var(--tap);padding:0 var(--s2);border-radius:6px;
font:700 var(--t-xs)/1 var(--ui);text-decoration:none;color:var(--ink-2)}
.size-pick a[aria-current="true"]{background:var(--petrol);color:var(--on-petrol)}
kbd{display:inline-flex;align-items:center;justify-content:center;min-width:1.35em;padding:.08rem .32rem;margin-left:.35em;border:1px solid var(--line);border-bottom-width:2px;border-radius:4px;background:var(--paper-top);color:var(--ink-2);font:700 .72rem/1 var(--ui)}
.focus-bar{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:var(--s2);margin:0 0 var(--s4);padding:var(--s2) var(--s3);
border:1px solid var(--line);border-radius:var(--r-m);background:var(--surface);box-shadow:var(--shadow-1)}
.focus-controls{display:flex;align-items:center;gap:var(--s2)}
.resume-pill{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:var(--s2);padding:var(--s2) var(--s3);margin:0 0 var(--s4);
border:1px solid var(--line);border-left:3px solid var(--petrol);border-radius:var(--r-m);background:var(--surface);font-size:var(--t-xs);color:var(--ink-2)}
.resume-pill strong{color:var(--ink)}
.resume-cta{display:inline-flex;align-items:center;font-weight:650;color:var(--petrol-ink);text-decoration:none}
.resume-cta:hover{text-decoration:underline}
.drill-switch{display:inline-flex;gap:2px;padding:2px;border-radius:var(--r-m);background:var(--neutral-wash);border:1px solid var(--line)}
.drill-switch a{display:inline-flex;align-items:center;min-height:var(--tap);padding:0 var(--s3);border-radius:6px;font:600 var(--t-xs)/1 var(--ui);
text-decoration:none;color:var(--ink-2)}
.drill-switch a[aria-current="true"]{background:var(--petrol);color:var(--on-petrol)}
.drill-stage{padding:var(--s5);border:1px solid var(--line);border-top:3px solid var(--petrol);border-radius:var(--r-l);background:var(--surface);box-shadow:var(--shadow-1)}
.drill-top{display:flex;align-items:center;justify-content:space-between;gap:var(--s2);margin:0 0 var(--s2)}
.drill-pos{font:700 var(--t-xs)/1 var(--ui);color:var(--petrol-ink);background:var(--petrol-wash);padding:.28rem .6rem;border-radius:var(--r-pill);font-variant-numeric:tabular-nums}
.drill-meter{height:4px;border-radius:var(--r-pill);background:var(--neutral-wash);overflow:hidden;margin:0 0 var(--s4)}
.drill-meter span{display:block;height:100%;background:var(--petrol);border-radius:var(--r-pill)}
.drill-q{margin:0 0 var(--s4);font:650 clamp(1.1rem,1.8vw,1.3rem)/1.38 var(--display);color:var(--ink)}
details.drill-reveal>summary{list-style:none;display:inline-flex;cursor:pointer}
details.drill-reveal>summary::-webkit-details-marker{display:none}
details.drill-reveal[open] .dr-show{display:none}
details.drill-reveal:not([open]) .dr-hide{display:none}
.drill-btn{border-color:var(--petrol);color:var(--petrol-ink);background:var(--petrol-wash)}
.drill-btn:hover{background:var(--petrol);color:var(--on-petrol)}
.drill-ans{margin-top:var(--s4);padding:var(--s4);border-radius:var(--r-m);background:var(--paper-top);border:1px solid var(--line-2)}
.drill-ans p{margin:0 0 var(--s3);font-size:var(--t-sm);line-height:1.65;color:var(--ink)}
.drill-nav{display:flex;align-items:center;justify-content:space-between;gap:var(--s2);margin-top:var(--s4);padding-top:var(--s3);border-top:1px solid var(--line-2)}
.cards-tools{display:flex;flex-wrap:wrap;align-items:center;gap:var(--s2)}
.mastery-strip{display:grid;gap:6px;margin:0 0 var(--s3);padding:var(--s2) var(--s3);border:1px solid var(--line-2);border-radius:var(--r-m);background:var(--paper-top)}
.mastery-strip .drill-meter{margin:0}
.drill-top-r{display:flex;align-items:center;gap:var(--s2)}
.grade-bar{margin:var(--s3) 0;padding:var(--s3);border:1px solid var(--line);border-radius:var(--r-m);background:var(--surface);display:grid;gap:var(--s2)}
.grade-btns{display:flex;flex-wrap:wrap;gap:var(--s2)}
.grade-warn{border-color:var(--gold);color:var(--amber);background:var(--amber-wash)}
.grade-warn:hover{background:var(--gold);color:#1b2a4a}
.grade-mid{border-color:var(--line);color:var(--ink)}
.grade-ok{border-color:var(--petrol);color:var(--petrol-ink);background:var(--petrol-wash)}
.grade-ok:hover{background:var(--petrol);color:var(--on-petrol)}
.fc-state{font-weight:700}.fc-st-ok{color:var(--petrol-ink)}.fc-st-warn{color:var(--amber)}.fc-st-mid{color:var(--ink-2)}
ol.journey-bar{list-style:none;margin:0 0 var(--s4);padding:0;display:grid;gap:var(--s2);grid-template-columns:repeat(auto-fit,minmax(11rem,1fr))}
ol.journey-bar li{padding:var(--s3);border:1px solid var(--line);border-radius:var(--r-m);background:var(--surface);display:flex;flex-direction:column;gap:2px}
ol.journey-bar li strong{font:700 var(--t-xs)/1.2 var(--ui);color:var(--ink)}
ol.journey-bar li span{font-size:var(--t-xs);color:var(--ink-2)}
ol.journey-bar li.done{border-color:var(--petrol);background:var(--petrol-wash)}
ol.journey-bar li.done strong,ol.journey-bar li.done span{color:var(--petrol-ink)}
.due-banner{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:var(--s2);padding:var(--s2) var(--s3);margin:0 0 var(--s4);
border:1px solid var(--gold);border-left:4px solid var(--gold);border-radius:var(--r-m);background:var(--amber-wash);font-size:var(--t-xs);color:var(--ink)}
.arch-snippet{margin:var(--s2) 0;padding:var(--s2) var(--s3);border-left:2px solid var(--petrol);background:var(--paper-top);border-radius:0 var(--r-s) var(--r-s) 0;font-size:var(--t-xs);color:var(--ink-2);line-height:1.5}
.arch-snippet mark{background:var(--amber-wash);color:var(--ink);padding:0 2px;border-radius:2px;font-weight:650}
.read-progress{display:none}
@supports (animation-timeline:scroll()){
@keyframes ybs-read-grow{from{transform:scaleX(0)}to{transform:scaleX(1)}}
.read-progress{display:block;position:fixed;top:0;left:0;right:0;height:3px;z-index:30;transform-origin:0 50%;
background:linear-gradient(90deg,var(--petrol),var(--gold));animation:ybs-read-grow linear both;animation-timeline:scroll(root);pointer-events:none}}
@media print{
.side,.topbar,.learn-bar,.day-strip,.day-mobile,.studio-bar,.jumpbar,.in-report,.focus-bar,.resume-pill,.read-progress,.bib-target-bar,footer{display:none!important}
.shell,.studio-grid{display:block!important}main{max-width:none!important;padding:0!important}
body{background:#fff!important;color:#000!important}}
.card-filter{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 var(--s3)}
.card-filter a{display:inline-flex;align-items:center;gap:.4em;min-height:var(--tap);padding:0 var(--s3);border-radius:var(--r-pill);font:600 var(--t-xs)/1 var(--ui);
text-decoration:none;color:var(--ink-2);border:1px solid var(--line);background:var(--surface)}
.card-filter a span{opacity:.75;font-variant-numeric:tabular-nums}
.card-filter a[aria-current="true"]{background:var(--petrol);border-color:var(--petrol);color:var(--on-petrol)}
.today-mini{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:var(--s2);padding:var(--s1) var(--s3);margin:0 0 var(--s4);
border:1px solid var(--line);border-left:4px solid var(--gold);border-radius:var(--r-m);background:var(--surface);font-size:var(--t-xs);color:var(--ink-2)}
.today-mini strong{color:var(--ink)}
.today-mini-acts{display:inline-flex;align-items:center;gap:var(--s1)}
.today-mini-link{display:inline-flex;align-items:center;min-height:var(--tap);padding:0 var(--s2);font-weight:650;color:var(--petrol-ink);text-decoration:none}
.today-mini-link:hover{text-decoration:underline}
.today-mini-close{display:inline-flex;align-items:center;justify-content:center;min-width:var(--tap);min-height:var(--tap);border-radius:var(--r-s);color:var(--ink-2);text-decoration:none;font:700 1.1rem/1 var(--ui)}
.today-mini-close:hover{background:var(--neutral-wash);color:var(--ink)}
.day-mobile{display:grid;gap:var(--s2);margin:0 0 var(--s4)}
.day-mobile .dm-row{display:flex;align-items:center;justify-content:space-between;gap:var(--s2)}
details.day-picker{border:1px solid var(--line);border-radius:var(--r-m);background:var(--surface)}
details.day-picker>summary{list-style:none;cursor:pointer;padding:var(--s2) var(--s3);min-height:var(--tap);display:flex;flex-direction:column;gap:2px}
details.day-picker>summary::-webkit-details-marker{display:none}
details.day-picker .dp-m-head{display:flex;align-items:center;justify-content:space-between;font:650 var(--t-xs)/1.2 var(--ui);color:var(--petrol-ink)}
details.day-picker .dp-m-title{font:650 var(--t-sm)/1.3 var(--ui);color:var(--ink);display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
details.day-picker ul{list-style:none;margin:0;padding:var(--s1) var(--s2) var(--s2);border-top:1px solid var(--line-2);display:grid;gap:4px}
details.day-picker ul a{display:block;padding:var(--s2);border-radius:var(--r-s);text-decoration:none;color:var(--ink);font-size:var(--t-sm)}
details.day-picker ul a[aria-current="page"]{background:var(--petrol-wash);color:var(--petrol-ink);font-weight:650}
@media (max-width:899px){.day-strip{display:none}}
@media (min-width:900px){.day-mobile{display:none}.day-pill .dp-title{white-space:normal;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical}}
body.focus-mode .side,body.focus-mode .topbar,body.focus-mode .learn-bar,body.focus-mode .day-strip,body.focus-mode .day-mobile,body.focus-mode .today,body.focus-mode .today-mini{display:none}
body.focus-mode .shell{display:block!important;width:100%!important}
body.focus-mode main{max-width:52rem!important;margin-inline:auto!important}
.focus-grid{grid-template-columns:1fr!important}
.palette-pick{margin-top:var(--s4);padding-top:var(--s3);border-top:1px solid var(--side-line)}
.palette-pick .pp-label{display:block;font:650 var(--t-xs)/1.2 var(--ui);color:var(--side-ink-2);margin:0 0 var(--s2)}
.palette-pick .pp-list{display:flex;flex-wrap:wrap;gap:6px}
.palette-pick a{display:inline-flex;align-items:center;min-height:var(--tap);padding:0 var(--s3);border-radius:var(--r-pill);font-size:var(--t-xs);
font-weight:600;text-decoration:none;color:var(--side-ink-2);border:1px solid var(--side-line);background:var(--side-hover)}
.palette-pick a:hover{border-color:var(--gold);color:var(--side-ink)}
.palette-pick a[aria-current="true"]{background:var(--gold);border-color:var(--gold);color:#1b2a4a;font-weight:700}
html[data-palette="parsomen"]{
--paper:#fbf8f1;--paper-top:#fffdf9;--surface:#fffefb;--side:#f2ede1;
--side-ink:#1c2240;--side-ink-2:#4c5578;--side-line:#dcd4c2;--side-hover:#e8e1d1;--side-active-bg:#e6edf9;
--ink:#1c2240;--ink-2:#2d3134;--muted:#565e7a;--line:#dcd4c2;--line-2:#ece6d9;--neutral-wash:#efeae0;
--petrol:#2b4c9b;--petrol-ink:#1e3a7a;--petrol-wash:#e6edf9;--on-petrol:#ffffff;
--gold:#d4a338;--amber:#8a6514;--amber-wash:#fdf2dc;--focus:#2b4c9b}
html[data-palette="adacayi"]{
--paper:#f7f6f2;--paper-top:#fbfaf7;--surface:#ffffff;--side:#eceee8;
--side-ink:#1d2b24;--side-ink-2:#4c5e54;--side-line:#d5dcd4;--side-hover:#dfe5dd;--side-active-bg:#e2efe8;
--ink:#1d2b24;--ink-2:#2d3134;--muted:#526158;--line:#d5dcd4;--line-2:#e6ebe5;--neutral-wash:#eaefe9;
--petrol:#2d5a45;--petrol-ink:#204434;--petrol-wash:#e2efe8;--on-petrol:#ffffff;
--gold:#d4a338;--amber:#9e4f24;--amber-wash:#f9ece3;--focus:#2d5a45}
@media (prefers-color-scheme:dark){
html:not([data-theme="acik"]){
--paper:#111827;--paper-top:#141e33;--surface:#17223b;--side:#0d1424;
--side-ink:#f4f4f0;--side-ink-2:#b6c0d0;--side-line:#26334d;--side-hover:rgb(244 244 240 / .07);--side-active-bg:rgb(212 163 56 / .18);
--ink:#f4f4f0;--ink-2:#d2d6dc;--muted:#9aa5b5;--line:#2d3134;--line-2:#222c42;--neutral-wash:#1f293d;
--petrol:#3e9a5d;--petrol-ink:#6cc78a;--petrol-wash:#153423;--on-petrol:#0d1424;
--gold:#d4a338;--amber:#e5ba56;--amber-wash:#312814;--danger:#f28b82;--danger-wash:#361b19;--focus:#d4a338}
html:not([data-theme="acik"])[data-palette="parsomen"]{
--paper:#11141f;--paper-top:#161a29;--surface:#191e2e;--side:#0d1019;
--side-ink:#e5eaf5;--side-ink-2:#a0acc7;--side-line:#29314a;--side-hover:rgb(255 255 255 / .06);--side-active-bg:#1a2945;
--ink:#e5eaf5;--ink-2:#c7d0e3;--muted:#92a0bd;--line:#29314a;--line-2:#20273c;--neutral-wash:#1f2538;
--petrol:#60a5fa;--petrol-ink:#93c5fd;--petrol-wash:#1a2945;--on-petrol:#0d1626;
--gold:#d4a338;--amber:#fbbf24;--amber-wash:#332712;--focus:#60a5fa}
html:not([data-theme="acik"])[data-palette="adacayi"]{
--paper:#121815;--paper-top:#171f1b;--surface:#1a241f;--side:#0e1310;
--side-ink:#e6efe9;--side-ink-2:#a2b5aa;--side-line:#28382f;--side-hover:rgb(255 255 255 / .06);--side-active-bg:#163326;
--ink:#e6efe9;--ink-2:#c8d6cd;--muted:#92a89b;--line:#28382f;--line-2:#1f2c25;--neutral-wash:#1d2922;
--petrol:#6ee7b7;--petrol-ink:#a7f3d0;--petrol-wash:#163326;--on-petrol:#0b1f16;
--gold:#d4a338;--amber:#f3a678;--amber-wash:#332218;--focus:#6ee7b7}}
html[data-theme="koyu"]{
--paper:#111827;--paper-top:#141e33;--surface:#17223b;--side:#0d1424;
--side-ink:#f4f4f0;--side-ink-2:#b6c0d0;--side-line:#26334d;--side-hover:rgb(244 244 240 / .07);--side-active-bg:rgb(212 163 56 / .18);
--ink:#f4f4f0;--ink-2:#d2d6dc;--muted:#9aa5b5;--line:#2d3134;--line-2:#222c42;--neutral-wash:#1f293d;
--petrol:#3e9a5d;--petrol-ink:#6cc78a;--petrol-wash:#153423;--on-petrol:#0d1424;
--gold:#d4a338;--amber:#e5ba56;--amber-wash:#312814;--danger:#f28b82;--danger-wash:#361b19;--focus:#d4a338}
html[data-theme="koyu"][data-palette="parsomen"]{
--paper:#11141f;--paper-top:#161a29;--surface:#191e2e;--side:#0d1019;
--side-ink:#e5eaf5;--side-ink-2:#a0acc7;--side-line:#29314a;--side-hover:rgb(255 255 255 / .06);--side-active-bg:#1a2945;
--ink:#e5eaf5;--ink-2:#c7d0e3;--muted:#92a0bd;--line:#29314a;--line-2:#20273c;--neutral-wash:#1f2538;
--petrol:#60a5fa;--petrol-ink:#93c5fd;--petrol-wash:#1a2945;--on-petrol:#0d1626;
--gold:#d4a338;--amber:#fbbf24;--amber-wash:#332712;--focus:#60a5fa}
html[data-theme="koyu"][data-palette="adacayi"]{
--paper:#121815;--paper-top:#171f1b;--surface:#1a241f;--side:#0e1310;
--side-ink:#e6efe9;--side-ink-2:#a2b5aa;--side-line:#28382f;--side-hover:rgb(255 255 255 / .06);--side-active-bg:#163326;
--ink:#e6efe9;--ink-2:#c8d6cd;--muted:#92a89b;--line:#28382f;--line-2:#1f2c25;--neutral-wash:#1d2922;
--petrol:#6ee7b7;--petrol-ink:#a7f3d0;--petrol-wash:#163326;--on-petrol:#0b1f16;
--gold:#d4a338;--amber:#f3a678;--amber-wash:#332218;--focus:#6ee7b7}
@media (prefers-reduced-motion:no-preference){.btn,.nav a,ol.sources h2 a,.day-pill,.cite-chip,.palette-pick a{transition:background-color .15s ease-out,color .15s ease-out,border-color .15s ease-out,transform .08s ease-out}}
"""
