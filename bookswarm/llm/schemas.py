from pydantic import BaseModel


class LLMConfig(BaseModel):
    model: str = ""
    max_tokens: int = 4096
    temperature: float = 0.7
    api_key: str = ""


class LLMAPIError(Exception):
    def __init__(self, message: str, status_code: int) -> None:
        super().__init__(message)
        self.status_code = status_code


class LLMJSONError(Exception):
    def __init__(self, message: str, raw_response: str) -> None:
        super().__init__(message)
        self.raw_response = raw_response
