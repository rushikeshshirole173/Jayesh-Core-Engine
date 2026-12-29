import time
import ollama

from core.agent_manager import AgentManager
from core.knowledge_base import KnowledgeBase


class Orchestrator:

    def __init__(self):

        self.manager = AgentManager()
        self.knowledge = KnowledgeBase()

    # =========================================================
    # AGENT SELECTION
    # =========================================================

    def choose_agent(self, task: str) -> str:

        text = task.lower()

        # -----------------------------------------------------
        # CODING
        # -----------------------------------------------------

        coding_words = [
            "python",
            "java",
            "javascript",
            "typescript",
            "c++",
            "c#",
            "html",
            "css",
            "sql",
            "programming",
            "program",
            "code",
            "coding",
            "developer",
            "software",
            "algorithm",
            "function",
            "class",
            "debug",
            "bug",
            "script",
            "api",
            "database"
        ]

        if any(
            word in text
            for word in coding_words
        ):

            return "coding"

        # -----------------------------------------------------
        # WRITING
        # -----------------------------------------------------

        writing_words = [
            "write",
            "writing",
            "essay",
            "article",
            "report",
            "letter",
            "story",
            "rewrite",
            "rephrase",
            "proofread",
            "caption",
            "speech",
            "presentation"
        ]

        if any(
            word in text
            for word in writing_words
        ):

            return "writing"

        # -----------------------------------------------------
        # QA / DATA
        # -----------------------------------------------------

        qa_words = [
            "calculate",
            "calculation",
            "excel",
            "spreadsheet",
            "csv",
            "data",
            "dataset",
            "verify",
            "verification",
            "check",
            "analysis",
            "analyze",
            "statistics",
            "formula"
        ]

        if any(
            word in text
            for word in qa_words
        ):

            return "qa"

        # -----------------------------------------------------
        # DEFAULT
        # -----------------------------------------------------

        return "research"

    # =========================================================
    # AGENT + MODEL
    # =========================================================

    def resolve_agent_and_model(
        self,
        task: str,
        selected_agent="auto",
        selected_model="auto"
    ):

        if selected_agent == "auto":

            agent = self.choose_agent(
                task
            )

        else:

            agent = selected_agent

        if selected_model == "auto":

            model = self.manager.get_model(
                agent
            )

        else:

            model = selected_model

        return agent, model

    # =========================================================
    # OUTPUT LIMIT
    # =========================================================

    def get_num_predict(
        self,
        agent
    ):

        limits = {

            "research": 256,

            "writing": 384,

            "coding": 512,

            "qa": 256

        }

        return limits.get(
            agent,
            256
        )

    # =========================================================
    # KNOWLEDGE SEARCH
    # =========================================================

    def get_knowledge_context(
        self,
        task
    ):

        start = time.perf_counter()

        try:

            context = (
                self.knowledge.build_context(
                    task,
                    max_results=1,
                    max_chars=250
                )
            )

        except Exception as error:

            print(
                f"[KNOWLEDGE ERROR] {error}"
            )

            context = ""

        elapsed = (
            time.perf_counter()
            - start
        )

        return context, elapsed

    # =========================================================
    # PROMPT
    # =========================================================

    def build_prompt(
        self,
        task,
        context
    ):

        if not context:

            return task

        return (
            "Use the source below to answer "
            "the question.\n\n"
            "SOURCE:\n"
            f"{context}\n\n"
            "QUESTION:\n"
            f"{task}"
        )

    # =========================================================
    # STREAM
    # =========================================================

    def stream(
        self,
        task: str,
        selected_agent="auto",
        selected_model="auto",
        use_knowledge=False
    ):

        total_start = time.perf_counter()

        # -----------------------------------------------------
        # AGENT / MODEL
        # -----------------------------------------------------

        agent, model = (
            self.resolve_agent_and_model(
                task,
                selected_agent,
                selected_model
            )
        )

        # -----------------------------------------------------
        # OUTPUT LIMIT
        # -----------------------------------------------------

        num_predict = self.get_num_predict(
            agent
        )

        # -----------------------------------------------------
        # KNOWLEDGE
        # -----------------------------------------------------

        knowledge_time = 0.0
        context = ""

        if use_knowledge:

            context, knowledge_time = (
                self.get_knowledge_context(
                    task
                )
            )

        # -----------------------------------------------------
        # PROMPT
        # -----------------------------------------------------

        prompt_start = time.perf_counter()

        prompt = self.build_prompt(
            task,
            context
        )

        prompt_build_time = (
            time.perf_counter()
            - prompt_start
        )

        print()
        print("=" * 65)
        print("[JAYESH PERFORMANCE TEST]")
        print("=" * 65)

        print(
            f"Agent:              {agent}"
        )

        print(
            f"Model:              {model}"
        )

        print(
            f"Knowledge enabled:  "
            f"{use_knowledge}"
        )

        print(
            f"Output limit:       "
            f"{num_predict} tokens"
        )

        print(
            f"Knowledge search:   "
            f"{knowledge_time:.4f}s"
        )

        print(
            f"Context characters: "
            f"{len(context)}"
        )

        print(
            f"Prompt creation:    "
            f"{prompt_build_time:.4f}s"
        )

        print("-" * 65)

        # -----------------------------------------------------
        # OLLAMA
        # -----------------------------------------------------

        request_start = time.perf_counter()

        stream = ollama.chat(
            model=model,

            messages=[
                {
                    "role": "user",
                    "content": prompt
                }
            ],

            stream=True,

            options={
                "num_predict": num_predict
            },

            keep_alive=-1
        )

        first_token_seen = False

        # -----------------------------------------------------
        # MONITORED STREAM
        # -----------------------------------------------------

        def monitored_stream():

            nonlocal first_token_seen

            generated_text = ""

            for part in stream:

                if not first_token_seen:

                    first_token = (
                        time.perf_counter()
                        - request_start
                    )

                    print(
                        f"First token:        "
                        f"{first_token:.4f}s"
                    )

                    print("-" * 65)

                    first_token_seen = True

                text = (
                    part
                    .get(
                        "message",
                        {}
                    )
                    .get(
                        "content",
                        ""
                    )
                )

                if text:

                    generated_text += text

                yield part

            # -------------------------------------------------
            # FINAL TIMING
            # -------------------------------------------------

            request_time = (
                time.perf_counter()
                - request_start
            )

            total_time = (
                time.perf_counter()
                - total_start
            )

            print()
            print("-" * 65)

            print(
                f"Ollama request:     "
                f"{request_time:.4f}s"
            )

            print(
                f"TOTAL APPLICATION:  "
                f"{total_time:.4f}s"
            )

            print(
                f"Output characters:  "
                f"{len(generated_text)}"
            )

            print("=" * 65)
            print()

        return (
            agent,
            model,
            monitored_stream()
        )

    # =========================================================
    # EXACT PERFORMANCE TEST
    # =========================================================

    def performance_test(
        self,
        task: str,
        selected_agent="auto",
        selected_model="auto",
        use_knowledge=True
    ):

        total_start = time.perf_counter()

        agent, model = (
            self.resolve_agent_and_model(
                task,
                selected_agent,
                selected_model
            )
        )

        num_predict = self.get_num_predict(
            agent
        )

        knowledge_time = 0.0
        context = ""

        if use_knowledge:

            context, knowledge_time = (
                self.get_knowledge_context(
                    task
                )
            )

        prompt = self.build_prompt(
            task,
            context
        )

        print()
        print("=" * 65)
        print("[JAYESH EXACT PERFORMANCE TEST]")
        print("=" * 65)

        print(
            f"Agent:              {agent}"
        )

        print(
            f"Model:              {model}"
        )

        print(
            f"Knowledge enabled:  "
            f"{use_knowledge}"
        )

        print(
            f"Output limit:       "
            f"{num_predict} tokens"
        )

        print(
            f"KB search:          "
            f"{knowledge_time:.4f}s"
        )

        print(
            f"Context chars:      "
            f"{len(context)}"
        )

        print("-" * 65)

        request_start = time.perf_counter()

        response = ollama.chat(
            model=model,

            messages=[
                {
                    "role": "user",
                    "content": prompt
                }
            ],

            stream=False,

            options={
                "num_predict": num_predict
            },

            keep_alive=-1
        )

        request_time = (
            time.perf_counter()
            - request_start
        )

        total_time = (
            time.perf_counter()
            - total_start
        )

        # -----------------------------------------------------
        # OLLAMA NATIVE TIMING
        # -----------------------------------------------------

        total_duration = response.get(
            "total_duration",
            0
        )

        load_duration = response.get(
            "load_duration",
            0
        )

        prompt_eval_duration = response.get(
            "prompt_eval_duration",
            0
        )

        eval_duration = response.get(
            "eval_duration",
            0
        )

        prompt_eval_count = response.get(
            "prompt_eval_count",
            0
        )

        eval_count = response.get(
            "eval_count",
            0
        )

        print(
            f"Ollama request:     "
            f"{request_time:.4f}s"
        )

        print(
            f"Ollama total:       "
            f"{total_duration / 1e9:.4f}s"
        )

        print(
            f"Model load:         "
            f"{load_duration / 1e9:.4f}s"
        )

        print(
            f"Prompt evaluation:  "
            f"{prompt_eval_duration / 1e9:.4f}s"
        )

        print(
            f"Generation:         "
            f"{eval_duration / 1e9:.4f}s"
        )

        print(
            f"Prompt tokens:      "
            f"{prompt_eval_count}"
        )

        print(
            f"Output tokens:      "
            f"{eval_count}"
        )

        if eval_duration > 0:

            speed = (
                eval_count
                /
                (eval_duration / 1e9)
            )

            print(
                f"Generation speed:   "
                f"{speed:.2f} tokens/s"
            )

        print(
            f"TOTAL APPLICATION:  "
            f"{total_time:.4f}s"
        )

        print("=" * 65)
        print()

        return response

    # =========================================================
    # REFRESH KNOWLEDGE
    # =========================================================

    def refresh_knowledge(self):

        return self.knowledge.refresh()