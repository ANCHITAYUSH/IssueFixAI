from github_client import GitHubClient
from repository_explorer import RepositoryExplorer

from embedding_service import EmbeddingService
from repository_indexer import RepositoryIndexer

from semantic_search import SemanticSearch
from keyword_ranker import KeywordRanker
from hybrid_ranker import HybridRanker

from config import RETRIEVAL_TOP_K


def main():

    # Initialize existing GitHub services.
    github = GitHubClient()
    explorer = RepositoryExplorer(github)

    # Initialize the new local retrieval services.
    embeddings = EmbeddingService()

    indexer = RepositoryIndexer(
        github,
        embeddings
    )

    semantic_search = SemanticSearch(embeddings)

    keyword_ranker = KeywordRanker()
    hybrid_ranker = HybridRanker()

    # Retrieve a GitHub issue.
    issue_url = input(
        "Enter GitHub issue URL: "
    ).strip()

    issue = github.get_issue(issue_url)

    print("\nIssue:", issue["title"])

    # Explore the repository.
    repository = explorer.explore(
        issue["owner"],
        issue["repository"]
    )

    # Prioritize keyword matches when the repository
    # exceeds our maximum indexing capacity.
    candidates = keyword_ranker.rank(
        issue,
        repository["files"],
        top_k=len(repository["files"])
    )

    # Build the repository's vector index.
    index = indexer.build_index(
        owner=issue["owner"],
        repo=issue["repository"],
        files=candidates,
        commit_sha=repository["commit_sha"]
    )

    print("\nIndexed files:", index["indexed_files"])
    print("Code chunks:", len(index["chunks"]))
    print("Embedding shape:", index["vectors"].shape)

    print(
        "Indexing latency:",
        round(index["latency"], 2),
        "seconds"
    )

    # Allow multiple queries against the same index.
    # This avoids downloading and embedding the
    # repository again for every experiment.
    while True:

        query = input(
            "\nSearch query (/exit to stop): "
        ).strip()

        if query == "/exit":
            break

        if not query:
            continue

        # Build an issue-like object for the
        # existing Day 2 keyword ranker.
        query_issue = {
            "title": query,
            "body": ""
        }

        lexical_results = keyword_ranker.rank(
            query_issue,
            repository["files"],
            top_k=RETRIEVAL_TOP_K
        )

        semantic_results = semantic_search.search_files(
            query,
            index
        )

        hybrid_results = hybrid_ranker.rank(
            lexical_results,
            semantic_results
        )

        print("\nLEXICAL SEARCH")

        for item in lexical_results[:5]:

            print(
                item["path"],
                item["keyword_score"]
            )

        print("\nSEMANTIC SEARCH")

        for item in semantic_results[:5]:

            print(
                item["path"],
                round(item["semantic_score"], 4),
                item["best_symbol"]
            )

        print("\nHYBRID SEARCH")

        for item in hybrid_results[:5]:

            print(
                item["path"],
                round(item["rrf_score"], 5)
            )


if __name__ == "__main__":
    main()
