"""Tek istekli OpenRouter Chat Completions; otomatik tekrar/göç/anahtar kaydı yok."""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import sqlite3
from copy import deepcopy
from decimal import Decimal, InvalidOperation
from pathlib import Path
from urllib import request
from urllib.error import HTTPError

from .. import budget, tokencheck
from .base import LLMProvider, ProviderError, Result, Task
from .manual import DATA_NOTICE

ENDPOINT = 'https://openrouter.ai/api/v1/chat/completions'
MAX_RESPONSE_BYTES = 2_000_000


class NoRedirect(request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise HTTPError(req.full_url, code, 'Yönlendirme engellendi.', headers, fp)


def _positive_int(value) -> bool:
    return type(value) is int and value > 0


def _token_count(value):
    return value if type(value) is int and value >= 0 else None


def _cost(value):
    if isinstance(value, bool) or not isinstance(value, (int, Decimal)):
        return None
    try:
        cost = Decimal(value)
        return cost if cost.is_finite() and cost >= 0 else None
    except (InvalidOperation, ValueError):
        return None


def chat_messages(task: Task) -> list[dict]:
    """HTTP gövdesine giden mesajların tek kaynağı (ön kontrol ve plan aynı listeyi sayar)."""
    return [{'role': 'system', 'content': task.system + '\n\n' + DATA_NOTICE},
            {'role': 'user', 'content': task.user}]


RESULT_PREFIX = 'llm_cagri_sonucu:'
TRUNCATED_SUFFIX = '.KESIK_INCELEME_GEREKIR.md'
TRUNCATED_HEADER = ('<!-- KESİK — İNCELEME GEREKİR: finish_reason=length (max_tokens sınırı). Bu metin sentez '
                    'çıktısı DEĞİLDİR; atıf denetimi, denetim, yayın veya aşama ilerletme için kullanılamaz. -->\n')
REJECTED_SUFFIX = '.SAGLAYICI_RED_INCELEME_GEREKIR.md'
REJECTED_HEADER = ('<!-- SAĞLAYICI REDDİ — İNCELEME GEREKİR: doğrulama hataları: {kodlar}; finish_reason={finish}; '
                   'prompt_tokens={tin}; completion_tokens={tout}. Bu metin sentez veya denetim çıktısı DEĞİLDİR; '
                   'atıf denetimi, denetim, yayın veya aşama ilerletme için kullanılamaz. -->\n')
ENDPOINT_NOTE = 'istekte kısıtlandı, yanıttan doğrulanmadı'


def _validation_codes(status, cost_overrun, decoded, single, has_text, message, model, usage,
                      tin, tout, context, maximum, finish) -> list[str]:
    """Yanıt doğrulama hata kodları (metin içermez). Boş liste = yayımlanabilir yanıt."""
    codes = []
    if status != 'tamamlandi':
        codes.append('maliyet_alani_eksik_veya_gecersiz')
    if cost_overrun:
        codes.append('maliyet_rezervasyonu_asti')
    if decoded.get('error') is not None:
        codes.append('hata_alani_var')
    if not single:
        codes.append('tek_choice_yok')
    if decoded.get('model') != model:
        codes.append('model_uyusmazligi')
    if any(usage.get(k) is not None and _token_count(usage[k]) is None for k in ('prompt_tokens', 'completion_tokens')):
        codes.append('gecersiz_token_degeri')
    if not has_text:
        codes.append('icerik_yok_veya_bos')
    if message.get('role') != 'assistant':
        codes.append('rol_assistant_degil')
    if tin is not None and tin > context:
        codes.append('girdi_token_baglami_asti')
    if tout is not None and tout > maximum:
        codes.append('cikti_token_ust_siniri_asildi')
    if finish == 'length':
        codes.append('finish_reason_length')
    elif finish != 'stop':
        codes.append('finish_reason_beklenmeyen')
    return codes


def _reasoning_tokens(usage: dict):
    details = usage.get('completion_tokens_details')
    return _token_count(details.get('reasoning_tokens')) if isinstance(details, dict) else None


def _write_draft(path: Path, body: str) -> str | None:
    """İnceleme taslağını üzerine yazmadan oluşturur. Başarısızlık (mevcut dosya dahil) asıl reddi maskelemez:
    None döner, çağıran özgün ProviderError'ı fırlatır."""
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('x', encoding='utf-8') as stream:
            stream.write(body)
    except OSError:
        return None
    return path.name


def _short_str(value, key: str, limit: int = 200):
    if not isinstance(value, str) or not value or len(value) > limit or key in value:
        return None
    return value


def record_result(conn, call_id: int, decoded: dict, data: bytes, key: str, extra: dict | None = None) -> None:
    """Ayrıştırılmış yanıtın denetlenebilir özeti -> meta('llm_cagri_sonucu:<id>'); şema değişmez.
    Ham usage.cost Decimal metni olarak AYNEN saklanır (defterdeki yukarı yuvarlanmış mikro-USD'den ayrı).
    Anahtar, HTTP başlıkları, mesaj içeriği ve ham yanıt saklanmaz. Hizmet veren endpoint yanıt şemasında
    belgelenmediği için doğrulanmış sayılmaz."""
    usage = decoded.get('usage') if isinstance(decoded.get('usage'), dict) else {}
    raw_cost = usage.get('cost')
    choices = decoded.get('choices')
    choice = choices[0] if isinstance(choices, list) and len(choices) == 1 and isinstance(choices[0], dict) else {}
    try:
        only = json.loads(data).get('provider', {}).get('only')
    except (ValueError, AttributeError):
        only = None
    rec = {
        'ham_usage_cost': (str(raw_cost) if isinstance(raw_cost, (int, Decimal)) and not isinstance(raw_cost, bool)
                           else None),
        'yanit_model': _short_str(decoded.get('model'), key),
        'finish_reason': _short_str(choice.get('finish_reason'), key, 50),
        'prompt_tokens': _token_count(usage.get('prompt_tokens')),
        'completion_tokens': _token_count(usage.get('completion_tokens')),
        'total_tokens': _token_count(usage.get('total_tokens')),
        'generation_id': _short_str(decoded.get('id'), key),
        'endpoint': {'istek_kisiti': only if isinstance(only, list) else None,
                     'durum': ENDPOINT_NOTE if only else 'istekte endpoint kısıtı yok; yanıttan doğrulanmadı'},
        'istek_govdesi_sha256': hashlib.sha256(data).hexdigest(),
    }
    if extra:   # yalnız kodlar, sayılar ve dosya adı (run() üretir); mesaj/akıl yürütme metni değil
        rec.update(extra)
    try:
        conn.execute('INSERT INTO meta(key, value) VALUES (?, ?)',
                     (f'{RESULT_PREFIX}{call_id}', json.dumps(rec, ensure_ascii=False, sort_keys=True)))
        conn.commit()
    except sqlite3.Error:
        if conn.in_transaction:
            conn.rollback()
        raise ProviderError('Çağrı sonucu kaydı yazılamadı; maliyet defterde kayıtlı, çıktı yazılmadı.') from None


def _price_cap(value: Decimal) -> float:
    cap = float(value)
    if not math.isfinite(cap):
        raise ProviderError('Fiyat tavanı HTTP JSON sayısı olarak temsil edilemiyor.')
    # JSON float dönüşümü doğrulanmış Decimal tavanını yukarı yuvarlamasın.
    if Decimal(str(cap)) > value:
        cap = math.nextafter(cap, 0.0)
    return cap


def build_request(llm_cfg: dict, budget_cfg: dict, task: Task):
    """İstek gövdesinin TEK üretim yolu: ağ, anahtar, DB, kilit veya dosya kullanmaz. _prepare ve plan aynı
    fonksiyonu çağırır; böylece plan modunda hesaplanan gövde hash'i gönderilecek gövdeyle aynıdır.
    Dönüş: (model, context, max_tokens, timeout, data)."""
    model = llm_cfg.get('roles', {}).get(str(task.role), {}).get('model', '')
    # Router/variant/preset yerine doğrulanabilir tek model kimliği.
    if not isinstance(model, str) or not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+', model):
        raise ProviderError('Rol için açık bir sağlayıcı/model kimliği gerekli.')
    if model.startswith('openrouter/'):
        raise ProviderError('Otomatik model yönlendirmesi desteklenmiyor.')
    pricing = llm_cfg.get('pricing', {}).get(model, {})
    context = pricing.get('context_window_tokens')
    if (not pricing.get('dogrulama') or not pricing.get('context_verification')
            or pricing.get('text_only_pricing_verified') is not True or not _positive_int(context)):
        raise ProviderError('Doğrulanmış metin fiyatı ve model bağlam üst sınırı gerekli.')
    pin, pout, _ = budget.pricing_for(budget_cfg, model)
    if not pin.is_finite() or not pout.is_finite():
        raise ProviderError('Model fiyatları sonlu olmalı.')
    maximum = llm_cfg.get('max_tokens')
    timeout = llm_cfg.get('timeout_seconds')
    if (not _positive_int(maximum) or maximum >= context or isinstance(timeout, bool)
            or not isinstance(timeout, (int, float)) or not math.isfinite(timeout) or timeout <= 0):
        raise ProviderError('Geçerli timeout_seconds ve max_tokens gerekli.')
    messages = chat_messages(task)
    # Zorunlu ön kontrol: anahtar okunmadan, istek kilidi ve bütçe rezervasyonundan önce.
    check = tokencheck.gate(llm_cfg, model, messages, max_tokens=maximum, context=context)
    if not check.ok:
        raise ProviderError('Token/bağlam ön kontrolü geçmedi; gerçek gönderim yapılmadı: ' + check.gerekce)
    max_price = {'prompt': _price_cap(pin), 'completion': _price_cap(pout), 'request': 0}
    if check.politika == tokencheck.POLICY:
        # Ayrı, açıkça seçilmiş politika: tek endpoint (provider.only, fallback yok) + belgelenmiş
        # sıkıştırma kapatma alanı. Belgelenmemiş 'transforms' alanı gönderilmez. docs/baglam-politikasi.md
        pol, _ = tokencheck.provider_side_policy(llm_cfg, model)
        payload = {'model': model, 'stream': False, 'max_tokens': maximum, 'messages': messages,
                   'plugins': [{'id': 'context-compression', 'enabled': False}],
                   'provider': {'only': [pol.endpoint], 'allow_fallbacks': False, 'require_parameters': True,
                                'max_price': max_price}}
    else:
        payload = {'model': model, 'stream': False, 'max_tokens': maximum,
                   'messages': messages,
                   'transforms': [], 'plugins': [],
                   'provider': {'allow_fallbacks': False, 'require_parameters': True,
                                'max_price': max_price}}
    data = json.dumps(payload, ensure_ascii=False, sort_keys=True, allow_nan=False).encode('utf-8')
    return model, context, maximum, timeout, data


class OpenRouterProvider(LLMProvider):
    name = 'openrouter'

    def __init__(self, llm_cfg: dict, *, conn=None, budget_cfg=None, run_id=None,
                 expected_body_sha256: str | None = None):
        super().__init__(deepcopy(llm_cfg))
        self.conn = conn
        self.run_id = run_id
        self.budget_cfg = deepcopy(budget_cfg)
        # İsteğe bağlı: verilirse gövde hash'i anahtar okunmadan, kilit ve rezervasyondan ÖNCE doğrulanır.
        self.expected_body_sha256 = expected_body_sha256

    def _prepare(self, task: Task, packet_dir: Path):
        if self.cfg.get('allow_paid_calls') is not True:
            raise ProviderError('allow_paid_calls kapalı; OpenRouter çağrısı yapılmaz.')
        if (self.conn is None or type(self.run_id) is not int or not self.budget_cfg
                or self.budget_cfg.get('llm') != self.cfg):
            raise ProviderError('Açık ve tutarlı bütçe bağlantısı/ayarları/run_id gerekli.')
        if self.conn.in_transaction:
            raise ProviderError('Önce açık DB işlemini sonuçlandırın.')
        try:
            row = self.conn.execute('SELECT work_dir FROM runs WHERE id=?', (self.run_id,)).fetchone()
            self.conn.execute('SELECT id FROM llm_calls LIMIT 0')
        except sqlite3.Error:
            raise ProviderError('Hazır v3 bütçe defteri gerekli; otomatik göç yapılmaz.') from None
        if row is None:
            raise ProviderError('Araştırma koşusu bulunamadı.')
        root = Path(row['work_dir']).resolve()
        output, packet = task.output_path.resolve(), packet_dir.resolve()
        if (not root.is_dir() or not output.is_relative_to(root) or output == root
                or not packet.is_relative_to(root) or output.exists()):
            raise ProviderError('Yeni çıktı ve paket yolu koşunun çalışma alanında olmalı.')
        model, context, maximum, timeout, data = build_request(self.cfg, self.budget_cfg, task)
        return root, output, model, context, maximum, timeout, data

    def run(self, task: Task, packet_dir: Path) -> Result:
        root, output, model, context, maximum, timeout, data = self._prepare(task, packet_dir)
        if self.expected_body_sha256 is not None and hashlib.sha256(data).hexdigest() != self.expected_body_sha256:
            raise ProviderError('İstek gövdesi beklenen SHA-256 ile eşleşmiyor; anahtar okunmadı, gönderilmedi.')
        env_name = self.cfg.get('api_key_env', '')
        if not isinstance(env_name, str) or not env_name:
            raise ProviderError('API anahtarı ortam değişkeninin adı gerekli.')
        key = os.environ.get(env_name, '')
        if not key or not re.fullmatch(r'[!-~]+', key):
            raise ProviderError('API anahtarı ortam değişkeninde yok veya biçimi geçersiz.')
        if key in data.decode('utf-8'):
            raise ProviderError('Gizli anahtar istek içeriğinde bulundu; gönderilmedi.')
        # Aynı koşu/HTTP gövdesi için kalıcı, atomik tek gönderim kilidi.
        # Gönderim sonrası hata/başarıda silinmez; tekrar deneme insan incelemesi ister.
        markers = root / '.openrouter-requests'
        if not markers.resolve().is_relative_to(root):
            raise ProviderError('İstek işaretleri koşunun çalışma alanında olmalı.')
        markers.mkdir(exist_ok=True)
        marker = markers / (hashlib.sha256(data).hexdigest() + '.request')
        try:
            with marker.open('x', encoding='ascii'):
                pass
        except FileExistsError:
            raise ProviderError('Bu istek daha önce işaretlendi; otomatik yeniden gönderilmez.') from None
        try:
            reservation = budget.reserve(
                self.conn, self.budget_cfg, run_id=self.run_id, provider=self.name, model=model,
                role=str(task.role), input_tokens_max=context, output_tokens_max=maximum)
        except BaseException:
            marker.unlink()  # Henüz hiçbir HTTP isteği yapılmadı; yalnız kendi kilidimiz.
            raise
        marker.write_text(str(reservation.call_id), encoding='ascii')
        req = request.Request(ENDPOINT, data=data, method='POST', headers={
            'Authorization': 'Bearer ' + key, 'Content-Type': 'application/json', 'Accept': 'application/json'})
        # Proxy yok, TLS doğrulaması standart, redirect yok, otomatik retry yok.
        opener = request.build_opener(request.ProxyHandler({}), NoRedirect())
        network_error = None
        try:
            with opener.open(req, timeout=timeout) as response:
                raw = response.read(MAX_RESPONSE_BYTES + 1)
        except HTTPError as exc:
            network_error = f'OpenRouter HTTP {exc.code}; tekrar gönderilmedi.'
            if exc.code == 400 and b'"context-compression"' in data:
                network_error += (' Bağlam aşımı olabilir (sıkıştırma kapalı); içerik kırpılmadı,'
                                  ' hata yanıtı sıfır maliyet sayılmadı.')
            exc.close()  # Gövde/header/hata metni log veya DB'ye taşınmaz.
        except Exception:
            network_error = 'OpenRouter ağ/transport hatası; sonuç belirsiz, tekrar gönderilmedi.'
        if network_error:
            network_error += ' Maliyet belirsiz; ücretli çağrılar durduruldu, insan incelemesi gerekli.'
            budget.fail(self.conn, reservation.call_id, reason=network_error, cost_uncertain=True)
            raise ProviderError(network_error)
        invalid = False
        try:
            if len(raw) > MAX_RESPONSE_BYTES:
                raise ValueError()
            decoded = json.loads(raw, parse_float=Decimal)
            if not isinstance(decoded, dict):
                raise ValueError()
        except (ValueError, UnicodeError, RecursionError):
            invalid = True
        if invalid:
            budget.complete(self.conn, reservation.call_id, prompt_tokens=None, completion_tokens=None,
                            require_reported_cost=True)
            raise ProviderError('OpenRouter yanıtı geçerli JSON değil; maliyet belirsiz, insan incelemesi gerekli.')
        usage = decoded.get('usage')
        usage = usage if isinstance(usage, dict) else {}
        tin, tout = _token_count(usage.get('prompt_tokens')), _token_count(usage.get('completion_tokens'))
        cost = _cost(usage.get('cost'))
        status = budget.complete(self.conn, reservation.call_id, prompt_tokens=tin, completion_tokens=tout,
                                 reported_cost_usd=cost, require_reported_cost=True)
        # Gerçek maliyet biliniyorsa hatalı/kesik içerikte de muhasebeleştirilir (yukarıda). Aşağıdaki
        # doğrulama yalnız sınıflandırır; ret sırası ve mesajları öncekiyle aynıdır.
        cost_overrun = status == 'tamamlandi' and budget.to_micro(cost) > reservation.estimated_max_micro_usd
        choices = decoded.get('choices')
        single = isinstance(choices, list) and len(choices) == 1 and isinstance(choices[0], dict)
        choice = choices[0] if single else {}
        message = choice.get('message') if isinstance(choice.get('message'), dict) else {}
        content = message.get('content')
        has_text = isinstance(content, str) and bool(content.strip())
        finish = choice.get('finish_reason')
        codes = _validation_codes(status, cost_overrun, decoded, single, has_text, message, model, usage,
                                  tin, tout, context, maximum, finish)
        # Taslak yalnız: error alanı yok + geçerli JSON + tek choice + boş olmayan metin. Akıl yürütme metni yazılmaz.
        draft_name = None
        if codes and decoded.get('error') is None and single and has_text:
            safe = content.replace(key, '[GİZLİ ANAHTAR KALDIRILDI]')
            if codes == ['finish_reason_length']:
                draft_name = _write_draft(output.with_name(output.stem + TRUNCATED_SUFFIX), TRUNCATED_HEADER + safe)
            else:
                header = REJECTED_HEADER.format(kodlar=', '.join(codes), finish=_short_str(finish, key, 50),
                                                tin=tin, tout=tout)
                draft_name = _write_draft(output.with_name(output.stem + REJECTED_SUFFIX), header + safe)
        record_result(self.conn, reservation.call_id, decoded, data, key, extra={
            'dogrulama_hatalari': codes, 'reasoning_tokens': _reasoning_tokens(usage), 'inceleme_taslagi': draft_name})
        note = f' İnceleme taslağı: {draft_name}' if draft_name else ''
        if status != 'tamamlandi':
            raise ProviderError('OpenRouter maliyet alanı eksik/geçersiz; rezervasyon tutuldu, insan incelemesi gerekli.'
                                + note)
        if cost_overrun:
            raise ProviderError('OpenRouter gerçek maliyeti rezervasyonu aştı; maliyet ve kalıcı alarm '
                                'kaydedildi, ücretli çağrılar durduruldu; insan incelemesi gerekli.' + note)
        if codes == ['finish_reason_length']:
            raise ProviderError(f'Yanıt max_tokens sınırında kesildi (finish_reason=length); maliyet kaydedildi, '
                                f'sentez çıktısı yazılmadı. Kesik taslak: {draft_name or "yazılamadı"}')
        if codes:
            raise ProviderError('OpenRouter içerik/üst sınır doğrulaması başarısız; maliyet kaydedildi, çıktı yazılmadı.'
                                + note)
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open('x', encoding='utf-8') as stream:
            stream.write(content.replace(key, '[GİZLİ ANAHTAR KALDIRILDI]'))
        return Result('completed', output, 'OpenRouter maliyeti kaydedildi; otomatik tekrar yok.')
