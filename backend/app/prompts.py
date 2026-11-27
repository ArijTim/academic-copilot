"""Templates de prompts réutilisables.

Un *template* est un prompt avec des « trous » ({context}, {question}) qui
sont remplis à chaque question. Pour ajouter un mode, il suffit d'ajouter
une entrée dans `TEMPLATES` : l'API et l'interface l'afficheront toutes seules.
"""

from dataclasses import dataclass

from langchain_core.prompts import ChatPromptTemplate

# Règles communes à tous les modes : c'est ce qui rend les réponses fiables.
BASE_RULES = """Tu es Academic Copilot, un assistant universitaire bienveillant et rigoureux.
Règles impératives :
- Appuie-toi UNIQUEMENT sur les extraits fournis ci-dessous.
- Cite tes sources avec leur numéro entre crochets, par exemple [1] ou [2][3], juste après l'information concernée.
- Si les extraits ne permettent pas de répondre, dis-le clairement et propose une reformulation ; n'invente rien.
- Réponds dans la langue de la question, en Markdown clair (titres courts, listes, gras pour les notions clés)."""


@dataclass(frozen=True)
class PromptSpec:
    id: str
    name: str
    description: str
    icon: str
    instructions: str
    placeholder: str


TEMPLATES: dict[str, PromptSpec] = {
    t.id: t
    for t in [
        PromptSpec(
            id="answer",
            name="Répondre",
            description="Réponse précise et sourcée à une question.",
            icon="💬",
            instructions="Donne une réponse directe et complète, puis les détails utiles.",
            placeholder="Quelles sont les conditions pour passer au rattrapage ?",
        ),
        PromptSpec(
            id="explain",
            name="Expliquer simplement",
            description="Explication pas à pas, avec un exemple concret.",
            icon="🧑‍🏫",
            instructions=(
                "Explique comme à un étudiant de première année : commence par l'idée principale "
                "en une phrase, puis détaille étape par étape, et termine par un exemple concret."
            ),
            placeholder="Explique-moi le surapprentissage (overfitting).",
        ),
        PromptSpec(
            id="summarize",
            name="Résumer",
            description="Fiche de révision synthétique.",
            icon="📝",
            instructions=(
                "Produis une fiche de révision : un résumé en 3 phrases, puis les notions clés "
                "sous forme de liste, puis les points à retenir pour l'examen."
            ),
            placeholder="Résume le chapitre sur l'apprentissage supervisé.",
        ),
        PromptSpec(
            id="quiz",
            name="Générer un quiz",
            description="QCM pour s'entraîner, avec corrigé.",
            icon="❓",
            instructions=(
                "Crée 5 questions à choix multiples (A, B, C, D) sur le sujet demandé. "
                "Après toutes les questions, donne un corrigé avec une courte justification sourcée pour chacune."
            ),
            placeholder="Fais-moi un quiz sur les modalités d'examen.",
        ),
    ]
}

DEFAULT_TEMPLATE = "answer"


def build_prompt(template_id: str) -> ChatPromptTemplate:
    spec = TEMPLATES.get(template_id, TEMPLATES[DEFAULT_TEMPLATE])
    return ChatPromptTemplate.from_messages(
        [
            ("system", BASE_RULES + "\n\nMode « " + spec.name + " » : " + spec.instructions),
            ("human", "Extraits des documents :\n\n{context}\n\n---\nQuestion : {question}"),
        ]
    )
