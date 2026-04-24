"""AI Service with OpenRouter, Gemini, and offline mock fallback."""

from __future__ import annotations

import hashlib
import json
import os
import time
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import httpx

from dml_nexus.config.schema import AIProvider
from dml_nexus.constants import CACHE_DIR
from dml_nexus.exceptions.network import NetworkError
from dml_nexus.observability.logging import get_logger
from dml_nexus.utilities.platform_utils import IS_WINDOWS

logger = get_logger(__name__)


@dataclass
class AIResponse:
    """AI response model."""

    success: bool
    result: str
    provider: str
    model: str
    suggestions: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)
    error: str | None = None
    cached: bool = False


@dataclass
class AIRequest:
    """AI request model."""

    prompt: str
    action: str  # optimize, refactor, audit, explain, etc.
    context: dict[str, Any] = field(default_factory=dict)


class AICache:
    """Cache for AI responses using diskcache."""

    def __init__(self, cache_dir: Path | None = None) -> None:
        """Initialize AI cache."""
        try:
            from diskcache import Cache
            cache_path = cache_dir or CACHE_DIR / "ai_cache"
            cache_path.mkdir(parents=True, exist_ok=True)
            self._cache = Cache(str(cache_path), size_limit=100 * 1024 * 1024)  # 100MB
            self._enabled = True
        except Exception as e:
            logger.warning("ai_cache_disabled", error=str(e))
            self._enabled = False

    def _make_key(self, provider: str, model: str, prompt: str) -> str:
        """Create cache key."""
        content = f"{provider}:{model}:{prompt}"
        return hashlib.sha256(content.encode()).hexdigest()

    def get(self, provider: str, model: str, prompt: str) -> dict[str, Any] | None:
        """Get cached response."""
        if not self._enabled:
            return None
        
        key = self._make_key(provider, model, prompt)
        cached = self._cache.get(key)
        
        if cached:
            # Check TTL (7 days)
            cached_time = datetime.fromisoformat(cached["timestamp"])
            if datetime.now() - cached_time > timedelta(days=7):
                self._cache.delete(key)
                return None
            return cached["response"]
        
        return None

    def set(self, provider: str, model: str, prompt: str, response: dict[str, Any]) -> None:
        """Cache response."""
        if not self._enabled:
            return
        
        key = self._make_key(provider, model, prompt)
        self._cache.set(key, {
            "response": response,
            "timestamp": datetime.now().isoformat(),
        })


