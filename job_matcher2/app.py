# app.py
import os
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from flask_sqlalchemy import SQLAlchemy
db = SQLAlchemy()  # ✅ 單一實例

from werkzeug.security import generate_password_hash, check_password_hash
from config import SQLALCHEMY_DATABASE_URI, SQLALCHEMY_TRACK_MODIFICATIONS, ENABLE_LINKEDIN_SCRAPE
from crawler.crawl_104 import crawl_104
from nlp.match_score import compute_match_score
import urllib.parse



def create_app():
    app = Flask(__name__)
    app.config["SQLALCHEMY_DATABASE_URI"] = SQLALCHEMY_DATABASE_URI
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = SQLALCHEMY_TRACK_MODIFICATIONS
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev_secret_key")
    db.init_app(app)
    return app

app = create_app()

# -----------------------
# Models
# -----------------------
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(200), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    name = db.Column(db.String(100))
    phone = db.Column(db.String(50))
    national_id = db.Column(db.String(50))
    skills = db.Column(db.Text)  # 存成逗號分隔字串

class Job(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    source = db.Column(db.String(50))
    title = db.Column(db.String(500))
    company = db.Column(db.String(255))
    jobLink = db.Column(db.Text)
    match_score = db.Column(db.Float)
    keyword = db.Column(db.String(255))
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=True)  # optional owner for saved jobs
    saved_by = db.Column(db.Integer, nullable=True)  # user id who saved; allow null for initial storage

# -----------------------
# Helpers
# -----------------------
def current_user():
    uid = session.get("user_id")
    if not uid:
        return None
    return User.query.get(uid)

# -----------------------
# Routes: auth
# -----------------------
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        email = request.form["email"].strip()
        pw = request.form["password"]
        pw2 = request.form["password2"]
        name = request.form.get("name", "")
        phone = request.form.get("phone", "")
        nid = request.form.get("nid", "")
        skills = request.form.get("skills", "")

        if pw != pw2:
            flash("兩次密碼不一致", "danger")
            return redirect(url_for("register"))

        if User.query.filter_by(email=email).first():
            flash("此 email 已有人註冊", "danger")
            return redirect(url_for("register"))

        user = User(
            email=email,
            password_hash=generate_password_hash(pw),
            name=name,
            phone=phone,
            national_id=nid,
            skills=skills
        )
        db.session.add(user)
        db.session.commit()

        flash("註冊成功，請登入", "success")
        return redirect(url_for("login"))
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"].strip()
        pw = request.form["password"]
        user = User.query.filter_by(email=email).first()
        if not user or not check_password_hash(user.password_hash, pw):
            flash("帳號或密碼錯誤", "danger")
            return redirect(url_for("login"))
        session["user_id"] = user.id
        flash("登入成功", "success")
        return redirect(url_for("search"))
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    flash("已登出", "info")
    return redirect(url_for("login"))

# -----------------------
# Routes: search
# -----------------------
@app.route("/", methods=["GET"])
def index():
    return redirect(url_for("search"))

@app.route("/search", methods=["GET", "POST"])
def search():
    user = current_user()
    user_skills = ""
    if user and user.skills:
        user_skills = user.skills  # 逗號分隔字串

    keyword = ""
    if request.method == "POST":
        # 取得欄位
        skills_input = request.form.get("skills", "").strip()
        keyword = request.form.get("job_title", "").strip()
        save_skills_flag = request.form.get("save_skills", "off") == "on"

        # 若使用者登入且勾選儲存技能 → 更新 DB
        if save_skills_flag and user:
            user.skills = skills_input
            db.session.commit()

        # 搜尋：104
        encoded_keyword = urllib.parse.quote(keyword + skills_input)
        jobs_104 = crawl_104(encoded_keyword)  # 可調整 pages

        combined = jobs_104

        # 計算相似度
        job_texts = []
        for j in combined:
            txt_parts = [j.get("title",""), j.get("company",""), " ".join(j.get("skill_tags",[])), j.get("intro","")]
            job_texts.append(" ".join([p for p in txt_parts if p]))
        sims = compute_match_score(skills_input, job_texts) if job_texts else []

        # 保存每筆結果到 DB
        for i, j in enumerate(combined):
            score = float(sims[i]) if i < len(sims) else 0.0
            job = Job(
                source=j.get("source",""),
                title=j.get("title",""),
                company=j.get("company",""),
                jobLink=j.get("jobLink",""),
                match_score=round(score*100,2),
                keyword=keyword,
                saved_by=None
            )
            db.session.add(job)
        db.session.commit()  # commit 一次即可

        # ✅ 從 DB 查詢並直接排序 match_score 高到低
        results_db = (
            db.session.query(Job)
            .filter(Job.keyword == keyword)
            .order_by(Job.match_score.desc())
            .all()
        )

        # 傳給 template
        results = []
        for job in results_db:
            results.append({
                "id": job.id,
                "source": job.source,
                "title": job.title,
                "company": job.company,
                "jobLink": job.jobLink,
                "match_score": job.match_score
            })

    else:
        results = []

    return render_template("search.html", user_skills=user_skills, results=results, keyword=keyword)


