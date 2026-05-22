
import streamlit as st
import os
import sys
import tempfile

# Ajouter le répertoire courant au PYTHONPATH pour importer file2md.py
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import file2md
from tqdm import tqdm

st.set_page_config(page_title="file2md.py Web App", layout="centered")
st.title("📄 file2md.py : Convertisseur Universel vers Markdown pour IA")
st.markdown("Transformez vos documents en Markdown optimisé pour les modèles d'IA (ChatGPT, Claude, Mistral, Manus).")

# Options de l'application
output_target = st.selectbox("Cible IA :", ["ChatGPT", "Claude", "Mistral", "Manus"])
output_mode = st.radio("Mode de sortie :", ["Fusionné (un seul fichier)", "Séparé (un fichier par source)"])

# Upload de fichiers
uploaded_files = st.file_uploader("Glissez-déposez vos fichiers ici ou cliquez pour parcourir", type=file2md.SUPPORTED_EXTENSIONS, accept_multiple_files=True)

if uploaded_files:
    st.info(f"\nNombre de fichiers à traiter : {len(uploaded_files)}\n")

    # Créer un répertoire temporaire pour stocker les fichiers uploadés
    with tempfile.TemporaryDirectory() as tmpdir:
        temp_file_paths = []
        for uploaded_file in tqdm(uploaded_files, desc="Préparation des fichiers"):
            # Sauvegarder le fichier uploadé dans le répertoire temporaire
            temp_filepath = os.path.join(tmpdir, uploaded_file.name)
            with open(temp_filepath, "wb") as f:
                f.write(uploaded_file.getbuffer())
            temp_file_paths.append(temp_filepath)

        st.write("--- \n### Résultat de la conversion \n")

        if output_mode == "Fusionné (un seul fichier)":
            # Exécuter file2md en mode fusionné
            output_filename = os.path.join(tmpdir, "output_merged.md")
            # La logique de tqdm est gérée dans file2md.main_conversion_logic
            file2md.main_conversion_logic(temp_file_paths, output_filename, False, output_target, None, None, use_tqdm=True)

            with open(output_filename, "r", encoding="utf-8") as f:
                md_content = f.read()

            st.download_button(
                label="Télécharger le fichier Markdown fusionné",
                data=md_content,
                file_name="contexte_ia_fusionne.md",
                mime="text/markdown"
            )
            st.markdown("```markdown\n" + md_content[:5000] + "\n...\n```") # Afficher un aperçu

        else: # Mode Séparé
            output_dir = os.path.join(tmpdir, "output_split_md")
            os.makedirs(output_dir, exist_ok=True)
            # La logique de tqdm est gérée dans file2md.main_conversion_logic
            file2md.main_conversion_logic(temp_file_paths, output_dir, True, output_target, None, None, use_tqdm=True)

            st.success("Fichiers convertis avec succès en mode séparé.")
            # Pour le mode séparé, on peut offrir un zip ou lister les fichiers
            converted_files = [f for f in os.listdir(output_dir) if f.endswith(".md")]
            for cf in converted_files:
                with open(os.path.join(output_dir, cf), "r", encoding="utf-8") as f:
                    md_content = f.read()
                st.download_button(
                    label=f"Télécharger {cf}",
                    data=md_content,
                    file_name=cf,
                    mime="text/markdown",
                    key=cf # Clé unique pour chaque bouton de téléchargement
                )
                st.markdown(f"### Aperçu de {cf}\n```markdown\n" + md_content[:1000] + "\n...\n```")

else:
    st.info("Veuillez télécharger un ou plusieurs fichiers pour commencer la conversion.")
