# # 🤖 Local README Search Assistant

A lightweight, offline **ChatGPT-style search assistant** for browsing your local `.md` and `.txt` documentation files.  
It uses **Sentence Transformers** for semantic understanding and **ChromaDB** for fast vector search.

---

## 🚀 Features

- 🔍 **Semantic search** — understands meaning, not just keywords  
- 💾 **Persistent ChromaDB storage** — no need to re-index every time  
- 💬 **ChatGPT-like interface** using Streamlit  
- 🔄 **Rescan Files button** to update the database when files change  
- 📂 **Recursive indexing** — searches through all subfolders in your `readmes` directory  
- 🧠 **Completely offline** after first model download  

---

## 🧩 Requirements

- Python **3.9+**
- Basic PC (even 2 GB GPU or CPU-only works fine)
- Windows / Linux / macOS

---

## 📦 Installation

1. **Clone or copy the project folder** and open a terminal inside it.

2. (Optional) Create and activate a virtual environment:

```bash
python -m venv venv
venv\Scripts\activate        # On Windows
# or
source venv/bin/activate     # On Linux/Mac
```

## Run the App

```bash
(.venv) $ streamlit run app.py
```
