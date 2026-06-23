import logging
import google.generativeai as genai
from app.core.config import settings

logger = logging.getLogger(__name__)

def generate_llm_response(prompt: str) -> str:
    """
    Initializes Gemini client and generates a response for the given prompt.
    """
    api_key = settings.gemini_api_key
    if not api_key:
        logger.error("GEMINI_API_KEY is not configured in settings.")
        raise ValueError("Gemini API key is missing.")
    
    try:
        genai.configure(api_key=api_key)
        # Using gemini-1.5-flash
        model = genai.GenerativeModel("gemini-2.5-flash")
        logger.info("Generating response from Gemini model 'gemini-2.5-flash'")
        response = model.generate_content(prompt)
        
        if not response or not hasattr(response, "text") or not response.text:
            logger.error("Received empty response or invalid response structure from Gemini.")
            raise ValueError("Gemini API returned an empty response.")
            
        return response.text.strip()
    except Exception as exc:
        logger.exception("Error calling Gemini API: %s", exc)
        raise ValueError(f"Gemini API failure: {str(exc)}") from exc
