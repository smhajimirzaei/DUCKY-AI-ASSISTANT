import csv
import os
from typing import List, Tuple
import tiktoken as tkn
from PyPDF2 import PdfReader
from openai import OpenAI
from sklearn.neighbors import NearestNeighbors
import numpy as np
import services.llm
from pdf2image import convert_from_path
from PIL import Image
import io

# Global configuration
EMBEDDING_MODEL = "text-embedding-3-small"  # OpenAI's best embeddings as of Feb 2024
CSV_FILE_PATH = "data/ThePragmaticProgrammer.embeddings.csv"
PDF_PATH = "data/ThePragmaticProgrammer.pdf"

async def ask_book(query: str, return_image: bool = False):
    """
    Main RAG (Retrieval Augmented Generation) implementation.
    Takes a query about the book and returns relevant information with optional page image.
    
    Returns:
    {
        "answer": str,           # Generated response using context
        "page_number": int,      # Page where context was found
        "context": str,          # Text chunk used for answer
        "image_data": bytes      # Optional PNG of page if return_image=True
    }
    """
    # Keep the OpenAI client configuration
    client = OpenAI(
        base_url='http://aitools.cs.vt.edu:7860/openai/v1',
        api_key="aitools"
    )

    if not os.path.exists(CSV_FILE_PATH):
        pages_text = __extract_text_from_pdf(PDF_PATH)
        chunks = [(page, text) for page, text in pages_text]
        embeddings = await __calculate_embeddings(client, [text for _, text in chunks])
        save_embeddings_to_csv(CSV_FILE_PATH, "ThePragmaticProgrammer", [page for page, _ in chunks], embeddings, [text for _, text in chunks])
    
    embeddings_data = load_embeddings_from_csv(CSV_FILE_PATH)
    embeddings = np.array([np.array(eval(e['embedding'])) for e in embeddings_data])
    
    query_embedding = await __calculate_embeddings(client, [query])
    query_embedding = np.array(query_embedding)
    
    nn = NearestNeighbors(n_neighbors=1, metric='cosine').fit(embeddings)
    distances, indices = nn.kneighbors(query_embedding)

    best_match = embeddings_data[indices[0][0]]

    prompt_with_context = f"Context: {best_match['context']}\n\nQuestion: {query}\nAnswer:"
    answer_chunks = services.llm.converse([{"role": "user", "content": prompt_with_context}])
    answer = ""
    async for chunk in answer_chunks:
        if chunk != "END OF CHAT":
            answer += chunk

    image_data = __extract_page_as_image(PDF_PATH, best_match['page_number']) if return_image else None

    return {
        "answer": answer,
        "context": best_match['context'],
        "page_number": best_match['page_number'],
        "image_data": image_data
    }

def __extract_text_from_pdf(pdf_path: str) -> List[Tuple[int, str]]:
    reader = PdfReader(pdf_path)
    pages_text = []
    for i, page in enumerate(reader.pages):
        text = page.extract_text()
        pages_text.append((i + 1, text))
    return pages_text

def __extract_page_as_image(pdf_path: str, page_number: int) -> bytes:
    images = convert_from_path(pdf_path, first_page=page_number, last_page=page_number)
    img_byte_arr = io.BytesIO()
    images[0].save(img_byte_arr, format='PNG')
    return img_byte_arr.getvalue()

async def __calculate_embeddings(client: OpenAI, documents: List[str], batch_size: int = 20) -> List[List[float]]:
    embeddings = []
    for i in range(0, len(documents), batch_size):
        batch = documents[i:i+batch_size]
        response = client.embeddings.create(input=batch, model=EMBEDDING_MODEL)
        embeddings.extend([e.embedding for e in response.data])
    return embeddings

def save_embeddings_to_csv(file_path: str, document_name: str, page_numbers: List[int], embeddings: List[List[float]], contexts: List[str]):
    with open(file_path, mode='w', newline='', encoding='utf-8') as file:
        writer = csv.writer(file)
        writer.writerow(['document_name', 'page_number', 'embedding', 'context'])
        for page, embedding, context in zip(page_numbers, embeddings, contexts):
            writer.writerow([document_name, page, embedding, context])

def load_embeddings_from_csv(file_path: str) -> List[dict]:
    embeddings_data = []
    with open(file_path, mode='r', newline='', encoding='utf-8') as file:
        reader = csv.DictReader(file)
        for row in reader:
            embeddings_data.append({
                'document_name': row['document_name'],
                'page_number': int(row['page_number']),
                'embedding': row['embedding'],
                'context': row['context']
            })
    return embeddings_data

