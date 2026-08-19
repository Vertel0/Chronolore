"""
Time-Aware Anti-Spoiler RAG Engine with Multi-Provider LLM AI Natural Language Synthesis.
Supports:
1. Groq API keys (Groq Key) - Llama 3.3 70B (Ultra-fast, zero rate-limit drops)
2. Google AI Studio API keys (API_KEY...)
3. OpenRouter / OpenAI API keys (sk-...)
4. Strict temporal context filtering (WHERE timeline_index <= user_timeline_index)
"""

import json
import re
import os
import time
import subprocess
import tempfile
import requests
import numpy as np
from typing import List, Tuple, Dict, Any, Optional
from sqlalchemy.orm import Session
from backend.app.models.domain import LoreChunk, Work
from backend.app.models.schemas import SearchResponse, SearchSourceChunk
from backend.app.services.guardrail_service import GuardrailService
from backend.app.core.timeline import parse_timeline_index
from backend.app.core.config import settings


def simple_embedding(text: str) -> np.ndarray:
    """Generates 128-dim normalized embedding vector."""
    vec = np.zeros(128, dtype=np.float32)
    words = text.lower().split()
    for w in words:
        idx = abs(hash(w)) % 128
        vec[idx] += 1.0
    norm = np.linalg.norm(vec)
    if norm > 0:
        vec /= norm
    return vec


STOP_WORDS = {
    "кто", "такой", "что", "где", "почему", "как", "был", "была", "были", "есть",
    "это", "этот", "эта", "эти", "кого", "кому", "чем", "кем", "who", "what", "where",
    "why", "how", "is", "was", "are", "were"
}


def _call_aitunnel_api(payload: dict, timeout: int = 45) -> Optional[str]:
    """
    Calls AITunnel.ru Qwen3.7-Flash API directly via standard urllib with SSL cert bypass and desktop User-Agent.
    """
    aitunnel_key = getattr(settings, "AITUNNEL_API_KEY", "") or ""
    url = "https://api.aitunnel.ru/v1/chat/completions"
    
    # Ensure sufficient token limit for reasoning models
    if "max_tokens" not in payload:
        payload["max_tokens"] = 3500

    data = json.dumps(payload).encode("utf-8")

    import ssl
    import urllib.request

    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE

    req = urllib.request.Request(
        url,
        data=data,
        headers={
            "Authorization": f"Bearer {aitunnel_key}",
            "Content-Type": "application/json",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        }
    )

    try:
        with urllib.request.urlopen(req, context=ctx, timeout=timeout) as response:
            if response.status == 200:
                body = json.loads(response.read().decode("utf-8"))
                if body.get("choices") and len(body["choices"]) > 0:
                    choice = body["choices"][0]
                    msg = choice.get("message", {})
                    content = msg.get("content")
                    if content:
                        return content
                    if msg.get("reasoning_content"):
                        return msg.get("reasoning_content")
                    if msg.get("reasoning_details"):
                        for item in msg["reasoning_details"]:
                            if item.get("text"):
                                return item["text"]
    except Exception as e:
        print(f"[AITunnel Error]: {e}")
    return None


def translate_query_to_english_keywords(query: str) -> List[str]:
    """
    Uses AITunnel Qwen3.7-Flash to dynamically translate a Russian user query into English search keywords,
    character names, houses, relationships, and concepts to search against English Wiki synopses.
    """
    sys_prompt = (
        "You are an expert search query expander for Game of Thrones knowledge base.\n"
        "Translate the user query into comprehensive English search terms and key concept keywords (character names, house names, true parentage, titles, aliases, events, lore terms).\n"
        "Output ONLY a JSON object with key 'keywords' containing a list of lowercase English search terms.\n"
        "Example for 'Кто такой Джон Сноу?': {\"keywords\": [\"jon\", \"snow\", \"stark\", \"targaryen\", \"aegon\", \"lyanna\", \"rhaegar\", \"bastard\", \"parentage\", \"identity\"]}\n"
        "Example for 'Что произошло на Красной Свадьбе?': {\"keywords\": [\"red wedding\", \"wedding\", \"frey\", \"robb\", \"catelyn\", \"edmure\", \"betrayal\", \"massacre\", \"slaughter\"]}\n"
        "Example for 'Что такое валирийская сталь?': {\"keywords\": [\"valyrian steel\", \"steel\", \"sword\", \"valyria\", \"blade\", \"ice\", \"longclaw\", \"oathkeeper\"]}"
    )

    payload = {
        "model": "qwen3.7-flash",
        "messages": [
            {"role": "system", "content": sys_prompt},
            {"role": "user", "content": f"Query: {query}"}
        ],
        "temperature": 0.1
    }
    content = _call_aitunnel_api(payload, timeout=12)
    if content:
        match = re.search(r'\{.*\}', content, re.DOTALL)
        if match:
            try:
                kw_json = json.loads(match.group(0))
                kws = kw_json.get("keywords", [])
                return [str(k).lower().strip() for k in kws if len(str(k)) >= 2]
            except Exception:
                pass

    return []


