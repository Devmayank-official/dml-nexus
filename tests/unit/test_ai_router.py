"""Unit tests for AI router."""

from __future__ import annotations

import pytest

from dml_nexus.services.ai_router import (
    AIRouter,
    AIProcessorType,
    AIRequest,
    AIResponse,
    OptimizeProcessor,
    RefactorProcessor,
    SecurityAuditProcessor,
    CodeReviewProcessor,
    DocumentationProcessor,
    TestGenerationProcessor,
    get_ai_router,
)


class TestAIProcessors:
    """Test individual AI processors."""

    @pytest.mark.unit
    def test_optimize_processor(self) -> None:
        """Test OptimizeProcessor."""
        processor = OptimizeProcessor()
        request = AIRequest(
            prompt="Optimize this workflow",
            processor_type=AIProcessorType.OPTIMIZE,
        )
        
        response = processor.process(request)
        
        assert response.success is True
        assert len(response.suggestions) > 0
        assert response.metadata["processor"] == "optimize"

    @pytest.mark.unit
    def test_refactor_processor(self) -> None:
        """Test RefactorProcessor."""
        processor = RefactorProcessor()
        request = AIRequest(
            prompt="Refactor this code",
            processor_type=AIProcessorType.REFACTOR,
        )
        
        response = processor.process(request)
        
        assert response.success is True
        assert len(response.suggestions) > 0
        assert response.metadata["processor"] == "refactor"

    @pytest.mark.unit
    def test_security_audit_processor(self) -> None:
        """Test SecurityAuditProcessor."""
        processor = SecurityAuditProcessor()
        request = AIRequest(
            prompt="Audit this for security",
            processor_type=AIProcessorType.SECURITY_AUDIT,
        )
        
        response = processor.process(request)
        
        assert response.success is True
        assert len(response.suggestions) > 0
        assert response.metadata["processor"] == "security_audit"

    @pytest.mark.unit
    def test_code_review_processor(self) -> None:
        """Test CodeReviewProcessor."""
        processor = CodeReviewProcessor()
        request = AIRequest(
            prompt="Review this code",
            processor_type=AIProcessorType.CODE_REVIEW,
        )
        
        response = processor.process(request)
        
        assert response.success is True
        assert len(response.suggestions) > 0
        assert response.metadata["processor"] == "code_review"

    @pytest.mark.unit
    def test_documentation_processor(self) -> None:
        """Test DocumentationProcessor."""
        processor = DocumentationProcessor()
        request = AIRequest(
            prompt="Document this workflow",
            processor_type=AIProcessorType.DOCUMENTATION,
        )
        
        response = processor.process(request)
        
        assert response.success is True
        assert "Documentation" in response.result or "workflow" in response.result.lower()
        assert response.metadata["processor"] == "documentation"

    @pytest.mark.unit
    def test_test_generation_processor(self) -> None:
        """Test TestGenerationProcessor."""
        processor = TestGenerationProcessor()
        request = AIRequest(
            prompt="Generate tests for this",
            processor_type=AIProcessorType.TEST_GENERATION,
        )
        
        response = processor.process(request)
        
        assert response.success is True
        assert len(response.suggestions) > 0
        assert response.metadata["processor"] == "test_generation"


