
from github_client import GitHubClient
from repository_explorer import RepositoryExplorer


def main():

    # Initialize the GitHub API service.
    github = GitHubClient()

    # Inject the GitHub service into our explorer.
    explorer = RepositoryExplorer(github)

    # Accept a GitHub issue URL from the user.
    url = input("Enter GitHub issue URL: ")

    # We only need the owner and repository here.
    # The underscore indicates an unused value.
    owner, repo, _ = github.parse_issue_url(url)

    # Retrieve the repository inventory.
    result = explorer.explore(owner, repo)

    print("\nDefault branch:", result["default_branch"])
    print("Commit SHA:", result["commit_sha"])
    print("Total entries:", result["total_entries"])
    print("Eligible files:", len(result["files"]))

    print("\nRepository files:")

    # Enumerate all files that passed our filters.
    for file in result["files"]:

        print(
            file["path"],
            "-",
            file["size"],
            "bytes"
        )


# Execute main only when this file is run directly.
# Importing this module will not trigger API requests.
if __name__ == "__main__":
    main()
