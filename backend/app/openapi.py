"""Print the API's OpenAPI schema as JSON, for the frontend's generated types.

Run from the repo root with `pnpm api:types` (no server needed: FastAPI builds the schema from
the routes and Pydantic models in memory). In ASP.NET this is like exporting swagger.json with
the Swashbuckle CLI at build time.
"""

import json
import sys

from app.main import app


def main() -> None:
    json.dump(app.openapi(), sys.stdout, indent=2, ensure_ascii=False)
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()