def extract_search_terms(query: str) -> List[str]:
    """Extracts query tokens and adds dynamic LLM English translations."""
    q_lower = query.lower()
    words = re.findall(r'\w+', q_lower)
    search_terms = set()

    # 1. Direct tokens from user query
    for w in words:
        if len(w) >= 2:
            search_terms.add(w)

    # 2. Dynamic LLM Translation (Translates Russian query terms & character names -> English Wiki Keywords)
    if any(ord(c) > 127 for c in query):
        llm_en_kws = translate_query_to_english_keywords(query)
        if llm_en_kws:
            print(f"[RAG] Dynamic LLM English Search Keywords: {llm_en_kws}")
            search_terms.update(llm_en_kws)

    return list(search_terms)


def score_subtitle_chunk(query_terms: List[str], chunk_text: str, chunk_ti: int = 0, user_ti: int = 0, source_label: str = "") -> float:
    """Calculates relevance score with recency boost and narrative wiki preference."""
    text_lower = chunk_text.lower()
    score = 0.0
    key_terms = [t for t in query_terms if t not in STOP_WORDS and len(t) >= 3]
    
    if not key_terms:
        key_terms = [t for t in query_terms if len(t) >= 3]

    for term in key_terms:
        if term in text_lower:
            score += 3.0 if len(term) > 4 else 1.5

    # Narrative Wiki chunks summarize full plot context, decisions, twists & character arcs:
    if "wiki" in source_label.lower() or "synopsis" in source_label.lower():
        score += 3.5

    # High-relevance concept boost for pivotal revelations & relationships:
    reveal_terms = ["родители", "отец", "мать", "сын", "дочь", "lyanna", "rhaegar", "targaryen", "бастард", "убил", "смерть", "свадьб", "правда", "тайна", "рождение", "born", "wedding", "kill", "death", "secret", "truth", "steel", "sword", "king", "queen", "lord"]
    for rt in reveal_terms:
        if rt in text_lower and any(qt in rt or rt in qt for qt in key_terms):
            score += 3.0

    # Recency boost: chunks closer to user's current episode get significant priority
    if user_ti > 0 and chunk_ti > 0:
        recency_ratio = chunk_ti / user_ti  # 0.0 (very old) to 1.0 (just watched)
        score += recency_ratio * 4.0

    return score


