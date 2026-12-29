import time

from core.knowledge_base import KnowledgeBase


def print_header():

    print()
    print("=" * 60)
    print("              JAYESH KNOWLEDGE BASE")
    print("=" * 60)
    print()


def main():

    print_header()

    print("Loading local knowledge...")

    start = time.time()

    kb = KnowledgeBase()

    load_time = time.time() - start

    print()
    print(
        f"Loaded {len(kb.documents)} document(s)"
    )

    print(
        f"Loading time: {load_time:.2f} seconds"
    )

    print()
    print("-" * 60)

    if not kb.documents:

        print(
            "No supported files found in knowledge/"
        )

        input(
            "\nPress Enter to exit..."
        )

        return

    print("Available documents:")

    for filename in kb.documents:

        print(
            f"  📄 {filename}"
        )

    print()
    print("-" * 60)

    while True:

        query = input(
            "\n🔎 Search (or type 'exit'): "
        ).strip()

        if query.lower() == "exit":

            break

        if not query:

            continue

        start = time.time()

        results = kb.search(
            query,
            max_results=3
        )

        search_time = (
            time.time() - start
        )

        print()
        print("=" * 60)

        if not results:

            print(
                "No relevant information found."
            )

        else:

            print(
                f"Found {len(results)} relevant result(s)"
            )

            print(
                f"Search time: {search_time:.4f} seconds"
            )

            print()

            for number, result in enumerate(
                results,
                start=1
            ):

                print(
                    f"[{number}] "
                    f"{result['filename']}"
                )

                print(
                    f"Relevance score: "
                    f"{result['score']}"
                )

                print()

                print(
                    result["content"][
                        :1000
                    ]
                )

                print()
                print("-" * 60)

    print()
    print("Knowledge Base test finished.")


if __name__ == "__main__":

    main()