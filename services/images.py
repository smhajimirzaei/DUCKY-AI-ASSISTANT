import os
import pandas as pd
import httpx
from datetime import datetime
from typing import Literal, Tuple
from urllib.parse import urlparse
from dotenv import load_dotenv
from openai import OpenAI

# Load .env file
load_dotenv()

__IMAGES_BASE_FOLDER = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data/images')
os.makedirs(__IMAGES_BASE_FOLDER, exist_ok=True)

client = OpenAI(
    api_key=os.getenv('OPENAI_API_KEY'),
    base_url=os.getenv('OPENAI_API_BASE_URL', 'https://api.openai.com/v1')
)

def get_all_images() -> pd.DataFrame:
    images = []
    for file in os.listdir(__IMAGES_BASE_FOLDER):
        if file.endswith('.png'):
            image_path = os.path.join(__IMAGES_BASE_FOLDER, file)
            description_path = image_path.replace('.png', '.txt')
            description = ""
            if os.path.exists(description_path):
                with open(description_path, 'r') as desc_file:
                    description = desc_file.read().strip()
            date_created = datetime.fromtimestamp(os.path.getctime(image_path)).strftime('%Y-%m-%d %H:%M:%S')
            images.append({'Image': image_path, 'Description': description, 'Date Created': date_created})
    return pd.DataFrame(images)

def delete_image(image_path: str):
    if os.path.exists(image_path):
        os.remove(image_path)
    description_path = image_path.replace('.png', '.txt')
    if os.path.exists(description_path):
        os.remove(description_path)

def generate_image(
    prompt: str,
    model: str = "dall-e-3",
    style: Literal["vivid", "natural"] = "vivid",
    quality: Literal["standard", "hd"] = "hd",
    timeout: int = 100,
    size: Literal["256x256", "512x512", "1024x1024", "1792x1024", "1024x1792"] = "1024x1024"
) -> Tuple[str, str]:

    response = client.images.generate(
        model=model,
        prompt=prompt,
        style=style,
        quality=quality,
        size=size,
        n=1
    )

    image_url = response.data[0].url
    filename = _extract_filename_from_url(image_url)
    image_path = os.path.join(__IMAGES_BASE_FOLDER, filename)

    with httpx.Client(timeout=timeout) as http_client:
        image_data = http_client.get(image_url)
        with open(image_path, 'wb') as f:
            f.write(image_data.content)

    description_path = image_path.replace('.png', '.txt')
    with open(description_path, 'w') as desc_file:
        desc_file.write(prompt)

    return prompt, image_path

def _extract_filename_from_url(url: str) -> str:
    parsed_url = urlparse(url)
    return os.path.basename(parsed_url.path)
