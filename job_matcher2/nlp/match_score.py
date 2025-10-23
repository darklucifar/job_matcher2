# nlp/match_score.py
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np

def compute_match_score(user_skills_text, job_texts):
    """
    user_skills_text: 字串 (例如 "Python, SQL, Machine Learning")
    job_texts: list of strings (職缺 title + tags + intro)
    回傳 list of floats (0~1)
    """
    corpus = [user_skills_text] + job_texts
    try:
        vect = TfidfVectorizer().fit_transform(corpus)
        sims = cosine_similarity(vect[0:1], vect[1:]).flatten()
    except Exception:
        # 若 TF-IDF 發生錯誤，回傳 zeros
        sims = np.zeros(len(job_texts))
    return sims.tolist()
