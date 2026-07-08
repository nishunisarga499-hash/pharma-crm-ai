"""
Central place that builds the Groq-backed chat model so every tool
and the classifier share one configured client.
"""
from langchain_groq import ChatGroq
from app.config import get_settings

_settings = get_settings()

def get_llm(temperature: float = 0.0):
    return ChatGroq(
        model=_settings.groq_model,
        temperature=temperature,
        api_key=_settings.groq_api_key,
    )
