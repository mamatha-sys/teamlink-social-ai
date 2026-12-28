"""The outside services that can be connected from the app."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Field:
    name: str  # the setting it fills
    secret: bool = True


@dataclass(frozen=True)
class Service:
    fields: tuple[Field, ...]
    switches: dict[str, str]  # which adapters are used once the keys are saved

    @property
    def settings(self) -> list[str]:
        return [f.name for f in self.fields] + list(self.switches)


SERVICES: dict[str, Service] = {
    "claude": Service((Field("anthropic_api_key"),), {"llm_provider": "anthropic"}),
    "gemini": Service((Field("gemini_api_key"),), {"review_llm_provider": "gemini"}),
    "flux": Service((Field("bfl_api_key"),), {"image_provider": "bfl"}),
    "sarvam": Service((Field("sarvam_api_key"),), {"tts_provider": "sarvam"}),
    "pexels": Service((Field("pexels_api_key"),), {"stock_provider": "pexels"}),
    "r2": Service(
        (
            Field("s3_endpoint_url", secret=False),
            Field("s3_bucket", secret=False),
            Field("s3_access_key_id"),
            Field("s3_secret_access_key"),
        ),
        {"storage_provider": "s3"},
    ),
    "google": Service(
        (Field("google_client_id", secret=False), Field("google_client_secret")),
        {"youtube_adapter": "google"},
    ),
    "meta": Service(
        (Field("meta_app_id", secret=False), Field("meta_app_secret")),
        {"instagram_adapter": "meta", "facebook_adapter": "meta"},
    ),
}
