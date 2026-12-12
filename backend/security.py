
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse


TRUSTED_ORIGINS = {
    "http://localhost:3000",
    "http://localhost:8000"
}


class OriginProtectionMiddleware(BaseHTTPMiddleware):

    async def dispatch(self, request, call_next):

        if request.url.path.startswith("/api/"):

            if request.method not in {
                "GET",
                "HEAD",
                "OPTIONS"
            }:

                origin = request.headers.get("origin")

                if origin not in TRUSTED_ORIGINS:

                    return JSONResponse(
                        status_code=403,
                        content={
                            "detail": "Untrusted request origin"
                        }
                    )

        return await call_next(request)
