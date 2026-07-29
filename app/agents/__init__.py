# =============================================================================
# AI Agent Initialization Module
# =============================================================================
# Provides the shared get_model() function that all AI agents use.
# Centralizes the OpenRouter model configuration so every agent uses
# the same model and API key from .env.
#
# Called by:
#   WorkNoteAgent, StakeholderAgent, ReplyAnalysisAgent, CloseAgent
# =============================================================================

import os
from dotenv import load_dotenv

from pydantic_ai import Agent
from pydantic_ai.models.openrouter import OpenRouterModel
from pydantic_ai.providers.openrouter import OpenRouterProvider

# Load OPENROUTER_API_KEY and OPENROUTER_MODEL from .env
load_dotenv()


def get_model() -> OpenRouterModel:
    """
    Create and return an OpenRouter model instance.
    Reads the model name and API key from environment variables.

    Returns:
        OpenRouterModel configured with the user's chosen model and API key.
    """
    return OpenRouterModel(
        os.getenv("OPENROUTER_MODEL", "deepseek/deepseek-v4-flash"),
        provider=OpenRouterProvider(api_key=os.getenv("OPENROUTER_API_KEY")),
    )