"""Yerel araştırma paneli (yalnız standart kütüphane).

Görünümler: bugün (/ tek günlük görünüm; eski /bugun buraya yönlenir), kaynaklar (/kaynaklar/<koşu>, liste durumu URL'de),
makale okuyucu ve kişisel not
(/kaynaklar/<koşu>/<aday>), konu planı ve dönemler (/plan), rapor arşivi (/arsiv), rapor okuyucu (/rapor/<kayıt>),
dosya gezgini (/w/, /p/, /r/).

Yazma: yalnız plans/donemler/ altındaki dönem dosyaları (konu ekleme, başlamamış konuyu düzenleme ve sıralama,
taslak dönem oluşturma ve onaylama) ve panel_notlari/ altındaki kişisel makale notları. Silme ve araştırma başlatma
yoktur; kaydetme araştırma başlatmaz. SQLite yalnız salt okunur açılır; raw/, reports/, wiki/ ve work/ yazılmaz.
Yerel PDF yalnız kaynak kaydıyla doğrulanmış tek dosya olarak sunulur (sources.py); raw/ gezilemez.

Güvenlik:
- Yalnız yerel arayüze bağlanır (127.0.0.1, ::1 veya localhost); port özel bağlanır (Windows'ta SO_EXCLUSIVEADDRUSE).
- POST: Host başlığı yerel adres olmalı (DNS yeniden bağlama), Origin (yoksa Referer) aynı köken olmalı, form
  süreç başına gizli anahtardan türetilen CSRF belirtecini taşımalı, gövde en fazla 64 KB olmalı.
- Markdown ve tüm veriler kaçışlanır; CSP betik çalıştırmayı kapatır, formlar yalnız aynı kökene gönderilebilir.
"""
from __future__ import annotations

import argparse
import hashlib
import hmac
import html
import ipaddress
import json
import os
import re
import secrets
import socket
import sqlite3
import sys
import tomllib
from datetime import date, datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, unquote, urlencode, urlparse

from . import archive
from . import sources as srcmod
from . import study
from .markdown import render_markdown
from .notestore import NoteError, NoteStore
from .planstore import PlanStore, StoreError

try:
    from zoneinfo import ZoneInfo
    TZ = ZoneInfo("Europe/Istanbul")
except Exception:  # tzdata yoksa UTC gösterilir
    TZ = None

PANEL_VERSION = "5"
STARTED = datetime.now(timezone.utc)
CSRF_SECRET = secrets.token_bytes(32)
MAX_BODY = 64 * 1024
CSRF_ERROR = ("Form belirteci geçersiz veya süresi dolmuş (panel yeniden başlatılmış olabilir). "
              "Sayfayı yenileyip yeniden deneyin.")
# Makale okuyucu yalnız aynı kökenden PDF çerçevesi yükleyebilir; betik yine kapalı.
READER_CSP = ("default-src 'none'; style-src 'unsafe-inline'; img-src 'self' data:; frame-src 'self'; "
              "base-uri 'none'; form-action 'self'; frame-ancestors 'none'")

STAGE_TR = {"planned": "Planlandı", "searched": "Tarandı", "screened": "Elendi", "approved": "Onaylandı",
            "fetched": "Kaynaklar alındı", "extracted": "Metin çıkarıldı", "synthesized": "Sentezlendi",
            "audited": "Denetlendi", "published": "Yayımlandı", "wiki_ingested": "Wiki'ye işlendi"}
STAGE_ORDER = list(STAGE_TR)
STAGE_ACTION = {"planned": "Koşuyu planla", "searched": "Kaynakları tara", "screened": "Aday kaynakları ele",
                "approved": "Kaynak listesini incele ve onayla", "fetched": "Onaylı kaynakları al",
                "extracted": "Kaynak metinlerini çıkar", "synthesized": "Literatür sentezini hazırla",
                "audited": "Bağımsız denetimi tamamla", "published": "Raporu yayımla", "wiki_ingested": "Raporu wiki’ye işle"}
EVENT_TR = {"completed": "tamamlandı", "reopened": "geri açıldı", "failed": "başarısız",
            "revision_requested": "düzeltme istendi", "waiting_human": "onay bekliyor", "started": "başladı"}
STATUS_TR = {"waiting_human": "İnsan onayı bekliyor", "done": "Tamamlandı", "failed": "Başarısız",
             "pending": "Beklemede", "running": "Tamamlanmadı (kayıtlı durum: running)"}