class AIService:
    """AI service with multiple provider support."""

    # OpenRouter models (cost-effective, fast, powerful)
    OPENROUTER_MODELS = {
        "cost-effective": "deepseek/deepseek-v3.2",
        "fast": "mistralai/mistral-small",
        "powerful": "anthropic/claude-3-5-sonnet",
        "ultra-powerful": "openai/gpt-5",
    }

    # Gemini models
    GEMINI_MODELS = {
        "cost-effective": "gemini-2.5-flash",
        "fast": "gemini-2.5-flash-lite",
        "powerful": "gemini-2.5-pro",
        "ultra-powerful": "gemini-3.0-pro",
    }

    def __init__(
        self,
        provider: AIProvider = AIProvider.MOCK,
        model: str | None = None,
        api_key: str | None = None,
    ) -> None:
        """Initialize AI service.

        Args:
            provider: AI provider to use.
            model: Model name (auto-selected if None).
            api_key: API key (from env or keyring if None).
        """
        self.provider = provider
        self.model = model or self._get_default_model(provider)
        self.api_key = api_key or self._get_api_key(provider)
        self.cache = AICache()
        self._online = None
        self._last_check = None

    def _get_default_model(self, provider: AIProvider) -> str:
        """Get default model for provider."""
        if provider == AIProvider.OPENROUTER:
            return self.OPENROUTER_MODELS["cost-effective"]
        elif provider == AIProvider.GEMINI:
            return self.GEMINI_MODELS["cost-effective"]
        else:
            return "mock"

    def _get_api_key(self, provider: AIProvider) -> str | None:
        """Get API key from environment or keyring."""
        if provider == AIProvider.OPENROUTER:
            return os.getenv("DML_NEXUS_AI_OPENROUTER_API_KEY")
        elif provider == AIProvider.GEMINI:
            return os.getenv("DML_NEXUS_AI_GEMINI_API_KEY")
        return None

    def _is_online(self) -> bool:
        """Check if online and API is accessible."""
        # Check if we have a recent cached result
        now = time.time()
        if self._online is not None and self._last_check and (now - self._last_check) < 60:
            return self._online

        # Try to reach the API
        try:
            if self.provider == AIProvider.OPENROUTER:
                response = httpx.get("https://openrouter.ai/api/v1/models", timeout=5)
                self._online = response.status_code in (200, 401)  # 401 = auth needed but reachable
            elif self.provider == AIProvider.GEMINI:
                response = httpx.get(
                    f"https://generativelanguage.googleapis.com/v1/models/{self.model}",
                    params={"key": self.api_key or "test"},
                    timeout=5,
                )
                self._online = response.status_code in (200, 400, 403)  # Reachable
            else:
                self._online = True
        except Exception:
            self._online = False

        self._last_check = now
        return self._online

    def _get_fallback_provider(self) -> AIProvider:
        """Get fallback provider chain."""
        if self.provider == AIProvider.OPENROUTER:
            return AIProvider.GEMINI
        elif self.provider == AIProvider.GEMINI:
            return AIProvider.OPENROUTER
        return AIProvider.MOCK

    async def generate(self, request: AIRequest) -> AIResponse:
        """Generate AI response with automatic fallback.

        Args:
            request: AI request.

        Returns:
            AI response.
        """
        # Try cache first
        cached = self.cache.get(self.provider.value, self.model, request.prompt)
        if cached:
            logger.info("ai_response_cached", provider=self.provider.value)
            return AIResponse(
                success=True,
                result=cached["result"],
                provider=self.provider.value,
                model=self.model,
                suggestions=cached.get("suggestions", []),
                metadata={"cached": True},
                cached=True,
            )

        # Try primary provider
        if self._is_online() and self.api_key:
            try:
                response = await self._call_api(request)
                if response.success:
                    # Cache successful response
                    self.cache.set(self.provider.value, self.model, request.prompt, {
                        "result": response.result,
                        "suggestions": response.suggestions,
                    })
                    return response
            except Exception as e:
                logger.warning("ai_primary_failed", provider=self.provider.value, error=str(e))

        # Try fallback provider
        fallback = self._get_fallback_provider()
        if fallback != AIProvider.MOCK:
            logger.info("ai_fallback_attempt", fallback=fallback.value)
            fallback_service = AIService(fallback)
            try:
                response = await fallback_service.generate(request)
                if response.success:
                    return response
            except Exception:
                pass

        # Final fallback: mock
        logger.info("ai_fallback_mock")
        return self._mock_response(request)

    async def _call_api(self, request: AIRequest) -> AIResponse:
        """Call AI API.

        Args:
            request: AI request.

        Returns:
            AI response.

        Raises:
            NetworkError: If API call fails.
        """
        if self.provider == AIProvider.OPENROUTER:
            return await self._call_openrouter(request)
        elif self.provider == AIProvider.GEMINI:
            return await self._call_gemini(request)
        else:
            return self._mock_response(request)

    async def _call_openrouter(self, request: AIRequest) -> AIResponse:
        """Call OpenRouter API."""
        if not self.api_key:
            raise NetworkError("OpenRouter API key not configured", error_code="E901")

        system_prompt = self._get_system_prompt(request.action)
        
        async with httpx.AsyncClient(timeout=30.0) as client:
            try:
                response = await client.post(
                    "https://openrouter.ai/api/v1/chat/completions",
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json",
                        "HTTP-Referer": "https://github.com/devmayank-official/dml-nexus",
                    },
                    json={
                        "model": self.model,
                        "messages": [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": request.prompt},
                        ],
                        "max_tokens": 2048,
                        "temperature": 0.7,
                    },
                )

                if response.status_code != 200:
                    raise NetworkError(
                        f"OpenRouter API error: {response.status_code}",
                        error_code="E902",
                    )

                data = response.json()
                content = data["choices"][0]["message"]["content"]

                return AIResponse(
                    success=True,
                    result=content,
                    provider="openrouter",
                    model=self.model,
                    suggestions=self._extract_suggestions(content),
                    metadata={"usage": data.get("usage", {})},
                )

            except httpx.TimeoutException:
                raise NetworkError("OpenRouter API timeout", error_code="E101")
            except httpx.RequestError as e:
                raise NetworkError(f"OpenRouter API error: {e}", error_code="E100")

    async def _call_gemini(self, request: AIRequest) -> AIResponse:
        """Call Google Gemini API."""
        if not self.api_key:
            raise NetworkError("Gemini API key not configured", error_code="E901")

        system_prompt = self._get_system_prompt(request.action)
        
        async with httpx.AsyncClient(timeout=30.0) as client:
            try:
                response = await client.post(
                    f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent",
                    params={"key": self.api_key},
                    json={
                        "contents": [{
                            "parts": [{"text": f"{system_prompt}\n\n{request.prompt}"}]
                        }],
                        "generationConfig": {
                            "maxOutputTokens": 2048,
                            "temperature": 0.7,
                        },
                    },
                )

                if response.status_code != 200:
                    raise NetworkError(
                        f"Gemini API error: {response.status_code}",
                        error_code="E902",
                    )

                data = response.json()
                content = data["candidates"][0]["content"]["parts"][0]["text"]

                return AIResponse(
                    success=True,
                    result=content,
                    provider="gemini",
                    model=self.model,
                    suggestions=self._extract_suggestions(content),
                    metadata={},
                )

            except httpx.TimeoutException:
                raise NetworkError("Gemini API timeout", error_code="E101")
            except httpx.RequestError as e:
                raise NetworkError(f"Gemini API error: {e}", error_code="E100")

    def _get_system_prompt(self, action: str) -> str:
        """Get system prompt for action."""
        prompts = {
            "optimize": "You are a code optimization expert. Provide specific, actionable optimization suggestions for the given code or workflow. Focus on performance, efficiency, and best practices.",
            "refactor": "You are a code refactoring expert. Suggest improvements to code structure, modularity, and maintainability. Provide concrete examples.",
            "audit": "You are a security expert. Identify potential security vulnerabilities and suggest fixes. Focus on OWASP best practices.",
            "explain": "You are a technical educator. Explain code or concepts clearly and concisely. Use examples where helpful.",
            "generate": "You are a senior developer. Generate clean, production-ready code based on the description. Include error handling and documentation.",
        }
        return prompts.get(action, prompts["optimize"])

    def _extract_suggestions(self, content: str) -> list[str]:
        """Extract suggestions from AI response."""
        # Simple extraction - look for numbered or bulleted lists
        import re
        suggestions = []
        
        # Match numbered lists (1. 2. 3.)
        numbered = re.findall(r'\d+\.\s+(.+?)(?=\n\d+\.|\n\n|$)', content, re.DOTALL)
        suggestions.extend([s.strip() for s in numbered if len(s.strip()) > 10])
        
        # Match bullet points (- or *)
        bullets = re.findall(r'[-*]\s+(.+?)(?=\n[-*]|\n\n|$)', content, re.DOTALL)
        suggestions.extend([s.strip() for s in bullets if len(s.strip()) > 10])
        
        return suggestions[:10]  # Limit to 10 suggestions

    def _mock_response(self, request: AIRequest) -> AIResponse:
        """Generate mock response for offline mode."""
        mock_responses = {
            "optimize": {
                "result": """## Optimization Analysis

Based on my analysis, here are optimization suggestions:

1. **Performance**: Consider caching frequently accessed data
2. **Efficiency**: Batch similar operations together  
3. **Resource Usage**: Implement lazy loading where appropriate
4. **Parallel Processing**: Use concurrent execution for independent tasks

### Example:
```python
# Instead of sequential:
for item in items:
    process(item)

# Consider parallel:
from concurrent.futures import ThreadPoolExecutor
with ThreadPoolExecutor(max_workers=4) as executor:
    results = list(executor.map(process, items))
```""",
                "suggestions": [
                    "Apply parallel processing for independent tasks",
                    "Implement caching for repeated operations",
                    "Use lazy loading for large datasets",
                    "Batch database operations",
                ],
            },
            "refactor": {
                "result": """## Refactoring Suggestions

Here are ways to improve the code structure:

1. **Modularity**: Extract reusable components into separate functions
2. **Error Handling**: Add comprehensive try/except blocks
3. **Documentation**: Add docstrings and type hints
4. **Testing**: Add unit tests for critical paths

### Recommended Structure:
```
src/
├── services/     # Business logic
├── models/       # Data structures
├── repositories/ # Data access
└── utilities/    # Helper functions
```""",
                "suggestions": [
                    "Extract common logic into reusable functions",
                    "Add type hints for better IDE support",
                    "Implement dependency injection",
                    "Add comprehensive error handling",
                ],
            },
            "audit": {
                "result": """## Security Audit

Security considerations for this code:

1. **Input Validation**: Validate all user inputs
2. **Secrets Management**: Use environment variables for secrets
3. **Error Messages**: Don't expose internal details
4. **Access Control**: Implement proper authorization

### Recommendations:
- Use parameterized queries to prevent SQL injection
- Implement rate limiting for API endpoints
- Add audit logging for sensitive operations
- Regular security dependency updates""",
                "suggestions": [
                    "Validate and sanitize all inputs",
                    "Use environment variables for secrets",
                    "Implement proper error handling",
                    "Add security logging",
                ],
            },
        }

        mock = mock_responses.get(request.action, mock_responses["optimize"])
        
        return AIResponse(
            success=True,
            result=mock["result"],
            provider="mock",
            model="offline-simulator",
            suggestions=mock["suggestions"],
            metadata={"offline": True, "fallback": True},
        )


# Global service instance
_service: AIService | None = None


def get_ai_service() -> AIService:
    """Get global AI service instance."""
    global _service
    if _service is None:
        # Initialize from environment
        provider_str = os.getenv("DML_NEXUS_AI_PROVIDER", "mock")
        try:
            provider = AIProvider(provider_str)
        except ValueError:
            provider = AIProvider.MOCK
        
        model = os.getenv("DML_NEXUS_AI_MODEL")
        
        _service = AIService(provider=provider, model=model)
    
    return _service


__all__ = ["AIService", "AIRequest", "AIResponse", "get_ai_service"]
