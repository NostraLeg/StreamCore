
import argparse
import os
import datetime
import chardet
import subprocess
import sys
import re
from tqdm import tqdm

def install_dependencies():
    """Installe automatiquement les dépendances manquantes."""
    dependencies = {
        "Pillow": "PIL",
        "pytesseract": "pytesseract",
        "PyPDF2": "PyPDF2",
        "python-docx": "docx",
        "pandas": "pd",
        "openpyxl": "openpyxl",
        "python-pptx": "pptx",
        "beautifulsoup4": "bs4",
        "tabulate": "tabulate",
        "chardet": "chardet",
        "tqdm": "tqdm",
        "xlrd": "xlrd"
    }

    for package, import_name in dependencies.items():
        try:
            __import__(import_name if import_name != "pd" else "pandas")
        except ImportError:
            print(f"Installation de la dépendance manquante : {package}...")
            subprocess.check_call([sys.executable, "-m", "pip", "install", package])

# Tentative d'installation automatique
try:
    install_dependencies()
except Exception as e:
    print(f"Avertissement : Échec de l'auto-installation : {e}")

# Imports après installation potentielle
from PIL import Image
import pytesseract
import PyPDF2
from docx import Document
import pandas as pd
from pptx import Presentation
from bs4 import BeautifulSoup
from tabulate import tabulate

def clean_text_for_ai(text):
    """Optimise le texte pour les IA en supprimant les espaces excessifs et caractères inutiles."""
    if not text:
        return ""
    # Supprimer les espaces multiples
    text = re.sub(r' +', ' ', text)
    # Supprimer les lignes vides excessives (max 2 consécutives)
    text = re.sub(r'\n{3,}', '\n\n', text)
    # Supprimer les caractères de contrôle non imprimables
    text = "".join(char for char in text if char.isprintable() or char in "\n\t")
    return text.strip()

def generate_header(target_ai, source_files_list):
    """Génère l'en-tête Markdown pour le fichier de sortie."""
    header = f"""---
date: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
target_ai: {target_ai}
source_files_count: {len(source_files_list)}
source_files: {', '.join([os.path.basename(f) for f in source_files_list])}
---

"""
    return header

def convert_image_to_md(filepath):
    """Convertit une image en texte Markdown via OCR."""
    try:
        text = pytesseract.image_to_string(Image.open(filepath), lang='fra')
        return f"\n\n## Contenu de l'image : {os.path.basename(filepath)}\n\n```text\n{clean_text_for_ai(text)}\n```\n\n"
    except Exception as e:
        return f"\n\n```error\nErreur OCR sur {os.path.basename(filepath)}: {e}\n```\n\n"

def convert_pdf_to_md(filepath):
    """Extrait le texte d'un PDF."""
    text_content = []
    try:
        with open(filepath, 'rb') as f:
            reader = PyPDF2.PdfReader(f)
            for page_num in range(len(reader.pages)):
                page = reader.pages[page_num]
                text_content.append(f"\n### Page {page_num + 1}\n\n{clean_text_for_ai(page.extract_text())}\n")
        return f"\n\n## Contenu du PDF : {os.path.basename(filepath)}\n\n{''.join(text_content)}\n\n"
    except Exception as e:
        return f"\n\n```error\nErreur PDF sur {os.path.basename(filepath)}: {e}\n```\n\n"

def convert_doc_to_md(filepath):
    """Extrait le contenu d'un .doc via antiword."""
    try:
        result = subprocess.run(['antiword', filepath], capture_output=True, text=True)
        if result.returncode == 0:
            return f"\n\n## Contenu du DOC : {os.path.basename(filepath)}\n\n```text\n{clean_text_for_ai(result.stdout)}\n```\n\n"
        return f"\n\n```error\nErreur antiword sur {os.path.basename(filepath)}: {result.stderr}\n```\n\n"
    except Exception as e:
        return f"\n\n```error\nErreur DOC sur {os.path.basename(filepath)}: {e}\n```\n\n"

def convert_docx_to_md(filepath):
    """Extrait le contenu d'un DOCX."""
    md_content = []
    try:
        document = Document(filepath)
        md_content.append(f"\n\n## Contenu du DOCX : {os.path.basename(filepath)}\n\n")
        for para in document.paragraphs:
            style_name = para.style.name if para.style else ""
            if style_name.startswith('Heading'):
                level = 1
                try: level = int(style_name.split(' ')[-1])
                except: pass
                md_content.append(f"{'#' * level} {para.text}\n\n")
            else:
                md_content.append(f"{para.text}\n\n")
        for table in document.tables:
            table_data = [[cell.text.strip() for cell in row.cells] for row in table.rows]
            if table_data:
                md_content.append("\n" + tabulate(table_data, tablefmt='pipe') + "\n\n")
        return clean_text_for_ai(''.join(md_content))
    except Exception as e:
        return f"\n\n```error\nErreur DOCX sur {os.path.basename(filepath)}: {e}\n```\n\n"