TOPIC_STATE_TR = {"bekliyor": "Başlamadı", "basladi": "Başladı", "tamamlandi": "Tamamlandı"}
PERIOD_STATE_TR = {"taslak": "Taslak", "onaylandi": "Onaylandı", "tamamlandi": "Tamamlandı"}
TEXT_SUFFIXES = {".md", ".json", ".txt", ".toml"}
FLASH = {"eklendi": "Konu eklendi. Kaydetme araştırma başlatmaz.",
         "guncellendi": "Konu güncellendi; eski değerler konu geçmişine yazıldı.",
         "tasindi": "Sıra güncellendi; konu kimlikleri değişmedi.",
         "donem": "Taslak dönem oluşturuldu. Konuları elle ekleyin.",
         "onay": "Dönem onaylandı. Günlük motor ve zamanlama bağlı olmadığı için araştırma başlamadı."}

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
--r-s:4px;--r-m:8px;--r-pill:999px;--shadow-1:0 1px 2px rgb(20 35 58 / .05),0 2px 8px rgb(20 35 58 / .04);
--measure:68ch;--sidew:15.5rem;--tap:44px}
@media (prefers-color-scheme:dark){:root{
--paper:#0f1722;--paper-top:#121c29;--surface:#152132;--side:#111b28;
--ink:#e6ebf2;--ink-2:#aab7c8;--line:#2a3a52;--line-2:#1f2c3f;--neutral-wash:#1c2a3c;
--petrol:#6cc0bf;--petrol-ink:#90d4d2;--petrol-wash:#173438;--on-petrol:#0d1a24;
--amber:#f0c06a;--amber-wash:#2f2819;--danger:#ff9e94;--danger-wash:#3a1d1b;--focus:#90d4d2;--shadow-1:none}}
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%}
[id]{scroll-margin-top:5rem}@media (min-width:900px){[id]{scroll-margin-top:var(--s5)}}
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
.btn.primary{background:var(--petrol);border-color:var(--petrol);color:var(--on-petrol)}.btn.primary:hover{background:var(--petrol-ink);color:var(--on-petrol)}
.btn.icon{min-width:var(--tap);padding:0;font-size:1.05rem}
.btn[disabled]{opacity:.4;cursor:not-allowed}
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
.table-wrap{overflow-x:auto;margin:var(--s4) 0;border:1px solid var(--line-2);border-radius:var(--r-s);max-width:100%!important}
table{border-collapse:collapse;width:100%;min-width:36rem;font:var(--t-sm)/1.45 var(--ui)}
th,td{border-bottom:1px solid var(--line-2);padding:.5rem .65rem;text-align:left;vertical-align:top}th{color:var(--ink-2);font-weight:600;background:var(--paper)}
pre{white-space:pre-wrap;background:var(--surface);border:1px solid var(--line);padding:var(--s4);border-radius:var(--r-m);overflow-x:auto;font-size:var(--t-sm)}
ul.files{list-style:none;margin:0;padding:0;background:var(--surface);border:1px solid var(--line);border-radius:var(--r-m)}
ul.files li+li{border-top:1px solid var(--line-2)}ul.files a{display:flex;align-items:center;min-height:var(--tap);padding:0 var(--s4);overflow-wrap:anywhere}
footer{color:var(--ink-2);font-size:var(--t-xs);margin-top:var(--s7);padding-top:var(--s3);border-top:1px solid var(--line-2)}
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
h2.topic{font:650 clamp(1.25rem,1.9vw,1.5rem)/1.3 var(--display);margin:0 0 var(--s2);max-width:var(--measure);overflow-wrap:anywhere}
.today .topic-q{margin:0 0 var(--s4);color:var(--ink-2)}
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
.day-strip{display:flex;gap:var(--s2);overflow-x:auto;max-width:100%;padding:2px 2px var(--s2);margin:0 0 var(--s4);scrollbar-width:thin}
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
.studio-title{font:700 clamp(1.35rem,2.1vw,1.7rem)/1.25 var(--display);margin:0 0 var(--s3);max-width:var(--measure);overflow-wrap:anywhere;color:var(--ink)}
.metric-strip{display:grid;grid-template-columns:repeat(auto-fit,minmax(7.5rem,1fr));gap:var(--s2);margin:0 0 var(--s4);padding:var(--s3) var(--s4);
background:var(--surface);border:1px solid var(--line);border-top:3px solid var(--gold);border-radius:var(--r-m)}
.metric-strip div{min-width:0}
.metric-strip dt{font:600 var(--t-xs)/1.2 var(--ui);color:var(--muted,var(--ink-2));margin:0 0 2px}
.metric-strip dd{margin:0;font:700 var(--t-sm)/1.25 var(--ui);color:var(--ink);font-variant-numeric:tabular-nums}
.studio-apa{line-height:1.72;color:var(--ink-2)}
.studio-apa h2{color:var(--ink);padding-bottom:var(--s1);border-bottom:2px solid var(--line-2);margin-top:var(--s5)}
.studio-apa h2::after{content:"";display:block;width:2.5rem;height:2px;background:var(--gold);margin-top:var(--s1);margin-bottom:calc(-1 * var(--s1) - 2px)}
.studio-banner{display:flex;flex-wrap:wrap;align-items:center;gap:var(--s2) var(--s3);margin:0 0 var(--s3);font-size:var(--t-sm);color:var(--ink-2)}
.jumpbar{display:flex;flex-wrap:wrap;gap:var(--s1);margin:0 0 var(--s4);padding:var(--s2) 0;border-top:1px solid var(--line-2);border-bottom:1px solid var(--line-2)}
.jumpbar a{display:inline-flex;align-items:center;min-height:2.1rem;padding:0 var(--s3);border-radius:var(--r-pill);font-size:var(--t-xs);font-weight:600;
text-decoration:none;color:var(--ink-2);background:var(--neutral-wash)}
.jumpbar a:hover{background:var(--petrol-wash);color:var(--petrol-ink)}
@media (min-width:1100px){.jumpbar a.only-narrow{display:none}}
.cite-chip{display:inline-block;padding:0 .32em;border-radius:var(--r-s);background:var(--petrol-wash);color:var(--petrol-ink);
font-size:.86em;font-weight:600;text-decoration:none;white-space:nowrap}
.cite-chip:hover{background:var(--petrol);color:var(--on-petrol)}
.plain-box{margin:var(--s6) 0 0;padding:var(--s4) var(--s5);border:1px solid var(--line);border-left:4px solid var(--petrol);
border-radius:var(--r-l);background:var(--surface)}
@media (max-width:520px){.plain-box{padding:var(--s4)}}
.plain-head{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:var(--s2);margin:0 0 var(--s3)}
.plain-head h2{margin:0;font:650 var(--t-lg)/1.3 var(--display)}
.cards-sec{margin:var(--s6) 0 0}
.cards-head{display:flex;flex-wrap:wrap;align-items:baseline;justify-content:space-between;gap:var(--s2);margin:0 0 var(--s3)}
.cards-head h2{margin:0;font:650 var(--t-lg)/1.3 var(--display)}
.cards-grid{display:grid;gap:var(--s3);grid-template-columns:1fr}
@media (min-width:720px){.cards-grid{grid-template-columns:repeat(2,minmax(0,1fr))}}
details.flashcard{border:1px solid var(--line);border-radius:var(--r-l);background:var(--surface);overflow:hidden;box-shadow:var(--shadow-1)}
details.flashcard[open]{border-color:var(--petrol);box-shadow:0 0 0 1px var(--petrol)}
details.flashcard>summary{list-style:none;cursor:pointer;padding:var(--s4);display:flex;flex-direction:column;gap:var(--s2);min-height:var(--tap);position:relative;padding-right:2.6rem}
details.flashcard>summary::after{content:"+";position:absolute;right:var(--s4);top:var(--s4);width:1.6rem;height:1.6rem;display:grid;place-items:center;
border-radius:50%;background:var(--neutral-wash);color:var(--ink);font:700 1rem/1 var(--ui)}
details.flashcard[open]>summary::after{content:"−";background:var(--petrol);color:var(--on-petrol)}
details.flashcard>summary::-webkit-details-marker{display:none}
.fc-kind{font:600 var(--t-xs)/1.2 var(--ui);color:var(--petrol-ink)}
.fc-q{font:650 var(--t-md)/1.35 var(--display);color:var(--ink);overflow-wrap:anywhere}
.fc-cue{font:600 var(--t-xs)/1.2 var(--ui);color:var(--ink-2)}
details.flashcard[open] .fc-cue{display:none}
.fc-body{padding:0 var(--s4) var(--s4);border-top:1px solid var(--line-2);background:var(--paper-top)}
.fc-body p{margin:var(--s3) 0 var(--s2);font-size:var(--t-sm);line-height:1.6;color:var(--ink)}
.fc-foot{display:flex;flex-wrap:wrap;gap:var(--s2) var(--s4);align-items:center}
.bib-panel{background:var(--surface);border:1px solid var(--line);border-radius:var(--r-l);padding:var(--s4)}
@media (min-width:1100px){.bib-panel{position:sticky;top:var(--s4);max-height:calc(100vh - 2.5rem);overflow-y:auto}}
.bib-head h2{margin:0 0 var(--s1);font:650 var(--t-md)/1.3 var(--display)}
.bib-head p{margin:0 0 var(--s3)}
ol.bib-list{list-style:none;margin:0;padding:0;display:grid;gap:var(--s3)}
.bib-item{padding:var(--s3);border:1px solid var(--line-2);border-radius:var(--r-m);background:var(--paper-top);scroll-margin-top:var(--s4)}
.bib-item:target{border-color:var(--gold);box-shadow:0 0 0 2px var(--amber-wash);background:var(--surface)}
.bib-top{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:var(--s1) var(--s2);margin:0 0 var(--s2)}
.bib-code{font:700 var(--t-xs)/1.2 var(--ui);color:var(--petrol-ink);background:var(--petrol-wash);padding:.2rem .5rem;border-radius:var(--r-s)}
.bib-badges{display:flex;flex-wrap:wrap;gap:4px}
.bib-badges .badge{padding:.18rem .5rem;font-size:.72rem}
.bib-apa{margin:0 0 var(--s2);font-size:var(--t-xs);line-height:1.5;color:var(--ink);overflow-wrap:anywhere}
.bib-links{display:flex;flex-wrap:wrap;align-items:center;gap:var(--s2)}
.btn-sm{min-height:2.2rem;padding:0 var(--s3);font-size:var(--t-xs)}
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
details.quiz-card>summary{list-style:none;cursor:pointer;padding:var(--s4);display:flex;flex-direction:column;gap:var(--s1);min-height:var(--tap)}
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
.palette-pick{margin-top:var(--s4);padding-top:var(--s3);border-top:1px solid var(--side-line)}
.palette-pick .pp-label{display:block;font:650 var(--t-xs)/1.2 var(--ui);color:var(--side-ink-2);margin:0 0 var(--s2)}
.palette-pick .pp-list{display:flex;flex-wrap:wrap;gap:6px}
.palette-pick a{display:inline-flex;align-items:center;min-height:2.1rem;padding:0 var(--s3);border-radius:var(--r-pill);font-size:var(--t-xs);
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
:root{
--paper:#111827;--paper-top:#141e33;--surface:#17223b;--side:#0d1424;
--side-ink:#f4f4f0;--side-ink-2:#b6c0d0;--side-line:#26334d;--side-hover:rgb(244 244 240 / .07);--side-active-bg:rgb(212 163 56 / .18);
--ink:#f4f4f0;--ink-2:#d2d6dc;--muted:#9aa5b5;--line:#2d3134;--line-2:#222c42;--neutral-wash:#1f293d;
--petrol:#3e9a5d;--petrol-ink:#6cc78a;--petrol-wash:#153423;--on-petrol:#0d1424;
--gold:#d4a338;--amber:#e5ba56;--amber-wash:#312814;--danger:#f28b82;--danger-wash:#361b19;--focus:#d4a338}
html[data-palette="parsomen"]{
--paper:#11141f;--paper-top:#161a29;--surface:#191e2e;--side:#0d1019;
--side-ink:#e5eaf5;--side-ink-2:#a0acc7;--side-line:#29314a;--side-hover:rgb(255 255 255 / .06);--side-active-bg:#1a2945;
--ink:#e5eaf5;--ink-2:#c7d0e3;--muted:#92a0bd;--line:#29314a;--line-2:#20273c;--neutral-wash:#1f2538;
--petrol:#60a5fa;--petrol-ink:#93c5fd;--petrol-wash:#1a2945;--on-petrol:#0d1626;
--gold:#d4a338;--amber:#fbbf24;--amber-wash:#332712;--focus:#60a5fa}
html[data-palette="adacayi"]{
--paper:#121815;--paper-top:#171f1b;--surface:#1a241f;--side:#0e1310;
--side-ink:#e6efe9;--side-ink-2:#a2b5aa;--side-line:#28382f;--side-hover:rgb(255 255 255 / .06);--side-active-bg:#163326;
--ink:#e6efe9;--ink-2:#c8d6cd;--muted:#92a89b;--line:#28382f;--line-2:#1f2c25;--neutral-wash:#1d2922;
--petrol:#6ee7b7;--petrol-ink:#a7f3d0;--petrol-wash:#163326;--on-petrol:#0b1f16;
--gold:#d4a338;--amber:#f3a678;--amber-wash:#332218;--focus:#6ee7b7}}
@media (prefers-reduced-motion:no-preference){.btn,.nav a,ol.sources h2 a,.day-pill,.cite-chip,.palette-pick a{transition:background-color .15s ease-out,color .15s ease-out,border-color .15s ease-out}}
"""


def _root() -> Path:
    env = os.environ.get("YBS_HOME")
    return Path(env).resolve() if env else Path(__file__).resolve().parents[2]


def _settings(root: Path) -> dict:
    for name in ("settings.toml", "settings.example.toml"):
        f = root / "config" / name
        if f.exists():
            with f.open("rb") as fh:
                return tomllib.load(fh)
    return {}


def esc(x) -> str:
    return html.escape("" if x is None else str(x), quote=True)


def local_time(iso: str | datetime | None) -> str:
    if not iso:
        return "—"
    try:
        dt = iso if isinstance(iso, datetime) else datetime.fromisoformat(iso)
        if TZ and dt.tzinfo:
            dt = dt.astimezone(TZ)
        return dt.strftime("%d.%m.%Y %H:%M")
    except ValueError:
        return esc(iso)


def csrf_token() -> str:
    return hmac.new(CSRF_SECRET, b"ybs-panel-form", hashlib.sha256).hexdigest()


def csrf_field() -> str:
    return f"<input type='hidden' name='csrf' value='{csrf_token()}'>"


class Store:
    def __init__(self, reports: Path, work: Path, plans: Path, db: Path, raw: Path | None = None,
                 notes: Path | None = None, palette: str = "odak", req_path: str = "/"):
        self.reports, self.work, self.plans, self.db = reports, work, plans, db
        self.raw = raw or work.parent / "raw"
        self.notes = NoteStore(notes or work.parent / "panel_notlari")
        self.planstore = PlanStore(plans)
        self.palette = palette if palette in PALETTE_IDS else "odak"
        self.req_path = req_path if (req_path or "").startswith("/") and not (req_path or "").startswith("//") else "/"

    def run(self, run_id: int):
        rows = self.query("SELECT r.*, t.title, t.slug FROM runs r JOIN topics t ON t.id=r.topic_id WHERE r.id=?", (run_id,))
        return rows[0] if rows else None

    def run_dir(self, run) -> Path | None:
        """Koşu klasörü; yalnız work/ içindeyse döner."""
        work = self.work.resolve()
        d = Path(run["work_dir"] or "")
        d = (d if d.is_absolute() else work / d).resolve()
        if not d.is_relative_to(work):
            d = (work / d.name).resolve()
        return d if d.is_relative_to(work) and d != work and d.is_dir() else None

    def selection(self, day: date) -> dict | None:
        f = self.plans / "konu_secimleri" / f"{day.isoformat()}.json"
        try:
            data = json.loads(f.read_text(encoding="utf-8")) if f.is_file() else None
        except (OSError, ValueError):
            return {"hata": f"plans/konu_secimleri/{f.name} okunamadı."}
        return data if isinstance(data, dict) else None

    def query(self, sql: str, args=()) -> list[sqlite3.Row] | None:
        if not self.db.exists():
            return None
        try:
            con = sqlite3.connect(f"file:{self.db.as_posix()}?mode=ro", uri=True)
            con.row_factory = sqlite3.Row
            try:
                return con.execute(sql, args).fetchall()
            finally:
                con.close()
        except sqlite3.Error:
            return None

    def runs(self):
        return self.query("SELECT r.*, t.title, t.slug FROM runs r JOIN topics t ON t.id=r.topic_id ORDER BY r.run_date DESC, r.id DESC")

    def events(self, n: int = 5):
        return self.query("SELECT s.run_id, s.stage, s.event, s.note, s.at FROM stage_log s ORDER BY s.id DESC LIMIT ?", (n,))

    def profile_areas(self) -> list[str]:
        f = self.plans.parent / "config" / "research_profile.toml"
        try:
            return tomllib.loads(f.read_text(encoding="utf-8")).get("ilgi_alanlari", {}).get("alanlar", []) if f.exists() else []
        except tomllib.TOMLDecodeError:
            return []

    def archive(self) -> list[dict]:
        return archive.entries(self.work, self.reports)

    def max_revision_rounds(self) -> int:
        cfg = _settings(self.plans.parent)
        val = cfg.get("budget", {}).get("max_revision_rounds", 2)
        return val if isinstance(val, int) and val > 0 else 2

    def audit_status(self, run) -> dict:
        rows = self.query("SELECT event, note FROM stage_log WHERE run_id=? AND stage='audited' ORDER BY id ASC", (run["id"],))
        revs = [r for r in (rows or ()) if r["event"] == "revision_requested"]
        waiting = run["stage"] == "synthesized" and run["status"] not in ("done", "failed", "waiting_human")
        return {"waiting": waiting, "revisions": len(revs), "max_rounds": self.max_revision_rounds(),
                "last_note": revs[-1]["note"] if revs else None}


NAV = (("/", "Bugün", "home"), ("/defter", "Çalışma defterim", "defter"), ("/kaynaklar", "Kaynaklar", "kaynaklar"),
       ("/plan", "Konu planı", "plan"), ("/arsiv", "Rapor arşivi", "arsiv"), ("/w/", "Çalışma dosyaları", "files"))
PALETTES = (("odak", "Gece & Zümrüt"), ("parsomen", "Parşömen"), ("adacayi", "Adaçayı"))
PALETTE_IDS = {k for k, _ in PALETTES}


def badge(text: str, kind: str = "") -> str:
    return f"<span class='badge {kind}'>{esc(text)}</span>"


def _palette_picker(st: Store | None) -> str:
    cur = st.palette if st else "odak"
    back = quote(st.req_path if st else "/", safe="/?=&")
    links = "".join(
        f"<a href='/tema?palet={k}&geri={back}'" + (" aria-current='true'" if k == cur else "") + f">{esc(lbl)}</a>"
        for k, lbl in PALETTES
    )
    return f"<div class='palette-pick'><span class='pp-label'>Renk paleti</span><div class='pp-list'>{links}</div></div>"


def layout(title: str, body: str, active: str = "", desc: str = "", status: list[str] | None = None,
           st: Store | None = None, flash: str | None = None) -> bytes:
    nav = "".join(f"<a href='{h}'" + (" aria-current='page'" if k == active else "") + f">{esc(t)}</a>" for h, t, k in NAV)
    areas = st.profile_areas() if st else []
    prof = ("<details class='profile'><summary><strong>Araştırma profili</strong></summary><ul>"
            + "".join(f"<li>{esc(a)}</li>" for a in areas) + "</ul></details>") if areas else ""
    pal = _palette_picker(st)
    pal_attr = f" data-palette='{esc(st.palette)}'" if st and st.palette != "odak" else ""
    brand = "<a class='brand' href='/'>YBS Araştırma Paneli<small>Yerel çalışma alanı</small></a>"
    head = (f"<header class='page-head'><h1>{esc(title)}</h1>" + (f"<p>{desc}</p>" if desc else "")
            + (f"<ul class='status' aria-label='Durum'>{''.join(f'<li>{s}</li>' for s in status)}</ul>" if status else "")
            + "</header>")
    fl = f"<div class='note ok' role='status'><p>{esc(FLASH[flash])}</p></div>" if flash in FLASH else ""
    return (f"<!doctype html><html lang='tr'{pal_attr}><head><meta charset='utf-8'>"
            "<meta name='viewport' content='width=device-width,initial-scale=1'><meta name='color-scheme' content='light dark'>"
            f"<title>{esc(title)} | YBS Araştırma Paneli</title><style>{CSS}</style></head><body>"
            "<a class='skip' href='#icerik'>İçeriğe geç</a><div class='shell'>"
            f"<div class='topbar'>{brand}<details class='menu'><summary>Menü</summary><div class='panel'>"
            f"<nav class='nav' aria-label='Ana gezinme (mobil)'>{nav}</nav>{prof}{pal}</div></details></div>"
            f"<aside class='side'>{brand}<nav class='nav' aria-label='Ana gezinme'>{nav}</nav>{prof}{pal}</aside>"
            f"<main id='icerik' tabindex='-1'>{head}{fl}{body}"
            f"<footer>Yerel panel. Yalnız konu planını ve kişisel makale notlarını kaydeder; araştırma başlatmaz, veri silmez. Panel sürümü {PANEL_VERSION}, "
            f"sunucu başlangıcı {local_time(STARTED)}.</footer></main></div></body></html>").encode("utf-8")


def _next_stage(stage: str | None) -> str | None:
    if not stage:
        return STAGE_ORDER[0]
    i = STAGE_ORDER.index(stage) if stage in STAGE_ORDER else -1
    return STAGE_ORDER[i + 1] if 0 <= i < len(STAGE_ORDER) - 1 else None


def run_facts(r, audit: dict | None = None) -> str:
    """Kayıtlı durum ile aktiflik ayrı: motor süreç veya yaşam sinyali kaydı tutmaz."""
    nxt = _next_stage(r["stage"])
    act = ("Doğrulanamıyor. Motor aktif işlem kaydı tutmaz; aşamalar komutla ilerler. <code>running</code> yalnız "
           "'tamamlanmadı' demektir.") if r["status"] == "running" else "—"
    rev_html = (f"<dt>Düzeltme turu</dt><dd>{audit['revisions']}/{audit['max_rounds']} (en fazla {audit['max_rounds']})</dd>"
                if audit and audit.get("revisions", 0) > 0 else "")
    return (f"<dl class='facts'><dt>Son kayıtlı aşama</dt><dd>{esc(STAGE_TR.get(r['stage'], r['stage'] or '—'))}</dd>"
            f"<dt>Kayıtlı durum</dt><dd>{esc(STATUS_TR.get(r['status'], r['status']))}</dd><dt>Aktif işlem</dt><dd>{act}</dd>"
            f"{rev_html}"
            f"<dt>Sıradaki aşama</dt><dd>{esc(STAGE_TR.get(nxt, '—') if nxt else 'yok')}</dd>"
            f"<dt>Son güncelleme</dt><dd>{local_time(r['updated_at'])}</dd></dl>")


def _day_index(period: dict) -> int | None:
    """Onaylı ve başlangıç tarihi olan dönemde bugünün sıra indeksi."""
    if period.get("durum") != "onaylandi" or not period.get("baslangic_tarihi"):
        return None
    try:
        d0 = date.fromisoformat(period["baslangic_tarihi"])
    except ValueError:
        return None
    today = datetime.now(TZ).date() if TZ else date.today()
    i = (today - d0).days
    return i if 0 <= i < len(period["konular"]) else None


def next_period_html(st: Store, compact: bool = False) -> str:
    ns = st.planstore.next_period_status()
    if ns["durum"] == "donem_yok":
        return "<div class='note warn'><p><strong>Etkin dönem yok.</strong> Onaylı yeni dönem olmadan günlük akış durur.</p></div>"
    nxt = ns["sonraki"]
    state = (f"{esc(nxt['ad'])}: {PERIOD_STATE_TR[nxt['durum']].lower()}, {len(nxt['konular'])} konu." if nxt
             else "Sonraki dönem henüz yok.")
    need = (f"<div class='note warn'><p><strong>Yeni dönem gerekiyor.</strong> Mevcut dönemde {ns['kalan']} konu kaldı ve "
            "onaylı bir sonraki dönem yok.</p></div>") if ns["gerekli"] else \
        (f"<p class='small muted'>Mevcut dönemde {ns['kalan']} konu kaldı. Yeni dönem gereksinimi 3 konu kalınca gösterilir.</p>")
    rules = ("<ul class='small'><li>Otomatik konu üretimi bağlı değil; konular elle eklenir.</li>"
             "<li>Yeni dönem önce taslak olarak oluşturulur; onaylanmadan araştırma kuyruğuna alınmaz.</li>"
             "<li>Onaylı sonraki dönem yoksa mevcut dönem bitince günlük akış durur. Günlük motor ve zamanlama henüz bağlı değil.</li></ul>")
    return f"<p>{state}</p>{need}" + ("" if compact else rules)


def _lst(xs) -> str:
    return ("<ul>" + "".join(f"<li>{esc(x)}</li>" for x in xs) + "</ul>") if xs else "<p class='empty'>Belirtilmedi.</p>"


# ------------------------------------------------------------------ bugün (tek günlük görünüm)
AYLAR = ("Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık")
GUNLER = ("Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar")


def today_ist() -> date:
    """İstanbul saatine göre bugün (tzdata yoksa yerel saat)."""
    return datetime.now(TZ).date() if TZ else date.today()


def tr_date(d: date | str, weekday: bool = False) -> str:
    try:
        d = d if isinstance(d, date) else date.fromisoformat(str(d)[:10])
    except ValueError:
        return esc(d)
    return f"{d.day} {AYLAR[d.month - 1]} {d.year}" + (f", {GUNLER[d.weekday()]}" if weekday else "")


def operator_decision(run) -> str | None:
    """Kayıtlı duruma göre operatörden beklenen karar (yalnız durum alanından; canlı çalışma çıkarılmaz)."""
    nxt = _next_stage(run["stage"])
    if run["status"] == "waiting_human":
        if nxt == "approved":
            return "Kaynak listesini inceleyip onaylamanız bekleniyor."
        return f"Kayıtlı insan onayı bekleniyor: {STAGE_ACTION.get(nxt, 'sıradaki aşama')}."
    if run["status"] == "failed":
        return "Koşu başarısız kaydedildi; hatayı inceleyip nasıl sürdürüleceğine karar vermeniz gerekiyor."
    return None


def _today_run(runs, sel: dict | None, today: date):
    rid = ((sel or {}).get("kosu") or {}).get("run_id")
    return next((r for r in runs or () if (rid and r["id"] == rid) or r["run_date"] == today.isoformat()), None)


def _run_question(st: Store, run) -> str | None:
    d = st.run_dir(run)
    try:
        return tomllib.loads((d / "kosu.toml").read_text(encoding="utf-8")).get("arastirma_sorusu") if d else None
    except (OSError, tomllib.TOMLDecodeError):
        return None


def _screening_link(st: Store, run) -> str | None:
    d = st.run_dir(run)
    for name in ("eleme_ozet.md", "eleme.md"):
        if d and (d / name).is_file():
            return "/w/" + quote((d / name).relative_to(st.work.resolve()).as_posix())
    return None


def _report_link(run, arch: list[dict]) -> str | None:
    key = f"{run['run_date']}_{run['slug']}"
    g = next((e for e in arch if e["anahtar"] == key and (e.get("guncel") or {}).get("yayin")), None)
    return f"/rapor/{quote(key)}" if g else None


def _has_sources(st: Store, run) -> bool:
    d = st.run_dir(run)
    return bool(d and any((d / n).is_file() for n in ("adaylar.json", "kaynaklar.json")))


def run_actions(st: Store, run, arch: list[dict]) -> list[tuple[str, str]]:
    """Bağlama göre eylemler, ilki birincil: yayımlandıysa rapor, onay bekleniyorsa eleme özeti, kaynak varsa kaynaklar."""
    acts = []
    rep = _report_link(run, arch)
    if rep:
        acts.append(("Raporu oku", rep))
    if run["status"] == "waiting_human" and _next_stage(run["stage"]) == "approved":
        link = _screening_link(st, run)
        if link:
            acts.append(("Eleme özetini incele", link))
    if _has_sources(st, run):
        acts.append(("Kaynakları aç", f"/kaynaklar/{run['id']}"))
    return acts


def stage_track(run, audit: dict | None = None) -> str:
    """Kayıtlı son aşamaya göre on adımlık sıra (bu bir dizidir; canlı çalışma göstermez)."""
    done = STAGE_ORDER.index(run["stage"]) + 1 if run["stage"] in STAGE_ORDER else 0
    items = "".join(
        f"<li class='{'done' if i < done else 'next' if i == done else ''}'>"
        f"<span class='sr-only'>{esc(STAGE_TR[s])}: {'tamamlandı' if i < done else 'sıradaki' if i == done else 'bekliyor'}</span></li>"
        for i, s in enumerate(STAGE_ORDER))
    last = STAGE_TR.get(run["stage"], "Henüz kayıtlı aşama yok")
    nxt = _next_stage(run["stage"])
    waiting_audit = bool(audit and audit.get("waiting"))
    revs = int((audit or {}).get("revisions") or 0)
    mx = int((audit or {}).get("max_rounds") or 2)
    tags = ""
    if waiting_audit:
        tags += badge("Denetim bekliyor")
        if revs > 0:
            tags += badge(f"Düzeltme turu {revs}/{mx} (en fazla {mx})", "warn" if revs >= mx else "")
    if run["status"] == "done" or nxt is None:
        nxt_txt = "Koşu tamamlandı."
    elif waiting_audit and revs > 0:
        nxt_txt = f"Denetim/düzeltme aşamasında ({revs}/{mx} düzeltme turu kaydedildi; en fazla {mx}). Sıradaki: {STAGE_ACTION.get(nxt, STAGE_TR.get(nxt, nxt))}."
    elif waiting_audit:
        nxt_txt = f"Denetim bekliyor. Sıradaki: {STAGE_ACTION.get(nxt, STAGE_TR.get(nxt, nxt))}."
    else:
        nxt_txt = f"Sıradaki: {STAGE_ACTION.get(nxt, STAGE_TR.get(nxt, nxt))}."
    return (f"<div class='progress'><ol class='track' aria-label='Koşu aşamaları: {done}/{len(STAGE_ORDER)} tamamlandı'>{items}</ol>"
            f"<p class='stage'><strong>{esc(last)}</strong> <span class='muted'>({done}/{len(STAGE_ORDER)} aşama)</span>{tags}</p>"
            f"<p class='small muted'>{esc(nxt_txt)}</p></div>")


def _actions_html(acts: list[tuple[str, str]], primary: bool = True) -> str:
    if not acts:
        return ""
    first, rest = acts[0], acts[1:]
    return ("<div class='actions'>" + f"<a class='btn{' primary' if primary else ''}' href='{esc(first[1])}'>{esc(first[0])}</a>"
            + "".join(f"<a class='link-more' href='{esc(h)}'>{esc(t)}</a>" for t, h in rest) + "</div>")


def _run_state_short(run) -> tuple[str, str]:
    if run["status"] == "waiting_human" and _next_stage(run["stage"]) == "approved":
        return "Kaynak onayı bekliyor", "warn"
    if run["status"] == "failed":
        return "Başarısız", "err"
    if run["status"] == "done":
        return "Tamamlandı", "ok"
    if run["stage"] == "synthesized" and run["status"] == "running":
        return "Denetim bekliyor", ""
    return STAGE_TR.get(run["stage"], "Planlandı"), ""


def _published_for_run(run, arch: list[dict]) -> tuple[dict, dict] | None:
    key = f"{run['run_date']}_{run['slug']}"
    g = next((e for e in arch if e["anahtar"] == key and (e.get("guncel") or {}).get("yayin")), None)
    return (g, g["guncel"]) if g else None


def _run_for_key(runs, key: str):
    return next((r for r in runs or () if f"{r['run_date']}_{r['slug']}" == key), None)


def _day_strip_html(st: Store, runs, arch: list[dict], active_run_id: int | None, link_mode: str = "home") -> str:
    """Günler arası hızlı okuma, öğrenme ilerlemesi ve durum şeridi."""
    if not runs:
        return ""
    ordered = sorted(runs, key=lambda r: (r["run_date"], r["id"]))
    day_pairs = list(enumerate(ordered, 1))
    day_pairs.reverse()  # En yeni gün (süren + son hazır) ilk bakışta solda görünür
    pills = []
    ready_n = done_n = ozet_n = note_n = 0
    for idx, r in day_pairs:
        pub = _published_for_run(r, arch)
        prog = st.notes.run_progress(r["id"])
        note_n += prog["not_sayisi"]
        if prog["ozet"]:
            ozet_n += 1
        if pub:
            ready_n += 1
            if prog["durum"] == "okudum":
                done_n += 1
            g, _ = pub
            href = f"/?gun={r['id']}" if link_mode == "home" else f"/rapor/{quote(g['anahtar'])}"
            bits = []
            if prog["durum"] == "okudum":
                bits.append("✓ Okundu")
            elif prog["durum"] == "tekrar":
                bits.append("↻ Tekrar")
            else:
                bits.append("Hazır")
            if prog["ozet"]:
                bits.append("Özet")
            if prog["not_sayisi"]:
                bits.append(f"{prog['not_sayisi']} not")
            state_txt = " · ".join(bits)
            cls = "day-pill"
        else:
            href = "/" if link_mode == "home" else f"/kaynaklar/{r['id']}"
            lbl, _ = _run_state_short(r)
            audit = st.audit_status(r)
            if audit["waiting"] and audit["revisions"] > 0:
                state_txt = f"Denetim {audit['revisions']}/{audit['max_rounds']}"
            else:
                state_txt = lbl
            cls = "day-pill pending"
        cur = " aria-current='page'" if active_run_id and r["id"] == active_run_id else ""
        pills.append(
            f"<a class='{cls}' href='{esc(href)}'{cur}>"
            f"<span class='dp-top'><span>{idx}. Gün</span><span>{esc(tr_date(r['run_date']))}</span></span>"
            f"<span class='dp-title'>{esc(r['title'])}</span>"
            f"<span class='dp-state'>{esc(state_txt)}</span></a>"
        )
    bar = ""
    if ready_n:
        bar = (f"<div class='learn-bar'><span>Öğrenme ilerlemesi: <strong>{done_n}/{ready_n} gün okundu</strong>"
               f" · <strong>{ozet_n}</strong> Feynman özeti · <strong>{note_n}</strong> makale notu</span>"
               "<a href='/defter'>Çalışma defterim</a></div>")
    return f"{bar}<nav class='day-strip' aria-label='Günler arası geçiş'>{''.join(pills)}</nav>"


def _studio_html(st: Store, run, g: dict, v: dict, day_num: int | None = None,
                 primary_download: bool = False, ozet_saved: bool = False,
                 ozet_error: str = "", ozet_text: str | None = None,
                 ozet_rev: int | None = None, return_to: str = "/") -> str:
    f = archive.resolve(st.work, st.reports, v)
    md_text = f.read_text(encoding="utf-8", errors="replace")
    d = st.run_dir(run) if run else None
    recs = srcmod.load(d, st.raw)["kayitlar"] if d else []
    run_id = run["id"] if run else g.get("kosu_id")
    meta_bits = []
    if day_num is not None:
        meta_bits.append(badge(f"{day_num}. Gün", "ok"))
    meta_bits.append(badge(tr_date(g["tarih"])))
    meta_bits.append(badge("Sürüm " + v["surum"]))
    meta_html = f"<div class='studio-banner'>{''.join(meta_bits)}</div>"
    others = [x for x in g["surumler"] if x.get("surum") != v.get("surum") and x.get("var")]
    other_html = "".join(f"<a class='link-more' href='/rapor/{quote(g['anahtar'])}?surum={quote(x['surum'])}'>"
                         f"{esc(x['surum'])} sürümünü aç</a>" for x in others)
    dl_cls = "btn primary" if primary_download else "btn"
    full_link = ("" if primary_download
                 else f"<a class='link-more' href='/rapor/{quote(g['anahtar'])}'>Tam rapor sayfasında aç</a>")
    acts_html = (f"<div class='actions' style='margin:0 0 var(--s3)'>"
                 f"<a class='{dl_cls}' href='/indir/{v['kaynak']}/{quote(v['yol'])}'>Markdown dosyasını indir</a>"
                 f"{full_link}{other_html}</div>")
    feynman = None
    progress = None
    if isinstance(run_id, int) and run_id >= 1:
        try:
            note = st.notes.get(run_id, "OZET")
        except NoteError as exc:
            note, ozet_error = None, ozet_error or str(exc)
        feynman = {
            "text": (note or {}).get("metin", "") if ozet_text is None else ozet_text,
            "rev": int((note or {}).get("revizyon", 0)) if ozet_rev is None else ozet_rev,
            "updated": local_time((note or {}).get("guncelleme")) if note else "",
            "saved": ozet_saved,
            "error": ozet_error,
            "csrf": csrf_field(),
            "action": f"/ozet/{run_id}",
            "return_to": return_to,
        }
        try:
            drec = st.notes.get(run_id, "DURUM")
        except NoteError:
            drec = None
        progress = {
            "durum": (drec or {}).get("metin", ""),
            "rev": int((drec or {}).get("revizyon", 0)),
            "csrf": csrf_field(),
            "return_to": return_to,
        }
    return study.render_study_studio(md_text, recs, run_id, meta_html, acts_html, feynman=feynman, progress=progress)


def view_today(st: Store, today: date | None = None, flash: str | None = None,
               gun: int | None = None, ozet_saved: bool = False) -> bytes:
    today = today or today_ist()
    sel = st.selection(today)
    sel_ok = sel if sel and "hata" not in sel else None
    runs = st.runs()
    arch = st.archive()
    run = _today_run(runs, sel_ok, today)
    s = (sel_ok or {}).get("secim") or {}
    title = s.get("baslik") or (run["title"] if run else None)
    question = s.get("arastirma_sorusu") or (_run_question(st, run) if run else None)
    alerts = ""
    if sel and "hata" in sel:
        alerts += f"<div class='note err' role='alert'><p><strong>Konu seçim kaydı okunamadı.</strong> {esc(sel['hata'])}</p></div>"
    if runs is None:
        alerts += ("<div class='note err' role='alert'><p><strong>Koşu kayıtları okunamadı.</strong> Veritabanı yok veya açılamadı; "
                   "koşu durumu gösterilemiyor.</p></div>")
    if st.planstore.next_period_status().get("gerekli"):
        alerts += ("<div class='note warn'><p><strong>Yeni dönem gerekiyor.</strong> Mevcut dönemde az konu kaldı. "
                   "<a href='/plan'>Konu planını aç</a></p></div>")

    # Okuma stüdyosu için seçili gün (gun parametresi) veya en son yayımlanmış gün
    ordered_runs = sorted(runs or (), key=lambda r: (r["run_date"], r["id"]))
    day_index_map = {r["id"]: i for i, r in enumerate(ordered_runs, 1)}
    study_target = None
    if gun is not None:
        target_run = next((r for r in ordered_runs if r["id"] == gun), None)
        pub = _published_for_run(target_run, arch) if target_run else None
        if target_run and pub:
            study_target = (target_run, pub[0], pub[1])
    if study_target is None:
        for r in reversed(ordered_runs):
            pub = _published_for_run(r, arch)
            if pub:
                study_target = (r, pub[0], pub[1])
                break

    active_strip_id = study_target[0]["id"] if study_target else (run["id"] if run else None)
    strip_html = _day_strip_html(st, runs, arch, active_strip_id, "home") if (runs and len(runs) >= 1 and study_target) else ""

    if title:
        audit = st.audit_status(run) if run else None
        decision = operator_decision(run) if run else None
        acts = run_actions(st, run, arch) if run else []
        compact_hero = bool(study_target and run and not decision and not _published_for_run(run, arch))
        details = []
        if sel_ok:
            src = {"otomatik": "Otomatik seçim", "kullanici": "Kullanıcı seçimi"}.get(s.get("kaynak"), s.get("kaynak") or "—")
            details.append(f"<dt>Konu seçimi</dt><dd>{esc(src)}{', kullanıcı kararı kilitli' if sel_ok.get('kullanici_kilidi') else ''}"
                           f" (<a href='/p/konu_secimleri/{today.isoformat()}.json'>kayıt</a>)</dd>")
            if s.get("alan"):
                details.append(f"<dt>Alan</dt><dd>{esc(s['alan'])}</dd>")
        if compact_hero and question:
            details.append(f"<dt>Araştırma sorusu</dt><dd>{esc(question)}</dd>")
        tech = ""
        if run or details:
            events = [e for e in (st.events(40) or []) if run and e["run_id"] == run["id"]][:6]
            ev = ("<h3>Son kayıtlı aşamalar</h3><ol class='timeline'>" + "".join(
                f"<li><time datetime='{esc(e['at'])}'>{local_time(e['at'])}</time><div>"
                f"{esc(STAGE_TR.get(e['stage'], e['stage']))} {esc(EVENT_TR.get(e['event'], e['event']))}"
                + (f"<span class='n'>{esc((e['note'] or '')[:140])}</span>" if e["note"] else "") + "</div></li>" for e in events)
                + "</ol>") if events else ""
            tech = ("<details class='tech'><summary>Kayıt ayrıntıları</summary>"
                    + (f"<dl class='facts'>{''.join(details)}</dl>" if details else "")
                    + (f"<p class='small'>Koşu #{run['id']}</p>" + run_facts(run, audit) if run else "") + ev + "</details>")
        if compact_hero:
            hero = ("<div class='compact-row'><div class='compact-info'>"
                    f"<h2 id='h-konu' class='topic'>{esc(title)}</h2>"
                    f"{stage_track(run, audit)}</div>"
                    + (_actions_html(acts) or _actions_html([("Konu planını aç", "/plan")])) + "</div>")
            hero_sec = f"<section class='today raised compact-strip' aria-labelledby='h-konu'>{hero}{tech}</section>"
        else:
            hero = (f"<h2 id='h-konu' class='topic'>{esc(title)}</h2>"
                    + (f"<p class='topic-q'>{esc(question)}</p>" if question else "")
                    + (stage_track(run, audit) if run else "<p class='stage'><strong>Koşu henüz açılmadı.</strong> "
                       "<span class='muted'>Koşu motor komutuyla açılır; panel koşu açmaz.</span></p>")
                    + (f"<div class='note warn' role='status'><p><strong>Karar bekleniyor.</strong> {esc(decision)}</p></div>" if decision else "")
                    + (_actions_html(acts) or _actions_html([("Konu planını aç", "/plan")])))
            hero_sec = f"<section class='today raised' aria-labelledby='h-konu'>{hero}{tech}</section>"
    else:
        cur = st.planstore.current()
        i = _day_index(cur) if cur else None
        plan_hint = (f"<p class='small'>Plan sırasına göre bugünün konusu: <strong>{esc(cur['konular'][i]['baslik'])}</strong>. "
                     "Seçim kaydı olmadığı için koşu açılmadı.</p>") if i is not None else ""
        hero_sec = ("<section class='today raised' aria-labelledby='h-konu'><h2 id='h-konu' class='topic'>Bugün için kayıtlı konu yok</h2>"
                    f"<p class='topic-q'>{esc(tr_date(today))} tarihli konu seçimi veya koşu bulunmadı. Konu seçimi ve koşu motor "
                    f"komutlarıyla açılır; panel araştırma başlatmaz.</p>{plan_hint}"
                    + _actions_html([("Konu planını aç", "/plan")]) + "</section>")

    # Doğrudan okuma ve öğrenme stüdyosu (en son hazır gün veya seçili gün)
    studio_sec = ""
    if study_target:
        sr, sg, sv = study_target
        ret = f"/?gun={sr['id']}" if gun is not None else "/"
        studio_sec = (f"<section class='studio-sec' aria-label='Günlük okuma ve öğrenme stüdyosu'>"
                      f"{_studio_html(st, sr, sg, sv, day_index_map.get(sr['id']), primary_download=False, ozet_saved=ozet_saved, return_to=ret)}</section>")

    # Önceki koşular
    prev = [r for r in runs or () if not run or r["id"] != run["id"]][:6]
    if prev:
        rows = []
        for r in prev:
            label, kind = _run_state_short(r)
            acts = run_actions(st, r, arch)
            link = (f"<a class='link-more' href='{esc(acts[0][1])}'>{esc(acts[0][0])}</a>" if acts else "")
            rows.append(f"<li><time datetime='{esc(r['run_date'])}'>{esc(tr_date(r['run_date']))}</time>"
                        f"<span class='t'>{esc(r['title'])}</span>{badge(label, kind)}{link}</li>")
        prev_sec = (f"<section class='section' aria-labelledby='h-onceki'><h2 id='h-onceki'>Önceki koşular</h2>"
                    f"<ul class='runs'>{''.join(rows)}</ul><p class='small'><a href='/arsiv'>Tüm raporlar</a></p></section>")
    elif runs == [] and not run:
        prev_sec = "<section class='section'><h2>Önceki koşular</h2><p class='empty'>Henüz kayıtlı koşu yok.</p></section>"
    else:
        prev_sec = ""
    return layout("Bugün", alerts + strip_html + hero_sec + studio_sec + prev_sec, "home", esc(tr_date(today, True)), None, st, flash)


def view_notebook(st: Store, filtre: str = "") -> bytes:
    """Çalışma Defterim: tüm günlerdeki Feynman özetleri, makale notları ve tekrar işaretleri tek yerde."""
    runs = st.runs() or []
    ordered = sorted(runs, key=lambda r: (r["run_date"], r["id"]))
    day_map = {r["id"]: i for i, r in enumerate(ordered, 1)}
    entries = []
    for r in reversed(ordered):
        data = st.notes.all_for_run(r["id"])
        if data["ozet"] or data["makaleler"] or data["durum"]:
            entries.append((r, day_map[r["id"]], data))

    counts = {
        "": len(entries),
        "ozet": sum(1 for _, _, d in entries if d["ozet"]),
        "makale": sum(1 for _, _, d in entries if d["makaleler"]),
        "tekrar": sum(1 for _, _, d in entries if d["durum"] == "tekrar"),
    }
    if filtre not in counts:
        filtre = ""
    tabs = (("", "Tümü"), ("ozet", "Feynman özetleri"), ("makale", "Makale notları"), ("tekrar", "Tekrar edilecekler"))
    quick = ("<nav class='quick' aria-label='Defter filtresi'>" + "".join(
        f"<a href='/defter{('?f=' + k) if k else ''}'" + (" aria-current='true'" if k == filtre else "")
        + f">{lbl}<span>{counts[k]}</span></a>" for k, lbl in tabs) + "</nav>")

    shown = [e for e in entries if (
        filtre == "" or
        (filtre == "ozet" and e[2]["ozet"]) or
        (filtre == "makale" and e[2]["makaleler"]) or
        (filtre == "tekrar" and e[2]["durum"] == "tekrar")
    )]

    if not entries:
        content = ("<div class='raised'><p>Henüz kişisel Feynman özeti, öğrenme işareti veya makale notu eklemediniz. "
                   "Bir günün raporunu okuyup kendi cümlelerinizle özet yazarak veya bir kaynağa not düşerek başlayabilirsiniz.</p>"
                   "<div class='actions'><a class='btn primary' href='/'>Bugünkü çalışmaya git</a></div></div>")
    elif not shown:
        content = ("<p class='empty'>Bu filtrede kayıt yok. <a href='/defter'>Tüm kayıtları göster</a>.</p>"
                   "<div class='actions'><a class='btn primary' href='/'>Bugünkü çalışmaya git</a></div>")
    else:
        cards = []
        for r, dnum, data in shown:
            st_badge = (badge("✓ Okundu", "ok") if data["durum"] == "okudum"
                        else badge("↻ Tekrar edilecek", "warn") if data["durum"] == "tekrar" else "")
            oz_html = ""
            if data["ozet"]:
                oz = data["ozet"]
                oz_html = (f"<div class='nb-ozet'><p><strong>Feynman özeti</strong> "
                           f"<span class='small muted'>({local_time(oz.get('guncelleme'))})</span></p>"
                           f"<p>{esc(oz.get('metin', ''))}</p>"
                           f"<a class='link-more' href='/?gun={r['id']}#feynman-ozet'>Özeti düzenle</a></div>")
            art_html = ""
            if data["makaleler"]:
                lis = "".join(
                    f"<li><div class='nba-head'><span class='bib-code'>{esc(a.get('aday_no'))}</span>"
                    f"<strong>{esc(a.get('makale') or a.get('aday_no'))}</strong>"
                    f"<a class='link-more' href='/kaynaklar/{r['id']}/{esc(a.get('aday_no'))}#not'>Notu aç</a></div>"
                    f"<p>{esc(a.get('metin', ''))}</p></li>" for a in data["makaleler"]
                )
                art_html = f"<ul class='nb-articles'>{lis}</ul>"
            cards.append(
                f"<article class='nb-card'><div class='nb-head'><div>"
                f"<span class='badge ok'>{dnum}. Gün</span> <span class='small muted'>{esc(tr_date(r['run_date']))}</span>"
                f"<h2><a href='/?gun={r['id']}'>{esc(r['title'])}</a></h2></div>{st_badge}</div>"
                f"{oz_html}{art_html}</article>"
            )
        content = (f"<div class='actions' style='margin:0 0 var(--s4)'><a class='btn primary' href='/'>Bugünkü çalışmaya git</a></div>"
                   f"<div class='nb-list'>{''.join(cards)}</div>")
    body = quick + f"<p class='result' role='status'><strong>{len(shown)}</strong> gün gösteriliyor.</p>" + content
    return layout("Çalışma defterim", body, "defter",
                  "Tüm günlerde aldığınız kişisel Feynman özetleri, makale notları ve tekrar işaretleri. Yalnız panel_notlari/ klasöründen okunur.",
                  None, st)


# ------------------------------------------------------------------ kaynaklar
QUICK = (("onayli", "Onaylılar"), ("pdf", "Yerel PDF"), ("notlu", "Notlular"), ("tumu", "Tümü"))


def list_state(get) -> dict:
    """Kaynak listesi durumu (URL'de taşınır): hızlı filtre g, arama q, ayrıntılı karar/erişim. Yalnız bilinen değerler."""
    g, k, e = get("g"), get("karar"), get("erisim")
    g = g or {"onayli": "onayli"}.get(k, "") or {"yerel_pdf": "pdf"}.get(e, "")   # eski bağlantılar
    return {"g": g if g in dict(QUICK) else "", "q": get("q")[:100].strip(),
            "karar": k if k in srcmod.KARAR_TR else "", "erisim": e if e in srcmod.ERISIM_TR else ""}


def list_qs(state: dict | None, **extra) -> str:
    pairs = [(k, v) for k, v in {**(state or {}), **extra}.items() if v]
    return ("?" + urlencode(pairs)) if pairs else ""


def apply_list(recs: list[dict], state: dict, noted: set[str]) -> tuple[str, list[dict]]:
    """Hızlı filtre (varsayılan: onaylı kaynak varsa Onaylılar, yoksa Tümü) + arama + ayrıntılı filtre."""
    g = state.get("g") or ("onayli" if any(r["onay"] == "kullanildi" for r in recs) else "tumu")
    base = {"onayli": [r for r in recs if r["onay"] == "kullanildi"], "pdf": [r for r in recs if r["pdf"].get("uygun")],
            "notlu": [r for r in recs if r["aday_no"] in noted], "tumu": recs}[g]
    return g, srcmod.filtered(base, state.get("q", ""), state.get("karar", ""), state.get("erisim", ""))


def _decision_badge(r: dict) -> str:
    if r.get("onay") == "kullanildi":
        return badge("Onaylandı", "ok")
    if r.get("onay"):
        return badge(srcmod.ONAY_TR.get(r["onay"], r["onay"]))
    k = r.get("karar")
    return badge("Eleme: " + srcmod.KARAR_TR[k], {"dahil": "ok", "insana_sor": "warn"}.get(k, "")) if k in srcmod.KARAR_TR \
        else badge("Eleme kararı yok")


def _karar_badge(r: dict) -> str:
    """Okuyucu: eleme kararı ve onay ayrı ayrı."""
    k = r.get("karar")
    out = badge("Eleme: " + srcmod.KARAR_TR[k], {"dahil": "ok", "insana_sor": "warn"}.get(k, "")) if k in srcmod.KARAR_TR \
        else badge("Eleme kararı yok")
    if r.get("onay"):
        out += badge("Onaylandı", "ok") if r["onay"] == "kullanildi" else badge(srcmod.ONAY_TR.get(r["onay"], r["onay"]))
    return out


def _erisim_badge(r: dict) -> str:
    e = r.get("erisim")
    if e == "tam_metin":
        if r["pdf"].get("uygun"):
            return badge("Yerel PDF", "ok")
        if r.get("kaynak_kaydi"):
            return badge("Tam metin, PDF doğrulanamadı", "warn")
        return badge("Tam metin bağlantısı")
    return badge(srcmod.ERISIM_TR.get(e, "Erişim belirtilmemiş"))


def _hakem_badge(r: dict) -> str:
    h = r.get("hakem_durum")
    return badge(srcmod.HAKEM_TR.get(h, "Hakemlik belirtilmemiş"), {"dogrulandi": "ok", "belirsiz": "warn", "hayir": "warn"}.get(h, ""))


def _authors(r: dict, n: int = 3) -> str:
    a = r.get("yazarlar") or []
    return (", ".join(a[:n]) + (" vd." if len(a) > n else "")) if a else "Yazar belirtilmemiş"


def _short_cite(r: dict) -> str:
    a = r.get("yazarlar") or []
    who = (a[0].split()[-1] + (" vd." if len(a) > 2 else f" ve {a[1].split()[-1]}" if len(a) == 2 else "")) if a else "Yazar yok"
    return f"{who} ({r.get('yil') or 't.y.'}), {r.get('dergi') or 'yayın yeri belirtilmemiş'}"


def _run_or_404(st: Store, run_id: int):
    run = st.run(run_id)
    d = st.run_dir(run) if run else None
    return run, d


def run_picker(st: Store, run) -> str:
    """Tek satırlık koşu seçici (betiksiz açılır liste); koşu değişince filtreler sıfırlanır."""
    runs = st.runs() or []
    items = "".join(f"<li><a href='/kaynaklar/{r['id']}'" + (" aria-current='page'" if r["id"] == run["id"] else "")
                    + f">Koşu #{r['id']}, {esc(tr_date(r['run_date']))}<span>{esc(r['title'])}</span></a></li>" for r in runs)
    return (f"<details class='runpick'><summary><span class='sr-only'>Koşu seç: </span>Koşu #{run['id']}, "
            f"{esc(tr_date(run['run_date']))}</summary><ul>{items}</ul></details>")


def view_sources(st: Store, run_id: int, state: dict | None = None) -> tuple[int, bytes]:
    state = state or {"g": "", "q": "", "karar": "", "erisim": ""}
    run, d = _run_or_404(st, run_id)
    if not run or not d:
        return 404, layout("Kaynaklar", "<p class='empty'>Bu koşu veya koşu klasörü bulunamadı.</p>"
                                        "<p><a href='/kaynaklar'>Güncel koşunun kaynaklarına git</a></p>", "kaynaklar", st=st)
    data = srcmod.load(d, st.raw)
    recs = data["kayitlar"]
    noted = st.notes.has(run_id)
    g, shown = apply_list(recs, state, noted)
    cur = {**state, "g": g}
    counts = {"onayli": sum(r["onay"] == "kullanildi" for r in recs), "pdf": sum(bool(r["pdf"].get("uygun")) for r in recs),
              "notlu": sum(r["aday_no"] in noted for r in recs), "tumu": len(recs)}
    base = f"/kaynaklar/{run_id}"
    quick = ("<nav class='quick' aria-label='Hızlı filtre'>" + "".join(
        f"<a href='{base}{esc(list_qs({**state, 'g': k}))}'" + (" aria-current='true'" if k == g else "")
        + f">{v}<span>{counts[k]}</span></a>" for k, v in QUICK) + "</nav>")
    k_opts = "".join(f"<option value='{k}'" + (" selected" if k == state["karar"] else "") + f">{v}</option>"
                     for k, v in srcmod.KARAR_TR.items())
    e_opts = "".join(f"<option value='{k}'" + (" selected" if k == state["erisim"] else "") + f">{v}</option>"
                     for k, v in srcmod.ERISIM_TR.items())
    more_open = " open" if state["karar"] or state["erisim"] else ""
    form = (f"<form class='find' method='get' action='{base}' role='search' aria-label='Kaynaklarda ara'>"
            f"<input type='hidden' name='g' value='{g}'>"
            "<div class='find-row'><label class='sr-only' for='q'>Ara</label>"
            f"<input type='search' id='q' name='q' value='{esc(state['q'])}' maxlength='100' placeholder='Başlık, yazar, dergi, DOI veya A01'>"
            "<button class='btn' type='submit'>Ara</button></div>"
            f"<details class='more'{more_open}><summary>Ayrıntılı filtre</summary><div class='more-body'>"
            f"<div><label for='karar'>Eleme kararı</label><select id='karar' name='karar'><option value=''>Tümü</option>{k_opts}</select></div>"
            f"<div><label for='erisim'>Erişim</label><select id='erisim' name='erisim'><option value=''>Tümü</option>{e_opts}</select></div>"
            "<div><button class='btn' type='submit'>Uygula</button></div></div></details></form>")
    items = []
    for r in shown:
        link = f"{base}/{r['aday_no']}{esc(list_qs(cur))}"
        pdf = (f"<a class='btn' href='{base}/{r['aday_no']}/pdf' target='_blank' rel='noopener' "
               f"aria-label='{r['aday_no']} PDF dosyasını yeni sekmede aç'>PDF</a>") if r["pdf"].get("uygun") else ""
        flags = _decision_badge(r) + _erisim_badge(r) + (badge("Notunuz var", "ok") if r["aday_no"] in noted else "")
        items.append(f"<li><span class='code'>{r['aday_no']}</span><div><h2><a href='{link}'>{esc(r['baslik'])}</a></h2>"
                     f"<span class='by'>{esc(_short_cite(r))}</span>"
                     + (f"<p class='why'>{esc(r['gerekce'])}</p>" if r.get("gerekce") else "")
                     + f"<span class='flags'>{flags}</span></div>" + (f"<div class='actions'>{pdf}</div>" if pdf else "") + "</li>")
    label = dict(QUICK)[g]
    narrowed = bool(state["q"] or state["karar"] or state["erisim"])
    if not recs:
        lst = ("<p class='empty'>Bu koşuda henüz kaynak listesi yok. Liste tarama ve eleme sonrasında oluşur.</p>")
    elif not shown:
        hint = {"notlu": "Henüz not aldığınız kaynak yok. Bir makaleyi açıp not ekleyince burada görünür.",
                "pdf": "Bu koşuda doğrulanmış yerel PDF yok.", "onayli": "Bu koşuda onaylanmış kaynak yok."}.get(g, "")
        lst = (f"<p class='empty'>{esc(hint if not narrowed and hint else 'Bu filtrede kaynak yok.')} "
               + (f"<a href='{base}{esc(list_qs({'g': g}))}'>Aramayı temizle</a> veya " if narrowed else "")
               + f"<a href='{base}?g=tumu'>tüm {len(recs)} kaynağı gösterin</a>.</p>")
    else:
        lst = f"<ol class='sources' aria-label='{esc(label)}'>{''.join(items)}</ol>"
    warn = ""
    if data["eksik"]:
        warn = ("<div class='note warn'><p><strong>Kaynak listesi eksik olabilir.</strong> Okunamayan dosyalar: "
                + esc(", ".join(data["eksik"])) + ".</p></div>")
    result = (f"<p class='result' role='status'><strong>{esc(label)}</strong>: {len(shown)} kaynak"
              + (f", “{esc(state['q'])}” araması" if state["q"] else "") + (", ayrıntılı filtre açık" if state["karar"] or state["erisim"] else "")
              + (f" <a href='{base}{esc(list_qs({'g': g}))}'>Temizle</a>" if narrowed else "") + "</p>")
    body = (f"<div class='toolbar'>{run_picker(st, run)}{quick}</div>{form}{warn}{result}{lst}")
    return 200, layout("Kaynaklar", body, "kaynaklar", esc(run["title"]), None, st)


def _doi_url(doi: str) -> str | None:
    return f"https://doi.org/{quote(doi, safe='/:;()._-<>')}" if re.fullmatch(r"10\.\d{4,9}/\S{1,200}", doi or "") else None


def note_panel(run_id: int, r: dict, note: dict | None, text: str | None = None, error: str = "", saved: bool = False,
               rev: int | None = None, qs: str = "") -> str:
    """rev verilirse (gönderilen formun revizyonu) korunur: yeniden gönderim normal revizyon kontrolünden geçer."""
    rev = int((note or {}).get("revizyon", 0)) if rev is None else rev
    value = text if text is not None else (note or {}).get("metin", "")
    if error:
        state = (f"<div class='note err' role='alert' id='not-durum'><p><strong>Not kaydedilemedi.</strong> {esc(error)} "
                 "Metniniz aşağıda duruyor.</p></div>")
    elif saved and note:
        state = (f"<div class='access ok' role='status' id='not-durum'><p><strong>Not kaydedildi.</strong> "
                 f"{local_time(note.get('guncelleme'))}, revizyon {rev}.</p></div>")
    elif note:
        state = f"<p class='save-state' id='not-durum'>Son kayıt {local_time(note.get('guncelleme'))}</p>"
    else:
        state = "<p class='save-state' id='not-durum'>Bu makale için henüz not yok.</p>"
    inv = " aria-invalid='true'" if error else ""
    if error and note and rev != int(note.get("revizyon", 0)):
        state += ("<details class='verify'><summary>Kayıtlı sürümü göster</summary>"
                  f"<p class='small muted'>Revizyon {esc(note.get('revizyon'))}, {local_time(note.get('guncelleme'))}. Bu formdaki metin "
                  "onun üzerine yazılmaz; birleştirmek için sayfayı yenileyip metninizi yeniden ekleyin.</p>"
                  f"<pre tabindex='0'>{esc(note.get('metin', ''))}</pre></details>")
    return (f"<aside class='notes' id='not' aria-labelledby='h-not'>"
            "<p class='only-narrow' style='margin:0 0 var(--s2)'><a class='link-more' href='#makale'>Makaleye dön</a></p>"
            f"<h2 id='h-not'>Kişisel not</h2>{state}"
            f"<form method='post' action='/kaynaklar/{run_id}/{r['aday_no']}/not{esc(qs)}'>{csrf_field()}"
            f"<input type='hidden' name='rev' value='{rev}'>"
            f"<label class='small muted' for='not-metin'>{esc(r['aday_no'])} için notunuz. Kaydetmeden sayfadan çıkarsanız metin kaybolur.</label>"
            f"<textarea id='not-metin' name='metin' maxlength='{20000}' aria-describedby='not-durum not-yer'{inv}>{esc(value)}</textarea>"
            "<div class='actions' style='margin:0'><button class='btn primary' type='submit'>Notu kaydet</button></div>"
            f"<details class='verify' id='not-yer'><summary>Not nerede saklanır?</summary><p class='small muted'>Yalnız bu bilgisayarda "
            f"<code>panel_notlari/kosu-{run_id}/{esc(r['aday_no'])}.json</code> dosyasına yazılır. Araştırma kayıtlarını, raporları ve "
            "wiki’yi değiştirmez.</p></details></form></aside>")


def view_source(st: Store, run_id: int, aday: str, text: str | None = None, error: str = "", saved: bool = False,
                rev: int | None = None, code: int | None = None, state: dict | None = None) -> tuple[int, bytes]:
    state = state or {"g": "", "q": "", "karar": "", "erisim": ""}
    run, d = _run_or_404(st, run_id)
    recs = srcmod.load(d, st.raw)["kayitlar"] if d else []
    r = next((x for x in recs if x["aday_no"] == aday), None)
    if not run or r is None:
        return 404, layout("Kaynak bulunamadı", "<p class='empty'>Bu koşuda bu aday kimliği yok.</p>"
                                                f"<p><a href='/kaynaklar/{run_id}'>Kaynak listesine dön</a></p>", "kaynaklar", st=st)
    try:
        note = st.notes.get(run_id, aday)
    except NoteError as exc:
        note, error = None, error or str(exc)
    g, shown = apply_list(recs, state, st.notes.has(run_id))
    cur = {**state, "g": g}
    if not any(x["aday_no"] == aday for x in shown):          # liste dışı açıldıysa: tüm kaynaklarda gezin
        cur, shown = {"g": "tumu", "q": "", "karar": "", "erisim": ""}, recs
    qs = list_qs(cur)
    i = next(n for n, x in enumerate(shown) if x["aday_no"] == aday)
    base = f"/kaynaklar/{run_id}/{aday}"
    pdf = r["pdf"]
    doi_url = _doi_url(r["doi"])
    pub = doi_url or r.get("landing")
    pub_link = (f"<a class='btn' href='{esc(pub)}' target='_blank' rel='noopener noreferrer'>Yayıncı sayfasını aç (yeni sekme)</a>") if pub else ""
    if pdf.get("uygun"):
        access = ("<div class='access ok compact'><p><strong>Tam metin: doğrulanmış yerel açık erişim PDF'si.</strong></p>"
                  "<details class='verify'><summary>Doğrulama ayrıntıları</summary><ul class='small'>"
                  "<li>Dosyanın SHA-256'sı kaynak kaydıyla eşleşiyor; PDF kimliği doğrulandı.</li>"
                  + (f"<li>Lisans: <code>{esc(pdf.get('lisans'))}</code></li>" if pdf.get("lisans") else "")
                  + (f"<li>Sürüm: {esc(r['surum'])}</li>" if r.get("surum") else "")
                  + "<li>Sayfa etiketleri PDF sırasıdır; basılı sayfa numarası değildir.</li></ul></details></div>"
                  f"<div class='actions' style='margin:0 0 var(--s3)'><a class='btn' href='{base}/pdf' target='_blank' rel='noopener'>"
                  f"PDF'yi yeni sekmede aç</a><a class='btn' href='{base}/pdf?indir=1'>PDF'yi indir</a>{pub_link}</div>"
                  f"<iframe class='pdf-frame' src='{base}/pdf' title='{esc(aday)} tam metin PDF'></iframe>"
                  "<p class='small muted'>PDF burada görünmüyorsa yukarıdaki bağlantıyla yeni sekmede açın.</p>")
    elif r["erisim"] == "tam_metin":
        why = pdf.get("neden") if r.get("kaynak_kaydi") else "Bu aday onaylı kaynak listesinde değil; yerel dosya alınmadı."
        access = (f"<div class='access warn'><p><strong>Tam metin kaydı var, yerel PDF panelde açılmıyor.</strong> {esc(why)}</p>"
                  "<p class='small'>Tam metin iddiası bu panelde doğrulanmış sayılmaz.</p></div>"
                  + (f"<div class='actions' style='margin:0 0 var(--s3)'>{pub_link}</div>" if pub_link else ""))
    elif r["erisim"] == "yalnizca_ozet":
        access = ("<div class='access compact'><p><strong>Yalnız özet.</strong> Tam metin okunmadı; yöntem ayrıntısı ve sayfa numarası "
                  "bu kayıttan türetilemez.</p>"
                  + (f"<details class='verify'><summary>Erişim kaydı</summary><p class='small'>{esc(r['erisim_not'])}</p></details>"
                     if r.get("erisim_not") else "") + "</div>"
                  + (f"<div class='actions' style='margin:0 0 var(--s3)'>{pub_link}</div>" if pub_link else ""))
    else:
        access = ("<div class='access'><p><strong>" + esc(srcmod.ERISIM_TR.get(r["erisim"], "Erişim düzeyi belirtilmemiş"))
                  + ".</strong> Özet veya tam metin kayıtlı değil.</p></div>"
                  + (f"<div class='actions' style='margin:0 0 var(--s3)'>{pub_link}</div>" if pub_link else ""))
    abstract = (f"<h2>Özet</h2><p class='abstract'>{esc(r['ozet'])}</p>" if r.get("ozet")
                else "<h2>Özet</h2><p class='empty'>Özet kayıtlı değil.</p>")
    extract = ""
    tp = srcmod.text_path(d, r) if pdf.get("uygun") else None
    if tp:
        extract = ("<details class='tech'><summary>PDF'den çıkarılmış metin</summary>"
                   f"<pre class='extract' tabindex='0'>{esc(tp.read_text(encoding='utf-8', errors='replace'))}</pre></details>")
    cite = ", ".join(x for x in (f"{r['dergi']}" if r["dergi"] else "", f"cilt {r['cilt']}" if r.get("cilt") else "",
                                  f"sayı {r['sayi']}" if r.get("sayi") else "", f"s. {r['sayfa']}" if r.get("sayfa") else "") if x)
    doi_html = (f"<a href='{esc(doi_url)}' target='_blank' rel='noopener noreferrer'>{esc(r['doi'])}</a>" if doi_url
                else esc(r["doi"] or "Yok"))
    facts = (f"<dl class='facts'><dt>Yazarlar</dt><dd>{esc(', '.join(r['yazarlar']) or 'Belirtilmemiş')}</dd>"
             f"<dt>Yıl</dt><dd>{esc(r['yil'] or 'Belirtilmemiş')}</dd><dt>Yayın</dt><dd>{esc(cite or 'Belirtilmemiş')}</dd>"
             f"<dt>DOI</dt><dd>{doi_html}</dd></dl>")
    hakem = ("<h2>Hakemlik dayanağı</h2>" + f"<p>{_hakem_badge(r)}</p>"
             + ("<ul class='small'>" + "".join(f"<li>{esc(x)}</li>" for x in r["hakem_dayanak"]) + "</ul>" if r["hakem_dayanak"]
                else "<p class='small'>Kayıtlı dayanak bulunamadı.</p>")
             + (f"<p class='small muted'>{esc(r['hakem_belirsizlik'])}</p>" if r.get("hakem_belirsizlik") else ""))
    screening = ("<h2>Eleme</h2>" + f"<p>{_karar_badge(r)}</p>"
                 + (f"<p class='small'>{esc(r['gerekce'])}</p>" if r.get("gerekce") else "<p class='small'>Gerekçe kayıtlı değil.</p>")
                 + (f"<p class='small muted'>Kural {esc(r['kural'])}</p>" if r.get("kural") else ""))
    prev_r, next_r = (shown[i - 1] if i > 0 else None), (shown[i + 1] if i + 1 < len(shown) else None)
    label = dict(QUICK)[cur["g"]]

    def pager(where: str) -> str:
        return (f"<nav class='pager' aria-label='{esc(label)} içinde gezin ({where})'>"
                + (f"<a class='link-more' href='/kaynaklar/{run_id}/{prev_r['aday_no']}{esc(qs)}'>Önceki: {prev_r['aday_no']}</a>"
                   if prev_r else "<span></span>")
                + f"<span class='pos'>{i + 1}/{len(shown)}</span>"
                + (f"<a class='link-more' href='/kaynaklar/{run_id}/{next_r['aday_no']}{esc(qs)}'>Sonraki: {next_r['aday_no']}</a>"
                   if next_r else "<span></span>") + "</nav>")
    back = (f"<div class='readbar'><a class='link-more back' href='/kaynaklar/{run_id}{esc(qs)}'>Kaynaklara dön ({esc(label)})</a>"
            "<a class='link-more only-narrow' href='#not'>Nota geç</a>" f"{pager('üst')}</div>")
    to_note = ("<p class='only-narrow' style='margin:0 0 var(--s3)'><a class='link-more' href='#not'>Nota geç</a></p>"
               if pdf.get("uygun") else "")                 # uzun PDF çerçevesinden sonra ikinci geçiş
    article = (f"<article class='paper' id='makale' aria-labelledby='h-erisim'><h2 id='h-erisim' class='sr-only'>Metne erişim</h2>"
               f"{access}{to_note}{abstract}{extract}<h2>Künye</h2>{facts}{hakem}{screening}{pager('alt')}</article>")
    body = back + f"<div class='study'>{article}{note_panel(run_id, r, note, text, error, saved, rev, qs)}</div>"
    desc = f"{esc(aday)}: {esc(_authors(r))} ({esc(r['yil'] or 't.y.')}). {esc(r['dergi'] or '')}"
    code = code or (200 if not error else (409 if "değişti" in error else 400))
    return code, layout(r["baslik"], body, "kaynaklar", desc, None, st, None)


def new_period_form(value: str = "", error: str = "") -> str:
    err = f"<span class='error' id='ad-err'>{esc(error)}</span>" if error else ""
    inv = " aria-invalid='true' aria-describedby='ad-err'" if error else ""
    return ("<details class='tech'" + (" open" if error else "") + "><summary>Yeni taslak dönem oluştur</summary>"
            f"<form class='stack' method='post' action='/donem/yeni'>{csrf_field()}"
            "<p class='small'>Boş bir taslak dönem açar. Konular elle eklenir; otomatik konu üretimi bağlı değil.</p>"
            f"<div class='field'><label for='ad'>Dönem adı</label><input type='text' id='ad' name='ad' maxlength='60' required "
            f"value='{esc(value)}'{inv}>{err}</div><div><button class='btn' type='submit'>Taslak dönemi oluştur</button></div></form></details>")


def view_plan(st: Store, pid: str | None, flash: str | None = None) -> bytes:
    ps = st.planstore
    periods = ps.periods()
    desc = "Konu dönemleri. Gün sırası listedeki konumdur; konu kimliği sıradan ve tarihten bağımsızdır."
    if not periods:
        return layout("Konu planı", "<p class='empty'>Henüz dönem yok.</p>" + new_period_form(), "plan", desc, None, st, flash)
    cur = ps.current()
    period = next((d for d in periods if d["id"] == pid), None) or cur or periods[-1]
    tabs = "".join(f"<a href='/plan?donem={d['id']}'" + (" aria-current='page'" if d["id"] == period["id"] else "")
                   + f">{esc(d['ad'])}<span>{PERIOD_STATE_TR[d['durum']]}</span></a>" for d in periods)
    ks = period["konular"]
    editable = period["durum"] != "tamamlandi"
    status = [badge(PERIOD_STATE_TR[period["durum"]], "ok" if period["durum"] == "onaylandi" else ""), badge(f"{len(ks)} konu"),
              badge("Tarih atanmadı" if not period.get("baslangic_tarihi") else f"Başlangıç {period['baslangic_tarihi']}")]
    lits = {k.get("literatur_durumu") for k in ks}
    common = next(iter(lits)) if len(lits) == 1 else None
    common_html = (f"<div class='note'><p><strong>Tüm konular: {esc(common)}.</strong> Hiçbir konu için literatür taranmadı; "
                   "kaynak bulunduğu iddia edilmez.</p></div>") if common and "bekliyor" in common else ""
    waiting = [n for n, k in enumerate(ks) if k.get("durum") == "bekliyor"]
    rows = []
    for n, k in enumerate(ks):
        flags = []
        if k.get("durum") != "bekliyor":
            flags.append(badge(TOPIC_STATE_TR.get(k.get("durum"), k.get("durum")), "ok" if k.get("durum") == "tamamlandi" else ""))
        if not common and k.get("literatur_durumu"):
            flags.append(badge(k["literatur_durumu"]))
        if k.get("gecmis"):
            flags.append(badge(f"{len(k['gecmis'])} düzenleme"))
        if k.get("kaynak") == "panel":
            flags.append(badge("Panelden eklendi"))
        prev = f"<dt>Değiştirdiği konu</dt><dd><code>{esc(k['onceki_id'])}</code></dd>" if k.get("onceki_id") else ""
        can_edit = editable and k.get("durum") == "bekliyor"
        actions = (f"<div class='actions'><a class='btn' href='/donem/{period['id']}/konu/{quote(k['id'])}/duzenle'>Konuyu düzenle</a></div>"
                   if can_edit else "")
        order = ""
        if can_edit:
            i = waiting.index(n)

            def mv(direction: str, label: str, sym: str, enabled: bool) -> str:
                return (f"<form method='post' action='/donem/{period['id']}/konu/{quote(k['id'])}/tasi'>{csrf_field()}"
                        f"<input type='hidden' name='rev' value='{period['revizyon']}'><input type='hidden' name='yon' value='{direction}'>"
                        f"<button class='btn icon' type='submit' aria-label='Gün {n + 1}, {esc(k['baslik'])}: {label}'"
                        + ("" if enabled else " disabled") + f"><span aria-hidden='true'>{sym}</span></button></form>")
            order = f"<div class='order'>{mv('yukari', 'yukarı taşı', '↑', i > 0)}{mv('asagi', 'aşağı taşı', '↓', i < len(waiting) - 1)}</div>"
        rows.append(
            f"<li><details class='topic' id='{esc(k['id'])}'><summary><span class='day'><small>Gün</small>{n + 1}</span>"
            f"<span><span class='title'>{esc(k['baslik'])}</span><span class='area'>{esc(k.get('alan'))}</span>"
            + (f"<span class='flags'>{''.join(flags)}</span>" if flags else "") + "<span class='chev'>Ayrıntılar</span></span></summary>"
            f"<div class='body'><h3>Araştırma sorusu</h3><p class='q'>{esc(k.get('arastirma_sorusu'))}</p>"
            f"<div class='scope'><div><h3>Dahil etme</h3>{_lst(k.get('dahil'))}</div><div><h3>Dışlama</h3>{_lst(k.get('haric'))}</div></div>"
            + (f"<h3>YBS açısından katkı</h3><p class='small'>{esc(k['ybs_katkisi'])}</p>" if k.get("ybs_katkisi") else "")
            + f"{actions}<details class='tech'><summary>Anahtar kelimeler ve kimlik</summary><dl class='facts'>"
            f"<dt>Türkçe</dt><dd>{esc(', '.join(k.get('anahtar_tr') or []))}</dd><dt>İngilizce</dt><dd>{esc(', '.join(k.get('anahtar_en') or []))}</dd>"
            f"<dt>Konu kimliği</dt><dd><code>{esc(k['id'])}</code></dd>{prev}<dt>Durum</dt><dd>{esc(TOPIC_STATE_TR.get(k.get('durum'), '—'))}</dd></dl>"
            f"</details></div></details>{order}</li>")
    lst = f"<ol class='topics'>{''.join(rows)}</ol>" if rows else "<p class='empty'>Bu dönemde henüz konu yok. Konu ekleyerek başlayın.</p>"
    top_actions = (f"<div class='actions' style='margin:0 0 var(--s4)'><a class='btn primary' href='/donem/{period['id']}/konu/yeni'>Konu ekle</a>"
                   "<span class='small muted'>Kaydetme araştırma başlatmaz.</span></div>") if editable else ""
    approve = ""
    if period["durum"] == "taslak" and ks:
        approve = (f"<details class='tech'><summary>Dönem onayı</summary><form class='stack' method='post' action='/donem/{period['id']}/onayla'>"
                   f"{csrf_field()}<input type='hidden' name='rev' value='{period['revizyon']}'>"
                   "<p class='small'>Onay, dönemi araştırma kuyruğuna alınabilir olarak işaretler. Günlük motor ve zamanlama bağlı "
                   "olmadığı için bu sürümde araştırma başlamaz. Başlamamış konular onaydan sonra da düzenlenebilir ve sıralanabilir.</p>"
                   "<label class='check'><input type='checkbox' name='onay' value='evet' required> Konuları inceledim; dönemi onaylıyorum.</label>"
                   "<div><button class='btn' type='submit'>Dönemi onayla</button></div></form></details>")
    tech = (f"<details class='tech'><summary>Dönem ayrıntıları</summary><dl class='facts'><dt>Kimlik</dt><dd><code>{period['id']}</code></dd>"
            f"<dt>Kaynak</dt><dd>{esc(period.get('kaynak'))}</dd><dt>Revizyon</dt><dd>{period.get('revizyon')}</dd>"
            f"<dt>Son güncelleme</dt><dd>{local_time(period.get('guncelleme'))}</dd>"
            f"<dt>Ana kaynak türü</dt><dd>{esc((period.get('ortak_olcutler') or {}).get('ana_kaynak_turu', '—'))}</dd>"
            f"<dt>Dosya</dt><dd><a href='/p/donemler/{period['id']}.json'>plans/donemler/{period['id']}.json</a></dd>"
            "<dt>İlk plan</dt><dd><a href='/p/plan_15gun.toml'>plan_15gun.toml (değiştirilmez)</a>, <a href='/p/surumler/'>önceki sürümler</a></dd></dl></details>")
    has_next = bool(ps.next_period_status().get("sonraki"))
    nxt = (f"<section class='section' aria-labelledby='h-sonraki'><div class='section-head'><h2 id='h-sonraki'>Sonraki dönem</h2></div>"
           f"{next_period_html(st)}{'' if has_next else new_period_form()}</section>")
    body = (f"<nav class='periods' aria-label='Dönemler'>{tabs}</nav>{common_html}{top_actions}"
            f"<section class='section' aria-label='{esc(period['ad'])} konuları'>{lst}</section>{approve}{tech}{nxt}")
    return layout("Konu planı", body, "plan", desc, status, st, flash)


def view_topic_form(st: Store, pid: str, tid: str | None, values: dict | None = None, errors: dict | None = None,
                    message: str | None = None) -> bytes:
    period = st.planstore.get(pid)
    k = next((x for x in period["konular"] if x["id"] == tid), None) if tid else None
    if tid and (k is None or k.get("durum") != "bekliyor"):
        return layout("Konu düzenlenemez", "<p>Yalnız başlamamış konular düzenlenebilir.</p><p><a href='/plan'>Konu planına dön</a></p>",
                      "plan", st=st)
    fields = ("baslik", "arastirma_sorusu", "alan", "anahtar_tr", "anahtar_en", "dahil", "haric", "ybs_katkisi")
    v = values if values is not None else ({f: k.get(f) for f in fields} if k else {})
    errors = errors or {}
    areas = st.profile_areas()
    if k and k.get("alan") and k["alan"] not in areas:
        areas = [k["alan"], *areas]

    def joined(x, sep):
        return sep.join(x) if isinstance(x, list) else (x or "")

    def aria(name, e, hint=True):
        ids = " ".join(x for x in ((f"{name}-hint" if hint else ""), (f"{name}-err" if e else "")) if x)
        return (" aria-invalid='true'" if e else "") + (f" aria-describedby='{ids}'" if ids else "")

    def field(name, label, hint, ctrl):
        e = errors.get(name)
        return (f"<div class='field'><label for='{name}'>{label}</label>" + (f"<span class='hint' id='{name}-hint'>{hint}</span>" if hint else "")
                + ctrl(name, e, bool(hint)) + (f"<span class='error' id='{name}-err'>{esc(e)}</span>" if e else "") + "</div>")

    def text(name, e, h):
        return f"<input type='text' id='{name}' name='{name}' maxlength='200' required value='{esc(v.get(name, ''))}'{aria(name, e, h)}>"

    def area(sep="\n", rows=3):
        return lambda name, e, h: f"<textarea id='{name}' name='{name}' rows='{rows}'{aria(name, e, h)}>{esc(joined(v.get(name), sep))}</textarea>"

    def select(name, e, h):
        opts = "".join(f"<option value='{esc(a)}'" + (" selected" if a == v.get("alan") else "") + f">{esc(a)}</option>" for a in areas)
        return f"<select id='{name}' name='{name}' required{aria(name, e, h)}><option value=''>Alan seçin</option>{opts}</select>"

    summary = ""
    if errors:
        items = "".join(f"<li><a href='#{f}'>{esc(m)}</a></li>" for f, m in errors.items())
        summary = (f"<div class='note err' role='alert' id='hata-ozeti'><p><strong>{esc(message or 'Form kaydedilmedi.')}</strong></p>"
                   f"<ul>{items}</ul></div>")
    elif message:
        summary = f"<div class='note err' role='alert'><p><strong>{esc(message)}</strong></p></div>"
    action = f"/donem/{pid}/konu/{quote(tid)}/duzenle" if tid else f"/donem/{pid}/konu/ekle"
    form = (f"{summary}<form class='stack' method='post' action='{action}' novalidate>{csrf_field()}"
            f"<input type='hidden' name='rev' value='{period['revizyon']}'>"
            + field("baslik", "Başlık", "", text)
            + field("arastirma_sorusu", "Araştırma sorusu", "Tek, sınırları belli bir soru; soru işaretiyle bitsin.", area(rows=3))
            + field("alan", "Araştırma alanı", "", select)
            + field("anahtar_tr", "Anahtar kelimeler (Türkçe)", "Virgül veya satır sonuyla ayırın; 1–12 öğe.", area(", ", 2))
            + field("anahtar_en", "Anahtar kelimeler (İngilizce)", "Virgül veya satır sonuyla ayırın; 1–12 öğe.", area(", ", 2))
            + field("dahil", "Dahil etme ölçütleri", "Her ölçüt ayrı satıra; 1–10 satır.", area("\n", 4))
            + field("haric", "Dışlama ölçütleri", "Her ölçüt ayrı satıra; 1–10 satır.", area("\n", 4))
            + field("ybs_katkisi", "YBS açısından katkı (isteğe bağlı)", "En fazla 600 karakter.", area(rows=3))
            + "<p class='small muted'>Kaydetme araştırma başlatmaz. Konu kimliği kayıtta bir kez verilir ve değişmez.</p>"
            f"<div class='actions'><button class='btn primary' type='submit'>{'Değişiklikleri kaydet' if tid else 'Konuyu kaydet'}</button>"
            f"<a class='link-more' href='/plan?donem={pid}'>Vazgeç</a></div></form>")
    desc = esc(period["ad"]) + (f", konu kimliği <code>{esc(tid)}</code>" if tid else "")
    return layout("Konuyu düzenle" if tid else "Konu ekle", form, "plan", desc, None, st)


def view_archive(st: Store, q: str = "", tur: str = "") -> bytes:
    groups = st.archive()
    shown = archive.filtered(groups, q, tur)
    opts = "".join(f"<option value='{k}'" + (" selected" if k == tur else "") + f">{v}</option>" for k, v in archive.KINDS.items())
    filters = (f"<form class='filters' method='get' action='/arsiv' role='search' aria-label='Raporları filtrele'>"
               f"<div><label for='q'>Ara</label><input type='text' id='q' name='q' value='{esc(q)}' maxlength='100' placeholder='Başlık veya konu'></div>"
               f"<div><label for='tur'>Tür</label><select id='tur' name='tur'><option value=''>Tümü</option>{opts}</select></div>"
               "<div><button class='btn' type='submit'>Filtrele</button></div>"
               + ("<div><a class='link-more' href='/arsiv'>Filtreyi temizle</a></div>" if q or tur else "") + "</form>")
    items = []
    for g in shown:
        cur = g.get("guncel")
        meta = [badge(archive.KINDS.get(g["tur"], g["tur"])), badge(g["tarih"])]
        if g.get("kosu_id"):
            meta.append(badge(f"Koşu {g['kosu_id']}"))
        if g.get("hata"):
            meta.append(badge("Kayıt hatası", "err"))
        vlist = []
        for v in g["surumler"]:
            read = f"/rapor/{quote(g['anahtar'])}?surum={quote(v['surum'])}"
            dl = f"/indir/{v['kaynak']}/{quote(v['yol'])}"
            tags = (badge("Güncel", "ok") if v is cur else "") + ("" if v.get("var") else badge("Dosya yok", "err"))
            vlist.append(f"<li><div><span class='v'>{esc(v['surum'])}</span> {tags}<span class='d'>{esc(v.get('durum', ''))}"
                         + (f". {esc(v['denetim'])}" if v.get("denetim") else "") + "</span></div><div class='actions' style='margin:0'>"
                         + (f"<a class='btn{' primary' if v is cur else ''}' href='{read}'>{esc(v['surum'])} sürümünü oku</a>"
                            f"<a class='link-more' href='{dl}'>Markdown indir</a>" if v.get("var") else "") + "</div></li>")
        items.append(f"<li><h2>{esc(g['baslik'])}</h2><div class='meta'>{''.join(meta)}</div>"
                     + (f"<p class='small'>{esc(g['aciklama'])}</p>" if g.get("aciklama") else "")
                     + (f"<p class='small muted'>{esc(g['denetim_ozeti'])}</p>" if g.get("denetim_ozeti") else "")
                     + (f"<p class='small'>{esc(g['hata'])}</p>" if g.get("hata") else "")
                     + f"<ul class='versions' aria-label='Sürümler'>{''.join(vlist)}</ul></li>")
    if not groups:
        lst = "<p class='empty'>Henüz rapor yok. Raporlar, koşu klasöründe sürüm kaydı veya reports/ altında yayın oluştuğunda listelenir.</p>"
    elif not shown:
        lst = "<p class='empty'>Filtreye uyan rapor yok.</p>"
    else:
        lst = f"<ol class='archive'>{''.join(items)}</ol>"
    counts = [badge(f"{len(groups)} araştırma")] + [badge(f"{v}: {sum(1 for g in groups if g['tur'] == k)}") for k, v in archive.KINDS.items()]
    body = filters + f"<p class='small muted' role='status'>{len(shown)} kayıt gösteriliyor.</p>" + lst
    return layout("Rapor arşivi", body, "arsiv", "Pilot, taslak ve tamamlanmış raporlar. Düzeltmeler aynı araştırmanın sürümleri "
                  "olarak listelenir; yeni sürüm eskisinin üzerine yazılmaz.", counts, st)


def view_reader(st: Store, key: str | None, surum: str | None, ozet_saved: bool = False) -> bytes:
    groups = st.archive()
    if not key:
        g0 = next((g for g in groups if g.get("guncel")), None)
        if not g0:
            return layout("Rapor okuyucu", "<p class='empty'>Okunacak rapor yok.</p>", "arsiv", "", None, st)
        key = g0["anahtar"]
    found = archive.find(st.work, st.reports, key, surum)
    if not found:
        return layout("Rapor okuyucu", "<p class='empty'>Bu kayıt veya sürüm bulunamadı.</p><p><a href='/arsiv'>Rapor arşivine dön</a></p>",
                      "arsiv", "", None, st)
    g, v = found
    f = archive.resolve(st.work, st.reports, v)
    runs = st.runs()
    run = _run_for_key(runs, key)
    ordered_runs = sorted(runs or (), key=lambda r: (r["run_date"], r["id"]))
    day_num = next((i for i, r in enumerate(ordered_runs, 1) if run and r["id"] == run["id"]), None)
    strip_html = _day_strip_html(st, runs, groups, run["id"] if run else None, "rapor") if runs else ""
    is_cur = v.get("surum") == (g.get("guncel") or {}).get("surum")
    status = [badge(archive.KINDS.get(g["tur"], g["tur"])), badge("Sürüm " + v["surum"]),
              badge("Güncel sürüm", "ok") if is_cur
              else badge("Taslak; güncel sürüm yayımlanmış rapordur", "warn") if (g.get("guncel") or {}).get("yayin") and not v.get("yayin")
              else badge("Eski sürüm", "warn")]
    stat_items = []
    if g.get("aciklama"):
        stat_items.append(f"<div><dt>Durum</dt><dd>{esc(g['aciklama'])}</dd></div>")
    if g.get("denetim_ozeti"):
        stat_items.append(f"<div><dt>Denetim</dt><dd>{esc(g['denetim_ozeti'])}</dd></div>")
    if v.get("denetim"):
        stat_items.append(f"<div><dt>Bu sürüm</dt><dd>{esc(v['denetim'])}</dd></div>")
    doc_status = f"<dl class='doc-status'>{''.join(stat_items)}</dl>" if stat_items else ""
    rel = [f"<a href='/w/{quote(f.parent.name)}/{quote(name)}'>{esc(name)}</a>" for name in (v.get("ilgili") or [])
           if v["kaynak"] == "w" and (f.parent / name).is_file()]
    ret_url = f"/rapor/{quote(key)}" + (f"?surum={quote(surum)}" if surum else "")
    studio_body = _studio_html(st, run, g, v, day_num, primary_download=True, ozet_saved=ozet_saved, return_to=ret_url)
    body = (strip_html + doc_status + studio_body
            + "<p class='small' style='margin-top:var(--s4)'><a class='link-more' href='/arsiv'>Arşive dön</a></p>"
            "<details class='tech'><summary>Dosya ayrıntıları</summary><dl class='facts'>"
            f"<dt>Kayıt</dt><dd><code>{esc(key)}</code></dd><dt>Dosya</dt><dd><code>{esc(v['yol'])}</code></dd>"
            + (f"<dt>Sürüm kaydı</dt><dd>{esc(g['teknik_not'])}</dd>" if g.get("teknik_not") else "")
            + f"<dt>Sürüm durumu</dt><dd>{esc(v.get('durum') or '—')}</dd>"
            f"<dt>Son değişiklik</dt><dd>{local_time(datetime.fromtimestamp(f.stat().st_mtime, timezone.utc))}</dd>"
            + (f"<dt>İlgili dosyalar</dt><dd>{', '.join(rel)}</dd>" if rel else "") + "</dl></details>")
    return layout("Rapor okuyucu", body, "arsiv", esc(g["baslik"]), status, st)


class Handler(BaseHTTPRequestHandler):
    reports: Path
    work: Path
    plans: Path
    db_path: Path
    raw: Path | None = None
    notes: Path | None = None
    port: int = 8765

    def _cookie_palette(self) -> str:
        raw = self.headers.get("Cookie", "")
        for part in raw.split(";"):
            k, _, v = part.strip().partition("=")
            if k == "ybs_tema" and v in PALETTE_IDS:
                return v
        return "odak"

    @property
    def store(self) -> Store:
        return Store(self.reports, self.work, self.plans, self.db_path, self.raw, self.notes,
                     palette=self._cookie_palette(), req_path=self.path)

    def _send(self, code: int, content: bytes, ctype: str = "text/html; charset=utf-8", extra: dict | None = None,
              csp: str | None = None) -> None:
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Content-Security-Policy", csp or ("default-src 'none'; style-src 'unsafe-inline'; img-src 'self' data:; "
                                                           "base-uri 'none'; form-action 'self'; frame-ancestors 'none'"))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "same-origin")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-YBS-Panel", f"surum={PANEL_VERSION}; baslangic={STARTED.isoformat(timespec='seconds')}; pid={os.getpid()}")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(content)

    def _redirect(self, location: str) -> None:
        self._send(303, b"", extra={"Location": location})

    def _allowed_hosts(self) -> set[str]:
        return {f"127.0.0.1:{self.port}", f"localhost:{self.port}", f"[::1]:{self.port}"}

    def do_GET(self) -> None:  # noqa: N802
        u = urlparse(self.path)
        path, qs = unquote(u.path), parse_qs(u.query)

        def one(k: str) -> str:
            return (qs.get(k) or [""])[0][:200]
        flash = one("mesaj") or None
        st = self.store
        st.planstore.ensure_initial()
        try:
            if path == "/":
                graw = one("gun")
                gun_id = int(graw) if graw.isdigit() else None
                return self._send(200, view_today(st, flash=flash, gun=gun_id, ozet_saved=one("ozet") == "kaydedildi"))
            if path == "/tema":
                pal = one("palet") if one("palet") in PALETTE_IDS else "odak"
                geri = one("geri")
                loc = geri if geri.startswith("/") and not geri.startswith("//") else "/"
                return self._send(303, b"", extra={
                    "Location": loc,
                    "Set-Cookie": f"ybs_tema={pal}; Path=/; SameSite=Lax; HttpOnly; Max-Age=31536000",
                })
            if path in ("/bugun", "/bugun/"):                 # eski bağlantı: tek günlük görünüme
                return self._redirect("/")
            if path in ("/defter", "/defter/"):
                return self._send(200, view_notebook(st, one("f")))
            if path in ("/kaynaklar", "/kaynaklar/"):
                return self._sources_index(st)
            m = re.fullmatch(r"/kaynaklar/(\d{1,6})/?", path)
            if m:
                return self._send(*view_sources(st, int(m.group(1)), list_state(one)))
            m = re.fullmatch(r"/kaynaklar/(\d{1,6})/(A\d{1,4})", path)
            if m:
                code, page = view_source(st, int(m.group(1)), m.group(2), saved=one("not") == "kaydedildi",
                                         state=list_state(one))
                return self._send(code, page, csp=READER_CSP)
            m = re.fullmatch(r"/kaynaklar/(\d{1,6})/(A\d{1,4})/pdf", path)
            if m:
                return self._pdf(st, int(m.group(1)), m.group(2), one("indir") == "1")
            if path in ("/plan", "/plan/"):
                return self._send(200, view_plan(st, one("donem") or None, flash))
            if path in ("/arsiv", "/arsiv/"):
                return self._send(200, view_archive(st, one("q"), one("tur") if one("tur") in archive.KINDS else ""))
            if path == "/rapor" or path.startswith("/rapor/"):
                key = path[len("/rapor/"):].strip("/") if path.startswith("/rapor/") else ""
                return self._send(200, view_reader(st, key or None, one("surum") or None, ozet_saved=one("ozet") == "kaydedildi"))
            m = re.fullmatch(r"/donem/(D\d{2,3})/konu/yeni", path)
            if m:
                return self._send(200, view_topic_form(st, m.group(1), None))
            m = re.fullmatch(r"/donem/(D\d{2,3})/konu/([A-Za-z0-9-]{1,90})/duzenle", path)
            if m:
                return self._send(200, view_topic_form(st, m.group(1), m.group(2)))
        except StoreError as exc:
            return self._send(404, layout("Bulunamadı", f"<p>{esc(exc)}</p><p><a href='/plan'>Konu planına dön</a></p>", st=st))
        if path.startswith("/indir/"):
            return self._download(path[len("/indir/"):])
        for prefix, base in (("/r/", self.reports), ("/w/", self.work), ("/p/", self.plans)):
            if path.startswith(prefix):
                return self._browse(prefix, base, path[len(prefix):])
        self._send(404, layout("Bulunamadı", "<p>Bu adreste sayfa yok. <a href='/'>Ana ekrana dönün.</a></p>", st=st))

    def _check_post(self) -> tuple[dict | None, str | None]:
        """Yerel istek denetimleri. Yalnız CSRF belirteci geçersizse form yine döner (hata ile): çağıran hiçbir şey yazmaz,
        yalnız kullanıcının metnini korumak için kullanabilir."""
        if self.headers.get("Host", "") not in self._allowed_hosts():
            return None, "Host başlığı yerel panel adresi değil."
        allowed_origins = {f"http://{h}" for h in self._allowed_hosts()}
        origin = self.headers.get("Origin")
        if origin:
            if origin not in allowed_origins:
                return None, "İstek başka bir kökenden geldi."
        else:
            ref = self.headers.get("Referer", "")
            if not any(ref.startswith(o + "/") for o in allowed_origins):
                return None, "İsteğin kökeni doğrulanamadı (Origin ve Referer yok)."
        if (self.headers.get("Content-Type") or "").split(";")[0].strip() != "application/x-www-form-urlencoded":
            return None, "Desteklenmeyen form biçimi."
        try:
            n = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            return None, "Geçersiz istek boyutu."
        if n < 0 or n > MAX_BODY:
            return None, "Form çok büyük."
        raw = self.rfile.read(n).decode("utf-8", errors="replace")
        form = {k: v[0] for k, v in parse_qs(raw, keep_blank_values=True).items()}
        if not hmac.compare_digest(form.get("csrf", ""), csrf_token()):
            return form, CSRF_ERROR
        return form, None

    def _sources_index(self, st: Store) -> None:
        runs = st.runs()
        if runs:
            sel = st.selection(today_ist())
            run = _today_run(runs, sel if sel and "hata" not in sel else None, today_ist()) or runs[0]
            return self._redirect(f"/kaynaklar/{run['id']}")
        msg = ("Koşu kayıtları okunamadı, veritabanı yok veya açılamadı." if runs is None
               else "Henüz kayıtlı koşu yok. Kaynak listesi bir koşu tarandıktan sonra burada görünür.")
        return self._send(200, layout("Kaynaklar", f"<p class='empty'>{msg}</p>", "kaynaklar", st=st))

    def _pdf(self, st: Store, run_id: int, aday: str, download: bool) -> None:
        """Yalnız sources.pdf_status ile doğrulanmış tek PDF; yol URL'den değil kaynak kaydından gelir."""
        run, d = _run_or_404(st, run_id)
        rec = next((r for r in srcmod.load(d, st.raw)["kayitlar"] if r["aday_no"] == aday), None) if d else None
        pdf = (rec or {}).get("pdf") or {}
        if not pdf.get("uygun") or not pdf.get("yol"):
            reason = pdf.get("neden") or "Bu koşuda bu aday yok."
            return self._send(404, layout("PDF açılamıyor", f"<div class='note err' role='alert'><p><strong>PDF açılamıyor.</strong> "
                                                            f"{esc(reason)}</p></div><p><a href='/kaynaklar/{run_id}/{esc(aday)}'>"
                                                            "Makale sayfasına dön</a></p>", "kaynaklar", st=st))
        data = pdf["yol"].read_bytes()
        doi = re.sub(r"[^A-Za-z0-9._-]+", "_", rec.get("doi") or "")[:60]
        name = f"kosu{run_id}_{aday}" + (f"_{doi}" if doi else "") + ".pdf"
        disp = ("attachment" if download else "inline") + f"; filename=\"{name}\""
        self._send(200, data, "application/pdf", {"Content-Disposition": disp, "X-Frame-Options": "SAMEORIGIN"},
                   csp="default-src 'none'; frame-ancestors 'self'")

    def _list_state(self) -> dict:
        """POST adresindeki liste durumu (geri dönüş ve önceki/sonraki aynı filtrede kalsın)."""
        q = parse_qs(urlparse(self.path).query)
        return list_state(lambda k: (q.get(k) or [""])[0][:200])

    def _post_note(self, st: Store, run_id: int, aday: str, form: dict) -> None:
        run, d = _run_or_404(st, run_id)
        rec = next((r for r in srcmod.load(d, st.raw, check_pdf=False)["kayitlar"] if r["aday_no"] == aday), None) if d else None
        if not run or not rec:
            return self._send(404, layout("Kaynak bulunamadı", "<p class='empty'>Bu koşuda bu aday kimliği yok; not kaydedilmedi.</p>",
                                          "kaynaklar", st=st))
        text = form.get("metin", "")
        try:
            rev = int(form.get("rev", "-1"))
        except ValueError:
            rev = -1
        try:
            st.notes.save(run_id, aday, text, rev, rec["baslik"])
        except (NoteError, OSError) as exc:
            msg = str(exc) if isinstance(exc, NoteError) else f"Dosya yazılamadı ({exc.__class__.__name__})."
            code, page = view_source(st, run_id, aday, text=text, error=msg, rev=rev, state=self._list_state())
            return self._send(code if isinstance(exc, NoteError) else 500, page, csp=READER_CSP)
        return self._redirect(f"/kaynaklar/{run_id}/{aday}{list_qs(self._list_state(), **{'not': 'kaydedildi'})}#not")

    def _note_csrf_recovery(self, st: Store, run_id: int, aday: str, form: dict) -> None:
        """Eskimiş belirteçli not formu: hiçbir dosyaya yazmadan aynı makale sayfasını 403 ile, gönderilen metin, gönderilen
        revizyon ve yeni belirteçle yeniden çizer. Yeniden gönderim normal doğrulama ve revizyon kontrolünden geçer."""
        try:
            rev = int(form.get("rev", "-1"))
        except ValueError:
            rev = -1
        code, page = view_source(st, run_id, aday, text=form.get("metin", ""), rev=rev, code=403, state=self._list_state(),
                                 error="Form belirteci eskimiş (panel yeniden başlatılmış olabilir); hiçbir şey kaydedilmedi. "
                                       "Kaydetmek için Notu kaydet düğmesine yeniden basın.")
        return self._send(code, page, csp=READER_CSP)

    def do_POST(self) -> None:  # noqa: N802
        path = unquote(urlparse(self.path).path)
        form, err = self._check_post()
        st = self.store
        m = re.fullmatch(r"/kaynaklar/(\d{1,6})/(A\d{1,4})/not", path)
        if m and err == CSRF_ERROR and form is not None:
            return self._note_csrf_recovery(st, int(m.group(1)), m.group(2), form)
        if err:
            return self._send(403, layout("İstek reddedildi", f"<div class='note err' role='alert'><p><strong>{esc(err)}</strong></p></div>"
                                                              "<p><a href='/plan'>Konu planına dön</a></p>", st=st))
        m = re.fullmatch(r"/kaynaklar/(\d{1,6})/(A\d{1,4})/not", path)
        if m:
            return self._post_note(st, int(m.group(1)), m.group(2), form)
        m = re.fullmatch(r"/ozet/(\d{1,6})", path)
        if m:
            run_id = int(m.group(1))
            run = st.run(run_id)
            if not run:
                return self._send(404, layout("Koşu bulunamadı", "<p class='empty'>Bu koşu bulunamadı; özet kaydedilmedi.</p>", "home", st=st))
            text = form.get("metin", "")
            try:
                rev = int(form.get("rev", "-1"))
            except ValueError:
                rev = -1
            try:
                st.notes.save(run_id, "OZET", text, rev, run["title"])
            except (NoteError, OSError) as exc:
                msg = str(exc) if isinstance(exc, NoteError) else f"Dosya yazılamadı ({exc.__class__.__name__})."
                code = 409 if "değişti" in msg else (400 if isinstance(exc, NoteError) else 500)
                return self._send(code, layout("Özet kaydedilemedi", f"<div class='note err' role='alert'><p><strong>{esc(msg)}</strong></p></div>"
                                                                     "<p><a href='/'>Bugüne dön</a></p>", "home", st=st))
            geri = form.get("geri", "/")
            loc = geri if geri.startswith("/") and not geri.startswith("//") else "/"
            sep = "&" if "?" in loc else "?"
            return self._redirect(f"{loc}{sep}ozet=kaydedildi#feynman-ozet")
        m = re.fullmatch(r"/durum/(\d{1,6})", path)
        if m:
            run_id = int(m.group(1))
            run = st.run(run_id)
            if not run:
                return self._send(404, layout("Koşu bulunamadı", "<p class='empty'>Bu koşu bulunamadı.</p>", "home", st=st))
            durum = form.get("durum", "")
            if durum not in ("", "okudum", "tekrar"):
                return self._send(400, layout("Geçersiz durum", "<p class='empty'>Geçersiz öğrenme durumu.</p>", "home", st=st))
            try:
                rev = int(form.get("rev", "-1"))
            except ValueError:
                rev = -1
            try:
                st.notes.save(run_id, "DURUM", durum, rev, run["title"])
            except (NoteError, OSError) as exc:
                msg = str(exc) if isinstance(exc, NoteError) else f"Dosya yazılamadı ({exc.__class__.__name__})."
                code = 409 if "değişti" in msg else (400 if isinstance(exc, NoteError) else 500)
                return self._send(code, layout("Durum kaydedilemedi", f"<div class='note err' role='alert'><p><strong>{esc(msg)}</strong></p></div>"
                                                                      "<p><a href='/'>Bugüne dön</a></p>", "home", st=st))
            geri = form.get("geri", "/")
            loc = geri if geri.startswith("/") and not geri.startswith("//") else "/"
            return self._redirect(loc)
        areas = st.profile_areas()
        ps = st.planstore
        try:
            rev = int(form.get("rev", "-1"))
        except ValueError:
            rev = -1
        try:
            if path == "/donem/yeni":
                d = ps.create_period(form.get("ad", ""))
                return self._redirect(f"/plan?donem={d['id']}&mesaj=donem")
            m = re.fullmatch(r"/donem/(D\d{2,3})/konu/ekle", path)
            if m:
                try:
                    k = ps.add_topic(m.group(1), form, areas, rev)
                except StoreError as exc:
                    if not exc.fields:
                        raise
                    return self._send(400, view_topic_form(st, m.group(1), None, form, exc.fields, str(exc)))
                return self._redirect(f"/plan?donem={m.group(1)}&mesaj=eklendi#{quote(k['id'])}")
            m = re.fullmatch(r"/donem/(D\d{2,3})/konu/([A-Za-z0-9-]{1,90})/duzenle", path)
            if m:
                try:
                    ps.update_topic(m.group(1), m.group(2), form, areas, rev)
                except StoreError as exc:
                    return self._send(400, view_topic_form(st, m.group(1), m.group(2), form, exc.fields, str(exc)))
                return self._redirect(f"/plan?donem={m.group(1)}&mesaj=guncellendi#{quote(m.group(2))}")
            m = re.fullmatch(r"/donem/(D\d{2,3})/konu/([A-Za-z0-9-]{1,90})/tasi", path)
            if m:
                ps.move_topic(m.group(1), m.group(2), form.get("yon", ""), rev)
                return self._redirect(f"/plan?donem={m.group(1)}&mesaj=tasindi#{quote(m.group(2))}")
            m = re.fullmatch(r"/donem/(D\d{2,3})/onayla", path)
            if m:
                ps.approve(m.group(1), rev, form.get("onay") == "evet")
                return self._redirect(f"/plan?donem={m.group(1)}&mesaj=onay")
        except StoreError as exc:
            if path == "/donem/yeni" and exc.fields:
                return self._send(400, layout("Konu planı", new_period_form(form.get("ad", ""), exc.fields.get("ad", "")),
                                              "plan", "", None, st))
            return self._send(409 if "değişti" in str(exc) else 400,
                              layout("Kaydedilmedi", f"<div class='note err' role='alert'><p><strong>{esc(exc)}</strong></p></div>"
                                                     "<p><a href='/plan'>Konu planına dön</a></p>", "plan", st=st))
        self._send(404, layout("Bulunamadı", "<p>Bu adreste işlem yok.</p>", st=st))

    def _download(self, rel: str) -> None:
        kind, _, rest = rel.partition("/")
        if kind == "r":
            base, rel = self.reports, rest
        elif kind == "w":
            base, rel = self.work, rest
        else:
            base = self.work  # eski biçim: /indir/<koşu>/<dosya>
        target = (base / rel).resolve()
        if not target.is_relative_to(base.resolve()) or target.suffix != ".md" or not target.is_file():
            return self._send(404, layout("Bulunamadı", "<p>İndirilecek dosya yok.</p>", st=self.store))
        self._send(200, target.read_bytes(), "text/markdown; charset=utf-8",
                   {"Content-Disposition": f"attachment; filename=\"{target.name}\""})

    def _browse(self, prefix: str, base: Path, rel: str) -> None:
        target = (base / rel).resolve()
        st = self.store
        if not target.is_relative_to(base.resolve()):
            return self._send(403, layout("Erişim yok", "<p>Bu yol panel klasörlerinin dışında.</p>", st=st))
        active = {"/w/": "files"}.get(prefix, "")
        if target.is_dir():
            items = "".join(
                f"<li><a href='{prefix}{quote(p.relative_to(base).as_posix())}'>{esc(p.name)}{'/' if p.is_dir() else ''}</a></li>"
                for p in sorted(target.iterdir()) if (p.is_dir() or p.suffix in TEXT_SUFFIXES) and not p.name.startswith("."))
            return self._send(200, layout(target.name, f"<ul class='files'>{items or '<li class=empty>Klasör boş.</li>'}</ul>",
                                          active, f"Klasör: <code>{esc(prefix)}{esc(rel)}</code>", None, st))
        if target.is_file() and target.suffix in TEXT_SUFFIXES:
            text = target.read_text(encoding="utf-8", errors="replace")
            body = (f"<article class='doc'>{render_markdown(text)[0]}</article>" if target.suffix == ".md"
                    else f"<pre>{esc(text)}</pre>")
            return self._send(200, layout(target.name, body, active, f"Dosya: <code>{esc(prefix)}{esc(rel)}</code>", None, st))
        self._send(404, layout("Bulunamadı", "<p>Bu adreste dosya yok.</p>", st=st))

    def log_message(self, fmt, *args):  # sessiz
        pass


class ExclusiveServer(ThreadingHTTPServer):
    """Port paylaşımını kapatır (Windows'ta SO_REUSEADDR ikinci sürecin aynı porta bağlanmasına izin verir)."""
    allow_reuse_address = False

    def server_bind(self):
        if sys.platform == "win32" and hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


def is_loopback(host: str) -> bool:
    if host == "localhost":
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def main(argv: list[str] | None = None) -> int:
    root = _root()
    cfg = _settings(root)
    panel = cfg.get("panel", {})
    paths = cfg.get("paths", {})
    ap = argparse.ArgumentParser(prog="ybs-panel")
    ap.add_argument("--host", default=panel.get("host", "127.0.0.1"))
    ap.add_argument("--port", type=int, default=int(os.environ.get("YBS_PANEL_PORT") or panel.get("port", 8765)))
    args = ap.parse_args(argv)
    if not is_loopback(args.host):
        print(f"Panel yalnız yerel arayüzde çalışır (127.0.0.1, ::1, localhost). İstenen: {args.host}")
        return 2
    Handler.reports = root / paths.get("reports", "reports")
    Handler.work = root / paths.get("work", "work")
    Handler.plans = root / paths.get("plans", "plans")
    Handler.db_path = root / paths.get("state_db", "state/ybs.sqlite3")
    Handler.raw = root / paths.get("raw", "raw")
    Handler.notes = root / panel.get("notes", "panel_notlari")
    protected = [Handler.raw, Handler.reports, Handler.work, root / paths.get("wiki", "wiki"), Handler.db_path.parent]
    if any(Handler.notes.resolve().is_relative_to(p.resolve()) or p.resolve().is_relative_to(Handler.notes.resolve())
           for p in protected):
        print(f"Not klasörü araştırma klasörleriyle çakışıyor: {Handler.notes}. [panel] notes ayarını değiştirin.")
        return 2
    Handler.port = args.port
    try:
        srv = ExclusiveServer((args.host, args.port), Handler)
    except OSError as exc:
        print(f"Port {args.port} kullanımda ({exc}). Muhtemelen başka bir panel açık: onu kapatın veya --port ile başka port seçin.")
        return 1
    created = PlanStore(Handler.plans).ensure_initial()
    if created:
        print(f"İlk dönem oluşturuldu: plans/donemler/{created['id']}.json (kaynak: plan_15gun.toml, değiştirilmedi)")
    print(f"Panel sürümü {PANEL_VERSION}: http://{args.host}:{args.port}  (proje: {root}; Ctrl+C ile durdur)")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0
