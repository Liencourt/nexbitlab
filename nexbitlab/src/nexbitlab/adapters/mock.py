"""Adaptador simulado, determinístico e sem efeitos externos."""

from nexbitlab.core.models import ModelRequest, ModelResponse

# Alterar qualquer campo exige nova model_version.
MOCK_RESPONSE = ModelResponse(
    model_ref="mock",
    model_version="1",
    simulated=True,
    cost_usd=0.0,
    text="Resposta simulada. Nenhum modelo de IA foi executado.",
)


class MockAdapter:
    """Devolve sempre a mesma resposta, sem usar o conteúdo da entrada."""

    def generate(self, request: ModelRequest) -> ModelResponse:
        """Produz a resposta fixa para qualquer entrada válida."""
        return MOCK_RESPONSE
