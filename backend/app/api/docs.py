"""Serve the API documentation without external assets."""

from fastapi import FastAPI, Request
from fastapi.openapi.docs import (
    get_redoc_html,
    get_swagger_ui_html,
    get_swagger_ui_oauth2_redirect_html,
)
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

from app.core.config import BACKEND_ROOT

ASSETS = "/static/swagger"


def register_docs(app: FastAPI) -> None:
    # Keep private uploads outside the public mount.
    app.mount(ASSETS, StaticFiles(directory=BACKEND_ROOT / "static" / "swagger"), name="swagger")
    schema = app.openapi_url
    if not schema:
        return
    redirect = app.swagger_ui_oauth2_redirect_url

    async def swagger(request: Request) -> HTMLResponse:
        root = request.scope.get("root_path", "").rstrip("/")
        base = root + ASSETS
        return get_swagger_ui_html(
            openapi_url=root + schema,
            title=f"{app.title} - Swagger UI",
            swagger_js_url=f"{base}/swagger-ui/swagger-ui-bundle.js",
            swagger_css_url=f"{base}/swagger-ui/swagger-ui.css",
            swagger_favicon_url=f"{base}/favicon.png",
            oauth2_redirect_url=root + redirect if redirect else None,
            init_oauth=app.swagger_ui_init_oauth,
            swagger_ui_parameters=app.swagger_ui_parameters,
        )

    async def oauth_redirect(request: Request) -> HTMLResponse:
        return get_swagger_ui_oauth2_redirect_html()

    async def redoc(request: Request) -> HTMLResponse:
        root = request.scope.get("root_path", "").rstrip("/")
        base = root + ASSETS
        return get_redoc_html(
            openapi_url=root + schema,
            title=f"{app.title} - ReDoc",
            redoc_js_url=f"{base}/redoc/bundles/redoc.standalone.js",
            redoc_favicon_url=f"{base}/favicon.png",
            with_google_fonts=False,
        )

    app.add_route("/docs", swagger, include_in_schema=False)
    app.add_route("/redoc", redoc, include_in_schema=False)
    if redirect:
        app.add_route(redirect, oauth_redirect, include_in_schema=False)