def convert_excel_to_md(filepath):
    """Convertit Excel/CSV en tableaux Markdown."""
    md_content = []
    try:
        if filepath.endswith('.csv'):
            df = pd.read_csv(filepath)
            md_content.append(f"\n\n## Contenu du CSV : {os.path.basename(filepath)}\n\n")
            md_content.append(tabulate(df, headers='keys', tablefmt='pipe'))
        else:
            engine = 'xlrd' if filepath.endswith('.xls') else None
            xls = pd.ExcelFile(filepath, engine=engine)
            md_content.append(f"\n\n## Contenu de l'Excel : {os.path.basename(filepath)}\n\n")
            for sheet_name in xls.sheet_names:
                df = pd.read_excel(xls, sheet_name=sheet_name, engine=engine)
                md_content.append(f"### Feuille : {sheet_name}\n\n")
                md_content.append(tabulate(df, headers='keys', tablefmt='pipe') + "\n\n")
        return ''.join(md_content)
    except Exception as e:
        return f"\n\n```error\nErreur Excel/CSV sur {os.path.basename(filepath)}: {e}\n```\n\n"

def convert_pptx_to_md(filepath):
    """Extrait le texte d'un PowerPoint."""
    md_content = []
    try:
        prs = Presentation(filepath)
        md_content.append(f"\n\n## Contenu du PowerPoint : {os.path.basename(filepath)}\n\n")
        for i, slide in enumerate(prs.slides):
            md_content.append(f"### Diapositive {i + 1}\n\n")
            for shape in slide.shapes:
                if hasattr(shape, 'text'):
                    md_content.append(f"{shape.text}\n\n")
        return clean_text_for_ai(''.join(md_content))
    except Exception as e:
        return f"\n\n```error\nErreur PPTX sur {os.path.basename(filepath)}: {e}\n```\n\n"

def convert_html_to_md(filepath):
    """Extrait le texte d'un HTML."""
    try:
        with open(filepath, 'rb') as f:
            raw_data = f.read()
            encoding = chardet.detect(raw_data)['encoding'] or 'utf-8'
            html_content = raw_data.decode(encoding)
        soup = BeautifulSoup(html_content, 'html.parser')
        for script in soup(["script", "style"]): script.extract()
        text = soup.get_text(separator=' ')
        return f"\n\n## Contenu HTML : {os.path.basename(filepath)}\n\n```text\n{clean_text_for_ai(text)}\n```\n\n"
    except Exception as e:
        return f"\n\n```error\nErreur HTML sur {os.path.basename(filepath)}: {e}\n```\n\n"

def convert_text_code_to_md(filepath):
    """Formate texte/code en blocs Markdown."""
    try:
        with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()
        ext = os.path.splitext(filepath)[1].lstrip('.') or 'text'
        return f"\n\n## Contenu du fichier : {os.path.basename(filepath)}\n\n```{ext}\n{content}\n```\n\n"
    except Exception as e:
        return f"\n\n```error\nErreur lecture sur {os.path.basename(filepath)}: {e}\n```\n\n"

def process_single_file(fpath, target_ai):
    """Traite un seul fichier et retourne son contenu Markdown."""
    if "docs.google.com" in fpath:
        return f"\n\n## Note Google Docs : {fpath}\n> Exportez en .docx/.xlsx pour une conversion optimale.\n"

    ext = os.path.splitext(fpath)[1].lower()
    if ext in ['.png', '.jpg', '.jpeg', '.bmp', '.webp']:
        return convert_image_to_md(fpath)
    elif ext == '.pdf':
        return convert_pdf_to_md(fpath)
    elif ext == '.docx':
        return convert_docx_to_md(fpath)
    elif ext == '.doc':
        return convert_doc_to_md(fpath)
    elif ext in ['.xlsx', '.xls', '.csv']:
        return convert_excel_to_md(fpath)
    elif ext == '.pptx':
        return convert_pptx_to_md(fpath)
    elif ext == '.html':
        return convert_html_to_md(fpath)
    elif ext in ['.json', '.yaml', '.xml', '.txt', '.py', '.js', '.sql', '.md', '.css', '.sh'] or not ext:
        return convert_text_code_to_md(fpath)
    else:
        content = f"\n\n```warning\nFormat inconnu : {os.path.basename(fpath)}\n```\n"
        try:
            with open(fpath, 'r', encoding='utf-8', errors='ignore') as f:
                raw_content = f.read()
            content += f"\n```text\n{raw_content}\n```\n\n"
        except Exception as e:
            content += f"\n\n```error\nImpossible de lire le contenu brut du fichier {os.path.basename(fpath)}: {e}\n```\n\n"
        return content

