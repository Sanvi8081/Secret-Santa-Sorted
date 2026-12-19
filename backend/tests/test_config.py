import pytest
from pydantic import ValidationError

from app.config import Settings


def test_local_environment_allows_default_pagination_secret() -> None:
    settings = Settings(environment="local", _env_file=None)

    assert settings.pagination_secret == Settings.local_pagination_secret


@pytest.mark.parametrize("environment", ["dev", "prod"])
def test_deployed_environment_requires_explicit_pagination_secret(environment: str) -> None:
    with pytest.raises(ValidationError, match="must be explicitly configured"):
        Settings(
            environment=environment,
            pagination_secret=None,
            _env_file=None,
        )


@pytest.mark.parametrize("environment", ["dev", "prod"])
def test_deployed_environment_rejects_default_pagination_secret(environment: str) -> None:
    with pytest.raises(ValidationError, match="default development pagination secret"):
        Settings(
            environment=environment,
            pagination_secret=Settings.local_pagination_secret,
            _env_file=None,
        )


@pytest.mark.parametrize("secret", ["short", "x" * 31])
def test_pagination_secret_requires_at_least_32_characters(secret: str) -> None:
    with pytest.raises(ValidationError, match="at least 32 characters"):
        Settings(
            environment="prod",
            pagination_secret=secret,
            _env_file=None,
        )


@pytest.mark.parametrize("ttl", [0, -1, -3600])
def test_pagination_ttl_must_be_positive(ttl: int) -> None:
    with pytest.raises(
        ValidationError,
        match="pagination_token_ttl_seconds must be greater than zero",
    ):
        Settings(
            environment="prod",
            pagination_secret="x" * 32,
            pagination_token_ttl_seconds=ttl,
            _env_file=None,
        )


def test_deployed_environment_accepts_long_explicit_secret() -> None:
    settings = Settings(
        environment="prod",
        pagination_secret="a-secure-pagination-secret-with-more-than-32-chars",
        pagination_token_ttl_seconds=900,
        _env_file=None,
    )

    assert len(settings.pagination_secret) >= 32


def test_aws_region_defaults_to_mumbai() -> None:
    settings = Settings(
        aws_region=None,
        environment="local",
        _env_file=None,
    )

    assert settings.aws_region == "ap-south-1"


@pytest.mark.parametrize("region", ["", "   "])
def test_blank_aws_region_defaults_to_mumbai(region: str) -> None:
    settings = Settings(
        aws_region=region,
        environment="local",
        _env_file=None,
    )

    assert settings.aws_region == "ap-south-1"


def test_explicit_aws_region_override_is_preserved() -> None:
    settings = Settings(
        aws_region="us-west-2",
        environment="local",
        _env_file=None,
    )

    assert settings.aws_region == "us-west-2"
