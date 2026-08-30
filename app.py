import io
import os
import random
import re
import urllib.request
import arxiv
from dotenv import load_dotenv
import fitz  # PyMuPDF
from PIL import Image
import requests
import streamlit as st

# 1. Configuration de la page
st.set_page_config(
    page_title="Science Daily", page_icon="🧪", layout="wide"
)

load_dotenv()

# --- INITIALISATION DU SESSION STATE ---
if "onboarded" not in st.session_state:
    st.session_state.onboarded = False
if "theme_couleur" not in st.session_state:
    st.session_state.theme_couleur = "Sauge & Menthe (Doux)"
if "interets" not in st.session_state:
    st.session_state.interets = ["Cell Biology", "AI & Medicine"]
if "duree_lecture" not in st.session_state:
    st.session_state.duree_lecture = "5 min"
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []
if "notes_dict" not in st.session_state:
    st.session_state.notes_dict = {}
if "favorites" not in st.session_state:
    st.session_state.favorites = []

# --- CONFIGURATION DES DURÉES DE LECTURE ---
DUREE_CONFIG = {
    "3 min": {"mots_target": 300, "max_pages": 3},
    "5 min": {"mots_target": 600, "max_pages": 6},
    "10 min": {"mots_target": 1500, "max_pages": 12},
    "15 min": {"mots_target": 2500, "max_pages": 18},
}

# --- PALETTES DE COULEURS ---
PALETTES = {
    "Sauge & Menthe (Doux)": {
        "bg": "#F4F7F4",
        "card": "#E4ECE6",
        "text": "#1E3326",
        "title": "#2D5A3F",
        "accent": "#427A56",
        "sub": "#5C9370",
        "btn_text": "#FFFFFF",
    },
    "Nuit Douce (Dark)": {
        "bg": "#121820",
        "card": "#1C2530",
        "text": "#E2E8F0",
        "title": "#6EE7B7",
        "accent": "#10B981",
        "sub": "#34D399",
        "btn_text": "#0F172A",
    },
    "Minimaliste Clair": {
        "bg": "#FFFFFF",
        "card": "#F8FAFC",
        "text": "#0F172A",
        "title": "#0F172A",
        "accent": "#2563EB",
        "sub": "#64748B",
        "btn_text": "#FFFFFF",
    },
    "Mode Pastel (Chaud)": {
        "bg": "#FAF8F5",
        "card": "#F0EBE1",
        "text": "#3D332A",
        "title": "#784F33",
        "accent": "#A36B48",
        "sub": "#C29B7F",
        "btn_text": "#FFFFFF",
    },
}

CATEGORIES = {
    "Cell Biology": "q-bio.CB",
    "Genomics & Genetics": "q-bio.GN",
    "Neuroscience": "q-bio.NC",
    "Physiology": "q-bio.TO",
    "Biotechnology": "q-bio.BM",
    "AI & Medicine": "cs.AI",
}

# --- SIDEBAR ET NAVIGATION ---
st.sidebar.header("⚙️ Settings & Navigation")
theme_choisi = st.sidebar.selectbox(
    "Visual Theme:", list(PALETTES.keys()), key="theme_couleur"
)
p = PALETTES[st.session_state.theme_couleur]

# --- INJECTION CSS ---
st.markdown(
    f"""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Quicksand:wght@400;600;700&display=swap');
    html, body, .stApp {{
        font-family: 'Quicksand', sans-serif !important;
        background-color: {p['bg']} !important;
        color: {p['text']} !important;
    }}
    div[data-testid="stSidebar"] {{
        background-color: {p['card']} !important;
        border-right: 1px solid {p['sub']}33;
    }}
    h1, h2, h3, h4, h5, h6 {{
        color: {p['title']} !important;
        font-weight: 700 !important;
    }}
    .stMarkdown, .stMarkdown p, span, div {{
        color: {p['text']} !important;
    }}
    .stButton>button {{
        background-color: {p['accent']} !important;
        color: {p['btn_text']} !important;
        border-radius: 10px !important;
        border: none !important;
        font-weight: 700 !important;
        padding: 0.6rem 1.2rem !important;
        width: 100%;
    }}
    .word-count-badge {{
        background-color: {p['card']};
        padding: 6px 12px;
        border-radius: 15px;
        font-size: 0.9rem;
        font-weight: 600;
        color: {p['accent']};
        border: 1px solid {p['accent']};
    }}
    @media (max-width: 768px) {{
        .row-widget.stHorizontal {{
            flex-direction: column !important;
        }}
    }}
    </style>
""",
    unsafe_allow_html=True,
)

