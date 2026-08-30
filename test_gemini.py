import os
import arxiv
from dotenv import load_dotenv
from google import genai

# 1. Charger la clé API depuis le fichier .env
load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")

# 2. Initialiser le client Gemini
client_gemini = genai.Client(api_key=api_key)

# 3. Récupérer un article depuis arXiv
client_arxiv = arxiv.Client(page_size=1, delay_seconds=3.0)
search = arxiv.Search(
    query="cat:q-bio.CB", 
    max_results=1, 
    sort_by=arxiv.SortCriterion.SubmittedDate
)
results = list(client_arxiv.results(search))

if results:
    article = results[0]
    print("Article extrait :", article.title)
    print("=" * 60)
    
    # 4. Formuler les instructions (prompt) pour l'IA
    prompt = f"""
    Tu es un assistant scientifique pédagogue.
    Voici les informations d'un article scientifique récents :
    Titre : {article.title}
    Résumé originel : {article.summary}

    Effectue les tâches suivantes en français :
    1. Propose un résumé clair, synthétique et vulgarisé (en 4 à 5 phrases).
    2. Liste 3 points clés à retenir sous forme de puces.
    3. Crée un quiz rapide de 2 questions à choix multiples (QCM) pour vérifier la compréhension, avec 3 options par question et indique la bonne réponse à la fin.
    """

    # 5. Appeler le modèle Gemini
    response = client_gemini.models.generate_content(
        model="gemini-3.6-flash",
        contents=prompt
    )

    print(response.text)
else:
    print("Aucun article n'a été trouvé.")