# Feature: FastAPI Request Logging Middleware

## Feature Description
Add comprehensive HTTP request logging middleware to the FastAPI webhook server (`trigger_webhook.py`) to capture all incoming requests with method, path, timestamp, response status, and processing duration. This middleware will provide visibility into all webhook requests, enabling better debugging, monitoring, and troubleshooting of the ADW system's webhook endpoint. The logging will follow the existing logging patterns used in the ADW system, utilizing structured logging with timestamps and appropriate log levels.

## User Story
As a DevOps engineer or system administrator
I want to see detailed logs of all incoming HTTP requests to the webhook server
So that I can debug issues, monitor traffic patterns, analyze performance, and troubleshoot webhook processing failures

## Problem Statement
The current FastAPI webhook server (`trigger_webhook.py`) lacks comprehensive request logging. While the application logs some events (like webhook receipt and background process launches), there is no systematic logging of all HTTP requests including their methods, paths, response status codes, and processing times. This makes it difficult to:
- Debug webhook delivery issues from GitHub
- Monitor server health and traffic patterns
- Analyze performance bottlenecks
- Troubleshoot failed requests
- Audit webhook activity for security purposes

## Solution Statement
Implement a FastAPI middleware component that intercepts all incoming HTTP requests before they reach endpoint handlers and logs them after processing. The middleware will capture:
- HTTP method (GET, POST, etc.)
- Request path and query parameters
- Timestamp of request arrival
- Response status code
- Request processing duration
- Client IP address (useful for debugging webhook sources)

The logging will integrate seamlessly with FastAPI's request/response lifecycle and use Python's standard logging module to maintain consistency with the existing ADW logging infrastructure. The middleware will be non-blocking and have minimal performance impact.

## Relevant Files
Use these files to implement the feature:

- **trigger_webhook.py** (line 35) - Main FastAPI application where middleware will be added
  - Currently defines the FastAPI app instance and endpoints
  - Middleware will be registered with this app instance
  - Already imports FastAPI and Request from fastapi module
  - Uses print statements for logging (will be enhanced with structured logging)

- **utils.py** (lines 15-67) - Existing logging utilities
  - Contains `setup_logger()` and `get_logger()` functions
  - Provides structured logging with file and console handlers
  - Uses ADW ID-based logging pattern
  - Will serve as reference for logging style and patterns

### New Files
- **test_request_logging.py** - Unit and integration tests for the request logging middleware
  - Test middleware logs all HTTP methods
  - Test timestamp formatting
  - Test performance metrics (duration calculation)
  - Test error handling for failed requests
  - Test integration with FastAPI test client

## Implementation Plan

### Phase 1: Foundation
Create the logging middleware infrastructure with proper imports and basic structure. Set up Python's standard logging module with appropriate formatting that matches the existing ADW logging style. Ensure the middleware can intercept requests and responses without breaking existing functionality.

### Phase 2: Core Implementation
Implement the core middleware logic to capture request details (method, path, client IP) before processing, execute the endpoint handler, capture response details (status code, processing duration) after processing, and emit structured log messages. The middleware should handle exceptions gracefully and log error conditions appropriately.

### Phase 3: Integration
Register the middleware with the FastAPI application instance in `trigger_webhook.py`, ensuring it applies to all endpoints (including `/gh-webhook` and `/health`). Configure appropriate log levels (INFO for successful requests, WARNING for client errors, ERROR for server errors). Test the middleware with both successful and failing requests to ensure comprehensive coverage.

## Step by Step Tasks

### 1. Set up logging infrastructure
- Import required modules (logging, time) at the top of `trigger_webhook.py`
- Configure a dedicated logger for request logging using Python's `logging.getLogger("adw.webhook.requests")`
- Set up log formatting to include timestamp, log level, and message (consistent with `utils.py` patterns)
- Ensure logs are written to both console and optionally to file

### 2. Create request logging middleware function
- Define an async middleware function using FastAPI's `@app.middleware("http")` decorator
- Accept `request: Request` and `call_next` callable as parameters (standard FastAPI middleware signature)
- Extract request metadata: method, path, query params, and client host
- Record start timestamp using `time.time()` for duration calculation
- Call `await call_next(request)` to process the request through the endpoint handler
- Capture response and calculate processing duration
- Return the response unchanged to maintain transparency

### 3. Implement structured logging output
- Log request details at INFO level: `"{method} {path}" status={status_code} duration={duration}ms ip={client_ip}`
- Include query parameters in the log if present
- Format duration in milliseconds with 2 decimal places for readability
- Add conditional log levels based on status code:
  - INFO for 2xx and 3xx responses
  - WARNING for 4xx responses (client errors)
  - ERROR for 5xx responses (server errors)

### 4. Add error handling and edge cases
- Wrap middleware logic in try/except to handle unexpected errors
- Log exceptions that occur during request processing
- Ensure middleware doesn't interfere with FastAPI's exception handlers
- Handle cases where response might not have standard attributes
- Test with malformed requests to ensure robustness

### 5. Create comprehensive test suite
- Write unit tests for the middleware function using FastAPI's `TestClient`
- Test all HTTP methods (GET, POST, PUT, DELETE)
- Test successful requests (200 status codes)
- Test client errors (404, 400 status codes)
- Test server errors (500 status codes) by creating a test endpoint that raises exceptions
- Verify log messages contain expected fields (method, path, status, duration)
- Test with query parameters to ensure they are logged
- Use pytest fixtures for test client setup

### 6. Integrate middleware with existing endpoints
- Register the middleware in `trigger_webhook.py` after the FastAPI app is created (around line 35)
- Ensure it runs for both `/gh-webhook` and `/health` endpoints
- Test with actual webhook payloads to verify no interference with business logic
- Verify existing functionality (webhook processing, health checks) continues to work