class RAGService:
    @classmethod
    def search_and_answer(
        cls, db: Session, work_id: str, query: str, timeline_index: int, top_k: int = 15
    ) -> SearchResponse:
        """
        Retrieves subtitle & wiki context up to user_timeline_index and uses AI/LLM synthesis
        to generate a fluent, natural language anti-spoiler response.
        """
        work = db.query(Work).filter(Work.id == work_id).first()
        work_type = work.type if work else "tv"
        timeline_info = parse_timeline_index(timeline_index, work_type)

        search_terms = extract_search_terms(query)
        is_ru = any(ord(c) > 127 for c in query)

        # 1. Retrieve subtitle chunks WHERE timeline_index <= user_progress
        chunks = db.query(LoreChunk).filter(
            LoreChunk.work_id == work_id,
            LoreChunk.timeline_index <= timeline_index
        ).all()

        scored_chunks: List[Tuple[LoreChunk, float]] = []

        for chunk in chunks:
            s = score_subtitle_chunk(search_terms, chunk.content, chunk.timeline_index, timeline_index, chunk.source_label)
            if s >= 2.0:  # Require meaningful term match
                scored_chunks.append((chunk, s))

        # 2. Retrieve structured Knowledge Graph EntityFacts WHERE valid_from_timeline_index <= user_progress
        from backend.app.models.domain import Entity, EntityFact
        facts = db.query(EntityFact).join(Entity, EntityFact.entity_id == Entity.id).filter(
            EntityFact.valid_from_timeline_index <= timeline_index
        ).all()

        for fact in facts:
            entity = fact.entity
            fact_text = f"{entity.name} ({fact.attribute_name}): {fact.attribute_value}"
            s = score_subtitle_chunk(search_terms, fact_text, fact.valid_from_timeline_index, timeline_index, fact.source_label)
            # High boost if entity name is directly in search terms
            if any(t in entity.name.lower() or t in entity.id.lower() for t in search_terms if len(t) >= 3):
                s += 7.0
            if s >= 2.0:
                virtual_chunk = LoreChunk(
                    id=f"fact_{fact.id}",
                    work_id=work_id,
                    timeline_index=fact.valid_from_timeline_index,
                    source_label=f"Хроника {fact.source_label}",
                    content=fact_text,
                    summary=fact.attribute_name
                )
                scored_chunks.append((virtual_chunk, s))

        scored_chunks.sort(key=lambda x: x[1], reverse=True)

        # 3-Phase Stratified Chronological Retrieval with recency priority (up to 15 chunks)
        min_ti = 10100000  # S01E01 start
        max_ti = timeline_index
        time_span = max_ti - min_ti

        if time_span > 2000000:  # If user is past early Season 1
            p1_end = min_ti + int(time_span * 0.3)
            p2_end = min_ti + int(time_span * 0.7)

            phase1 = [item for item in scored_chunks if item[0].timeline_index <= p1_end]
            phase2 = [item for item in scored_chunks if p1_end < item[0].timeline_index <= p2_end]
            phase3 = [item for item in scored_chunks if item[0].timeline_index > p2_end]

            top_chunks: List[LoreChunk] = []

            # Prioritize recent events (phase 3) while keeping foundational background
            for item in phase3[:8]:  # Up to 8 recent/current status chunks
                top_chunks.append(item[0])
            for item in phase2[:4]:  # Up to 4 middle evolution chunks
                top_chunks.append(item[0])
            for item in phase1[:3]:  # Up to 3 origin/foundation chunks
                top_chunks.append(item[0])

            # Fill remaining slots up to top_k if any phase was short
            existing_ids = {c.id for c in top_chunks}
            for c, s in scored_chunks:
                if len(top_chunks) >= top_k:
                    break
                if c.id not in existing_ids:
                    top_chunks.append(c)
                    existing_ids.add(c.id)
        else:
            top_chunks = [c for c, s in scored_chunks[:top_k]]

        # Sort top_chunks in chronological order so the LLM reads events from past to present
        top_chunks.sort(key=lambda c: c.timeline_index)

        # Generate AI / LLM Natural Language Response from retrieved contexts
        if top_chunks:
            answer = cls._generate_ai_response(
                query=query,
                top_chunks=top_chunks,
                timeline_label=timeline_info["label"],
                is_ru=is_ru
            )
        else:
            if is_ru:
                answer = f"По состоянию на {timeline_info['label']}: На данный момент в материалах сериала до этой серии еще нет сведений по вашему запросу."
            else:
                answer = f"As of {timeline_info['label']}: There are no mentions or details regarding your query in show material prior to this episode."

        cited_sources = [
            SearchSourceChunk(
                id=c.id,
                source_label=c.source_label,
                timeline_index=c.timeline_index,
                content=c.content,
                summary=c.summary,
                score=round(float(s), 2)
            )
            for c, s in scored_chunks[:top_k]
        ]

        # Anti-Spoiler Guardrail Check
        guardrail_passed, guardrail_notes = GuardrailService.validate_anti_spoiler(
            db=db, work_id=work_id, answer_text=answer, timeline_index=timeline_index
        )

        return SearchResponse(
            query=query,
            timeline_index=timeline_index,
            timeline_label=timeline_info["label"],
            answer=answer,
            cited_sources=cited_sources,
            guardrail_passed=guardrail_passed,
            guardrail_notes=guardrail_notes
        )

    @classmethod
    def _generate_ai_response(
        cls,
        query: str,
        top_chunks: List[LoreChunk],
        timeline_label: str,
        is_ru: bool
    ) -> str:
        """
        Synthesizes a fluent, natural-language LLM response based strictly on retrieved contexts
        via AITunnel Qwen 3.7-Flash / Groq Llama 3.3 70B.
        """
        api_key = settings.GEMINI_API_KEY.strip()
        # Build chronological context from top chunks (up to 15 most relevant, full content untruncated)
        context_text = "\n\n".join([f"[{c.source_label}]: {c.content}" for c in top_chunks[:15]])

        # Universal Anti-Spoiler & Chronological Ground Truth System Prompt
        system_prompt = (
            "CRITICAL ANTI-SPOILER & REASONING INSTRUCTIONS:\n"
            f"1. TIMELINE STRICTNESS: The user is watching Game of Thrones and is currently at episode {timeline_label}.\n"
            "   You have ABSOLUTELY ZERO KNOWLEDGE of anything happening after this point. You must NEVER reveal or hint at future events, deaths, or twists.\n"
            "   Rely EXCLUSIVELY on the provided context below.\n\n"
            "2. CHRONOLOGICAL GROUND TRUTH & CONFLICT RESOLUTION:\n"
            "   The provided context passages are sorted chronologically from earliest to latest episodes.\n"
            "   If facts, beliefs, relationships, or status EVOLVE or CONFLICT over time (e.g. an earlier assumption is later disproved, or a hidden truth/secret is revealed in later seasons):\n"
            "   - The information from the LATEST episode present in the context is the DEFINITIVE CURRENT TRUTH as of this moment.\n"
            "   - When answering, always state the most up-to-date accurate facts first in the current status, and explain the chronological progression/reveal in the history section.\n\n"
            "3. UNIVERSAL TWO-PART RESPONSE STRUCTURE (Apply this exact structure to ANY query - characters, events, lore, places, objects, battles):\n"
            f"   • **Актуальный статус на момент {timeline_label}**\n"
            "     Прямой, точный и ёмкий ответ на суть вопроса, отражающий самое свежее и актуальное положение дел/истину на основе последних серий контекста.\n\n"
            "   • **История развития и ключевые события**\n"
            "     Хронологическая предыстория, причины, как развивались события, и как менялось положение/знание о предмете вопроса от ранних серий к текущей.\n\n"
            "4. Language & Quality: Write in natural, expressive Russian. Anti-hallucination: Do not invent facts not supported by the context."
        )

        user_prompt = (
            f"Вопрос пользователя: {query}\n\n"
            f"Хронологический контекст (серии до {timeline_label}):\n"
            f"{context_text}\n\n"
            f"Дай точный, структурированный и естественный ответ на русском языке с учетом указаний выше."
        )

        print(f"[RAG DEBUG] Sending {len(top_chunks[:15])} full chunks to LLM for query '{query}' at {timeline_label}")
        for i, c in enumerate(top_chunks[:15]):
            print(f"  chunk[{i}]: [{c.source_label}] ti={c.timeline_index}")

        # AITunnel.ru API (qwen3.7-flash) - Primary & Exclusive LLM Provider
        payload = {
            "model": "qwen3.7-flash",
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            "temperature": 0.05,
            "max_tokens": 4000
        }
        ai_text = _call_aitunnel_api(payload, timeout=90)
        if ai_text:
            clean_ai_text = re.sub(r'<thought>.*?</thought>', '', ai_text, flags=re.DOTALL).strip()
            if clean_ai_text:
                return f"[ИИ-Ответ AITunnel Qwen3.7-Flash на момент {timeline_label}]:\n\n" + clean_ai_text

        # Dynamic AI RAG Synthesizer (Offline Fallback if network drops)
        return cls._synthesize_dynamic_subtitle_rag_answer(query, top_chunks, timeline_label, is_ru)

    @classmethod
    def _synthesize_dynamic_subtitle_rag_answer(
        cls,
        query: str,
        top_chunks: List[LoreChunk],
        timeline_label: str,
        is_ru: bool
    ) -> str:
        """
        100% Dynamic RAG Synthesizer: Analyzes retrieved subtitle contexts, extracts key statements
        specifically containing the query subject, and composes a clean natural-language answer.
        """
        search_terms = extract_search_terms(query)
        target_terms = [t for t in search_terms if t not in STOP_WORDS and len(t) >= 3]

        key_dialogues = []
        sources = []

        for c in top_chunks:
            if c.source_label not in sources:
                sources.append(c.source_label)

            clean_text = re.sub(r'<[^>]+>', '', c.content)
            sentences = re.split(r'(?<=[.!?])\s+', clean_text)
            
            for s in sentences:
                s_clean = s.strip()
                if len(s_clean) < 25:
                    continue
                s_lower = s_clean.lower()
                if any(term in s_lower for term in target_terms):
                    if s_clean not in key_dialogues:
                        key_dialogues.append((c.source_label, s_clean))

        sources_str = ", ".join(sources[:3])

        if key_dialogues:
            statement_lines = []
            for src_lbl, stmt in key_dialogues[:4]:
                statement_lines.append(f"• **[{src_lbl}]**: «{stmt}»")

            quotes_formatted = "\n".join(statement_lines)

            if is_ru:
                return (
                    f"На момент серии **{timeline_label}** (Поисковый фоллбэк RAG по субтитрам серий {sources_str}):\n\n"
                    f"{quotes_formatted}\n\n"
                    f"*(Информация извлечена строго в рамках хронологии до серии {timeline_label} без раскрытия спойлеров из будущего).* "
                )
            else:
                return (
                    f"As of **{timeline_label}** (RAG Subtitle Fallback {sources_str}):\n\n"
                    f"{quotes_formatted}"
                )
        else:
            clean_content = re.sub(r'<[^>]+>', '', top_chunks[0].content)
            summary_excerpt = clean_content[:350]
            if is_ru:
                return (
                    f"На момент серии **{timeline_label}** (по субтитрам {top_chunks[0].source_label}):\n\n"
                    f"{summary_excerpt}..."
                )
            else:
                return f"As of {timeline_label} (per subtitles {top_chunks[0].source_label}): {summary_excerpt}..."