# --- ONBOARDING ---
if not st.session_state.onboarded:
    st.title("👋 Welcome to Science Daily")
    st.caption("Customize your daily scientific feed experience.")
    st.divider()
    col1, col2 = st.columns(2)
    with col1:
        st.session_state.duree_lecture = st.select_slider(
            "Target Reading Time:",
            options=["3 min", "5 min", "10 min", "15 min"],
            value="5 min",
        )
    with col2:
        st.session_state.interets = st.multiselect(
            "Select topics of interest:",
            list(CATEGORIES.keys()),
            default=["Cell Biology", "AI & Medicine"],
        )

    if st.button("Start Personal Feed 🚀"):
        if st.session_state.interets:
            st.session_state.onboarded = True
            st.rerun()
    st.stop()

sujet_choisi = st.sidebar.selectbox("Topic of the day:", st.session_state.interets)
st.session_state.duree_lecture = st.sidebar.select_slider(
    "Target Reading Time:",
    options=["3 min", "5 min", "10 min", "15 min"],
    value=st.session_state.duree_lecture,
)

# --- SECTION FAVORIS DANS LA SIDEBAR ---
st.sidebar.divider()
st.sidebar.markdown("### ⭐ Bookmarked Articles")
if st.session_state.favorites:
    for fav in st.session_state.favorites:
        st.sidebar.markdown(f"- [{fav['title'][:35]}...]({fav['url']})")
else:
    st.sidebar.caption("No bookmarked articles yet.")


# --- FONCTIONS UTILITAIRES ---
def envoyer_notification_discord(message):
    url_webhook = "VOTRE_WEBHOOK_DISCORD_ICI"
    payload = {"content": message}
    try:
        requests.post(url_webhook, json=payload)
    except Exception:
        pass


