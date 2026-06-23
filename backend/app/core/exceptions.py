from fastapi import Request, status
from fastapi.responses import JSONResponse

class ResearchMindException(Exception):
    """Base exception for ResearchMind AI application"""
    def __init__(self, message: str, error_code: str = "INTERNAL_ERROR", status_code: int = 500):
        super().__init__(message)
        self.message = message
        self.error_code = error_code
        self.status_code = status_code

class DatabaseException(ResearchMindException):
    def __init__(self, message: str, error_code: str = "DATABASE_ERROR"):
        super().__init__(message, error_code, status.HTTP_500_INTERNAL_SERVER_ERROR)

class LLMException(ResearchMindException):
    def __init__(self, message: str, error_code: str = "LLM_SERVICE_ERROR"):
        super().__init__(message, error_code, status.HTTP_502_BAD_GATEWAY)

class DocumentNotIndexedException(ResearchMindException):
    def __init__(self, message: str = "Document is not indexed. Please index it first."):
        super().__init__(message, "DOCUMENT_NOT_INDEXED", status.HTTP_400_BAD_REQUEST)

class UnauthorizedException(ResearchMindException):
    def __init__(self, message: str = "Access denied."):
        super().__init__(message, "UNAUTHORIZED", status.HTTP_403_FORBIDDEN)

def register_exception_handlers(app):
    @app.exception_handler(ResearchMindException)
    def handle_custom_exception(request: Request, exc: ResearchMindException):
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "success": False,
                "message": exc.message,
                "error_code": exc.error_code
            }
        )

    @app.exception_handler(Exception)
    def handle_global_exception(request: Request, exc: Exception):
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "success": False,
                "message": str(exc) or "An unexpected error occurred.",
                "error_code": "UNKNOWN_ERROR"
            }
        )
