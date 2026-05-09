import anthropic
from extractor import CarouselStructure


def _build_structure_summary(carousel: CarouselStructure) -> str:
    lines = [
        f"ESTRUTURA DO CARROSSEL ANALISADO",
        f"================================",
        f"Total de slides: {carousel.slide_count}",
        f"",
        f"HOOK (Slide 1 / Primeira linha do caption):",
        f"  {carousel.hook}",
        f"",
        f"CORPO ({len(carousel.body_lines)} linhas):",
    ]
    for i, line in enumerate(carousel.body_lines, 1):
        lines.append(f"  {i}. {line}")

    lines += [
        f"",
        f"CTA (Chamada para ação):",
        f"  {carousel.cta}",
        f"",
        f"HASHTAGS ({len(carousel.hashtags)}): {', '.join(['#' + h for h in carousel.hashtags[:15]])}",
        f"EMOJIS USADOS: {' '.join(carousel.emojis)}",
        f"MENÇÕES: {', '.join(['@' + m for m in carousel.mentions])}",
        f"LINK NA BIO: {'Sim' if carousel.has_link_in_bio else 'Não'}",
        f"",
        f"GATILHOS DE ENGAJAMENTO DETECTADOS:",
    ]
    for trigger in carousel.engagement_triggers:
        lines.append(f"  • {trigger}")

    lines += [
        f"",
        f"DISTRIBUIÇÃO DE SLIDES:",
        f"  Imagens: {sum(1 for s in carousel.slides if s.type == 'image')}",
        f"  Vídeos: {sum(1 for s in carousel.slides if s.type == 'video')}",
    ]
    return "\n".join(lines)


def generate_carousel(
    carousel: CarouselStructure,
    icp: str,
    topic: str,
    tone: str,
    api_key: str,
) -> dict:
    client = anthropic.Anthropic(api_key=api_key)

    structure_summary = _build_structure_summary(carousel)

    prompt = f"""Você é um especialista em marketing de conteúdo para Instagram com foco em copywriting de alta conversão.

Você analisou um carrossel de referência com a seguinte estrutura:

{structure_summary}

Agora você deve criar um NOVO carrossel aplicando EXATAMENTE a mesma estrutura (mesmo número de slides, mesma lógica de hook + corpo + CTA), mas adaptado para:

**ICP (Perfil de Cliente Ideal):** {icp}
**Tema/Assunto:** {topic}
**Tom de voz:** {tone}

REGRAS OBRIGATÓRIAS:
1. Mantenha EXATAMENTE {carousel.slide_count} slides
2. Slide 1 DEVE ter um hook poderoso que pare o scroll
3. Slides intermediários devem entregar valor real, seguindo a lógica do original
4. Último slide DEVE ter um CTA claro e irresistível
5. Use emojis de forma estratégica (como no original)
6. Crie {min(len(carousel.hashtags), 20)} hashtags relevantes para o tema e ICP
7. Adapte os gatilhos mentais do original: {', '.join(carousel.engagement_triggers) or 'nenhum detectado'}

FORMATO DE RESPOSTA (JSON válido, sem markdown):
{{
  "caption": "texto completo do caption com quebras de linha",
  "slides": [
    {{
      "slide": 1,
      "titulo": "texto principal do slide (headline)",
      "subtitulo": "texto de apoio (opcional)",
      "visual_sugerido": "descrição do visual ideal para este slide"
    }}
  ],
  "hashtags": ["hashtag1", "hashtag2"],
  "hook_analise": "por que este hook funciona para o ICP",
  "cta_analise": "por que este CTA converte para o ICP",
  "dicas_design": "3 dicas de design para este carrossel"
}}"""

    message = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=4096,
        messages=[{"role": "user", "content": prompt}],
    )

    raw = message.content[0].text.strip()

    # Remove possíveis blocos de código markdown
    if raw.startswith("```"):
        raw = re.sub(r"^```[a-z]*\n?", "", raw)
        raw = re.sub(r"\n?```$", "", raw)

    import json, re
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        # Tenta extrair JSON do texto
        match = re.search(r"\{[\s\S]+\}", raw)
        if match:
            data = json.loads(match.group())
        else:
            data = {"raw": raw, "error": "Não foi possível parsear o JSON"}

    return data
