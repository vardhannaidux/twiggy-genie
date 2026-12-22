"""Settings read from the environment, or from .env during development."""

from pydantic import AnyHttpUrl, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class McpSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    commerce_api_url: AnyHttpUrl = AnyHttpUrl("http://127.0.0.1:8000")
    # Host names this server answers to, besides localhost. Comma separated.
    mcp_allowed_hosts: str = ""
    # Render sets this itself, so a deployment works without extra configuration.
    render_external_hostname: str = ""
    commerce_timeout_seconds: float = Field(default=20, gt=0)

    @property
    def allowed_hosts(self) -> list[str]:
        named = [*self.mcp_allowed_hosts.split(","), self.render_external_hostname]
        hosts = ["127.0.0.1", "localhost", "[::1]", *(host.strip() for host in named if host.strip())]
        # An entry matches exactly, so list each host with and without a port.
        return [entry for host in hosts for entry in (host, f"{host}:*")]
