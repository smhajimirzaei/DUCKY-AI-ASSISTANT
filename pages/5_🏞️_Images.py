import streamlit as st
import helpers.sidebar
import asyncio
from services.images import generate_image, get_all_images, delete_image
from PIL import Image

st.set_page_config(
    page_title="Images",
    page_icon="🏞️",
    layout="wide"
)

helpers.sidebar.show()

st.header("Image Generation")

# Tabs for Image Generation and Image List
tabs = st.tabs(["Image Generation", "Image List"])

with tabs[0]:
    prompt = st.text_input("Prompt", placeholder="Enter a prompt for the image generation model")
    generate_button = st.button("Generate Image")

    if generate_button and prompt:
        with st.spinner("Generating image..."):
            generated_prompt, image_path = generate_image(prompt)
            st.success("Image generated successfully!")
            st.image(image_path, caption=generated_prompt)

with tabs[1]:
    images_df = get_all_images()

    if images_df.empty:
        st.write("No images generated yet.")
    else:
        for _, row in images_df.iterrows():
            col1, col2, col3, col4 = st.columns([2, 4, 3, 2])

            with col1:
                st.image(row['Image'], width=100)
            with col2:
                st.write(row['Description'])
            with col3:
                st.write(row['Date Created'])
            with col4:
                view = st.button("View", key=f"view_{row['Image']}")
                delete = st.button("Delete", key=f"delete_{row['Image']}")

                if view:
                    st.image(row['Image'], caption=row['Description'], use_column_width=True)
                if delete:
                    delete_image(row['Image'])
                    st.experimental_rerun()



