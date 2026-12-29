
import os
import re
import json
import hashlib
from collections import defaultdict, Counter

import pandas as pd

from pypdf import PdfReader
from docx import Document


class KnowledgeBase:

    SUPPORTED_EXTENSIONS = {
        ".txt",
        ".pdf",
        ".docx",
        ".xlsx",
        ".csv",
    }

    INDEX_FOLDER = "knowledge_index"

    # Faster/smaller RAG defaults
    DEFAULT_CHUNK_SIZE = 1200
    DEFAULT_RESULTS = 2
    DEFAULT_MAX_CHARS = 1500

    STOP_WORDS = {
        "the",
        "a",
        "an",
        "is",
        "are",
        "was",
        "were",
        "what",
        "how",
        "why",
        "when",
        "where",
        "which",
        "who",
        "and",
        "or",
        "to",
        "of",
        "in",
        "on",
        "for",
        "with",
        "about",
        "my",
        "this",
        "that",
        "these",
        "those",
        "it",
        "its",
        "be",
        "by",
        "from",
        "as",
        "at",
        "into",
        "can",
        "could",
        "would",
        "should",
        "do",
        "does",
        "did",
        "has",
        "have",
        "had",
        "than",
        "then",
        "there",
        "their",
        "they",
        "them",
        "you",
        "your",
        "i",
        "we",
        "our",
    }

    def __init__(
        self,
        knowledge_folder="knowledge"
    ):

        self.knowledge_folder = knowledge_folder

        self.index_folder = self.INDEX_FOLDER

        os.makedirs(
            self.knowledge_folder,
            exist_ok=True
        )

        os.makedirs(
            self.index_folder,
            exist_ok=True
        )

        # -----------------------------------------------------
        # DOCUMENT STORAGE
        # -----------------------------------------------------

        self.documents = {}

        # -----------------------------------------------------
        # FAST SEARCH INDEX
        #
        # word -> list of:
        # {
        #     filename,
        #     chunk_id
        # }
        # -----------------------------------------------------

        self.inverted_index = defaultdict(list)

        self.load()

    # =========================================================
    # FILE LIST
    # =========================================================

    def list_files(self):

        files = []

        try:

            filenames = os.listdir(
                self.knowledge_folder
            )

        except OSError:

            return files

        for filename in filenames:

            path = os.path.join(
                self.knowledge_folder,
                filename
            )

            if not os.path.isfile(path):
                continue

            extension = os.path.splitext(
                filename
            )[1].lower()

            if extension in self.SUPPORTED_EXTENSIONS:

                files.append(filename)

        return sorted(files)

    # =========================================================
    # FILE HASH
    # =========================================================

    def get_file_hash(self, path):

        hasher = hashlib.sha256()

        with open(
            path,
            "rb"
        ) as file:

            while True:

                data = file.read(
                    1024 * 1024
                )

                if not data:
                    break

                hasher.update(data)

        return hasher.hexdigest()

    # =========================================================
    # INDEX PATH
    # =========================================================

    def get_index_path(
        self,
        filename
    ):

        safe_name = (
            filename
            .replace("\\", "_")
            .replace("/", "_")
            .replace(":", "_")
        )

        return os.path.join(
            self.index_folder,
            safe_name + ".json"
        )

    # =========================================================
    # LOAD KNOWLEDGE BASE
    # =========================================================

    def load(self):

        self.documents.clear()

        self.inverted_index.clear()

        files = self.list_files()

        print(
            f"[KNOWLEDGE] Checking "
            f"{len(files)} file(s)..."
        )

        for filename in files:

            try:

                self.load_document(
                    filename
                )

            except Exception as error:

                print(
                    f"[KNOWLEDGE ERROR] "
                    f"{filename}: {error}"
                )

        # Build fast search index once
        self.build_search_index()

        self.remove_old_indexes()

        print(
            f"[KNOWLEDGE] Loaded "
            f"{len(self.documents)} document(s)"
        )

        print(
            f"[KNOWLEDGE] Search index: "
            f"{len(self.inverted_index)} terms"
        )

    # =========================================================
    # LOAD ONE DOCUMENT
    # =========================================================

    def load_document(
        self,
        filename
    ):

        source_path = os.path.join(
            self.knowledge_folder,
            filename
        )

        index_path = self.get_index_path(
            filename
        )

        current_hash = self.get_file_hash(
            source_path
        )

        # -----------------------------------------------------
        # TRY EXISTING CACHE
        # -----------------------------------------------------

        if os.path.exists(index_path):

            try:

                with open(
                    index_path,
                    "r",
                    encoding="utf-8"
                ) as file:

                    cached = json.load(
                        file
                    )

                if (
                    cached.get("file_hash")
                    == current_hash
                ):

                    chunks = cached.get(
                        "chunks",
                        []
                    )

                    # Old index files are still accepted.
                    self.documents[filename] = {
                        "content": cached.get(
                            "content",
                            ""
                        ),
                        "chunks": chunks,
                    }

                    print(
                        f"[KNOWLEDGE] "
                        f"Using cached index: "
                        f"{filename}"
                    )

                    return

            except Exception:

                pass

        # -----------------------------------------------------
        # FILE NEEDS PROCESSING
        # -----------------------------------------------------

        print(
            f"[KNOWLEDGE] Processing: "
            f"{filename}"
        )

        content = self.read_file(
            filename
        )

        chunks = self.make_chunks(
            content,
            self.DEFAULT_CHUNK_SIZE
        )

        self.documents[filename] = {
            "content": content,
            "chunks": chunks,
        }

        # -----------------------------------------------------
        # SAVE CACHE
        # -----------------------------------------------------

        cached = {
            "filename": filename,
            "file_hash": current_hash,
            "content": content,
            "chunks": chunks,
        }

        with open(
            index_path,
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(
                cached,
                file,
                ensure_ascii=False
            )

        print(
            f"[KNOWLEDGE] "
            f"Index created: "
            f"{filename}"
        )

    # =========================================================
    # BUILD FAST SEARCH INDEX
    # =========================================================

    def build_search_index(self):

        self.inverted_index.clear()

        for filename, document in self.documents.items():

            chunks = document.get(
                "chunks",
                []
            )

            for chunk_id, chunk in enumerate(chunks):

                words = set(
                    self.clean_words(chunk)
                )

                for word in words:

                    self.inverted_index[word].append(
                        (
                            filename,
                            chunk_id
                        )
                    )

        print(
            "[KNOWLEDGE] Fast search index ready"
        )

    # =========================================================
    # REMOVE OLD INDEXES
    # =========================================================

    def remove_old_indexes(self):

        current_files = set(
            self.list_files()
        )

        try:

            index_files = os.listdir(
                self.index_folder
            )

        except OSError:

            return

        for index_name in index_files:

            if not index_name.endswith(
                ".json"
            ):

                continue

            found = False

            for filename in current_files:

                expected = (
                    filename
                    .replace("\\", "_")
                    .replace("/", "_")
                    .replace(":", "_")
                    + ".json"
                )

                if index_name == expected:

                    found = True

                    break

            if not found:

                try:

                    os.remove(
                        os.path.join(
                            self.index_folder,
                            index_name
                        )
                    )

                    print(
                        f"[KNOWLEDGE] "
                        f"Removed old index: "
                        f"{index_name}"
                    )

                except Exception:
                    pass

    # =========================================================
    # TXT
    # =========================================================

    def read_txt(
        self,
        path
    ):

        with open(
            path,
            "r",
            encoding="utf-8",
            errors="ignore"
        ) as file:

            return file.read()

    # =========================================================
    # PDF
    # =========================================================

    def read_pdf(
        self,
        path
    ):

        reader = PdfReader(path)

        pages = []

        total_pages = len(
            reader.pages
        )

        print(
            f"[PDF] Reading "
            f"{total_pages} page(s)..."
        )

        for number, page in enumerate(
            reader.pages,
            start=1
        ):

            try:

                text = page.extract_text()

                if text:

                    pages.append(
                        text
                    )

            except Exception as error:

                print(
                    f"[PDF] Page "
                    f"{number} error: "
                    f"{error}"
                )

            if (
                number % 50 == 0
                or number == total_pages
            ):

                print(
                    f"[PDF] "
                    f"{number}/{total_pages} pages"
                )

        return "\n\n".join(
            pages
        )

    # =========================================================
    # DOCX
    # =========================================================

    def read_docx(
        self,
        path
    ):

        document = Document(
            path
        )

        paragraphs = []

        for paragraph in document.paragraphs:

            text = paragraph.text.strip()

            if text:

                paragraphs.append(
                    text
                )

        return "\n".join(
            paragraphs
        )

    # =========================================================
    # XLSX
    # =========================================================

    def read_xlsx(
        self,
        path
    ):

        sheets = pd.read_excel(
            path,
            sheet_name=None
        )

        output = []

        for (
            sheet_name,
            dataframe
        ) in sheets.items():

            output.append(
                f"Sheet: {sheet_name}"
            )

            output.append(
                dataframe.to_string(
                    index=False
                )
            )

        return "\n\n".join(
            output
        )

    # =========================================================
    # CSV
    # =========================================================

    def read_csv(
        self,
        path
    ):

        dataframe = pd.read_csv(
            path
        )

        return dataframe.to_string(
            index=False
        )

    # =========================================================
    # FILE READER
    # =========================================================

    def read_file(
        self,
        filename
    ):

        path = os.path.join(
            self.knowledge_folder,
            filename
        )

        extension = os.path.splitext(
            filename
        )[1].lower()

        if extension == ".txt":

            return self.read_txt(
                path
            )

        if extension == ".pdf":

            return self.read_pdf(
                path
            )

        if extension == ".docx":

            return self.read_docx(
                path
            )

        if extension == ".xlsx":

            return self.read_xlsx(
                path
            )

        if extension == ".csv":

            return self.read_csv(
                path
            )

        raise ValueError(
            f"Unsupported file type: "
            f"{extension}"
        )

    # =========================================================
    # CHUNKING
    # =========================================================

    def make_chunks(
        self,
        text,
        chunk_size=None
    ):

        if chunk_size is None:

            chunk_size = (
                self.DEFAULT_CHUNK_SIZE
            )

        text = text.strip()

        if not text:

            return []

        paragraphs = re.split(
            r"\n\s*\n",
            text
        )

        chunks = []

        current = ""

        for paragraph in paragraphs:

            paragraph = paragraph.strip()

            if not paragraph:

                continue

            if (
                len(current)
                + len(paragraph)
                + 2
                <= chunk_size
            ):

                if current:

                    current += "\n\n"

                current += paragraph

            else:

                if current:

                    chunks.append(
                        current
                    )

                current = paragraph

        if current:

            chunks.append(
                current
            )

        final_chunks = []

        for chunk in chunks:

            if len(chunk) <= chunk_size:

                final_chunks.append(
                    chunk
                )

            else:

                for i in range(
                    0,
                    len(chunk),
                    chunk_size
                ):

                    final_chunks.append(
                        chunk[
                            i:i + chunk_size
                        ]
                    )

        return final_chunks

    # =========================================================
    # WORD CLEANING
    # =========================================================

    def clean_words(
        self,
        text
    ):

        return re.findall(
            r"\b[a-zA-Z0-9]+\b",
            text.lower()
        )

    # =========================================================
    # QUERY WORDS
    # =========================================================

    def get_query_words(
        self,
        query
    ):

        words = self.clean_words(
            query
        )

        return [
            word
            for word in words
            if word not in self.STOP_WORDS
            and len(word) > 1
        ]

    # =========================================================
    # FAST SEARCH
    # =========================================================

    def search(
        self,
        query,
        max_results=None
    ):

        if max_results is None:

            max_results = (
                self.DEFAULT_RESULTS
            )

        query_words = self.get_query_words(
            query
        )

        if not query_words:

            return []

        # -----------------------------------------------------
        # Only inspect chunks containing query words.
        # -----------------------------------------------------

        candidate_scores = Counter()

        for word in query_words:

            locations = self.inverted_index.get(
                word,
                []
            )

            for filename, chunk_id in locations:

                candidate_scores[
                    (filename, chunk_id)
                ] += 1

        if not candidate_scores:

            return []

        # -----------------------------------------------------
        # Score candidates.
        #
        # Exact repeated terms receive a small bonus.
        # -----------------------------------------------------

        ranked = []

        for (
            filename,
            chunk_id
        ), base_score in candidate_scores.items():

            chunk = self.documents[
                filename
            ][
                "chunks"
            ][
                chunk_id
            ]

            chunk_words = self.clean_words(
                chunk
            )

            word_counts = Counter(
                chunk_words
            )

            score = base_score

            for word in query_words:

                count = word_counts.get(
                    word,
                    0
                )

                if count > 1:

                    score += min(
                        count - 1,
                        3
                    )

            ranked.append({
                "filename": filename,
                "score": score,
                "content": chunk,
            })

        ranked.sort(
            key=lambda item: item["score"],
            reverse=True
        )

        return ranked[
            :max_results
        ]

    # =========================================================
    # BUILD CONTEXT
    # =========================================================

    def build_context(
        self,
        query,
        max_results=None,
        max_chars=None
    ):

        if max_results is None:

            max_results = (
                self.DEFAULT_RESULTS
            )

        if max_chars is None:

            max_chars = (
                self.DEFAULT_MAX_CHARS
            )

        results = self.search(
            query,
            max_results
        )

        if not results:

            return ""

        context = []

        total_chars = 0

        for result in results:

            remaining = (
                max_chars
                - total_chars
            )

            if remaining <= 0:

                break

            content = result[
                "content"
            ][
                :remaining
            ]

            context.append(
                f"[Source: "
                f"{result['filename']}]\n"
                f"{content}"
            )

            total_chars += len(
                content
            )

        return "\n\n---\n\n".join(
            context
        )

    # =========================================================
    # REFRESH
    # =========================================================

    def refresh(self):

        self.load()

        return len(
            self.documents
        )
