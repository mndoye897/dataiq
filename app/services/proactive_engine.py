import pandas as pd
from datetime import datetime
from app.services.db_loader import get_dataset, get_metadata

_opportunities: dict = {}

async def analyze_business_opportunities(session_id: str) -> dict:
    df = get_dataset(session_id)
    meta = get_metadata(session_id)
    if df is None:
        return {"error": "Pas de données"}

    numeric_cols = df.select_dtypes(include="number").columns.tolist()
    cat_cols = df.select_dtypes(include="object").columns.tolist()
    warnings = []
    opportunities = []
    quick_wins = []

    # Nulls
    null_pct = df.isnull().mean()
    for col in null_pct[null_pct > 0.05].index:
        pct = round(null_pct[col] * 100, 1)
        warnings.append({
            "type": "quality", "icon": "⚠️",
            "title": f"Données manquantes : {col}",
            "description": f"{pct}% de valeurs manquantes.",
            "action": "Complétez ou excluez cette colonne.",
            "impact": "high" if pct > 30 else "medium"
        })

    # Concentration 80/20
    for cat in cat_cols[:3]:
        for num in numeric_cols[:2]:
            try:
                grouped = df.groupby(cat)[num].sum().sort_values(ascending=False)
                total = grouped.sum()
                if total <= 0 or len(grouped) < 2:
                    continue
                top1_pct = round(grouped.iloc[0] / total * 100, 1)
                if top1_pct > 40:
                    opportunities.append({
                        "type": "risk", "icon": "⚠️",
                        "title": f"Dépendance : {grouped.index[0]}",
                        "description": f"{grouped.index[0]} représente {top1_pct}% de {num}.",
                        "action": "Diversifiez vos segments.",
                        "impact": "high"
                    })
            except Exception:
                continue

    # Quick wins
    quick_wins = [
        {"icon": "📊", "title": "Rapport hebdomadaire automatique",
         "description": "Envoyez les KPIs chaque lundi à votre direction.",
         "effort": "Faible", "impact": "Fort"},
        {"icon": "🎯", "title": "Segmenter vos clients",
         "description": "Adaptez votre offre à chaque segment.",
         "effort": "Moyen", "impact": "Très fort"},
    ]

    # AI analysis
    ai_opportunities = []
    try:
        from app.services.gemini_service import chat_with_gemini
        stats = df[numeric_cols[:4]].describe().round(2).to_markdown() if numeric_cols else ""
        prompt = f"""Tu es un consultant business expert.
Analyse cette base et donne 3 opportunités concrètes pour augmenter le chiffre d'affaires.
BASE: {meta['name']} — {meta['rows']:,} lignes
COLONNES: {', '.join(numeric_cols[:6]+cat_cols[:4])}
{stats}

Réponds UNIQUEMENT en JSON:
[{{"icon":"💡","title":"...","description":"...","action":"...","impact_estimate":"...","priority":"immediate"}}]"""
        result = await chat_with_gemini(session_id, prompt, [])
        import json, re
        raw = result.get("answer", "[]")
        raw = re.sub(r'```json|```', '', raw).strip()
        ai_opportunities = json.loads(raw)
    except Exception:
        pass

    score = max(0, min(100, 100 - len(warnings)*10 - len(opportunities)*5))

    result = {
        "session_id": session_id,
        "analyzed_at": datetime.now().isoformat(),
        "database": meta["name"],
        "rows": meta["rows"],
        "opportunities": opportunities[:8],
        "warnings": warnings[:5],
        "quick_wins": quick_wins,
        "ai_opportunities": ai_opportunities,
        "score": score
    }
    _opportunities[session_id] = result
    return result

def get_opportunities(session_id: str):
    return _opportunities.get(session_id, {})