from starlette.middleware.base import BaseHTTPMiddleware
from fastapi import Request
from jose import jwt, JWTError
from fastapi.responses import JSONResponse


class AuthMiddleware(BaseHTTPMiddleware):

    def __init__(self, app, SECRET_KEY, ALGORITHM, public_paths=None):
        super().__init__(app)

        self.secret_key = SECRET_KEY
        self.algorithm = ALGORITHM
        self.public_paths = public_paths 

    async def dispatch(self, request: Request, call_next):

        if request.url.path in self.public_paths:
            return await call_next(request)

        auth_header = request.headers.get("Authorization")

        if not auth_header or not auth_header.startswith("Bearer "):
            return JSONResponse(status_code=401,content={ "Authorization token missing"})

        token = auth_header.split(" ")[1]

        try:
            payload = jwt.decode(
                token,self.secret_key,algorithms=[self.algorithm])

            request.state.user = payload

        except JWTError:
            return JSONResponse(status_code=401,content={"detail": "Invalid or expired token"})

        return await call_next(request)