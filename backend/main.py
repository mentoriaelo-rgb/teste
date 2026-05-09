import os
import json
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from dotenv import load_dotenv

from extractor import extract_carousel, CarouselStructure
from generator import generate_carousel

load_dotenv()

app = FastAPI(title="Instagram Carousel Extractor", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

FRONTEND_DIR = Path(__file__).parent.parent / "frontend"
app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR / "static")), name="static")


# ── Schemas ──────────────────────────────────────────────────────────────────

class ExtractRequest(BaseModel):
    url: str
    ig_username: Optional[str] = ""
    ig_password: Optional[str] = ""


class GenerateRequest(BaseModel):
    carousel_data: dict
    icp: str
    topic: str
    tone: str = "profissional e empático"
    api_key: Optional[str] = ""


# ── Helpers ──────────────────────────────────────────────────────────────────

def carousel_to_dict(c: CarouselStructure) -> dict:
    return {
        "shortcode": c.shortcode,
        "url": c.url,
        "caption": c.caption,
        "hashtags": c.hashtags,
        "mentions": c.mentions,
        "slide_count": c.slide_count,
        "hook": c.hook,
        "cta": c.cta,
        "body_lines": c.body_lines,
        "emojis": c.emojis,
        "has_link_in_bio": c.has_link_in_bio,
        "engagement_triggers": c.engagement_triggers,
        "slides": [
            {
                "index": s.index,
                "type": s.type,
                "image_url": s.image_url,
                "video_url": s.video_url,
            }
            for s in c.slides
        ],
    }


def dict_to_carousel(d: dict) -> CarouselStructure:
    from extractor import Slide

    slides = [
        Slide(
            index=s["index"],
            type=s["type"],
            image_url=s.get("image_url"),
            video_url=s.get("video_url"),
        )
        for s in d.get("slides", [])
    ]
    return CarouselStructure(
        shortcode=d.get("shortcode", ""),
        url=d.get("url", ""),
        caption=d.get("caption", ""),
        hashtags=d.get("hashtags", []),
        mentions=d.get("mentions", []),
        slides=slides,
        slide_count=d.get("slide_count", len(slides)),
        hook=d.get("hook", ""),
        cta=d.get("cta", ""),
        body_lines=d.get("body_lines", []),
        emojis=d.get("emojis", []),
        has_link_in_bio=d.get("has_link_in_bio", False),
        engagement_triggers=d.get("engagement_triggers", []),
    )


# ── Routes ───────────────────────────────────────────────────────────────────

@app.get("/")
async def index():
    return FileResponse(str(FRONTEND_DIR / "index.html"))


@app.post("/api/extract")
async def extract(req: ExtractRequest):
    ig_user = req.ig_username or os.getenv("INSTAGRAM_USERNAME", "")
    ig_pass = req.ig_password or os.getenv("INSTAGRAM_PASSWORD", "")

    try:
        carousel = extract_carousel(req.url, ig_user, ig_pass)
        return {"success": True, "data": carousel_to_dict(carousel)}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erro ao extrair: {str(e)}")


@app.post("/api/generate")
async def generate(req: GenerateRequest):
    api_key = req.api_key or os.getenv("ANTHROPIC_API_KEY", "")
    if not api_key:
        raise HTTPException(
            status_code=400,
            detail="ANTHROPIC_API_KEY não configurada. Adicione no .env ou informe no campo.",
        )

    if not req.icp:
        raise HTTPException(status_code=400, detail="ICP é obrigatório.")
    if not req.topic:
        raise HTTPException(status_code=400, detail="Tema é obrigatório.")

    try:
        carousel = dict_to_carousel(req.carousel_data)
        result = generate_carousel(carousel, req.icp, req.topic, req.tone, api_key)
        return {"success": True, "data": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erro ao gerar conteúdo: {str(e)}")


@app.get("/api/health")
async def health():
    return {"status": "ok", "version": "1.0.0"}