# =============================================================================
# @app.route("/search", methods=["GET", "POST"])
# def search():
#     user = current_user()
#     user_skills = ""
#     if user and user.skills:
#         user_skills = user.skills  # 逗號分隔字串
# 
#     results = []
#     keyword = ""
#     if request.method == "POST":
#         # 取得欄位（技能可修改並儲存）
#         skills_input = request.form.get("skills", "").strip()
#         keyword = request.form.get("job_title", "").strip()
#         save_skills_flag = request.form.get("save_skills", "off") == "on"
# 
#         # 若使用者登入且勾選儲存技能 → 更新 DB
#         if save_skills_flag and user:
#             user.skills = skills_input
#             db.session.commit()
# 
#         # 搜尋：104
#         encoded_keyword = urllib.parse.quote(keyword + skills_input)
#         jobs_104 = crawl_104(encoded_keyword)  # pages 可調整
# 
#         # LinkedIn（若設定允許且環境支援 selenium）
# # =============================================================================
# #         jobs_linkedin = []
# #         if ENABLE_LINKEDIN_SCRAPE:
# #             try:
# #                 jobs_linkedin = crawl_linkedin(keyword, max_results=10)
# #             except Exception as e:
# #                 print("LinkedIn 爬蟲例外：", e)
# #                 jobs_linkedin = []
# # =============================================================================
# 
#         # combined = jobs_104 + jobs_linkedin
#         combined = jobs_104
# 
#         # 準備 job_texts 供 NLP 計分（組合 title + company + intro + tags）
#         job_texts = []
#         for j in combined:
#             txt_parts = [j.get("title",""), j.get("company",""), " ".join(j.get("skill_tags",[])), j.get("intro","")]
#             job_texts.append(" ".join([p for p in txt_parts if p]))
# 
#         # 計算相似度
#         sims = compute_match_score(skills_input, job_texts) if job_texts else []
# 
#         # 保存每筆結果到 DB (作為搜尋紀錄或初始資料)
#         for i, j in enumerate(combined):
#             score = float(sims[i]) if i < len(sims) else 0.0
#             job = Job(
#                 source=j.get("source",""),
#                 title=j.get("title",""),
#                 company=j.get("company",""),
#                 link=j.get("link",""),
#                 match_score=round(score*100,2),
#                 keyword=keyword,
#                 saved_by=None
#             )
#             db.session.add(job)
#             db.session.commit()
#             results.append({
#                 "id": job.id,
#                 "source": job.source,
#                 "title": job.title,
#                 "company": job.company,
#                 "link": job.link,
#                 "match_score": job.match_score
#             })
#             
#         print(results)
#             
# 
#     return render_template("search.html", user_skills=user_skills, results=results, keyword=keyword)
# 
# =============================================================================
# -----------------------
# Routes: myJobList (save / delete)
# -----------------------
@app.route("/save_job/<int:job_id>", methods=["POST"])
def save_job(job_id):
    user = current_user()
    if not user:
        flash("請先登入再儲存職缺", "warning")
        return redirect(url_for("login"))
    job = Job.query.get(job_id)
    if not job:
        flash("找不到該職缺", "danger")
        return redirect(url_for("search"))
    job.saved_by = user.id
    db.session.commit()
    flash("已儲存到我的職缺清單", "success")
    return redirect(url_for("myJobList"))

@app.route("/myJobList")
def myJobList():
    user = current_user()
    if not user:
        flash("請先登入", "warning")
        return redirect(url_for("login"))

    jobs = Job.query.filter_by(saved_by=user.id).all()
    # 準備 Chart.js 所需資料
    labels = [f"{j.title[:30]}..." for j in jobs]
    scores = [j.match_score for j in jobs]
    return render_template("myJobList.html", jobs=jobs, labels=labels, scores=scores)

@app.route("/delete_job/<int:job_id>", methods=["POST"])
def delete_job(job_id):
    user = current_user()
    if not user:
        flash("請先登入", "warning")
        return redirect(url_for("login"))
    job = Job.query.get(job_id)
    if not job or job.saved_by != user.id:
        flash("無效操作", "danger")
        return redirect(url_for("myJobList"))
    job.saved_by = None
    db.session.commit()
    flash("已從我的職缺移除", "success")
    return redirect(url_for("myJobList"))

# -----------------------
# Run
# -----------------------
if __name__ == "__main__":
    app.run(debug=True)