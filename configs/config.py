from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    AUTH_API_URL: str

    # opcional: sem a chave o serviço sobe normalmente e só a chamada ao LLM responde 503
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-6-luna"
