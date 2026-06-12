"""真实 LLM API 客户端。

第一版只支持一个兼容 OpenAI Chat Completions 风格的接口即可。
例如 OpenAI、DeepSeek、Qwen 的兼容接口。
"""

import os
from pathlib import Path

import requests

try:
    from dotenv import load_dotenv
except ImportError:
    load_dotenv = None


class LLMClient:
    """封装真实 LLM API 调用。

    Args:
        api_key: LLM 服务的 API Key。
        model: 模型名称。
        base_url: API 基础地址，可用于兼容不同厂商。

    这个类只负责调用模型 API，不负责：
    - 解析 JSON；
    - 判断是否调用工具；
    - 保存 session。
    """

    def __init__(self, api_key=None, model=None, base_url=None, timeout=60):
        """初始化 LLM 客户端。

        Args:
            api_key (str | None): API Key。为空时读取 LLM_API_KEY。
            model (str | None): 模型名称。为空时读取 LLM_MODEL。
            base_url (str | None): OpenAI 兼容接口地址。为空时读取 LLM_BASE_URL。
            timeout (int): HTTP 请求超时时间，单位秒。

        Raises:
            ValueError: 缺少必要配置时抛出。
        """
        # os.getenv() 不会自动读取 .env 文件，所以这里先主动加载一次。
        self._load_env_file()

        self.api_key = api_key or os.getenv("LLM_API_KEY")
        self.model = model or os.getenv("LLM_MODEL")
        self.base_url = (base_url or os.getenv("LLM_BASE_URL") or "").rstrip("/")
        self.timeout = timeout

        missing = []
        if not self.api_key:
            missing.append("LLM_API_KEY")
        if not self.model:
            missing.append("LLM_MODEL")
        if not self.base_url:
            missing.append("LLM_BASE_URL")

        if missing:
            names = ", ".join(missing)
            raise ValueError(f"missing LLM config: {names}")

        self.chat_completions_url = f"{self.base_url}/chat/completions"
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

    def chat(self, messages):
        """调用真实 LLM API。

        Args:
            messages (list[dict]): OpenAI 风格 messages。

        Returns:
            str: 模型返回的文本内容。

        Raises:
            ValueError: messages 格式不正确时抛出。
            RuntimeError: API 请求失败或响应格式异常时抛出。
        """
        if not isinstance(messages, list):
            raise ValueError("messages must be a list")

        payload = {
            "model": self.model,
            "messages": messages,
            # MVP 需要模型稳定输出 JSON，较低温度更适合。
            "temperature": 0,
        }

        try:
            response = requests.post(
                self.chat_completions_url,
                headers=self.headers,
                json=payload,
                timeout=self.timeout,
            )
        except requests.RequestException as exc:
            raise RuntimeError(f"LLM request failed: {exc}") from exc

        if response.status_code >= 400:
            raise RuntimeError(
                f"LLM API error {response.status_code}: {response.text}"
            )

        try:
            data = response.json()
        except ValueError as exc:
            raise RuntimeError("LLM API returned non-JSON response") from exc

        try:
            content = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise RuntimeError(f"LLM API response format is invalid: {data}") from exc

        if not isinstance(content, str):
            raise RuntimeError("LLM API message content is not a string")

        return content

    def _load_env_file(self):
        """加载 .env 配置。

        如果安装了 python-dotenv，就使用它。
        如果没有安装，也用一个简单解析器读取当前项目目录下的 .env。
        """
        if load_dotenv is not None:
            load_dotenv()
            return

        env_path = Path.cwd() / ".env"
        if not env_path.exists():
            return

        try:
            lines = env_path.read_text(encoding="utf-8").splitlines()
        except OSError:
            return

        for line in lines:
            stripped = line.strip()
            if not stripped or stripped.startswith("#") or "=" not in stripped:
                continue

            key, value = stripped.split("=", 1)
            key = key.strip()
            value = value.strip().strip('"').strip("'")

            # 不覆盖用户已经在系统环境变量里设置的值。
            os.environ.setdefault(key, value)
