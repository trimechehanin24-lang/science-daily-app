import arxiv

# 1. Utilisation du code de catégorie officiel arXiv pour la biologie cellulaire ("q-bio.CB")
# Tu peux aussi essayer "cs.AI" pour l'intelligence artificielle
sujet = "cat:q-bio.CB"

# 2. Configuration d'un client respectueux des limites de requêtes
client = arxiv.Client(
    page_size=1,
    delay_seconds=3.0,
    num_retries=3
)

# 3. Paramétrage de la recherche
search = arxiv.Search(
    query=sujet,
    max_results=1,
    sort_by=arxiv.SortCriterion.SubmittedDate
)

# 4. Exécution et affichage
try:
    results = list(client.results(search))
    if results:
        article = results[0]
        print("=== ARTICLE TROUVÉ ===")
        print("Titre :", article.title)
        print("Auteurs :", [author.name for author in article.authors])
        print("Date :", article.published.strftime("%d-%m-%Y"))
        print("\nRésumé :\n", article.summary[:300], "...")
        print("\nLien PDF :", article.pdf_url)
    else:
        print("Aucun article trouvé.")
except Exception as e:
    print("Erreur de connexion :", e)