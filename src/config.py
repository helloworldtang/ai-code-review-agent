import os


class Config:
    def __init__(self):
        self.deepseek_api_key = os.environ.get("DEEPSEEK_API_KEY", "")
        self.deepseek_base_url = os.environ.get("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
        self.fast_model = os.environ.get("FAST_MODEL", "deepseek-chat")
        self.deep_model = os.environ.get("DEEP_MODEL", "deepseek-chat")
        self.github_token = os.environ.get("GITHUB_TOKEN", "")
        self.chunk_size = int(os.environ.get("CHUNK_SIZE", "4000"))
        self.chunk_overlap = int(os.environ.get("CHUNK_OVERLAP", "200"))

    def validate(self):
        if not self.deepseek_api_key:
            raise ValueError("DEEPSEEK_API_KEY is required")