def generate_toc(processed_content_str):
    """Génère une table des matières à partir du contenu Markdown."""
    toc = ["## Table des Matières\n"]
    for line in processed_content_str.splitlines():
        if line.startswith("## "):
            title = line[3:].strip()
            anchor = re.sub(r'[^\w\- ]', '', title).lower().replace(' ', '-')
            toc.append(f"- [{title}](#{anchor})")
        elif line.startswith("### "):
            title = line[4:].strip()
            anchor = re.sub(r'[^\w\- ]', '', title).lower().replace(' ', '-')
            toc.append(f"  - [{title}](#{anchor})")
    return "\n".join(toc) + "\n\n"

SUPPORTED_EXTENSIONS = [
    "png", "jpg", "jpeg", "bmp", "webp",
    "pdf", "docx", "doc", "xlsx", "xls", "csv",
    "pptx", "html", "json", "yaml", "xml",
    "txt", "py", "js", "sql", "md", "css", "sh"
]

def main_conversion_logic(input_paths, output_path, is_split_mode, target_ai, include_ext_arg, exclude_ext_arg, is_recursive=False, use_tqdm=False):
    # Collecte des fichiers
    all_files = []
    include_ext = [ "." + e.strip().lower().lstrip(".") for e in include_ext_arg.split(",")] if include_ext_arg else None
    exclude_ext = [ "." + e.strip().lower().lstrip(".") for e in exclude_ext_arg.split(",")] if exclude_ext_arg else []

    for path in input_paths:
        if os.path.isfile(path):
            all_files.append(path)
        elif os.path.isdir(path):
            for root, _, files in (os.walk(path) if is_recursive else [(path, [], os.listdir(path))]):
                for f in files:
                    fpath = os.path.join(root, f)
                    ext = os.path.splitext(f)[1].lower()
                    if include_ext and ext not in include_ext: continue
                    if ext in exclude_ext: continue
                    all_files.append(fpath)
        else:
            print(f"Avertissement : Le chemin '{path}' n'existe pas ou n'est pas un fichier/répertoire valide. Il sera ignoré.")

    if not all_files:
        print("Aucun fichier trouvé à traiter.")
        return

    if is_split_mode:
        output_dir = output_path if output_path != 'context_ia.md' else 'output_md_files'
        os.makedirs(output_dir, exist_ok=True)
        print(f"Conversion en mode split. Les fichiers Markdown seront enregistrés dans '{output_dir}'.")

        for fpath in (tqdm(all_files, desc="Conversion des fichiers (mode split)") if use_tqdm else all_files):
            md_content = process_single_file(fpath, target_ai)

            header = generate_header(target_ai, [fpath])
            toc = generate_toc(md_content)
            final_md = header + toc + md_content

            output_filename = os.path.join(output_dir, os.path.basename(fpath) + ".md")
            with open(output_filename, 'w', encoding='utf-8') as f:
                f.write(final_md)
        print(f"\nSuccès ! {len(all_files)} fichiers convertis en mode split dans '{output_dir}'.")

    else: # Mode fusionné (comportement par défaut)
        processed_content_parts = []
        for fpath in (tqdm(all_files, desc="Conversion des fichiers (mode split)") if use_tqdm else all_files):
            processed_content_parts.append(process_single_file(fpath, target_ai))

        full_processed_content_str = "".join(processed_content_parts)

        toc = generate_toc(full_processed_content_str)

        header = generate_header(target_ai, all_files)
        final_md = header + toc + full_processed_content_str

        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(final_md)

        print(f"\nSuccès ! Fichier généré : {output_path} ({len(all_files)} fichiers traités)")

def main():
    parser = argparse.ArgumentParser(description="file2md.py Pro - Convertisseur de fichiers pour IA")
    parser.add_argument('input_paths', nargs='+', help="Fichiers ou dossiers à convertir")
    parser.add_argument('-o', '--output', default='context_ia.md', help="Fichier de sortie ou répertoire de sortie en mode --split")
    parser.add_argument('-r', '--recursive', action='store_true', help="Scan récursif des dossiers")
    parser.add_argument('--target', default='ChatGPT', help="IA cible")
    parser.add_argument('--include', help="Extensions à inclure (ex: .py,.txt)")
    parser.add_argument('--exclude', help="Extensions à exclure (ex: .log,.tmp)")
    parser.add_argument('--split', action='store_true', help="Convertir chaque fichier en un .md séparé")

    args = parser.parse_args()

    main_conversion_logic(
        args.input_paths,
        args.output,
        args.split,
        args.target,
        args.include,
        args.exclude,
        args.recursive
    )

if __name__ == '__main__':
    main()