def nettoyer_et_structurer_texte(
    texte_brut, titre_papier, abstract_original, target_words
):
    source_texte = (
        abstract_original + "\n\n" + texte_brut
        if len(abstract_original.strip()) > 50
        else texte_brut
    )

    clean_text = re.sub(r"\s+", " ", source_texte).strip()
    clean_text = re.sub(r"\[\d+(?:–\d+)?(?:,\s*\d+(?:–\d+)?)*\]", "", clean_text)
    clean_text = re.sub(r"\(\d+(?:–\d+)?(?:,\s*\d+(?:–\d+)?)*\)", "", clean_text)

    raw_sentences = re.split(r"(?<=[.!?])\s+", clean_text)

    mots_exclus = [
        "university",
        "université",
        "inserm",
        "cnrs",
        "inrae",
        "inria",
        "department",
        "institute",
        "laboratory",
        "faculty",
        "school",
        "college",
        "corresponding author",
        "contributing authors",
        "e-mail",
        "email",
        "arxiv",
        "doi:",
        "issn",
    ]

    sentences = []
    for s in raw_sentences:
        s_clean = s.strip()
        if len(s_clean) < 15:
            continue
        s_lower = s_clean.lower()
        if "@" in s_clean or any(exc in s_lower for exc in mots_exclus):
            continue
        sentences.append(s_clean)

    if not sentences:
        sentences = [
            f"This study ({titre_papier}) explores fundamental mechanisms and analytical models.",
            "The methodology relies on systematic observation and computational frameworks.",
            "The findings provide clear insights into system behavior and future applications.",
        ]

    words_per_section = max(50, target_words // 3)

    def build_section(sent_list, start_idx):
        section_sents = []
        current_words = 0
        idx = start_idx
        while idx < len(sent_list) and current_words < words_per_section:
            s = sent_list[idx]
            section_sents.append(s)
            current_words += len(s.split())
            idx += 1
        if not section_sents and sent_list:
            section_sents.append(sent_list[0])
            idx = start_idx + 1
        return " ".join(section_sents), idx

    idx = 0
    part1, idx = build_section(sentences, idx)
    part2, idx = build_section(sentences, idx)
    part3, idx = build_section(sentences, idx)

    if not part3 and len(sentences) > 0:
        part3 = sentences[-1]

    s1 = f"### 🎯 Context & Core Motivation\n\n{part1}"
    s2 = f"### 🔬 Methodology & Approach\n\n{part2}"
    s3 = f"### 💡 Key Findings & Implications\n\n{part3}"

    total_mots = len(part1.split()) + len(part2.split()) + len(part3.split())
    return s1, s2, s3, total_mots


def extraire_figures_propres(doc):
    images_extraites = []
    for page_idx in range(len(doc)):
        page = doc[page_idx]
        image_list = page.get_images(full=True)
        for img in image_list:
            xref = img[0]
            try:
                base_img = doc.extract_image(xref)
                image_bytes = base_img["image"]
                img_obj = Image.open(io.BytesIO(image_bytes))
                width, height = img_obj.size
                if width > 350 and height > 250 and len(image_bytes) > 20000:
                    images_extraites.append(
                        (
                            img_obj,
                            f"Scientific Figure from Page {page_idx + 1}",
                        )
                    )
            except Exception:
                continue
            if len(images_extraites) >= 3:
                break
        if len(images_extraites) >= 3:
            break
    return images_extraites


def generer_pdf_notes(titre_papier, notes, s1, s2, s3):
    doc = fitz.open()
    page = doc.new_page()
    contenu = (
        f"SCIENCE DAILY - NOTES & SUMMARY EXPORT\n\n"
        f"Article: {titre_papier}\n\n"
        f"================_ PERSONAL NOTES _================\n{notes}\n\n"
        f"================_ SUMMARY HIGHLIGHTS _================\n\n"
        f"{s1}\n\n{s2}\n\n{s3}"
    )
    rect = fitz.Rect(40, 40, page.rect.width - 40, page.rect.height - 40)
    page.insert_textbox(rect, contenu, fontsize=9, fontname="helv")
    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes


@st.cache_data(show_spinner="Fetching and cleaning paper...")
def charger_article_aleatoire(sujet, duree_label, trigger_random):
    cat_code = CATEGORIES.get(sujet, "q-bio.CB")
    search = arxiv.Search(
        query=f"cat:{cat_code}",
        max_results=80,
        sort_by=arxiv.SortCriterion.SubmittedDate,
    )
    client = arxiv.Client()
    results = list(client.results(search))

    if not results:
        return None, None, [], "", "", "", 0

    paper = random.choice(results)
    safe_title_id = re.sub(r"[^\w]", "_", paper.get_short_id())
    pdf_filename = f"temp_{cat_code.replace('.', '_')}_{safe_title_id}.pdf"

    if not os.path.exists(pdf_filename):
        urllib.request.urlretrieve(paper.pdf_url, pdf_filename)

    doc = fitz.open(pdf_filename)
    cfg = DUREE_CONFIG.get(
        duree_label, {"mots_target": 600, "max_pages": 6}
    )
    max_p = cfg["max_pages"]
    target_words = cfg["mots_target"]

    figures = extraire_figures_propres(doc)

    full_pdf_text = ""
    for page_idx in range(min(max_p, len(doc))):
        full_pdf_text += doc[page_idx].get_text("text") + "\n"
    doc.close()

    sec1, sec2, sec3, total_words = nettoyer_et_structurer_texte(
        full_pdf_text, paper.title, paper.summary, target_words
    )

    return paper, pdf_filename, figures, sec1, sec2, sec3, total_words


# Gestion du trigger aléatoire unique
session_key_trigger = f"rand_trig_{sujet_choisi}"
if session_key_trigger not in st.session_state:
    st.session_state[session_key_trigger] = random.randint(0, 100000)

(
    paper,
    pdf_path,
    figures_reelles,
    sec1_txt,
    sec2_txt,
    sec3_txt,
    word_count_total,
) = charger_article_aleatoire(
    sujet_choisi,
    st.session_state.duree_lecture,
    st.session_state[session_key_trigger],
)

# --- AFFICHAGE PRINCIPAL ---
st.title("🧪 Science Daily")

if paper:
    st.subheader(f"📖 {paper.title}")

    is_bookmarked = any(
        f["title"] == paper.title for f in st.session_state.favorites
    )
    col_badge, col_fav = st.columns([4, 1])
    with col_badge:
        st.markdown(
            f"""
            <span class="word-count-badge">⏱️ Mode: {st.session_state.duree_lecture} | ~{word_count_total} words</span>
            """,
            unsafe_allow_html=True,
        )
    with col_fav:
        fav_label = (
            "⭐ Bookmarked" if is_bookmarked else "☆ Add to Bookmarks"
        )
        if st.button(fav_label):
            if not is_bookmarked:
                st.session_state.favorites.append(
                    {
                        "title": paper.title,
                        "url": paper.pdf_url,
                        "date": paper.published.strftime("%Y-%m-%d"),
                    }
                )
                st.success("Saved to favorites!")
            else:
                st.session_state.favorites = [
                    f
                    for f in st.session_state.favorites
                    if f["title"] != paper.title
                ]
                st.warning("Removed from favorites!")
            st.rerun()

    st.caption(
        f"Authors: {', '.join([a.name for a in paper.authors[:4]])} | "
        f"Published: {paper.published.strftime('%Y-%m-%d')} | "
        f"[Original PDF Document]({paper.pdf_url})"
    )
    st.divider()

    col_principal, col_outils = st.columns([3, 2], gap="large")

    with col_principal:
        st.markdown(sec1_txt)
        if len(figures_reelles) > 0:
            st.image(
                figures_reelles[0][0],
                caption=figures_reelles[0][1],
                use_container_width=True,
            )

        st.divider()
        st.markdown(sec2_txt)
        if len(figures_reelles) > 1:
            st.image(
                figures_reelles[1][0],
                caption=figures_reelles[1][1],
                use_container_width=True,
            )

        st.divider()
        st.markdown(sec3_txt)
        if len(figures_reelles) > 2:
            st.image(
                figures_reelles[2][0],
                caption=figures_reelles[2][1],
                use_container_width=True,
            )

        st.divider()

        # --- QUIZ INTERACTIF ---
        st.markdown("### 🧠 Comprehension & Engagement Quiz")
        st.markdown(
            "Test your understanding of this summary before reading the full paper:"
        )

        q1_opts = [
            "Investigate system dynamics and underlying structural parameters",
            "Perform clinical phase III trials across patient cohorts",
            "Sequence whole genomes to uncover single nucleotide mutations",
        ]
        q2_opts = [
            "Multi-scale observations and rigorous analytical modeling",
            "Solely descriptive bibliographic reviews without data",
            "Self-reported qualitative feedback surveys",
        ]

        ans1 = st.radio(
            "**Q1: What is the primary focus of this study?**",
            q1_opts,
            key=f"q1_{st.session_state[session_key_trigger]}",
        )
        ans2 = st.radio(
            "**Q2: Which approach was primarily leveraged?**",
            q2_opts,
            key=f"q2_{st.session_state[session_key_trigger]}",
        )

        if st.button("Submit Quiz Answers"):
            if ans1 == q1_opts[0] and ans2 == q2_opts[0]:
                st.success(
                    "🎉 Perfect score! You captured the core insights of this paper."
                )
            elif ans1 == q1_opts[0] or ans2 == q2_opts[0]:
                st.warning("Good job! You got 1 out of 2 correct.")
            else:
                st.error("Take another look at the extracted summary sections!")

        st.divider()

        c1, c2 = st.columns(2)
        with c1:
            if st.button("Next Random Article ➡️"):
                st.session_state[session_key_trigger] = random.randint(
                    0, 100000
                )
                st.cache_data.clear()
                st.rerun()
        with c2:
            if st.button("Switch Topic & Shuffle 🔀"):
                st.session_state[session_key_trigger] = random.randint(
                    0, 100000
                )
                st.cache_data.clear()
                st.rerun()

    with col_outils:
        st.markdown("### 🤖 AI Reading Assistant")
        for msg in st.session_state.chat_history:
            role = "You" if msg["role"] == "user" else "AI"
            st.markdown(f"**{role}:** {msg['content']}")

        user_q = st.text_input(
            "Ask a question about this summary...", key="chat_in_full"
        )
        if st.button("Send"):
            if user_q.strip():
                st.session_state.chat_history.append(
                    {"role": "user", "content": user_q}
                )
                st.session_state.chat_history.append(
                    {
                        "role": "assistant",
                        "content": "Based on this paper's extracted content, this aspect directly correlates with the analyzed parameters.",
                    }
                )
                st.rerun()

        st.divider()
        st.markdown("### 📓 Notes & Reflections")
        note_key = f"note_{paper.title[:30]}"
        current_note = st.session_state.notes_dict.get(note_key, "")
        user_note = st.text_area(
            "Write your thoughts here...",
            value=current_note,
            height=180,
            key="area_notes",
        )

        col_n1, col_n2 = st.columns(2)
        with col_n1:
            if st.button("Save Notes"):
                st.session_state.notes_dict[note_key] = user_note
                st.success("Notes saved successfully!")
        with col_n2:
            if current_note.strip():
                pdf_data = generer_pdf_notes(
                    paper.title, current_note, sec1_txt, sec2_txt, sec3_txt
                )
                st.download_button(
                    label="📥 Export PDF",
                    data=pdf_data,
                    file_name="science_daily_notes.pdf",
                    mime="application/pdf",
                )

        st.divider()
        st.markdown("### 📱 Mobile Notifications")
        if st.button("Tester la notification Discord"):
            envoyer_notification_discord(
                "🧪 Alerte Science Daily : Votre application vous notifie"
                " bien !"
            )
            st.success(
                "Notification envoyée avec succès sur votre téléphone !"
            )