"""Model sağlayıcı katmanı. Seçim yalnız config/settings.toml -> [llm].provider ile yapılır."""
from __future__ import annotations

from .base import LLMProvider, ProviderError, Role
from .manual import ManualProvider
from .openrouter import OpenRouterProvider

# Ücretli/uzak sağlayıcılar Aşama 2+'de buraya eklenecek; her biri allow_paid_calls kontrolünden geçer.
_REGISTRY: dict[str, type[LLMProvider]] = {
    "manual": ManualProvider,
    "openrouter": OpenRouterProvider,
}

PAID_PROVIDERS = {"anthropic", "openai_compatible", "openrouter"}


def get_provider(llm_cfg: dict, *, conn=None, budget_cfg=None, run_id=None) -> LLMProvider:
    name = llm_cfg.get("provider", "manual")
    if name in PAID_PROVIDERS and not llm_cfg.get("allow_paid_calls", False):
        raise ProviderError(
            f"'{name}' ücretli bir sağlayıcı; settings.toml içinde allow_paid_calls=true olmadan kullanılamaz."
        )
    try:
        cls = _REGISTRY[name]
    except KeyError:
        raise ProviderError(f"Sağlayıcı henüz uygulanmadı: {name}. Mevcut: {sorted(_REGISTRY)}") from None
    if cls is OpenRouterProvider:
        return cls(llm_cfg, conn=conn, budget_cfg=budget_cfg, run_id=run_id)
    return cls(llm_cfg)


__all__ = ["LLMProvider", "ProviderError", "Role", "get_provider"]
