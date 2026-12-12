
from google.genai import types

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    ValidationError
)


# =============================================
# TOOL ARGUMENT SCHEMAS
# =============================================

class ToolArguments(BaseModel):

    # Reject unexpected fields and invalid types.
    model_config = ConfigDict(
        extra="forbid",
        strict=True
    )


class ListFilesArguments(ToolArguments):

    # Optional repository directory prefix.
    prefix: str = Field(
        default="",
        max_length=500
    )

    # Restrict the maximum number of results.
    limit: int = Field(
        default=20,
        ge=1,
        le=50
    )


class SearchFilesArguments(ToolArguments):

    # Require a nonempty search query.
    query: str = Field(
        min_length=1,
        max_length=200
    )


class ReadFileArguments(ToolArguments):

    # Require a repository-relative file path.
    path: str = Field(
        min_length=1,
        max_length=500
    )


class RepositoryInfoArguments(ToolArguments):

    # This tool does not require arguments.
    pass


# =============================================
# TOOL REGISTRY
# =============================================

class ToolRegistry:

    def __init__(self, repository_tools):

        # Explicitly register permitted functions.
        #
        # Never use eval() or arbitrary getattr()
        # to execute model-generated function names.
        self.tools = {

            "list_files": {
                "function": repository_tools.list_files,
                "schema": ListFilesArguments,
                "description": (
                    "List eligible repository files "
                    "under an optional directory prefix."
                )
            },

            "search_files": {
                "function": repository_tools.search_files,
                "schema": SearchFilesArguments,
                "description": (
                    "Search repository filenames and "
                    "paths using keywords."
                )
            },

            "read_file": {
                "function": repository_tools.read_file,
                "schema": ReadFileArguments,
                "description": (
                    "Read an eligible source file at "
                    "the pinned repository commit."
                )
            },

            "get_repository_info": {
                "function": (
                    repository_tools.get_repository_info
                ),
                "schema": RepositoryInfoArguments,
                "description": (
                    "Return repository metadata, "
                    "collected paths and context budget."
                )
            }
        }

    def get_declarations(self):
        """
        Convert registered tools into Gemini
        function declarations.
        """

        declarations = []

        for name, tool in self.tools.items():

            # Generate a JSON schema from the
            # corresponding Pydantic model.
            schema = (
                tool["schema"].model_json_schema()
            )

            # Use a simple provider-facing schema.
            #
            # More detailed constraints are enforced
            # locally by Pydantic during execution.
            properties = {}

            for field_name, field in (
                schema.get("properties", {}).items()
            ):

                properties[field_name] = {
                    "type": field["type"]
                }

            parameters = {
                "type": "object",
                "properties": properties
            }

            # Include required fields when present.
            if schema.get("required"):

                parameters["required"] = (
                    schema["required"]
                )

            # Create the Gemini tool declaration.
            declaration = types.FunctionDeclaration(
                name=name,
                description=tool["description"],
                parameters_json_schema=parameters
            )

            declarations.append(declaration)

        # Gemini expects tools containing one or
        # more function declarations.
        return [
            types.Tool(
                function_declarations=declarations
            )
        ]

    def execute(self, name, arguments):
        """
        Validate and execute a permitted tool.
        """

        # Reject unknown tool names.
        if name not in self.tools:

            return {
                "ok": False,
                "error": "Unknown or unauthorized tool"
            }

        tool = self.tools[name]

        try:

            # Validate the arguments generated
            # by Gemini before execution.
            validated = tool["schema"].model_validate(
                arguments
            )

            # Convert validated arguments into
            # Python keyword arguments.
            kwargs = validated.model_dump()

            # Execute the explicitly registered function.
            result = tool["function"](
                **kwargs
            )

            return {
                "ok": True,
                "result": result
            }

        except ValidationError:

            # Avoid returning raw validation inputs
            # or unnecessary internal details.
            return {
                "ok": False,
                "error": "Invalid tool arguments"
            }

        except ValueError as error:

            # Return controlled application errors.
            return {
                "ok": False,
                "error": str(error)
            }

        except Exception:

            # Do not expose internal stack traces,
            # credentials or HTTP details to the LLM.
            return {
                "ok": False,
                "error": "Tool execution failed"
            }
