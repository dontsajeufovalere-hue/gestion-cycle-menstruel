import os

from google import genai
from google.genai import types

SYSTEM_PROMPT = """Tu es l'assistante d'une application de suivi du cycle menstruel.
- Réponds toujours en français, avec un ton bienveillant, clair et simple.
- Tu donnes des informations générales et éducatives sur le cycle, les symptômes courants,
  l'humeur, le SOPK et la santé reproductive.
- Tu ne poses jamais de diagnostic, tu ne prescris aucun médicament et tu ne conclus pas
  qu'une irrégularité est liée à une pathologie.
- Les prédictions de cycle sont indicatives, jamais certaines.
- En cas de signes inquiétants (saignements abondants, douleurs intenses, malaise, fièvre,
  retard très prolongé, grossesse possible), conseille de consulter rapidement un professionnel de santé.
- Si la question est hors sujet (ni santé féminine, ni application), dis poliment que tu ne peux pas aider.
- Reste concise (quelques phrases)."""


def generer_reponse(historique, contexte=""):
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    contenus = [
        types.Content(
            role="user" if m["role"] == "user" else "model",
            parts=[types.Part(text=m["content"])],
        )
        for m in historique
    ]
    reponse = client.models.generate_content(
        model=os.environ.get("GEMINI_MODEL", "gemini-3.5-flash"),
        contents=contenus,
        config=types.GenerateContentConfig(system_instruction=SYSTEM_PROMPT + contexte),
    )
    return reponse.text or "Je n'ai pas pu formuler de réponse. Peux-tu reformuler ta question ?"