### 7. Update documentation and add usage examples
- Add inline code comments explaining the middleware behavior
- Document the log format in the module docstring of `trigger_webhook.py`
- Provide example log output in comments showing what operators should expect
- No separate README needed - keep documentation in code

### 8. Run validation commands
- Execute all validation commands listed below to ensure the feature works correctly with zero regressions
- Verify logs appear in console with correct format
- Test by starting the server and making sample requests
- Confirm all tests pass and no existing functionality is broken

## Testing Strategy

### Unit Tests
- **Test middleware registration**: Verify the middleware is properly registered with the FastAPI app
- **Test log message format**: Verify log messages contain method, path, status, duration, and IP
- **Test duration calculation**: Mock time to verify duration is calculated correctly
- **Test different HTTP methods**: Test GET, POST, PUT, DELETE, PATCH
- **Test log levels by status code**:
  - 200, 201 responses → INFO level
  - 404, 400 responses → WARNING level
  - 500, 503 responses → ERROR level

### Integration Tests
- **Test with TestClient**: Use FastAPI's TestClient to make real requests and capture logs
- **Test existing endpoints**: Verify `/gh-webhook` POST endpoint logs correctly
- **Test health endpoint**: Verify `/health` GET endpoint logs correctly
- **Test with GitHub webhook payloads**: Use realistic webhook payloads to ensure no interference
- **Test concurrent requests**: Send multiple requests to verify thread safety

### Edge Cases
- **Malformed requests**: Requests with invalid JSON or missing headers
- **Large payloads**: Webhook payloads with large issue descriptions
- **Slow endpoints**: Endpoints that take several seconds to process (verify duration is accurate)
- **Exceptions in endpoints**: Verify middleware logs correctly even when endpoints raise exceptions
- **Missing client IP**: Handle cases where request.client might be None
- **Query parameters**: Verify query params are logged correctly when present

## Acceptance Criteria
- [ ] All incoming HTTP requests to any endpoint are logged
- [ ] Log messages include: HTTP method, path, status code, duration in milliseconds, and client IP
- [ ] Duration is accurately calculated and formatted in milliseconds (e.g., "123.45ms")
- [ ] Log levels are appropriate: INFO for success, WARNING for 4xx, ERROR for 5xx
- [ ] Middleware does not interfere with existing webhook processing or health check functionality
- [ ] All tests pass with 100% coverage of the middleware code
- [ ] Logs are written to console in a structured, parseable format
- [ ] Performance impact is negligible (< 1ms overhead per request)
- [ ] Existing print statements in the application continue to work alongside structured logs
- [ ] The feature works correctly when the server is started with `uv run trigger_webhook.py`

## Validation Commands
Execute every command to validate the feature works correctly with zero regressions.

- `cd /Users/rincewind/Ix/ai/tac/tac-2/tac-4/adws && uv run pytest test_request_logging.py -v` - Run all request logging middleware tests
- `cd /Users/rincewind/Ix/ai/tac/tac-2/tac-4/adws && uv run pytest test_request_logging.py::test_logs_all_http_methods -v` - Verify all HTTP methods are logged
- `cd /Users/rincewind/Ix/ai/tac/tac-2/tac-4/adws && uv run pytest test_request_logging.py::test_log_format_includes_required_fields -v` - Verify log format is correct
- `cd /Users/rincewind/Ix/ai/tac/tac-2/tac-4/adws && uv run pytest test_request_logging.py::test_log_levels_by_status_code -v` - Verify log levels match status codes
- `cd /Users/rincewind/Ix/ai/tac/tac-2/tac-4/adws && uv run pytest test_request_logging.py::test_middleware_does_not_interfere -v` - Verify no interference with existing endpoints
- `cd /Users/rincewind/Ix/ai/tac/tac-2/tac-4/adws && uv run pytest test_request_logging.py -v --cov=trigger_webhook --cov-report=term` - Run with coverage report to ensure middleware code is fully tested
- `cd /Users/rincewind/Ix/ai/tac/tac-2/tac-4/adws && uv run python -c "import trigger_webhook; print('Import successful')"` - Verify no syntax errors in modified file
- `cd /Users/rincewind/Ix/ai/tac/tac-2/tac-4/adws && timeout 5 uv run trigger_webhook.py &` - Start server briefly to verify it starts without errors (background test)

## Notes

### Dependencies
- No new dependencies required - uses standard library `logging` and `time` modules
- FastAPI middleware feature is built-in and already available
- Testing will use `pytest` which should be added to dependencies if not present: `uv add --dev pytest pytest-cov`

### Performance Considerations
- The middleware uses `time.time()` which has minimal overhead (microseconds)
- Logging to console is buffered by Python and has negligible impact
- Consider adding optional file logging in the future if persistent logs are needed
- The middleware runs for every request but is non-blocking and async-compatible

### Future Enhancements
- Add optional structured logging to file (JSON format) for log aggregation systems
- Add request/response body logging (with size limits and sensitive data filtering)
- Add correlation IDs to track request chains across services
- Integrate with existing ADW ID tracking for webhook-triggered workflows
- Add metrics collection (request counts, latency percentiles) for monitoring dashboards
- Add configurable log levels via environment variables

### Security Considerations
- Be careful not to log sensitive data from request headers (authorization tokens, etc.)
- Client IP logging is safe and useful for debugging
- Webhook payloads may contain GitHub tokens - ensure they are not logged
- Consider adding log sampling for high-traffic scenarios to prevent log flooding

### Integration with Existing ADW System
- The logging pattern follows the same style as `utils.py` (timestamp, level, message)
- Request logs will appear alongside existing print statements in the console
- The logger name `adw.webhook.requests` clearly identifies the source
- Future work could integrate with the ADW ID-based logging system for end-to-end tracing
