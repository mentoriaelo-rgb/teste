import re
import httpx
import instaloader
from dataclasses import dataclass, field
from typing import Optional
from urllib.parse import urlparse


@dataclass
class Slide:
    index: int
    type: str  # "image" | "video"
    image_url: Optional[str] = None
    video_url: Optional[str] = None
    alt_text: Optional[str] = None


@dataclass
class CarouselStructure:
    shortcode: str
    url: str
    caption: str
    hashtags: list[str]
    mentions: list[str]
    slides: list[Slide]
    slide_count: int
    hook: str
    cta: str
    body_lines: list[str]
    emojis: list[str]
    has_link_in_bio: bool
    engagement_triggers: list[str]


def _parse_shortcode(url: str) -> str:
    """Extrai o shortcode de uma URL do Instagram."""
    patterns = [
        r"instagram\.com/p/([A-Za-z0-9_\-]+)",
        r"instagram\.com/reel/([A-Za-z0-9_\-]+)",
        r"instagram\.com/tv/([A-Za-z0-9_\-]+)",
    ]
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
    # Tenta usar a URL diretamente como shortcode
    path = urlparse(url).path.strip("/").split("/")
    if len(path) >= 2:
        return path[-1]
    raise ValueError(f"Não foi possível extrair o shortcode da URL: {url}")


def _extract_hook(caption: str) -> str:
    """Extrai a primeira linha como gancho (hook)."""
    lines = [l.strip() for l in caption.split("\n") if l.strip()]
    return lines[0] if lines else ""


def _extract_cta(caption: str) -> str:
    """Detecta chamadas para ação comuns no caption."""
    cta_keywords = [
        r"coment[ae]",
        r"salv[ae]",
        r"compartilh",
        r"segu[ei]",
        r"clique",
        r"acesse",
        r"link na bio",
        r"marqu[ae]",
        r"manda mensagem",
        r"dm",
        r"curta",
        r"like",
        r"comment",
        r"save",
        r"follow",
        r"click",
        r"tap",
        r"swipe",
        r"check",
    ]
    lines = [l.strip() for l in caption.split("\n") if l.strip()]
    for line in reversed(lines):
        lower = line.lower()
        for kw in cta_keywords:
            if re.search(kw, lower):
                return line
    return lines[-1] if lines else ""


def _extract_emojis(text: str) -> list[str]:
    emoji_pattern = re.compile(
        "["
        "\U0001F600-\U0001F64F"
        "\U0001F300-\U0001F5FF"
        "\U0001F680-\U0001F6FF"
        "\U0001F1E0-\U0001F1FF"
        "\U00002700-\U000027BF"
        "\U0001F900-\U0001F9FF"
        "\U00002600-\U000026FF"
        "]+",
        flags=re.UNICODE,
    )
    return list(set(emoji_pattern.findall(text)))


def _detect_engagement_triggers(caption: str) -> list[str]:
    triggers = []
    lower = caption.lower()
    trigger_map = {
        "pergunta ao leitor": r"\?",
        "urgência": r"(agora|hoje|últim[ao]s?|restam|vagas limitadas|não perca)",
        "prova social": r"(pessoas|clientes|usuários|já usam|já fizeram|aprovad)",
        "benefício claro": r"(como|aprend[ae]|descubr|saib[ae]|transform)",
        "curiosidade": r"(segredo|método|estratégia|técnica|truque|hack)",
        "storytelling": r"(quando eu|minha história|um dia|era uma vez|aconteceu)",
        "lista": r"(\d+\s*(passos?|dicas?|formas?|maneiras?|segredos?))",
        "autoridade": r"(anos? de|especialista|certificad|formad|expert)",
    }
    for name, pattern in trigger_map.items():
        if re.search(pattern, lower):
            triggers.append(name)
    return triggers


def extract_carousel(url: str, ig_username: str = "", ig_password: str = "") -> CarouselStructure:
    """
    Extrai a estrutura de um carrossel do Instagram a partir da URL pública.
    Usa instaloader com login opcional para posts privados.
    """
    shortcode = _parse_shortcode(url)

    loader = instaloader.Instaloader(
        download_pictures=False,
        download_videos=False,
        download_video_thumbnails=False,
        download_geotags=False,
        download_comments=False,
        save_metadata=False,
        quiet=True,
    )

    if ig_username and ig_password:
        try:
            loader.login(ig_username, ig_password)
        except Exception:
            pass  # Continua sem login se falhar

    post = instaloader.Post.from_shortcode(loader.context, shortcode)
    caption = post.caption or ""
    hashtags = list(post.caption_hashtags) if post.caption_hashtags else []
    mentions = list(post.caption_mentions) if post.caption_mentions else []

    slides: list[Slide] = []
    if post.typename == "GraphSidecar":
        for i, node in enumerate(post.get_sidecar_nodes()):
            if node.is_video:
                slides.append(Slide(index=i + 1, type="video", video_url=node.video_url))
            else:
                slides.append(Slide(index=i + 1, type="image", image_url=node.display_url))
    elif post.is_video:
        slides.append(Slide(index=1, type="video", video_url=post.video_url))
    else:
        slides.append(Slide(index=1, type="image", image_url=post.url))

    lines = [l.strip() for l in caption.split("\n") if l.strip()]
    body_lines = lines[1:-1] if len(lines) > 2 else lines

    return CarouselStructure(
        shortcode=shortcode,
        url=url,
        caption=caption,
        hashtags=hashtags,
        mentions=mentions,
        slides=slides,
        slide_count=len(slides),
        hook=_extract_hook(caption),
        cta=_extract_cta(caption),
        body_lines=body_lines,
        emojis=_extract_emojis(caption),
        has_link_in_bio="link" in caption.lower() and "bio" in caption.lower(),
        engagement_triggers=_detect_engagement_triggers(caption),
    )