class TestAIRouter:
    """Test AIRouter functionality."""

    @pytest.mark.unit
    def test_route_to_optimize(self) -> None:
        """Test routing to optimize processor."""
        router = AIRouter()
        response = router.route("Optimize this workflow", AIProcessorType.OPTIMIZE)
        
        assert response.success is True
        assert response.metadata["processor"] == "optimize"

    @pytest.mark.unit
    def test_route_to_refactor(self) -> None:
        """Test routing to refactor processor."""
        router = AIRouter()
        response = router.route("Refactor this code", AIProcessorType.REFACTOR)
        
        assert response.success is True
        assert response.metadata["processor"] == "refactor"

    @pytest.mark.unit
    def test_route_string_processor_type(self) -> None:
        """Test routing with string processor type."""
        router = AIRouter()
        response = router.route("Optimize this", "optimize")
        
        assert response.success is True

    @pytest.mark.unit
    def test_route_invalid_processor(self) -> None:
        """Test routing with invalid processor type."""
        router = AIRouter()
        
        with pytest.raises(ValueError):
            router.route("Test", "invalid_processor")

    @pytest.mark.unit
    def test_auto_route_optimize(self) -> None:
        """Test auto-routing for optimize keyword."""
        router = AIRouter()
        response = router.auto_route("How can I optimize this?")
        
        assert response.success is True
        assert response.metadata["processor"] == "optimize"

    @pytest.mark.unit
    def test_auto_route_refactor(self) -> None:
        """Test auto-routing for refactor keyword."""
        router = AIRouter()
        response = router.auto_route("Help me refactor this code")
        
        assert response.success is True
        assert response.metadata["processor"] == "refactor"

    @pytest.mark.unit
    def test_auto_route_security(self) -> None:
        """Test auto-routing for security keyword."""
        router = AIRouter()
        response = router.auto_route("Check for security vulnerabilities")
        
        assert response.success is True
        assert response.metadata["processor"] == "security_audit"

    @pytest.mark.unit
    def test_auto_route_code_review(self) -> None:
        """Test auto-routing for review keyword."""
        router = AIRouter()
        response = router.auto_route("Review this code quality")
        
        assert response.success is True
        assert response.metadata["processor"] == "code_review"

    @pytest.mark.unit
    def test_auto_route_documentation(self) -> None:
        """Test auto-routing for document keyword."""
        router = AIRouter()
        response = router.auto_route("Generate documentation for this")
        
        assert response.success is True
        assert response.metadata["processor"] == "documentation"

    @pytest.mark.unit
    def test_auto_route_test_generation(self) -> None:
        """Test auto-routing for test keyword."""
        router = AIRouter()
        response = router.auto_route("Generate test cases for this")
        
        assert response.success is True
        assert response.metadata["processor"] == "test_generation"

    @pytest.mark.unit
    def test_auto_route_default(self) -> None:
        """Test auto-routing default behavior."""
        router = AIRouter()
        response = router.auto_route("Random prompt without keywords")
        
        assert response.success is True
        # Should default to optimize
        assert response.metadata["processor"] == "optimize"

    @pytest.mark.unit
    def test_get_available_processors(self) -> None:
        """Test getting available processors."""
        router = AIRouter()
        processors = router.get_available_processors()
        
        assert len(processors) >= 6  # At least 6 built-in processors
        assert any(p["type"] == "optimize" for p in processors)
        assert any(p["type"] == "security_audit" for p in processors)

    @pytest.mark.unit
    def test_register_custom_processor(self) -> None:
        """Test registering custom processor."""
        from dml_nexus.services.ai_router import BaseAIProcessor
        
        class CustomProcessor(BaseAIProcessor):
            processor_type = AIProcessorType.OPTIMIZE  # Reuse existing type
            
            def process(self, request: AIRequest) -> AIResponse:
                return AIResponse(
                    success=True,
                    result="Custom processor result",
                    metadata={"processor": "custom"},
                )
            
            def get_description(self) -> str:
                return "Custom test processor"
        
        router = AIRouter()
        router.register_processor("custom", CustomProcessor())
        
        processors = router.get_available_processors()
        assert any(p["type"] == "custom" for p in processors)

    @pytest.mark.unit
    def test_ai_response_structure(self) -> None:
        """Test AIResponse structure."""
        response = AIResponse(
            success=True,
            result="Test result",
            suggestions=["Suggestion 1", "Suggestion 2"],
            metadata={"key": "value"},
        )
        
        assert response.success is True
        assert response.result == "Test result"
        assert len(response.suggestions) == 2
        assert response.metadata["key"] == "value"
        assert response.error is None

    @pytest.mark.unit
    def test_ai_response_with_error(self) -> None:
        """Test AIResponse with error."""
        response = AIResponse(
            success=False,
            result="",
            error="Test error",
        )
        
        assert response.success is False
        assert response.error == "Test error"


class TestGetAIRouter:
    """Test get_ai_router singleton."""

    @pytest.mark.unit
    def test_get_ai_router_singleton(self) -> None:
        """Test that get_ai_router returns singleton."""
        router1 = get_ai_router()
        router2 = get_ai_router()
        
        assert router1 is router2
