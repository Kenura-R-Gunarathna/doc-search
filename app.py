import os
import re
import streamlit as st
import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer

# ---------- CONFIG ----------
# Define constants for directories
PERSIST_DIR = "./chroma_db"
DOCS_DIR = "./docs"

# ---------- SETUP ----------
st.set_page_config(page_title="Local README Chat", layout="centered")
st.title("Local README Chat Assistant")

# Ensure the document directory exists
if not os.path.exists(DOCS_DIR):
    os.makedirs(DOCS_DIR)

# Initialize persistent ChromaDB client
# This will save your indexed data in the 'chroma_db' folder
client = chromadb.Client(Settings(persist_directory=PERSIST_DIR, is_persistent=True))

# Get or create the collection.
collection = client.get_or_create_collection("readmes")

# ---------- LOAD MODEL ----------
@st.cache_resource
def load_model():
    """Load the Sentence Transformer model and cache it."""
    return SentenceTransformer("all-MiniLM-L6-v2")

model = load_model()

# ---------- INDEXING ----------
def index_files():
    """Scan the DOCS_DIR directory and index markdown/text files."""
    st.info("🔄 Scanning folder and updating database...")
    count = 0
    
    indexed_files = {item['source'] for item in collection.get()['metadatas']}

    for root, _, files in os.walk(DOCS_DIR):
        for file in files:
            if file.endswith((".md", ".txt")):
                path = os.path.join(root, file)
                doc_id = os.path.relpath(path, DOCS_DIR)

                # Skip if already indexed
                if doc_id in indexed_files:
                    continue

                try:
                    with open(path, "r", encoding="utf-8", errors="ignore") as f:
                        text = f.read()
                    if text.strip():  # Only index files with content
                        collection.add(
                            documents=[text],
                            metadatas=[{"source": doc_id}],
                            ids=[doc_id]
                        )
                        count += 1
                except Exception as e:
                    st.error(f"Failed to read or index {path}: {e}")

    if count > 0:
        st.success(f"✅ Indexed {count} new files.")
    else:
        st.warning("No new files found to index.")

# ---------- UI HEADER ----------
with st.sidebar:
    st.header("Controls")
    if st.button("🔁 Rescan Files & Index"):
        index_files()
    if st.button("🧹 Clear Database"):
        try:
            all_ids = collection.get(include=[])['ids']
            if all_ids:
                collection.delete(ids=all_ids)
                st.success("✅ Database cleared successfully.")
            else:
                st.info("Database is already empty.")
        except Exception as e:
            st.error(f"⚠️ Could not clear database: {e}")

# ---------- CHAT STATE ----------
if "messages" not in st.session_state:
    st.session_state.messages = []

# ---------- HELPER FUNCTION ----------
def highlight_query(text, query):
    """Bold words from the query within the text for better readability."""
    if not query:
        return text
    # Escape special characters in query and split into words
    query_words = re.split(r'\s+', re.escape(query))
    # Create a regex pattern to find whole words, case-insensitively
    pattern = r'\b(' + '|'.join(query_words) + r')\b'
    # Substitute found words with their bolded version
    highlighted_text = re.sub(pattern, r'**\1**', text, flags=re.IGNORECASE)
    return highlighted_text

# --- RENDER EXISTING CHAT MESSAGES ---
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        # If it's an assistant message and has results, display them in an expander
        if msg["role"] == "assistant" and "results" in msg and msg["results"]:
            with st.expander("View Relevant Documents"):
                for result in msg["results"]:
                    source = result['source']
                    snippet = result['snippet']
                    
                    st.markdown(f"##### 📄 {source}")
                    st.markdown(f'###### {snippet}', unsafe_allow_html=True)
                    
                    # Use a unique key to prevent Streamlit widget conflicts
                    button_key = f"view_{source}_{msg['id']}"
                    if st.button("View Full Document", key=button_key):
                        try:
                            file_path = os.path.join(DOCS_DIR, source)
                            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                                full_content = f.read()
                            
                            # Use st.dialog to show the full content in a modal
                            @st.dialog(f"Viewing: {source}", width="large")
                            def show_document():
                                st.markdown(full_content, unsafe_allow_html=True)

                            show_document()

                        except FileNotFoundError:
                             st.error(f"Error: Could not find the file at `{file_path}`.")
                        except Exception as e:
                             st.error(f"An error occurred while reading the file: {e}")
                    st.divider()

# ---------- CHAT INPUT ----------
prompt = st.chat_input("Ask about your documentation...")
if prompt:
    # Add user message to chat history
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    # Query the vector DB
    results = collection.query(query_texts=[prompt], n_results=3)

    assistant_response_content = ""
    assistant_response_results = []

    if results and results["documents"] and results["documents"][0]:
        num_results = len(results["documents"][0])
        assistant_response_content = f"💡 I found {num_results} relevant document(s)."

        for doc, meta in zip(results["documents"][0], results["metadatas"][0]):
            snippet = doc[:600].replace("\n", " ")
            highlighted_snippet = highlight_query(snippet, prompt)
            
            # Store structured data instead of pre-formatted HTML
            assistant_response_results.append({
                "source": meta['source'],
                "snippet": f"{highlighted_snippet}..."
            })
    else:
        assistant_response_content = "😕 No relevant documents found."

    # Display assistant response and save to state
    with st.chat_message("assistant"):
        st.markdown(assistant_response_content)
        # Also render the results expander for the *new* message immediately
        if assistant_response_results:
             with st.expander("View Relevant Documents", expanded=True):
                for result in assistant_response_results:
                    source = result['source']
                    snippet = result['snippet']

                    st.markdown(f"##### 📄 {source}")
                    st.markdown(f'###### {snippet}', unsafe_allow_html=True)

                    # Unique key for the button in the new message
                    # Using a hash of the prompt ensures it's unique for this turn
                    button_key = f"view_{source}_{hash(prompt)}"
                    if st.button("View Full Document", key=button_key):
                        try:
                            file_path = os.path.join(DOCS_DIR, source)
                            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                                full_content = f.read()

                            @st.dialog(f"Viewing: {source}", width="large")
                            def show_document():
                                st.markdown(full_content, unsafe_allow_html=True)

                            show_document()
                        except FileNotFoundError:
                             st.error(f"Error: Could not find file at `{file_path}`.")
                        except Exception as e:
                             st.error(f"An error occurred: {e}")
                    st.divider()

    # Add the complete assistant message to the session state
    st.session_state.messages.append({
        "role": "assistant",
        "content": assistant_response_content,
        "results": assistant_response_results,
        "id": hash(prompt) # Add a unique ID for this message turn
    })