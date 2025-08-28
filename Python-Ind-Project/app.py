
import streamlit as st 
import pickle
import pandas as pd
import requests
import sqlite3
from datetime import datetime


user_conn = sqlite3.connect("users.db", check_same_thread=False)
user_cursor = user_conn.cursor()
user_cursor.execute("CREATE TABLE IF NOT EXISTS users (username TEXT PRIMARY KEY, password TEXT)")
user_conn.commit()

history_conn = sqlite3.connect("history.db", check_same_thread=False)
history_cursor = history_conn.cursor()
history_cursor.execute("CREATE TABLE IF NOT EXISTS history (username TEXT, movie_title TEXT, timestamp TEXT)")
history_conn.commit()


def add_user(username, password):
    try:
        user_cursor.execute("INSERT INTO users (username, password) VALUES (?, ?)", (username, password))
        user_conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False

def login_user(username, password):
    user_cursor.execute("SELECT * FROM users WHERE username=? AND password=?", (username, password))
    return user_cursor.fetchone()

def change_password(username, old_pwd, new_pwd):
    user_cursor.execute("SELECT * FROM users WHERE username=? AND password=?", (username, old_pwd))
    if user_cursor.fetchone():
        user_cursor.execute("UPDATE users SET password=? WHERE username=?", (new_pwd, username))
        user_conn.commit()
        return True
    return False

def save_history(username, movie_title):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    history_cursor.execute("INSERT INTO history (username, movie_title, timestamp) VALUES (?, ?, ?)", (username, movie_title, timestamp))
    history_conn.commit()

def fetch_history(username):
    history_cursor.execute("SELECT movie_title, timestamp FROM history WHERE username=? ORDER BY timestamp DESC", (username,))
    return history_cursor.fetchall()


movies = pd.DataFrame(pickle.load(open('movie_dict.pkl', 'rb')))
similarity = pickle.load(open('similarity.pkl', 'rb'))

def fetch_poster(movie_id):
    response = requests.get(
        f'https://api.themoviedb.org/3/movie/{movie_id}?api_key=c77a181b577bd9ee480aa7a014d84df5&language=en-US'
    )
    data = response.json()
    if 'poster_path' in data and data['poster_path']:
        return "https://image.tmdb.org/t/p/w500/" + data['poster_path']
    else:
        return "https://via.placeholder.com/500x750?text=No+Image"

def recommend(movie):
    movie_index = movies[movies['title'] == movie].index[0]
    distances = similarity[movie_index]
    movies_list = sorted(list(enumerate(distances)), reverse=True, key=lambda x: x[1])[1:11]

    recommended_movies = []
    recommended_movies_poster = []

    for i in movies_list:
        movie_id = movies.iloc[i[0]].movie_id
        recommended_movies.append(movies.iloc[i[0]].title)
        recommended_movies_poster.append(fetch_poster(movie_id))

    return recommended_movies, recommended_movies_poster

st.set_page_config(page_title="MovieMatch", layout="wide", initial_sidebar_state="expanded", page_icon="🎬")

st.markdown("""
    <style>
        html, body, .stApp {
            background-color: #2b2b2b;
            color: #f5f5f5;
            font-family: 'Segoe UI', sans-serif;
        }
        h1, h2, h4 {
            text-align: center;
            font-weight: 600;
        }
        .stTextInput > div > div > input {
            background-color: #1f1f1f;
            color: #ffffff;
            border-radius: 8px;
            padding: 10px;
            font-size: 16px;
        }
        .stButton>button {
            background-color: #7e57c2;
            color: white;
            font-size: 16px;
            padding: 0.6em 2em;
            border-radius: 8px;
            border: none;
            transition: all 0.3s ease;
        }
        .stButton>button:hover {
            background-color: #5e35b1;
            transform: scale(1.03);
        }
        .stSelectbox>div>div {
            background-color: #1f1f1f;
            color: white;
        }
        .block-container {
            padding-top: 3rem;
        }
    </style>
""", unsafe_allow_html=True)

if 'logged_in' not in st.session_state:
    st.session_state.logged_in = False
if 'username' not in st.session_state:
    st.session_state.username = ""
if 'page' not in st.session_state:
    st.session_state.page = "Recommend"
if 'auth_mode' not in st.session_state:
    st.session_state.auth_mode = "signup"

if not st.session_state.logged_in:
    st.markdown("<h1>🎬 MovieMatch</h1>", unsafe_allow_html=True)
    st.markdown("<h4>AI-Based Movie Recommendation System</h4>", unsafe_allow_html=True)

    colA, colB = st.columns(2)
    with colA:
        if st.button("Sign Up"):
            st.session_state.auth_mode = "signup"
    with colB:
        if st.button("Login"):
            st.session_state.auth_mode = "login"

    user = st.text_input("Username", key="user")
    pwd = st.text_input("Password", type="password", key="pwd")

    if st.session_state.auth_mode == "signup":
        if st.button("Sign Up Now"):
            if user and pwd:
                if add_user(user, pwd):
                    st.success("Signup successful! Please log in.")
                else:
                    st.error("Username already exists")
    else:
        if st.button("Login Now"):
            if login_user(user, pwd):
                st.session_state.logged_in = True
                st.session_state.username = user
                st.session_state.page = "Recommend"
            else:
                st.error("Invalid credentials")

else:
    with st.sidebar:
        st.markdown("## 🎥 MovieMatch Menu")
        st.markdown(f"👤 Logged in as: `{st.session_state.username}`")
        selected_page = st.radio("Navigate", ["🎬 Recommend", "👤 Profile", "🕓 History", "🔓 Logout"])

    if selected_page == "🔓 Logout":
        st.session_state.logged_in = False
        st.session_state.username = ""
        st.session_state.page = "Recommend"
        st.rerun()
    else:
        st.session_state.page = selected_page

    st.markdown("<h1>🍿 Movie Recommendation System</h1>", unsafe_allow_html=True)
    st.divider()

    if st.session_state.page == "🎬 Recommend":
        st.subheader("Movie Recommendations")
        selected = st.selectbox("Choose a movie", movies['title'].values)
        if st.button("Recommend", key="go_recommend"):
            with st.spinner("Fetching recommendations..."):
                names, posters = recommend(selected)
                save_history(st.session_state.username, selected)

               
                cols = st.columns(5)
                for i in range(5):
                    with cols[i]:
                        st.text(names[i])
                        st.image(posters[i])

      
                cols = st.columns(5)
                for i in range(5, 10):
                    with cols[i - 5]:
                        st.text(names[i])
                        st.image(posters[i])

    elif st.session_state.page == "👤 Profile":
        st.subheader("Profile")
        st.info(f"Logged in as: {st.session_state.username}")
        with st.expander("Change Password"):
            old_pwd = st.text_input("Old Password", type="password")
            new_pwd = st.text_input("New Password", type="password")
            if st.button("Update Password"):
                if old_pwd and new_pwd:
                    if change_password(st.session_state.username, old_pwd, new_pwd):
                        st.success("Password updated successfully.")
                    else:
                        st.error("Old password is incorrect.")
                else:
                    st.warning("Please fill out both fields.")

    elif st.session_state.page == "🕓 History":
        st.subheader("Watch History")
        records = fetch_history(st.session_state.username)
        if records:
            for movie, time in records:
                st.write(f"**{movie}**")
                st.caption(f"Watched on: {time}")
        else:
            st.info("No watch history available.")
