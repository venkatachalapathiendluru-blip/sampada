import logging
import uuid


logger = logging.getLogger("edr.request")


class RequestCorrelationMiddleware:
    """Attach a safe correlation ID without logging request bodies or credentials."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex
        request_id = request_id[:128]
        request.correlation_id = request_id
        try:
            response = self.get_response(request)
        except Exception:
            logger.exception(
                "request_failed request_id=%s method=%s path=%s",
                request_id,
                request.method,
                request.path,
            )
            raise
        response["X-Request-ID"] = request_id
        logger.info(
            "request_complete request_id=%s method=%s path=%s status=%s",
            request_id,
            request.method,
            request.path,
            response.status_code,
        )
        return response
