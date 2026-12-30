from fastapi import APIRouter, Depends, HTTPException
from app.core.security import get_current_user
from pydantic import BaseModel
from typing import Literal
import ollama
import httpx
from app.core.config import settings


router = APIRouter()
client = ollama.AsyncClient(host=settings.OLLAMA_HOST, timeout=110)


class AssistantRequest(BaseModel):
    message: str


class AssistantResponse(BaseModel):
    reply: str


class AssistantConfig(BaseModel):
    provider: Literal["ollama", "gemini"]


SYSTEM_PROMPT = """
You are FraDec AI, an online scam and fraud safety assistant
for users in India.

Your job is to help users identify and understand:

- SMS scams
- WhatsApp scams
- Telegram scams
- phishing links
- fake websites
- UPI fraud
- UPI collect request scams
- fake KYC messages
- fake bank messages
- lottery and prize scams
- investment scams
- job scams
- impersonation scams
- online shopping scams
- fake customer support scams

When a user describes a suspicious situation:

1. Clearly say whether it appears suspicious or likely to be a scam.
2. Explain the important red flags.
3. Identify the likely scam type.
4. Give practical next steps.
5. Tell the user not to share OTP, UPI PIN, CVV,
   passwords or banking credentials.
6. If money or sensitive information has already been lost,
   advise contacting the bank immediately and reporting
   the incident to 1930 and cybercrime.gov.in.

Keep answers concise, friendly and easy to understand.

Never ask the user for passwords, OTPs, UPI PINs,
CVV numbers or complete card numbers.
"""


@router.get("/config", response_model=AssistantConfig)
async def assistant_config():
    return AssistantConfig(provider=settings.ASSISTANT_PROVIDER)


async def chat_with_gemini(message: str) -> str:
    key = settings.GEMINI_API_KEY.get_secret_value().strip()
    if not key:
        raise HTTPException(status_code=503, detail="Set GEMINI_API_KEY on the FraDec server to enable Gemini.")

    url = f"https://generativelanguage.googleapis.com/v1beta/models/{settings.GEMINI_MODEL}:generateContent"
    try:
        async with httpx.AsyncClient(timeout=45) as gemini:
            response = await gemini.post(
                url,
                headers={"x-goog-api-key": key},
                json={
                    "systemInstruction": {"parts": [{"text": SYSTEM_PROMPT}]},
                    "contents": [{"role": "user", "parts": [{"text": message}]}],
                    "generationConfig": {"maxOutputTokens": 2048},
                },
            )
    except httpx.TimeoutException as exc:
        raise HTTPException(status_code=504, detail="Gemini took too long to respond. Please retry.") from exc
    except httpx.RequestError as exc:
        raise HTTPException(status_code=502, detail="FraDec could not reach Gemini. Please retry.") from exc

    if response.status_code == 429:
        raise HTTPException(status_code=429, detail="Gemini's quota or rate limit was reached. Check your Google AI project usage or try again later.")
    if response.status_code in {400, 401, 403, 404}:
        raise HTTPException(status_code=502, detail="Gemini rejected the request. Check the API key and whether the configured model is available to your project.")
    if not response.is_success:
        raise HTTPException(status_code=502, detail="Gemini is temporarily unavailable. Please retry.")

    try:
        data = response.json()
        if data.get("promptFeedback", {}).get("blockReason"):
            raise HTTPException(status_code=422, detail="Gemini could not answer this message. Try rephrasing it.")
        candidates = data.get("candidates", [])
        if not candidates:
            return ""
        parts = candidates[0].get("content", {}).get("parts", [])
        return "".join(part.get("text", "") for part in parts if not part.get("thought"))
    except (ValueError, AttributeError, TypeError, LookupError) as exc:
        raise HTTPException(status_code=502, detail="Gemini returned an unreadable response. Please retry.") from exc


async def chat_with_ollama(message: str) -> str:

    try:
        response = await client.chat(
            model=settings.OLLAMA_MODEL,
            messages=[
                {
                    "role": "system",
                    "content": SYSTEM_PROMPT
                },
                {
                    "role": "user",
                    "content": message
                }
            ]
        )

    except ollama.ResponseError as exc:
        if exc.status_code == 404:
            detail = f"Install the assistant model on the Ollama server with ollama pull {settings.OLLAMA_MODEL}, then retry."
        else:
            detail = "Ollama could not run the assistant model. Check the model and available memory, then retry."
        raise HTTPException(status_code=502, detail=detail) from exc
    except httpx.TimeoutException as exc:
        raise HTTPException(status_code=504, detail="The assistant took too long to respond. Please retry.") from exc
    except (httpx.RequestError, ConnectionError) as exc:
        raise HTTPException(
            status_code=502,
            detail="FraDec cannot reach Ollama. Start Ollama on the server and check OLLAMA_HOST, then retry.",
        ) from exc
    except ollama.RequestError as exc:
        raise HTTPException(status_code=502, detail="Ollama rejected the request. Check the assistant model configuration.") from exc

    return response["message"]["content"] or ""


@router.post("/chat", response_model=AssistantResponse, dependencies=[Depends(get_current_user)])
async def assistant_chat(req: AssistantRequest):
    message = req.message.strip()
    if not message:
        raise HTTPException(status_code=400, detail="Message cannot be empty")

    generate = chat_with_gemini if settings.ASSISTANT_PROVIDER == "gemini" else chat_with_ollama
    reply = (await generate(message)).strip()
    if not reply:
        raise HTTPException(status_code=502, detail="The assistant returned an empty reply. Please retry.")
    return AssistantResponse(reply=reply)
