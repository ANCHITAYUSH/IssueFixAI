from github_client import GitHubClient
from llm_client import LLMClient

from prompts import (
    SYSTEM_INSTRUCTION,
    build_fix_prompt
)


def main():

    github = GitHubClient()
    llm = LLMClient()

    print("=" * 45)
    print("IssueFix AI")
    print("=" * 45)

    issue_url = input(
        "\nEnter GitHub issue URL: "
    ).strip()

    issue = github.get_issue(issue_url)

    print("\nIssue:", issue["title"])
    print("Description:", issue["body"])

    comments = github.get_comments(
        issue["owner"],
        issue["repository"],
        issue["number"]
    )

    print(
        "\nComments retrieved:",
        len(comments)
    )

    file_path = input(
        "\nEnter relevant source file path: "
    ).strip()

    source_code = github.get_file(
        issue["owner"],
        issue["repository"],
        file_path
    )

    if len(source_code) > 30000:
        raise ValueError(
            "Source file is too large for this prototype"
        )

    prompt = build_fix_prompt(
        issue=issue,
        comments=comments,
        file_path=file_path,
        source_code=source_code
    )

    print("\nAnalyzing issue...")

    result = llm.generate(
        prompt=prompt,
        system_instruction=SYSTEM_INSTRUCTION
    )

    print("\nPROPOSED FIX")
    print("=" * 45)
    print(result)


if __name__ == "__main__":

    try:
        main()

    except Exception as error:
        print("Error:", error)