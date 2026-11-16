"""Orchestrates a recommendation.

  recommend()         sync: load precedents, optional use-case similarity, match, shape response
  attach_explanation  async: LLM explanation with grounding check, cache, and a template fallback

The matcher decides what is recommended; the LLM only explains it."""
import logging
from functools import lru_cache

from fastapi.concurrency import run_in_threadpool
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.errors import GroundingError, ProviderError
from app.core.ratelimit import get_limiters
from app.providers.embeddings.base import Embedder
from app.providers.llm.base import LLMProvider
from app.repositories import precedent_repo
from app.schemas.catalog import ComponentSpec, RuleSpec
from app.schemas.recommend import (
    CitationOut, ExcludedOut, ExplanationOut, FindingOut, MatchOut, PrecedentOut,
    RecommendRequest, RecommendResponse,
)
from app.services import cache, explainer, similarity
from app.services.catalog import load_components, load_rules
from app.services.matcher import PrecedentView, Requirements, match

log = logging.getLogger(__name__)


@lru_cache(maxsize=1)
def _catalog() -> dict[str, list[ComponentSpec]]:
    return load_components()


@lru_cache(maxsize=1)
def _rules() -> list[RuleSpec]:
    return load_rules()


def _similarity(db: Session, embedder: Embedder | None, req: RecommendRequest,
                views: list[PrecedentView], notices: list[str]) -> dict | None:
    """Similarity map for the matcher, or None. Embedding problems degrade to profile-only
    ranking with a notice; they never fail the request."""
    if not req.use_case or not views:
        return None
    if embedder is None:
        notices.append("use_case was ignored because embeddings are disabled (EMBEDDING_PROVIDER=none).")
        return None
    try:
        res = similarity.use_case_similarity(db, embedder, req.use_case, [v.id for v in views])
    except ProviderError as e:
        log.warning("embedding unavailable: %s", e.message)
        notices.append("use_case could not be embedded right now; ranking used your profile only.")
        return None
    if res is None:
        notices.append("No precedents have embeddings yet (run scripts.embed_precedents); "
                       "ranking used your profile only.")
        return None
    if res.filled:
        notices.append(f"{res.filled} precedent(s) have no embedding and got a neutral similarity.")
    return res.by_id


def recommend(db: Session, req: RecommendRequest, embedder: Embedder | None = None) -> RecommendResponse:
    views = [PrecedentView.from_orm(p) for p in precedent_repo.list_all(db)]
    requirements = Requirements(
        data_type=req.data_type, scale=req.scale, latency_need=req.latency_need,
        budget_tier=req.budget_tier, hosting=req.hosting,
    )
    notices: list[str] = []
    sim = _similarity(db, embedder, req, views, notices)
    result = match(views, requirements, _catalog(), _rules(), similarity=sim, limit=req.limit)

    matches = [
        MatchOut(
            precedent_id=m.precedent.id, title=m.precedent.title, score=m.score,
            evidence_level=m.precedent.evidence_level, source_url=m.precedent.source_url,
            stack=dict(m.precedent.components), breakdown=dict(m.breakdown),
            warnings=[FindingOut(rule_id=w.rule_id, severity=w.severity,
                                 message=w.message, components=list(w.components))
                      for w in m.warnings],
        )
        for m in result.matches
    ]
    excluded = [ExcludedOut(precedent_id=e.precedent.id, title=e.precedent.title, reason=e.reason)
                for e in result.excluded]

    note = None
    if not views:
        note = "No precedents are loaded yet. Run scripts.seed_db after adding verified entries."
    elif not matches:
        note = "No precedent fits these requirements. See `excluded` for why each was ruled out."

    return RecommendResponse(
        requirements=requirements.as_dict(), matches=matches, excluded=excluded, note=note,
        similarity_used=sim is not None, notices=notices,
    )


def _citations(matches: list[MatchOut]) -> list[CitationOut]:
    return [CitationOut(ref=i, precedent_id=m.precedent_id, title=m.title, source_url=m.source_url)
            for i, m in enumerate(matches, 1)]


def _fallback(resp: RecommendResponse, why: str) -> ExplanationOut:
    return ExplanationOut(text=explainer.template_explanation(resp.requirements, resp.matches),
                          source="template", citations=_citations(resp.matches), note=why)


async def attach_explanation(db: Session, llm: LLMProvider, req: RecommendRequest,
                             resp: RecommendResponse) -> RecommendResponse:
    """Fill resp.explanation. Never raises for LLM trouble: the matches are the product and the
    explanation is a bonus, so failures fall back to a deterministic template."""
    if not req.explain or not resp.matches:
        return resp
    system, prompt = explainer.build_prompt(resp.requirements, req.use_case, resp.matches)
    key = cache.make_key("explanation", llm.name, system, prompt)  # prompt holds all the data

    hit = await run_in_threadpool(cache.get, db, key)
    if hit and isinstance(hit.get("text"), str):
        resp.explanation = ExplanationOut(text=hit["text"], source="llm", cached=True,
                                          citations=_citations(resp.matches))
        return resp

    allowed, _ = get_limiters()["llm"].check("global")
    if not allowed:
        resp.explanation = _fallback(resp, "The explanation budget is used up for this minute; "
                                           "showing a standard summary.")
        return resp
    try:
        text, attempts = await explainer.generate_grounded(
            llm, system, prompt, resp.matches, _catalog(), settings.EXPLAIN_MAX_ATTEMPTS)
    except ProviderError as e:
        log.warning("LLM unavailable: %s", e.message)
        resp.explanation = _fallback(resp, "The language model is unavailable; showing a standard summary.")
        return resp
    except GroundingError as e:
        log.warning("LLM output rejected after retries: %s", "; ".join(e.problems))
        resp.explanation = _fallback(resp, "The model's answer failed the grounding check; "
                                           "showing a standard summary.")
        return resp

    await run_in_threadpool(cache.put, db, key, "explanation", {"text": text},
                            settings.EXPLANATION_CACHE_TTL_SECONDS)
    resp.explanation = ExplanationOut(text=text, source="llm", attempts=attempts,
                                      citations=_citations(resp.matches))
    return resp


def to_precedent_out(p) -> PrecedentOut:
    v = PrecedentView.from_orm(p)
    return PrecedentOut(
        id=p.id, title=p.title, use_case=p.use_case, data_type=p.data_type, scale=p.scale,
        latency_need=p.latency_need, budget_tier=p.budget_tier, hosting=p.hosting,
        stack=dict(v.components), results=p.results or {}, evidence_level=v.evidence_level,
        source_url=p.source_url, source_type=p.source_type,
    )
