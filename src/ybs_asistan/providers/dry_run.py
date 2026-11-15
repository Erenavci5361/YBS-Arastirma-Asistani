"""Açıkça seçilen ağsız deney: python -m ybs_asistan.providers.dry_run.

Üretim sağlayıcı kaydına bağlanmaz, ayar/anahtar okumaz. DB ve çıktı yalnız
bu oturumun TemporaryDirectory alanında yaşar; çıkışta kaldırılır.
"""
from __future__ import annotations

from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory

from .. import budget, db
from .base import LLMProvider, ProviderError, Result, Role, Task


class DryRunProvider(LLMProvider):
    name = 'dry_run'

    def __init__(self, *, limits: dict | None = None):
        super().__init__({'provider': self.name, 'allow_paid_calls': False})
        self._limits = deepcopy(limits) if limits is not None else {
            'max_cost_usd_per_run': '0.25',
            'max_cost_usd_per_day': '0.50',
            'max_cost_usd_per_month': '5.00',
        }
        self._tmp = None

    def __enter__(self):
        if self._tmp is not None:
            raise ProviderError('SIMÜLASYON oturumu zaten açık.')
        self._tmp = TemporaryDirectory(prefix='ybs-simulation-')
        self.root = Path(self._tmp.name).resolve()
        self.database = self.root / 'simulation.sqlite3'
        # Gerçek model/fiyat değildir. Yalnız bu yeni geçici defterde bütçe
        # matematiğini sınayan sentetik birim; üretim kilidi değiştirilmez.
        self._budget_cfg = {
            'llm': {'allow_paid_calls': True, 'pricing': {
                'SIMULASYON': {'input_usd_per_mtok': '1', 'output_usd_per_mtok': '2'},
            }},
            'budget': self._limits,
        }
        try:
            conn = db.connect(self.database)
            try:
                db.init_db(conn)
                tid = db.upsert_topic(conn, 'simulation', 'SIMÜLASYON — akademik araştırma değildir')
                self._run_id = db.create_run(conn, tid, '2000-01-01', self.root)
                conn.commit()
            finally:
                conn.close()
        except BaseException:
            self.__exit__(None, None, None)
            raise
        return self

    def __exit__(self, *_):
        if self._tmp is not None:
            self._tmp.cleanup()
            self._tmp = None

    def _respond(self, task: Task) -> tuple[str, int | None, int | None]:
        return ('# SIMÜLASYON\n\nÖnceden belirlenmiş sahte yanıttır. '
                'Akademik analiz, kaynak veya gerçek harcama içermez.\n', 40_000, 10_000)

    def run(self, task: Task, packet_dir: Path) -> Result:
        if self._tmp is None:
            raise ProviderError('Dry Run yalnız açık geçici oturumda çalışır.')
        output = task.output_path.resolve()
        packet = packet_dir.resolve()
        if (not output.is_relative_to(self.root) or output == self.root
                or not packet.is_relative_to(self.root)):
            raise ProviderError('SIMÜLASYON çıktısı ve paket yolu geçici oturumda olmalı.')
        if output.exists():
            raise FileExistsError(output)
        # Bir bağlantı/çağrı: eşzamanlı rezervasyonlar aynı geçici SQLite'ta
        # budget.reserve BEGIN IMMEDIATE kilidinden geçer.
        conn = db.connect(self.database)
        try:
            reservation = budget.reserve(
                conn, self._budget_cfg, run_id=self._run_id, provider=self.name,
                model='SIMULASYON', role=str(task.role),
                input_tokens_max=100_000, output_tokens_max=50_000,
            )
            try:
                text, tin, tout = self._respond(task)
            except Exception as exc:
                budget.fail(conn, reservation.call_id, reason=f'SIMÜLASYON: {exc}')
                raise
            status = budget.complete(conn, reservation.call_id,
                                     prompt_tokens=tin, completion_tokens=tout)
            if status != 'tamamlandi':
                return Result(status, output, 'SIMÜLASYON — maliyet belirsiz; çıktı üretilmedi.')
            output.parent.mkdir(parents=True, exist_ok=True)
            # x: aynı ad için yarış halinde de mevcut dosyayı ezmez.
            with output.open('x', encoding='utf-8') as stream:
                stream.write('<!-- SIMÜLASYON; gerçek harcama değildir. -->\n' + text)
            return Result('completed', output, 'SIMÜLASYON — yalnız geçici defter ve çıktı.')
        finally:
            conn.close()


def main() -> None:
    with DryRunProvider() as provider:
        task = Task(Role.SYNTHESIZER, 'simulation', '', 'SIMÜLASYON', provider.root / 'output.md')
        result = provider.run(task, provider.root)
        print(result.output_path.read_text(encoding='utf-8'))
        print('SIMÜLASYON: rezervasyon 200000, hesaplanan 60000 mikro-USD; gerçek harcama 0.')
        print('Geçici DB ve çıktı oturum sonunda kaldırılır.')


if __name__ == '__main__':
    main()
