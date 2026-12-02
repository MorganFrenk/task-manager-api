"""OpenAPI post-processing: document the error responses of every operation.

The errors follow from the operation itself (a request body can be invalid,
a protected endpoint needs a token, a path with an id can miss), so they are
derived here once instead of being repeated in every @extend_schema.
"""

ERROR_SCHEMAS = {
    "ErrorDetail": {
        "type": "object",
        "properties": {"detail": {"type": "string"}},
        "required": ["detail"],
    },
    "ValidationErrors": {
        "type": "object",
        "description": "Field name (or non_field_errors) mapped to its error messages.",
        "additionalProperties": {"type": "array", "items": {"type": "string"}},
    },
}


def _error(description: str, schema: str) -> dict:
    return {
        "description": description,
        "content": {"application/json": {"schema": {"$ref": f"#/components/schemas/{schema}"}}},
    }


def add_error_responses(result: dict, generator, request, public: bool) -> dict:
    """drf-spectacular postprocessing hook adding 400/401/403/404 responses."""
    result.setdefault("components", {}).setdefault("schemas", {}).update(ERROR_SCHEMAS)
    for path, operations in result["paths"].items():
        for method, operation in operations.items():
            responses = operation["responses"]
            if "requestBody" in operation:
                responses.setdefault("400", _error("Invalid input.", "ValidationErrors"))
            security = operation.get("security", [])
            # An empty requirement ({}) means anonymous access is allowed.
            if security and {} not in security:
                responses.setdefault(
                    "401", _error("Missing, invalid or expired access token.", "ErrorDetail")
                )
            if method in {"put", "patch", "delete"} and "{id}" in path:
                responses.setdefault(
                    "403", _error("Only the author can modify or delete it.", "ErrorDetail")
                )
            if "{" in path:
                responses.setdefault(
                    "404", _error("Not found or not visible to the current user.", "ErrorDetail")
                )
    return result
